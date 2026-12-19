"""Read-only SQL (SQLite dialect) over the world's CSV tables."""

from __future__ import annotations

import sqlite3

from pydantic import BaseModel, Field

from bench.tools.base import Tool, ToolError
from bench.world import World

MAX_ROWS = 50
_NUMERIC = {"units", "unit_price", "salary", "start_year", "temp_c", "rain_mm", "id"}


class QueryArgs(BaseModel):
    sql: str = Field(description="One SELECT statement. Tables: sales, employees, weather. "
                                 "Use the query 'SCHEMA' to list tables and columns.")


def _connect(world: World) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    for name, rows in world.tables.items():
        cols = list(rows[0])
        decl = ", ".join(f"{c} {'REAL' if c in _NUMERIC else 'TEXT'}" for c in cols)
        conn.execute(f"CREATE TABLE {name} ({decl})")
        conn.executemany(f"INSERT INTO {name} VALUES ({', '.join('?' * len(cols))})",
                         [[r[c] for c in cols] for r in rows])
    conn.execute("PRAGMA query_only = ON")
    return conn


def schema(world: World) -> str:
    return "\n".join(f"{name}({', '.join(rows[0])}) — {len(rows)} rows"
                     for name, rows in world.tables.items())


def _fmt(v) -> str:
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() else str(round(v, 6))
    return "NULL" if v is None else str(v)


def query(world: World, args: QueryArgs) -> str:
    sql = args.sql.strip().rstrip(";")
    if sql.upper() == "SCHEMA":
        return schema(world)
    if not sql.lower().lstrip("( ").startswith(("select", "with")) or ";" in sql:
        raise ToolError("only a single SELECT statement is allowed")
    conn = _connect(world)
    try:
        cur = conn.execute(sql)
        rows = cur.fetchmany(MAX_ROWS + 1)
    except sqlite3.Error as e:
        raise ToolError(f"SQL error: {e}")
    finally:
        conn.close()
    header = " | ".join(d[0] for d in cur.description)
    body = [" | ".join(_fmt(v) for v in r) for r in rows[:MAX_ROWS]]
    more = [f"... (truncated to {MAX_ROWS} rows)"] if len(rows) > MAX_ROWS else []
    return "\n".join([header, *body, *more]) if body else header + "\n(no rows)"


TOOL = Tool("csv_query", "Run a read-only SQL SELECT over the CSV tables (sales, employees, "
            "weather). Send 'SCHEMA' to see columns.", QueryArgs, query)
