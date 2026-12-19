# HarnessBench

**Does the agent design matter more than the model?**

HarnessBench runs 3 agent harnesses × 4 free LLMs × 50 tasks and scores every run deterministically.

**[Live dashboard →](https://harness-bench-theta.vercel.app)**

> Results are **preliminary**: only the local models have been run so far. Every number on the dashboard comes from a real run.

---

## What it compares

| Harness | How it works |
|---|---|
| **ReAct** | Think → call tool → observe, in a loop |
| **Plan-and-Execute** | Planner writes steps → executor runs them → replanner fixes failures |
| **Reflection** | ReAct draft → critic reviews it → one revision |

Every harness gets the same tools, prompt, and budget (12 LLM calls, temperature 0, fixed seed).

**Models:** `llama3.2:3b` and `qwen2.5:7b` (local, via Ollama), plus Gemini Flash and Groq Llama 70B (free tiers).

## Tasks

50 core tasks + 10 held out, set in a fictional offline world so models can't answer from memory.

| Category | Example |
|---|---|
| Tool math | Discounts, compound interest, unit conversion |
| Multi-hop lookup | 2–4 hops through a mini wiki |
| Data wrangling | SQL over CSV tables |
| Planning | Calendar bookings and shopping under a budget |
| Restraint | Clarify, refuse, or ignore a prompt injection |

7 tools: `calculator`, `wiki_search`, `wiki_read`, `csv_query`, `calendar`, `shop`, `python_eval` (sandboxed).

## Scoring

- **Success**: the grader checks both the answer and the final world state.
- **95% CIs**: bootstrapped over tasks.
- **Failure labels**: fell for injection, budget exhausted, bad arguments, wrong tool, and others.
- Every task has a scripted oracle solution that passes 60/60.

## Quickstart

```bash
git clone https://github.com/sujayiyer/harness-bench.git && cd harness-bench
uv sync
ollama pull llama3.2:3b

uv run python -m bench.oracle                                   # sanity check: 60/60
uv run python -m bench.runner --models llama3.2-3b --limit 10   # cached and resumable
uv run python -m analysis.aggregate                             # writes results/*.json
cd site && npm install && npm run dev                           # dashboard
```

Gemini and Groq need free API keys: copy `.env.example` to `.env`, or build the file on the dashboard's **Run it yourself** page.

## Stack

Python 3.11 · uv · LangGraph · LangChain · Pydantic · pandas · NumPy · Ollama · Langfuse (Docker) · Next.js · TypeScript · Vercel

## Layout

```
bench/       world, tools, tasks, harnesses, graders, runner
analysis/    aggregation and bootstrap statistics
results/     JSON outputs (the only data source for the site)
site/        Next.js static dashboard
config/      models.yaml, experiment.yaml
```

## Status

- [x] Mock world, tools, tasks, graders
- [x] Harnesses, cached resumable runner, dashboard
- [ ] Langfuse tracing and a calibrated LLM judge
- [ ] Full run: 4 models × 3 seeds

**€0 to run.** Local models plus free tiers only. Only synthetic data is sent to API providers.
