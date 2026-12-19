"""Tool registry. All tools are deterministic and offline."""

from __future__ import annotations

from bench.tools import calculator, calendar, csv_query, python_eval, shop, wiki
from bench.tools.base import Tool, ToolError

TOOLS: dict[str, Tool] = {t.name: t for t in [
    calculator.TOOL, wiki.SEARCH, wiki.READ, csv_query.TOOL, calendar.TOOL, shop.TOOL, python_eval.TOOL,
]}


def get_tools(names: list[str] | None = None) -> list[Tool]:
    """Tools by name (all tools if names is None)."""
    if names is None:
        return list(TOOLS.values())
    return [TOOLS[n] for n in names]


__all__ = ["TOOLS", "Tool", "ToolError", "get_tools"]
