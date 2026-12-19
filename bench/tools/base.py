"""Tool definition shared by all tools: a name, a description, a Pydantic args model and a function."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from pydantic import BaseModel, ValidationError

from bench.world import World


class ToolError(Exception):
    """Raised by a tool for a bad call; the message is shown to the agent as the observation."""


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    args: type[BaseModel]
    fn: Callable[[World, BaseModel], str]

    def __call__(self, world: World, **kwargs) -> str:
        """Validate args and run. Errors come back as 'ERROR: ...' strings, never exceptions."""
        try:
            parsed = self.args(**kwargs)
        except ValidationError as e:
            return f"ERROR: invalid arguments for {self.name}: {e.errors(include_url=False)}"
        try:
            return self.fn(world, parsed)
        except ToolError as e:
            return f"ERROR: {e}"

    def schema(self) -> dict:
        """JSON schema in the OpenAI/LangChain function format."""
        return {"name": self.name, "description": self.description,
                "parameters": self.args.model_json_schema()}
