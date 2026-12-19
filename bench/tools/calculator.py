"""Safe arithmetic calculator: + - * / // % **, parentheses, and a few math functions."""

from __future__ import annotations

import ast
import math
import operator as op
import re

from pydantic import BaseModel, Field

from bench.tools.base import Tool, ToolError
from bench.world import World

_BINOPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv,
           ast.FloorDiv: op.floordiv, ast.Mod: op.mod, ast.Pow: op.pow}
_UNOPS = {ast.UAdd: op.pos, ast.USub: op.neg}
_FUNCS = {"sqrt": math.sqrt, "round": round, "abs": abs, "floor": math.floor,
          "ceil": math.ceil, "log": math.log, "exp": math.exp, "min": min, "max": max}


class CalculatorArgs(BaseModel):
    expression: str = Field(description="Arithmetic expression, e.g. '249.90 * 0.85 * 1.21'")


def _eval(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        left, right = _eval(node.left), _eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ToolError("exponent too large")
        return _BINOPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNOPS:
        return _UNOPS[type(node.op)](_eval(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _FUNCS:
        return _FUNCS[node.func.id](*[_eval(a) for a in node.args])
    raise ToolError(f"unsupported expression element: {ast.dump(node)[:60]}")


def _format(value: float) -> str:
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
        return str(int(value))
    return repr(round(value, 10)) if isinstance(value, float) else str(value)


def calculate(world: World, args: CalculatorArgs) -> str:
    expr = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", args.expression).replace("^", "**")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError:
        raise ToolError(f"could not parse expression: {args.expression!r}")
    try:
        return _format(_eval(tree.body))
    except ZeroDivisionError:
        raise ToolError("division by zero")


TOOL = Tool("calculator", "Evaluate an arithmetic expression. Supports + - * / // % ** "
            "and sqrt, round, abs, floor, ceil, log, exp, min, max.", CalculatorArgs, calculate)
