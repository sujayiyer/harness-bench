"""Deterministic, offline mock world: mini wiki, CSV tables, calendar and shop.

Read-only data is loaded once; each run gets a fresh `World` with its own
mutable state (calendar bookings, basket, orders), so runs never leak into each other.
"""

from __future__ import annotations

import copy
import csv
import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).parent / "data"


@dataclass(frozen=True)
class WikiPage:
    slug: str
    title: str
    text: str


@lru_cache(maxsize=1)
def load_wiki() -> dict[str, WikiPage]:
    pages = {}
    for path in sorted((DATA / "wiki").glob("*.md")):
        text = path.read_text().strip()
        title = text.splitlines()[0].lstrip("# ").strip()
        pages[path.stem] = WikiPage(path.stem, title, text)
    return pages


@lru_cache(maxsize=1)
def load_tables() -> dict[str, list[dict[str, str]]]:
    return {p.stem: list(csv.DictReader(p.open())) for p in sorted(DATA.glob("*.csv"))}


@lru_cache(maxsize=1)
def _load_json(name: str) -> dict:
    return json.loads((DATA / f"{name}.json").read_text())


@dataclass
class World:
    """Per-run world state. Create one per (task, harness, model, seed) run."""

    calendar: dict = field(default_factory=lambda: copy.deepcopy(_load_json("calendar")))
    shop: dict = field(default_factory=lambda: copy.deepcopy(_load_json("shop")))
    basket: dict[str, int] = field(default_factory=dict)
    orders: list[dict] = field(default_factory=list)
    bookings: list[dict] = field(default_factory=list)

    @property
    def wiki(self) -> dict[str, WikiPage]:
        return load_wiki()

    @property
    def tables(self) -> dict[str, list[dict[str, str]]]:
        return load_tables()

    def item(self, item_id: str) -> dict | None:
        return next((i for i in self.shop["items"] if i["id"] == item_id), None)

    def basket_total(self) -> float:
        return round(sum(self.item(i)["price"] * q for i, q in self.basket.items()), 2)
