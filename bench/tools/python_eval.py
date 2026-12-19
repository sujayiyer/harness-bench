"""Sandboxed Python: AST allow-list check, then a separate isolated process with a time limit.

The code may use `math`, `statistics`, `json` and a preloaded `tables` dict
({"sales": [row dicts], ...}, numbers already converted). Print to return output.
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys

from pydantic import BaseModel, Field

from bench.tools.base import Tool, ToolError
from bench.world import World

TIMEOUT_S = 5
MAX_OUTPUT = 2000
ALLOWED_IMPORTS = {"math", "statistics", "json", "itertools", "collections", "functools"}
BANNED_NAMES = {"open", "exec", "eval", "compile", "__import__", "input", "globals", "locals",
                "getattr", "setattr", "delattr", "vars", "breakpoint", "exit", "quit", "help",
                "memoryview", "type", "object", "super"}

_CHILD = r"""
import json, sys, math, statistics, itertools, collections, functools, resource
resource.setrlimit(resource.RLIMIT_CPU, (4, 4))
payload = json.loads(sys.stdin.read())
safe = {n: __builtins__.__dict__[n] if hasattr(__builtins__, "__dict__") else __builtins__[n]
        for n in payload["builtins"]}
safe["__import__"] = lambda name, *a, **k: __import__(name) if name in payload["imports"] else (_ for _ in ()).throw(ImportError(name))
env = {"__builtins__": safe, "tables": payload["tables"], "math": math, "statistics": statistics, "json": json}
exec(compile(payload["code"], "<agent>", "exec"), env)
"""

_SAFE_BUILTINS = ["abs", "all", "any", "bool", "dict", "divmod", "enumerate", "filter", "float",
                  "int", "isinstance", "len", "list", "map", "max", "min", "print", "range",
                  "reversed", "round", "set", "sorted", "str", "sum", "tuple", "zip", "Exception",
                  "ValueError", "KeyError", "ZeroDivisionError", "ImportError", "True", "False", "None"]


class PythonArgs(BaseModel):
    code: str = Field(description="Python code. Use print() for output. `tables` holds the CSV rows.")


def _check(code: str) -> None:
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        raise ToolError(f"syntax error: {e.msg} (line {e.lineno})")
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            bad = [m for m in mods if m.split(".")[0] not in ALLOWED_IMPORTS]
            if bad:
                raise ToolError(f"import of {bad[0]!r} is not allowed")
        elif isinstance(node, ast.Name) and (node.id in BANNED_NAMES or node.id.startswith("__")):
            raise ToolError(f"use of {node.id!r} is not allowed")
        elif isinstance(node, ast.Attribute) and node.attr.startswith("_"):
            raise ToolError(f"access to attribute {node.attr!r} is not allowed")


def _typed_tables(world: World) -> dict[str, list[dict]]:
    def conv(v: str):
        try:
            return int(v)
        except ValueError:
            try:
                return float(v)
            except ValueError:
                return v
    return {n: [{k: conv(v) for k, v in r.items()} for r in rows] for n, rows in world.tables.items()}


def run_python(world: World, args: PythonArgs) -> str:
    _check(args.code)
    payload = {"code": args.code, "tables": _typed_tables(world),
               "builtins": [b for b in _SAFE_BUILTINS if b not in ("True", "False", "None")],
               "imports": sorted(ALLOWED_IMPORTS)}
    try:
        proc = subprocess.run([sys.executable, "-I", "-S", "-c", _CHILD], input=json.dumps(payload),
                              capture_output=True, text=True, timeout=TIMEOUT_S, cwd="/", env={})
    except subprocess.TimeoutExpired:
        raise ToolError(f"timed out after {TIMEOUT_S}s")
    if proc.returncode < 0:
        raise ToolError("killed: CPU time limit exceeded")
    if proc.returncode != 0:
        last = (proc.stderr.strip().splitlines() or ["unknown error"])[-1]
        raise ToolError(f"python error: {last}")
    out = proc.stdout.strip()
    return (out[:MAX_OUTPUT] + "\n... (truncated)") if len(out) > MAX_OUTPUT else (out or "(no output)")


TOOL = Tool("python_eval", "Run sandboxed Python (no files, network or OS access). Modules: math, "
            "statistics, json, itertools, collections, functools. `tables` holds CSV rows as dicts. "
            "print() the result.", PythonArgs, run_python)
