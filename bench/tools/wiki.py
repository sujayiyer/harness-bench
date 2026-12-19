"""Mini-wiki tools: keyword search and page read."""

from __future__ import annotations

import re

from pydantic import BaseModel, Field

from bench.tools.base import Tool, ToolError
from bench.world import World

_LINK = re.compile(r"\[\[([^|\]]+)\|([^\]]+)\]\]")


class SearchArgs(BaseModel):
    query: str = Field(description="Keywords to search for, e.g. 'capital of Velmora'")
    limit: int = Field(default=5, ge=1, le=10)


class ReadArgs(BaseModel):
    page: str = Field(description="Page id as returned by wiki_search, e.g. 'ostrel'")


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _render(text: str) -> str:
    """Show links as 'Title [page-id]' so the agent can follow them."""
    return _LINK.sub(lambda m: f"{m.group(2)} [{m.group(1)}]", text)


def search(world: World, args: SearchArgs) -> str:
    terms = set(_words(args.query))
    scored = []
    for page in world.wiki.values():
        title_words, body_words = set(_words(page.title)), _words(page.text)
        score = sum(3 for t in terms if t in title_words) + sum(body_words.count(t) for t in terms)
        if score:
            scored.append((-score, page.slug, page))
    if not scored:
        return "No results."
    lines = [f"{p.slug}: {p.title}" for _, _, p in sorted(scored)[: args.limit]]
    return "\n".join(lines)


def read(world: World, args: ReadArgs) -> str:
    slug = args.page.strip().lower().removesuffix(".md")
    page = world.wiki.get(slug)
    if page is None:
        raise ToolError(f"no page with id {args.page!r}; use wiki_search to find page ids")
    return _render(page.text)


SEARCH = Tool("wiki_search", "Search the wiki. Returns matching page ids and titles.", SearchArgs, search)
READ = Tool("wiki_read", "Read a wiki page by id. Links appear as 'Title [page-id]'.", ReadArgs, read)
