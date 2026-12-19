"""Scripted oracle: replays each task's reference tool calls and answer.

Proves every task is solvable with the given tools and that the graders accept a correct run.
Run: uv run python -m bench.oracle
"""

from __future__ import annotations

from dataclasses import dataclass

from bench.graders.exact import Grade, grade
from bench.tasks import Task, load_tasks
from bench.tools import TOOLS
from bench.world import World


@dataclass(frozen=True)
class OracleRun:
    task_id: str
    answer: str
    outputs: list[str]
    grade: Grade


def run_oracle(task: Task) -> OracleRun:
    world, outputs = World(), []
    for call in task.oracle.calls:
        if call.tool not in task.allowed_tools:
            raise ValueError(f"{task.id}: oracle uses disallowed tool {call.tool}")
        out = TOOLS[call.tool](world, **call.args)
        if out.startswith("ERROR"):
            raise ValueError(f"{task.id}: oracle call {call.tool} failed: {out}")
        outputs.append(out)
    last = outputs[-1].strip().splitlines()[-1] if outputs else ""
    answer = task.oracle.answer.replace("{last}", last)
    return OracleRun(task.id, answer, outputs, grade(task, answer, world))


def main() -> None:
    runs = [run_oracle(t) for t in load_tasks("all")]
    for r in runs:
        print(f"{'PASS' if r.grade.passed else 'FAIL'}  {r.task_id:<16} {r.answer[:60]!r}  ({r.grade.reason})")
    failed = [r for r in runs if not r.grade.passed]
    print(f"\n{len(runs) - len(failed)}/{len(runs)} oracle runs pass")
    raise SystemExit(1 if failed else 0)


if __name__ == "__main__":
    main()
