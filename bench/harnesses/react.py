"""ReAct harness: one loop of think -> tool -> observe until a final answer or the step budget."""

from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from bench.harnesses.common import RunResult, Session, message_text, run_harness
from bench.models import ModelSpec, RateLimiter
from bench.tasks import Task

NAME = "react"
RECURSION_LIMIT = 200  # the step budget is enforced by Session; this only guards the graph


class ReactState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


def build_react_graph(session: Session, node_prefix: str = ""):
    """Compiled agent <-> tools loop. Reused by the Reflection harness."""

    def agent(state: ReactState) -> dict:
        return {"messages": [session.call_llm(state["messages"], f"{node_prefix}agent", with_tools=True)]}

    def tools(state: ReactState) -> dict:
        return {"messages": session.run_tools(state["messages"][-1], f"{node_prefix}tools")}

    def route(state: ReactState) -> str:
        last = state["messages"][-1]
        return "tools" if isinstance(last, AIMessage) and last.tool_calls else END

    graph = StateGraph(ReactState)
    graph.add_node("agent", agent)
    graph.add_node("tools", tools)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", route, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")
    return graph.compile()


def react_loop(session: Session, messages: list[BaseMessage], node_prefix: str = "") -> tuple[str, list[BaseMessage]]:
    """Run the loop from `messages`; return (final answer, full message history)."""
    final = build_react_graph(session, node_prefix).invoke(
        {"messages": messages}, config={"recursion_limit": RECURSION_LIMIT})
    history = final["messages"]
    return message_text(history[-1]), history


def run(task: Task, spec: ModelSpec, model: BaseChatModel, seed: int, callbacks=None,
        limiter: RateLimiter | None = None) -> RunResult:
    return run_harness(NAME, task, spec, model, seed, lambda s: react_loop(s, s.first_messages())[0],
                       callbacks, limiter)
