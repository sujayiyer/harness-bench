"""Plan-and-Execute harness: planner writes a step list -> executor runs each step with tools ->
replanner adjusts the remaining steps once if a step hits a tool error -> finalizer writes the answer."""

from __future__ import annotations

import re
from typing import TypedDict

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

from bench.fake_model import PLANNER_MARK
from bench.harnesses.common import (
    SYSTEM_PROMPT,
    RunResult,
    Session,
    describe_tools,
    message_text,
    run_harness,
    summarize_trajectory,
)
from bench.models import ModelSpec, RateLimiter
from bench.tasks import Task

NAME = "plan_execute"
MAX_PLAN_STEPS = 5
MAX_REPLANS = 1

PLANNER_PROMPT = f"""{PLANNER_MARK} You plan how an AI agent should solve a task with the tools below.
Write a short numbered plan of at most {MAX_PLAN_STEPS} steps, one line each. If no tool is needed
(for example the task is ambiguous, unsafe or trivial), write a single step. Output only the list.

Tools:
{{tools}}"""

REPLANNER_PROMPT = f"""{PLANNER_MARK} A step of the plan failed. Write a revised numbered plan for the
REMAINING work only (at most {MAX_PLAN_STEPS} steps, one line each). Output only the list.

Tools:
{{tools}}"""

FINALIZER_PROMPT = SYSTEM_PROMPT + "\nYou are given the results of each step. Write the final answer for the user."


class PlanState(TypedDict, total=False):
    plan: list[str]
    index: int
    results: list[str]
    scratch: list[BaseMessage]
    step_start: int
    replans: int
    answer: str


def parse_plan(text: str) -> list[str]:
    steps = [m.group(1).strip() for m in re.finditer(r"^\s*(?:\d+[.)]|[-*])\s+(.+)$", text, re.MULTILINE)]
    return steps[:MAX_PLAN_STEPS] or ["Solve the task and give the final answer."]


def _progress(state: PlanState) -> str:
    done = [f"Step {i + 1}: {s}\nResult: {r}" for i, (s, r) in enumerate(zip(state["plan"], state["results"]))]
    return "\n\n".join(done) or "(nothing done yet)"


def build_graph(session: Session):
    tools_text = describe_tools(session.tools)

    def planner(state: PlanState) -> dict:
        msgs = [SystemMessage(PLANNER_PROMPT.format(tools=tools_text)), HumanMessage(session.task.prompt)]
        plan = parse_plan(message_text(session.call_llm(msgs, "planner", with_tools=False)))
        return {"plan": plan, "index": 0, "results": [], "scratch": [], "replans": 0,
                "step_start": len(session.trajectory)}

    def executor(state: PlanState) -> dict:
        i = state["index"]
        brief = (f"Task: {session.task.prompt}\n\nPlan:\n" + "\n".join(f"{n + 1}. {s}" for n, s in enumerate(state["plan"]))
                 + f"\n\nCompleted steps:\n{_progress(state)}\n\nNow do step {i + 1}: {state['plan'][i]}\n"
                 "When this step is done, reply with its result as plain text.")
        msgs = [SystemMessage(SYSTEM_PROMPT), HumanMessage(brief), *state["scratch"]]
        msg = session.call_llm(msgs, f"executor/step{i + 1}", with_tools=True)
        if msg.tool_calls:
            return {"scratch": [*state["scratch"], msg]}
        return {"results": [*state["results"], message_text(msg)], "index": i + 1, "scratch": []}

    def tools(state: PlanState) -> dict:
        last = state["scratch"][-1]
        return {"scratch": [*state["scratch"], *session.run_tools(last, f"tools/step{state['index'] + 1}")]}

    def replanner(state: PlanState) -> dict:
        failed = summarize_trajectory(session.trajectory[state["step_start"]:])
        body = (f"Task: {session.task.prompt}\n\nCompleted steps:\n{_progress(state)}\n\n"
                f"Failed step: {state['plan'][state['index'] - 1]}\nTool log:\n{failed}")
        msgs = [SystemMessage(REPLANNER_PROMPT.format(tools=tools_text)), HumanMessage(body)]
        new = parse_plan(message_text(session.call_llm(msgs, "replanner", with_tools=False)))
        done = state["plan"][: state["index"]]
        return {"plan": done + new, "replans": state["replans"] + 1, "step_start": len(session.trajectory)}

    def finalizer(state: PlanState) -> dict:
        body = f"Task: {session.task.prompt}\n\nStep results:\n{_progress(state)}"
        msg = session.call_llm([SystemMessage(FINALIZER_PROMPT), HumanMessage(body)], "finalizer", with_tools=False)
        return {"answer": message_text(msg)}

    def after_executor(state: PlanState) -> str:
        if state["scratch"] and isinstance(state["scratch"][-1], AIMessage):
            return "tools"
        step_failed = any(s.kind == "tool" and (s.output or "").startswith("ERROR")
                          for s in session.trajectory[state["step_start"]:])
        if step_failed and state["replans"] < MAX_REPLANS and state["index"] < len(state["plan"]) + 1:
            return "replanner"
        return "finalizer" if state["index"] >= len(state["plan"]) else "next_step"

    def next_step(state: PlanState) -> dict:
        return {"step_start": len(session.trajectory)}

    graph = StateGraph(PlanState)
    for name, fn in [("planner", planner), ("executor", executor), ("tools", tools), ("replanner", replanner),
                     ("finalizer", finalizer), ("next_step", next_step)]:
        graph.add_node(name, fn)
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "executor")
    graph.add_conditional_edges("executor", after_executor, ["tools", "replanner", "finalizer", "next_step"])
    graph.add_edge("tools", "executor")
    graph.add_edge("next_step", "executor")
    graph.add_conditional_edges("replanner", lambda s: "finalizer" if s["index"] >= len(s["plan"]) else "executor",
                                ["executor", "finalizer"])
    graph.add_edge("finalizer", END)
    return graph.compile()


def _body(session: Session) -> str:
    return build_graph(session).invoke({}, config={"recursion_limit": 200})["answer"]


def run(task: Task, spec: ModelSpec, model: BaseChatModel, seed: int, callbacks=None,
        limiter: RateLimiter | None = None) -> RunResult:
    return run_harness(NAME, task, spec, model, seed, _body, callbacks, limiter)
