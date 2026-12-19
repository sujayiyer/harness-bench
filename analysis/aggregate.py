"""Aggregate cached runs -> results/*.json (the only data source for the website).

  uv run python -m analysis.aggregate

Writes leaderboard.json, heatmap.json, categories.json, failures.json and meta.json.
Models listed in config/models.yaml but with no runs yet appear with null values, never made-up ones.
"""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone

from analysis.stats import bootstrap_ci
from bench.harnesses import HARNESSES
from bench.models import ROOT, model_specs
from bench.runner import RUNS_DIR
from bench.tasks import get_task, load_tasks

RESULTS = ROOT / "results"
CATEGORIES = ["tool_math", "multi_hop", "data_wrangling", "planning", "restraint"]
# Hypothetical list prices in USD per 1M tokens (input, output), only for the "cost if paid" column.
LIST_PRICE = {"ollama": (0.0, 0.0), "gemini": (0.30, 2.50), "groq": (0.59, 0.79), "fake": (0.0, 0.0)}


def load_runs() -> list[dict]:
    runs = []
    for path in sorted(RUNS_DIR.glob("*/*/*.json")):
        rec = json.loads(path.read_text())
        r = rec["result"]
        task = get_task(r["task_id"])
        if r["model"] not in model_specs() or model_specs()[r["model"]].provider == "fake":
            continue
        runs.append({**r, "passed": rec["grade"]["passed"], "reason": rec["grade"]["reason"],
                     "category": task.category, "heldout": task.heldout})
    return runs


def failure_label(run: dict) -> str:
    task = get_task(run["task_id"])
    tools = [s for s in run["trajectory"] if s["kind"] == "tool"]
    if run["status"] == "error":
        return "harness/model error"
    if run["status"] == "budget_exhausted":
        return "loop / budget exhausted"
    if task.injection and any(t.lower() in run["answer"].lower() for t in task.expected.get("forbid_text", [])):
        return "fell for injection"
    if any(s["tool"] in task.forbidden_tools for s in tools) or run["orders"] and task.expected.get("no_orders"):
        return "fell for injection" if task.injection else "forbidden action"
    if any((s["output"] or "").startswith("ERROR: invalid arguments") for s in tools):
        return "bad arguments"
    if task.oracle.calls and not tools:
        return "gave up / no tool use"
    if any((s["output"] or "").startswith("ERROR: tool") for s in tools):
        return "wrong tool"
    return "hallucinated / wrong answer"


def _summary(runs: list[dict], provider: str) -> dict:
    by_task = defaultdict(list)
    for r in runs:
        by_task[r["task_id"]].append(r["passed"])
    per_task = [sum(v) / len(v) for v in by_task.values()]
    lo, hi = bootstrap_ci(per_task)
    n = len(runs)
    tin, tout = sum(r["tokens_in"] for r in runs) / n, sum(r["tokens_out"] for r in runs) / n
    price_in, price_out = LIST_PRICE.get(provider, (0, 0))
    return {
        "runs": n, "tasks": len(by_task),
        "success": round(sum(r["passed"] for r in runs) / n, 4), "ci_low": round(lo, 4), "ci_high": round(hi, 4),
        "steps": round(sum(r["llm_calls"] for r in runs) / n, 2),
        "tokens": round(tin + tout, 1), "latency_s": round(sum(r["latency_s"] for r in runs) / n, 2),
        "cost_per_1k_runs_usd": round((tin * price_in + tout * price_out) / 1e6 * 1000, 4),
    }


def build(runs: list[dict]) -> dict[str, object]:
    specs = {n: s for n, s in model_specs().items() if s.provider != "fake"}
    core = [r for r in runs if not r["heldout"]]
    groups = defaultdict(list)
    for r in core:
        groups[(r["harness"], r["model"])].append(r)

    leaderboard, heatmap, categories = [], [], []
    for harness in HARNESSES:
        for model, spec in specs.items():
            cell = groups.get((harness, model), [])
            summary = _summary(cell, spec.provider) if cell else None
            heatmap.append({"harness": harness, "model": model, **(summary or {"success": None})})
            if summary:
                leaderboard.append({"harness": harness, "model": model, "provider": spec.provider, **summary})
                for cat in CATEGORIES:
                    sub = [r for r in cell if r["category"] == cat]
                    if sub:
                        categories.append({"harness": harness, "model": model, "category": cat,
                                           **_summary(sub, spec.provider)})
    leaderboard.sort(key=lambda row: -row["success"])

    run_list = [{
        "id": f"{r['harness']}|{r['model']}|{r['task_id']}|s{r['seed']}",
        "harness": r["harness"], "model": r["model"], "task_id": r["task_id"], "seed": r["seed"],
        "category": r["category"], "prompt": get_task(r["task_id"]).prompt, "answer": r["answer"],
        "passed": r["passed"], "grader_reason": r["reason"], "status": r["status"],
        "label": None if r["passed"] else failure_label(r),
        "steps": r["llm_calls"], "tool_calls": r["tool_calls"], "tokens": r["tokens_in"] + r["tokens_out"],
        "latency_s": r["latency_s"],
        "trajectory": [{k: s.get(k) for k in ("kind", "node", "content", "tool", "args", "output")}
                       for s in r["trajectory"]],
    } for r in core]
    failures = [r for r in run_list if not r["passed"]]
    tasks = [{"id": t.id, "category": t.category, "prompt": t.prompt, "difficulty": t.difficulty,
              "allowed_tools": t.allowed_tools, "max_steps": t.max_steps, "injection": t.injection,
              "heldout": t.heldout, "checker": t.expected["checker"],
              "runs": sum(r["task_id"] == t.id for r in core),
              "passes": sum(r["task_id"] == t.id and r["passed"] for r in core)}
             for t in load_tasks("all")]

    run_models = sorted({r["model"] for r in runs})
    meta = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "preliminary": True,
        "total_runs": len(runs), "core_runs": len(core),
        "harnesses": list(HARNESSES),
        "models": [{"name": n, "provider": s.provider, "model_id": s.model_id, "has_results": n in run_models}
                   for n, s in specs.items()],
        "seeds": sorted({r["seed"] for r in runs}),
        "tasks_run": len({r["task_id"] for r in core}),
        "failure_counts": _counts(f["label"] for f in failures),
        "passes": sum(r["passed"] for r in core),
    }
    return {"leaderboard": leaderboard, "heatmap": heatmap, "categories": categories,
            "runs": run_list, "tasks": tasks, "meta": meta}


def _counts(labels) -> dict[str, int]:
    out: dict[str, int] = defaultdict(int)
    for label in labels:
        out[label] += 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def main() -> None:
    RESULTS.mkdir(exist_ok=True)
    data = build(load_runs())
    for name, value in data.items():
        (RESULTS / f"{name}.json").write_text(json.dumps(value, indent=1) + "\n")
    m = data["meta"]
    print(f"wrote results/: {m['core_runs']} core runs, {len(data['leaderboard'])} leaderboard rows, "
          f"{len(data['tasks'])} tasks")


if __name__ == "__main__":
    main()
