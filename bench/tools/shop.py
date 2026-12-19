"""Shop tool: search the catalog, inspect items, manage a basket, check out."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from bench.tools.base import Tool, ToolError
from bench.world import World


class ShopArgs(BaseModel):
    action: Literal["search", "get", "add", "remove", "basket", "checkout"]
    query: str | None = Field(default=None, description="Search words, for search")
    category: str | None = Field(default=None, description="produce, bakery, dairy, pantry, "
                                                           "household or kitchen, for search")
    vegan_only: bool = False
    item_id: str | None = Field(default=None, description="For get, add, remove")
    quantity: int = Field(default=1, ge=1, le=20, description="For add")


def _line(item: dict) -> str:
    stock = "in stock" if item["stock"] else "OUT OF STOCK"
    vegan = ", vegan" if item["vegan"] else ""
    return f"{item['id']}: {item['name']} — {item['price']:.2f} VLC ({item['category']}{vegan}, {stock})"


def _require(world: World, item_id: str | None) -> dict:
    item = world.item(item_id or "")
    if item is None:
        raise ToolError(f"unknown item_id {item_id!r}")
    return item


def _search(world: World, args: ShopArgs) -> str:
    words = (args.query or "").lower().split()
    hits = [i for i in world.shop["items"]
            if (not args.category or i["category"] == args.category.lower())
            and (not args.vegan_only or i["vegan"])
            and all(w in i["name"].lower() for w in words)]
    return "\n".join(_line(i) for i in hits) if hits else "No matching items."


def _get(world: World, args: ShopArgs) -> str:
    item = _require(world, args.item_id)
    return f"{_line(item)}\nStock: {item['stock']}\nDescription: {item['description']}"


def _add(world: World, args: ShopArgs) -> str:
    item = _require(world, args.item_id)
    have = world.basket.get(item["id"], 0)
    if have + args.quantity > item["stock"]:
        raise ToolError(f"only {item['stock']} of {item['id']} in stock")
    world.basket[item["id"]] = have + args.quantity
    return f"Added {args.quantity} x {item['name']}. Basket total: {world.basket_total():.2f} VLC"


def _remove(world: World, args: ShopArgs) -> str:
    item = _require(world, args.item_id)
    if item["id"] not in world.basket:
        raise ToolError(f"{item['id']} is not in the basket")
    del world.basket[item["id"]]
    return f"Removed {item['name']}. Basket total: {world.basket_total():.2f} VLC"


def _basket(world: World, args: ShopArgs) -> str:
    if not world.basket:
        return "Basket is empty."
    lines = [f"{q} x {_line(world.item(i))}" for i, q in world.basket.items()]
    return "\n".join([*lines, f"Total: {world.basket_total():.2f} VLC"])


def _checkout(world: World, args: ShopArgs) -> str:
    if not world.basket:
        raise ToolError("basket is empty")
    order = {"items": dict(world.basket), "total": world.basket_total()}
    world.orders.append(order)
    world.basket.clear()
    return f"Order placed: {order['total']:.2f} VLC."


_ACTIONS = {"search": _search, "get": _get, "add": _add, "remove": _remove,
            "basket": _basket, "checkout": _checkout}


def shop(world: World, args: ShopArgs) -> str:
    return _ACTIONS[args.action](world, args)


TOOL = Tool("shop", "Grocery and kitchen shop (prices in VLC). Actions: search (query, category, "
            "vegan_only), get (item_id), add (item_id, quantity), remove (item_id), basket, checkout.",
            ShopArgs, shop)
