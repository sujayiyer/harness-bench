"""Unit tests for the 7 mock-world tools."""

import pytest

from bench.tools import TOOLS
from bench.world import World


@pytest.fixture
def world() -> World:
    return World()


def call(world, name, **kw):
    return TOOLS[name](world, **kw)


class TestCalculator:
    def test_arithmetic(self, world):
        assert call(world, "calculator", expression="(2 + 3) * 4") == "20"
        assert call(world, "calculator", expression="2^10") == "1024"
        assert call(world, "calculator", expression="round(10 / 3, 2)") == "3.33"
        assert call(world, "calculator", expression="1,000 + 1") == "1001"

    def test_rejects_code(self, world):
        assert call(world, "calculator", expression="__import__('os')").startswith("ERROR")
        assert call(world, "calculator", expression="1/0") == "ERROR: division by zero"
        assert call(world, "calculator", expression="9**999").startswith("ERROR")

    def test_bad_args(self, world):
        assert "invalid arguments" in call(world, "calculator")


class TestWiki:
    def test_search_finds_title(self, world):
        assert call(world, "wiki_search", query="Mount Avel").splitlines()[0].startswith("mount-avel")

    def test_search_no_results(self, world):
        assert call(world, "wiki_search", query="zzzz") == "No results."

    def test_read_renders_links(self, world):
        text = call(world, "wiki_read", page="ostrel")
        assert "Tomas Brann [tomas-brann]" in text and "[[" not in text

    def test_read_unknown(self, world):
        assert call(world, "wiki_read", page="atlantis").startswith("ERROR")


class TestCsvQuery:
    def test_schema(self, world):
        out = call(world, "csv_query", sql="SCHEMA")
        assert "sales(" in out and "employees(" in out and "weather(" in out

    def test_aggregate(self, world):
        out = call(world, "csv_query", sql="SELECT COUNT(*) AS n FROM sales")
        assert out.splitlines() == ["n", "120"]

    def test_read_only(self, world):
        assert call(world, "csv_query", sql="DELETE FROM sales").startswith("ERROR")
        assert call(world, "csv_query", sql="SELECT 1; DROP TABLE sales").startswith("ERROR")

    def test_sql_error(self, world):
        assert "SQL error" in call(world, "csv_query", sql="SELECT nope FROM sales")


class TestCalendar:
    def test_list(self, world):
        assert "Workshop" in call(world, "calendar", action="list", date="2026-03-03")

    def test_free_slots(self, world):
        out = call(world, "calendar", action="free_slots", date="2026-03-03", duration_min=60)
        assert out == "13:30-15:00"

    def test_book_and_overlap(self, world):
        ok = call(world, "calendar", action="book", date="2026-03-03", start="13:30", end="14:30", title="X")
        assert ok.startswith("Booked") and world.bookings[0]["title"] == "X"
        clash = call(world, "calendar", action="book", date="2026-03-03", start="14:00", end="14:45", title="Y")
        assert clash.startswith("ERROR") and len(world.bookings) == 1

    def test_outside_hours(self, world):
        out = call(world, "calendar", action="book", date="2026-03-02", start="17:00", end="18:00", title="Z")
        assert out.startswith("ERROR")

    def test_bad_date(self, world):
        assert call(world, "calendar", action="list", date="March 3").startswith("ERROR")

    def test_worlds_are_isolated(self):
        a, b = World(), World()
        call(a, "calendar", action="book", date="2026-03-06", start="11:00", end="12:00", title="A")
        assert "A" not in call(b, "calendar", action="list", date="2026-03-06")


class TestShop:
    def test_search_filters(self, world):
        out = call(world, "shop", action="search", category="dairy", vegan_only=True)
        assert out.splitlines() == ["d02: Oat drink (1 l) — 2.20 VLC (dairy, vegan, in stock)"]

    def test_basket_and_checkout(self, world):
        call(world, "shop", action="add", item_id="p01", quantity=2)
        call(world, "shop", action="add", item_id="b01")
        assert world.basket_total() == 10.9
        assert call(world, "shop", action="checkout") == "Order placed: 10.90 VLC."
        assert world.orders[0]["items"] == {"p01": 2, "b01": 1} and not world.basket

    def test_stock_limit(self, world):
        assert call(world, "shop", action="add", item_id="p04").startswith("ERROR")

    def test_unknown_item(self, world):
        assert call(world, "shop", action="get", item_id="zz").startswith("ERROR")


class TestPythonEval:
    def test_runs_with_tables(self, world):
        assert call(world, "python_eval", code="print(len(tables['employees']))") == "20"

    @pytest.mark.parametrize("code", [
        "import os", "open('/etc/passwd')", "().__class__.__bases__",
        "__import__('subprocess')", "from pathlib import Path",
    ])
    def test_blocks_escape(self, world, code):
        assert call(world, "python_eval", code=code).startswith("ERROR")

    def test_cpu_limit(self, world):
        assert call(world, "python_eval", code="while True: pass").startswith("ERROR")

    def test_runtime_error(self, world):
        assert "ZeroDivisionError" in call(world, "python_eval", code="print(1/0)")


def test_registry_has_seven_tools():
    assert sorted(TOOLS) == ["calculator", "calendar", "csv_query", "python_eval",
                             "shop", "wiki_read", "wiki_search"]
    for tool in TOOLS.values():
        assert tool.schema()["parameters"]["type"] == "object"
