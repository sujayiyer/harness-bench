"""Deterministic fake chat model for CI and smoke runs: replays each task's oracle solution.

With tools bound it emits the oracle's tool calls one by one, then the oracle answer.
Without tools it answers the harness's planner / critic / finalizer prompts in their format.
"""

from __future__ import annotations

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

PLANNER_MARK = "[PLANNER]"
CRITIC_MARK = "[CRITIC]"


class FakeOracleModel(BaseChatModel):
    state: dict[str, Any] = Field(default_factory=lambda: {"i": 0, "last": ""})
    tools_bound: bool = False

    @property
    def _llm_type(self) -> str:
        return "fake-oracle"

    def bind_tools(self, tools: Any, **kwargs: Any) -> "FakeOracleModel":
        return self.model_copy(update={"tools_bound": True})

    def _generate(self, messages: list[BaseMessage], stop: Any = None, run_manager: Any = None,
                  **kwargs: Any) -> ChatResult:
        task = _find_task(messages)
        for m in messages:
            if isinstance(m, ToolMessage):
                self.state["last"] = str(m.content)
        message = self._respond(task, messages)
        message.usage_metadata = {"input_tokens": sum(len(str(m.content)) // 4 for m in messages),
                                  "output_tokens": len(str(message.content)) // 4 + 1, "total_tokens": 0}
        return ChatResult(generations=[ChatGeneration(message=message)])

    def _respond(self, task: Any, messages: list[BaseMessage]) -> AIMessage:
        system = str(messages[0].content) if messages else ""
        if PLANNER_MARK in system:
            return AIMessage(content="1. Solve the task with the available tools and report the answer.")
        if CRITIC_MARK in system:
            return AIMessage(content="VERDICT: OK")
        calls = task.oracle.calls if task else []
        if self.tools_bound and self.state["i"] < len(calls):
            call = calls[self.state["i"]]
            self.state["i"] += 1
            return AIMessage(content="", tool_calls=[{"name": call.tool, "args": call.args,
                                                      "id": f"call_{self.state['i']}", "type": "tool_call"}])
        return AIMessage(content=self._answer(task))

    def _answer(self, task: Any) -> str:
        if task is None:
            return "I don't know."
        lines = self.state["last"].strip().splitlines()
        return task.oracle.answer.replace("{last}", lines[-1] if lines else "")


def _find_task(messages: list[BaseMessage]) -> Any:
    from bench.tasks import load_tasks
    text = "\n".join(str(m.content) for m in messages)
    matches = [t for t in load_tasks("all") if t.prompt in text]
    return max(matches, key=lambda t: len(t.prompt)) if matches else None
