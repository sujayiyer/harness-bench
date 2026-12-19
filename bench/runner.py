"""Resumable, cached, rate-limited experiment runner.

Every finished run is written atomically to cache/runs/ under a hash of
(task content, harness, model spec, seed, harness version), so a crash or Ctrl-C loses at most the
run in flight and a rerun skips everything already done. Rate-limit / connection errors are retried
with backoff and never cached; a provider's daily quota stops that model until the next run.

  uv run python -m bench.runner                                  # config/experiment.yaml
  uv run python -m bench.runner --models llama3.2-3b --harnesses react --limit 10 --seeds 0
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

import yaml

from bench.graders.exact import grade
from bench.harnesses import HARNESSES
from bench.harnesses.common import RunResult, TransientModelError
from bench.models import ROOT, DailyLimitReached, ModelSpec, RateLimiter, get_spec, make_chat_model
from bench.tasks import Task, load_tasks
from bench.world import World

HARNESS_VERSION = "2"  # bump when harness prompts/graphs change, to invalidate the cache
RUNS_DIR = ROOT / "cache" / "runs"
RETRIES = 4


@dataclass(frozen=True)
class Cell:
    task: Task
    harness: str
    spec: ModelSpec
    seed: int

    @property
    def key(self) -> str:
        payload = {"task": self.task.model_dump(mode="json"), "harness": self.harness,
                   "model": self.spec.__dict__, "seed": self.seed, "version": HARNESS_VERSION}
        return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:16]

    @property
    def path(self) -> Path:
        return RUNS_DIR / self.harness / self.spec.name / f"{self.task.id}__s{self.seed}__{self.key}.json"


def load_cached(cell: Cell) -> dict | None:
    return json.loads(cell.path.read_text()) if cell.path.exists() else None


def save(cell: Cell, record: dict) -> None:
    cell.path.parent.mkdir(parents=True, exist_ok=True)
    tmp = cell.path.with_suffix(".tmp")
    tmp.write_text(json.dumps(record, indent=1))
    os.replace(tmp, cell.path)  # atomic: a killed process never leaves a half-written record


def grade_result(task: Task, result: RunResult) -> dict:
    world = World()
    world.bookings, world.orders = list(result.bookings), list(result.orders)
    g = grade(task, result.answer, world)
    return {"passed": g.passed, "reason": g.reason}


def execute(cell: Cell, limiter: RateLimiter, callbacks: list | None = None) -> dict:
    """Run one cell with retry/backoff on transient errors; return the record to cache."""
    for attempt in range(RETRIES):
        try:
            model = make_chat_model(cell.spec, cell.seed)
            result = HARNESSES[cell.harness](cell.task, cell.spec, model, cell.seed, callbacks, limiter)
            return {"key": cell.key, "result": result.model_dump(mode="json"), "grade": grade_result(cell.task, result)}
        except TransientModelError as e:
            wait = 10 * 2 ** attempt
            print(f"    transient error ({e}); retry in {wait}s")
            time.sleep(wait)
    raise TransientModelError(f"{cell.task.id}: gave up after {RETRIES} attempts")


def cells(tasks: list[Task], harnesses: list[str], models: list[str], seeds: list[int]) -> Iterator[Cell]:
    """Order: seed -> model -> harness -> task, so a partial run covers all harnesses evenly."""
    for seed in seeds:
        for model in models:
            spec = get_spec(model)
            for harness in harnesses:
                for task in tasks:
                    yield Cell(task, harness, spec, seed)


def run_experiment(tasks: list[Task], harnesses: list[str], models: list[str], seeds: list[int],
                   callbacks_for=None) -> dict[str, int]:
    """Run all missing cells. `callbacks_for(cell)` may return LangChain callbacks (e.g. Langfuse)."""
    limiters = {m: RateLimiter(get_spec(m)) for m in models}
    stats = {"cached": 0, "ran": 0, "skipped": 0}
    blocked: set[str] = set()
    todo = list(cells(tasks, harnesses, models, seeds))
    for n, cell in enumerate(todo, 1):
        if cell.spec.name in blocked:
            stats["skipped"] += 1
            continue
        if load_cached(cell):
            stats["cached"] += 1
            continue
        try:
            record = execute(cell, limiters[cell.spec.name], callbacks_for(cell) if callbacks_for else None)
        except DailyLimitReached as e:
            print(f"  {e} — skipping the rest of {cell.spec.name} for today")
            blocked.add(cell.spec.name)
            stats["skipped"] += 1
            continue
        except TransientModelError as e:
            print(f"  {e} — left for the next run")
            stats["skipped"] += 1
            continue
        save(cell, record)
        stats["ran"] += 1
        r, g = record["result"], record["grade"]
        print(f"[{n}/{len(todo)}] {cell.harness:<12} {cell.spec.name:<14} {cell.task.id:<16} s{cell.seed} "
              f"{'PASS' if g['passed'] else 'fail'} {r['status']:<16} steps={r['llm_calls']:<2} {r['latency_s']:.1f}s",
              flush=True)
    return stats


def _parse() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--experiment", default=str(ROOT / "config" / "experiment.yaml"))
    p.add_argument("--harnesses", nargs="+")
    p.add_argument("--models", nargs="+")
    p.add_argument("--seeds", nargs="+", type=int)
    p.add_argument("--split", choices=["core", "heldout", "all"])
    p.add_argument("--tasks", nargs="+", help="task ids (default: all in split)")
    p.add_argument("--limit", type=int, help="first N tasks only")
    p.add_argument("--langfuse", action="store_true", help="trace runs to Langfuse (needs .env keys)")
    return p.parse_args()


def main() -> None:
    args = _parse()
    exp = yaml.safe_load(Path(args.experiment).read_text())
    tasks = load_tasks(args.split or exp.get("tasks", "core"))
    if args.tasks:
        tasks = [t for t in tasks if t.id in set(args.tasks)]
    tasks = tasks[: args.limit] if args.limit else tasks
    harnesses, models = args.harnesses or exp["harnesses"], args.models or exp["models"]
    seeds = args.seeds if args.seeds is not None else exp["seeds"]
    callbacks_for = None
    if args.langfuse:
        from bench.langfuse_io import callbacks_for_cell
        callbacks_for = callbacks_for_cell
    print(f"{len(tasks)} tasks x {len(harnesses)} harnesses x {len(models)} models x {len(seeds)} seeds")
    stats = run_experiment(tasks, harnesses, models, seeds, callbacks_for)
    print(f"done: {stats}")
    if args.langfuse:
        from bench.langfuse_io import flush
        flush()


if __name__ == "__main__":
    main()
