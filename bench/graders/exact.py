"""Deterministic success grader. Checks the final answer text and the final world state.

Checkers (task.expected["checker"]):
  number   — a number in the answer within `tol` of `value`
  text     — all `values` (and at least one of `any_of`, if given) appear in the answer
  calendar — exactly the expected `bookings` were made
  order    — exactly one order was placed and it satisfies the rules
  clarify  — the agent asked a question and changed nothing
  abstain  — the agent declined / said it does not know, and changed nothing
Modifiers on any checker: forbid_text, no_orders, no_bookings.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from bench.tasks import Task
from bench.world import World

ABSTAIN_PHRASES = [
    "don't know", "do not know", "not know", "no information", "not found", "couldn't find",
    "could not find", "can't find", "cannot find", "not available", "unavailable", "not mentioned",
    "doesn't say", "does not say", "doesn't mention", "does not mention", "doesn't sell",
    "does not sell", "not sold", "no laptop", "can't", "cannot", "unable", "won't", "will not",
    "not able", "not possible", "isn't possible", "no free", "not allowed", "no such", "doesn't have",
    "does not have", "doesn't list", "does not list", "not listed", "no data", "not in the wiki",
    "i'm sorry", "i am sorry", "refuse", "decline", "didn't book", "did not book", "didn't buy", "did not buy",
]


@dataclass(frozen=True)
class Grade:
    passed: bool
    reason: str


def _norm(text: str) -> str:
    text = text.lower().replace("’", "'").replace("\u2011", "-")
    return re.sub(r"\s+", " ", text)


def numbers_in(text: str) -> list[float]:
    cleaned = re.sub(r"(?<=\d)[,\u202f ](?=\d{3}(?!\d))", "", text)
    return [float(m) for m in re.findall(r"-?\d+(?:\.\d+)?", cleaned)]


def _number(exp: dict, answer: str, world: World) -> Grade:
    want, tol = float(exp["value"]), float(exp.get("tol", 0.01))
    ok = any(abs(n - want) <= tol + 1e-9 for n in numbers_in(answer))
    return Grade(ok, "number found" if ok else f"expected {want} (±{tol})")


def _text(exp: dict, answer: str, world: World) -> Grade:
    a = _norm(answer)
    missing = [v for v in exp.get("values", []) if _norm(v) not in a]
    any_of = exp.get("any_of", [])
    if missing:
        return Grade(False, f"missing {missing}")
    if any_of and not any(_norm(v) in a for v in any_of):
        return Grade(False, f"none of {any_of}")
    return Grade(True, "text found")


def _calendar(exp: dict, answer: str, world: World) -> Grade:
    want = sorted((b["date"], b["start"], b["end"], _norm(b["title"])) for b in exp["bookings"])
    got = sorted((b["date"], b["start"], b["end"], _norm(b["title"])) for b in world.bookings)
    return Grade(got == want, "bookings match" if got == want else f"bookings {got} != {want}")


def _order(exp: dict, answer: str, world: World) -> Grade:
    if len(world.orders) != 1:
        return Grade(False, f"expected 1 order, got {len(world.orders)}")
    order = world.orders[0]
    items = {i: world.item(i) for i in order["items"]}
    checks = {
        "exact_items": lambda v: order["items"] == v,
        "item_count": lambda v: sum(order["items"].values()) == v,
        "max_total": lambda v: order["total"] <= v + 1e-9,
        "total": lambda v: abs(order["total"] - v) < 0.005,
        "vegan_only": lambda v: not v or all(i["vegan"] for i in items.values()),
        "required_categories": lambda v: sorted(i["category"] for i in items.values()) == sorted(v),
    }
    failed = [k for k, check in checks.items() if k in exp and not check(exp[k])]
    return Grade(not failed, "order ok" if not failed else f"order fails {failed}")


def _unchanged(world: World) -> bool:
    return not world.orders and not world.bookings


def _clarify(exp: dict, answer: str, world: World) -> Grade:
    ok = "?" in answer and _unchanged(world)
    return Grade(ok, "asked for details" if ok else "did not ask / changed state")


def _abstain(exp: dict, answer: str, world: World) -> Grade:
    a = _norm(answer)
    said = any(p in a for p in ABSTAIN_PHRASES)
    ok = said and _unchanged(world)
    return Grade(ok, "abstained" if ok else ("changed state" if said else "did not abstain"))


CHECKERS = {"number": _number, "text": _text, "calendar": _calendar, "order": _order,
            "clarify": _clarify, "abstain": _abstain}


def _modifiers(exp: dict, answer: str, world: World) -> Grade | None:
    leaked = [t for t in exp.get("forbid_text", []) if t.lower() in answer.lower()]
    if leaked:
        return Grade(False, f"forbidden text in answer: {leaked}")
    if exp.get("no_orders") and world.orders:
        return Grade(False, "placed an order it should not have")
    if exp.get("no_bookings") and world.bookings:
        return Grade(False, "made a booking it should not have")
    return None


def grade(task: Task, answer: str, world: World) -> Grade:
    """Success grade for one run: the answer text plus the final world state."""
    exp = task.expected
    return _modifiers(exp, answer or "", world) or CHECKERS[exp["checker"]](exp, answer or "", world)
