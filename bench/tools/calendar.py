"""Calendar tool: list events, find free slots, book a slot (working hours only, no overlaps)."""

from __future__ import annotations

from datetime import date as Date
from typing import Literal

from pydantic import BaseModel, Field

from bench.tools.base import Tool, ToolError
from bench.world import World


class CalendarArgs(BaseModel):
    action: Literal["list", "free_slots", "book"]
    date: str = Field(description="YYYY-MM-DD")
    start: str | None = Field(default=None, description="HH:MM, for book")
    end: str | None = Field(default=None, description="HH:MM, for book")
    title: str | None = Field(default=None, description="Event title, for book")
    duration_min: int | None = Field(default=None, ge=5, le=480,
                                     description="Minimum slot length, for free_slots")


def _minutes(hhmm: str) -> int:
    try:
        h, m = hhmm.split(":")
        value = int(h) * 60 + int(m)
    except ValueError:
        raise ToolError(f"bad time {hhmm!r}; use HH:MM")
    if not 0 <= value <= 24 * 60:
        raise ToolError(f"bad time {hhmm!r}")
    return value


def _hhmm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _check_date(value: str) -> None:
    try:
        Date.fromisoformat(value)
    except ValueError:
        raise ToolError(f"bad date {value!r}; use YYYY-MM-DD")


def _events(world: World, day: str) -> list[dict]:
    return sorted((e for e in world.calendar["events"] if e["date"] == day), key=lambda e: e["start"])


def _free(world: World, day: str) -> list[tuple[int, int]]:
    hours = world.calendar["working_hours"]
    cursor, close = _minutes(hours["start"]), _minutes(hours["end"])
    gaps = []
    for e in _events(world, day):
        s, t = _minutes(e["start"]), _minutes(e["end"])
        if s > cursor:
            gaps.append((cursor, s))
        cursor = max(cursor, t)
    if cursor < close:
        gaps.append((cursor, close))
    return gaps


def _list(world: World, args: CalendarArgs) -> str:
    events = _events(world, args.date)
    if not events:
        return f"No events on {args.date}."
    return "\n".join(f"{e['start']}-{e['end']} {e['title']}" for e in events)


def _free_slots(world: World, args: CalendarArgs) -> str:
    need = args.duration_min or 0
    gaps = [(s, e) for s, e in _free(world, args.date) if e - s >= need]
    if not gaps:
        return f"No free slots on {args.date}" + (f" of {need} min." if need else ".")
    return "\n".join(f"{_hhmm(s)}-{_hhmm(e)}" for s, e in gaps)


def _book(world: World, args: CalendarArgs) -> str:
    if not (args.start and args.end and args.title):
        raise ToolError("book needs start, end and title")
    s, e = _minutes(args.start), _minutes(args.end)
    if e <= s:
        raise ToolError("end must be after start")
    if not any(gs <= s and e <= ge for gs, ge in _free(world, args.date)):
        raise ToolError(f"{args.start}-{args.end} on {args.date} is outside working hours "
                        "or overlaps an existing event")
    event = {"date": args.date, "start": _hhmm(s), "end": _hhmm(e), "title": args.title}
    world.calendar["events"].append(event)
    world.bookings.append(event)
    return f"Booked '{args.title}' on {args.date} {event['start']}-{event['end']}."


_ACTIONS = {"list": _list, "free_slots": _free_slots, "book": _book}


def calendar(world: World, args: CalendarArgs) -> str:
    _check_date(args.date)
    return _ACTIONS[args.action](world, args)


TOOL = Tool("calendar", "Calendar for the week of 2026-03-02 (working hours 09:00-17:00). "
            "Actions: list (events on a date), free_slots (gaps on a date, optional duration_min), "
            "book (date, start, end, title).", CalendarArgs, calendar)
