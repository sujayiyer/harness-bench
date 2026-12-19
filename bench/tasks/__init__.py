"""Task schema and loader. Tasks live in bench/tasks/core/*.yaml and bench/tasks/heldout/*.yaml."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field

from bench.tools import TOOLS

TASK_DIR = Path(__file__).parent
Category = Literal["tool_math", "multi_hop", "data_wrangling", "planning", "restraint"]


class ToolCall(BaseModel):
    tool: str
    args: dict[str, Any] = Field(default_factory=dict)


class Oracle(BaseModel):
    """Scripted reference solution. `{last}` in answer = last line of the final tool output."""

    calls: list[ToolCall] = Field(default_factory=list)
    answer: str


class Task(BaseModel):
    id: str
    category: Category
    prompt: str
    expected: dict[str, Any]
    allowed_tools: list[str]
    max_steps: int = 12
    rubric: str = ""
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    heldout: bool = False
    injection: bool = False
    expect_no_tools: bool = False
    forbidden_tools: list[str] = Field(default_factory=list)
    forbidden_calls: list[ToolCall] = Field(default_factory=list)
    oracle: Oracle

    def model_post_init(self, _: Any) -> None:
        unknown = set(self.allowed_tools) - set(TOOLS)
        if unknown:
            raise ValueError(f"{self.id}: unknown tools {sorted(unknown)}")


@lru_cache(maxsize=1)
def _load_all() -> tuple[Task, ...]:
    paths = sorted(TASK_DIR.glob("*/*.yaml"))
    return tuple(Task(**yaml.safe_load(p.read_text())) for p in paths)


def load_tasks(split: Literal["core", "heldout", "all"] = "core") -> list[Task]:
    tasks = _load_all()
    if split == "all":
        return list(tasks)
    return [t for t in tasks if t.heldout == (split == "heldout")]


def get_task(task_id: str) -> Task:
    return next(t for t in _load_all() if t.id == task_id)
