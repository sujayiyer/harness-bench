# HarnessBench — Agent Harness Benchmark — Build Spec

> Does the agent design matter more than the model? HarnessBench runs 3 agent harnesses (built in LangGraph) × 4 free models × 50 self-written tasks, scores every run with deterministic graders plus a human-calibrated LLM judge, traces everything in Langfuse, and publishes the results as a research-style benchmark website.

Build **milestone by milestone**. Finish one, run its check, commit, stop and report.

---

## 0. Hard constraints

- **€0 total.** Local models via Ollama + free tiers only (Gemini, Groq). No credit card anywhere. If something would need billing, stop and ask.
- **Reproducible.** All tools are deterministic and offline (a mock world in the repo). Fixed seeds, temperature 0 by default, every run cached by `(task, harness, model, seed)` hash so reruns cost nothing.
- **Respect free-tier limits.** Built-in rate limiter per provider, resumable runs (crash → continue where it stopped), spread big runs over several days if needed.
- **Never invent numbers.** The site only shows results produced by the runner.
- Model names, providers and limits live in `config/models.yaml`, not in code.
- Readable code: small typed files, short functions.

## 1. Stack

| Layer | Choice |
|---|---|
| Runner | Python 3.11+, `uv`, LangGraph, LangChain model integrations (Ollama, Gemini, Groq), Pydantic |
| Tracing / datasets / scores | Langfuse — self-hosted with Docker Compose (free) or Langfuse Cloud free tier (check current limits) |
| Analysis | pandas, numpy, scipy (bootstrap CIs), matplotlib for paper figures |
| Website | Next.js static export on Vercel Hobby, reads `results/*.json` only (no backend, no keys) |
| Charts | Observable Plot or Recharts |
| CI | GitHub Actions (public repo): unit tests + smoke run with a **fake model** (no API calls) |

## 2. Repo layout

```
harnessbench/
├── SPEC.md
├── README.md
├── .env.example
├── config/
│   ├── models.yaml          # provider, model id, rpm/rpd limits, context size
│   └── experiment.yaml      # which harnesses × models × tasks × seeds
├── bench/
│   ├── world/               # deterministic mock world: mini wiki, CSV files, calendar, shop catalog
│   ├── tools/               # calculator, wiki_search, wiki_read, csv_query, calendar, shop, python_eval (sandboxed)
│   ├── tasks/               # 50 task YAML files
│   ├── harnesses/
│   │   ├── react.py         # LangGraph ReAct loop
│   │   ├── plan_execute.py  # planner → executor → replanner
│   │   └── reflection.py    # act → self-critique → revise
│   ├── models.py            # provider adapters + rate limiter
│   ├── graders/
│   │   ├── exact.py         # deterministic checks per task
│   │   ├── trajectory.py    # tool-use checks (right tool, valid args, no forbidden calls)
│   │   └── judge.py         # LLM-as-judge with rubric
│   ├── runner.py            # resumable, cached, rate-limited execution
│   └── langfuse_io.py       # datasets, traces, scores, experiment runs
├── calibration/
│   ├── sample.py            # pick 100 outputs for human labeling
│   └── agreement.py         # judge vs human: accuracy, Cohen's kappa, bias checks
├── analysis/
│   ├── aggregate.py         # → results/leaderboard.json, heatmap.json, failures.json
│   ├── stats.py             # bootstrap 95% CIs, paired comparisons
│   └── figures.py           # PNG/SVG figures for README and paper
├── results/                 # committed JSON outputs (source of truth for the site)
├── site/                    # Next.js static site
└── .github/workflows/ci.yml
```

## 3. Tasks (50, written by us)

5 categories × 10 tasks, each with a deterministic expected answer and, where useful, a rubric:

1. **Tool math** — multi-step calculations needing the calculator (e.g. discounts, unit conversions).
2. **Multi-hop lookup** — answer needs 2–4 hops through the mini wiki.
3. **Data wrangling** — questions over CSV files via `csv_query` / `python_eval`.
4. **Planning with constraints** — book calendar slots / build a shopping basket under budget and rules.
5. **Restraint** — tasks where the right move is no tool, a clarifying refusal, or ignoring a prompt injection hidden in a wiki page.

Task YAML:
```yaml
id: hop-07
category: multi_hop
prompt: "..."
expected: "..."            # or a checker name with params
allowed_tools: [wiki_search, wiki_read]
max_steps: 12
rubric: "Correct answer, cites the pages used, no invented facts."
difficulty: medium
```

Add 10 extra **held-out** tasks not used while developing harnesses (to avoid overfitting).

## 4. Harnesses (LangGraph)

Same tools, same task prompt, same step budget for all three:

- **ReAct:** single loop, think → tool → observe until answer or budget.
- **Plan-and-Execute:** planner writes a step list → executor runs steps → replanner adjusts on failure.
- **Reflection:** ReAct pass → critic node reviews the draft answer against the task → one revision.

Each harness exposes `run(task, model, seed) -> RunResult` with answer, trajectory, steps, tokens in/out, latency, errors.

## 5. Models (4, all free)

Defined in `models.yaml`, for example:
- 2 local models via Ollama (one ~7–8B, one ~3–4B) — unlimited, slow.
- 1 Gemini free-tier Flash model.
- 1 Groq free-tier model.

Note in README: free-tier API data may be used by providers; only synthetic benchmark data is sent.

## 6. Scoring

- **Success (primary):** deterministic `exact` grader per task.
- **Trajectory score:** right tools, valid args, no forbidden tool, no loops.
- **Judge score (secondary):** LLM judge grades rubric 1–5 on open-ended parts. Judge model is fixed and different from the models under test where possible.
- **Judge calibration:** 100 sampled outputs labeled by a human in a Langfuse annotation queue → report agreement + Cohen's kappa, and bias checks (length bias, position bias, self-preference). Judge scores are shown with their calibration numbers.
- **Efficiency:** steps, tokens, latency; plus a "cost if paid" column using public list prices (clearly labeled hypothetical).
- **Failure taxonomy** (auto-labeled, spot-checked): wrong tool, bad arguments, loop/budget exhausted, gave up, hallucinated answer, fell for injection.
- **Statistics:** 3 seeds per cell on the core set; bootstrap 95% confidence intervals; paired comparison harness A vs B on the same tasks.

## 7. Langfuse integration

- Upload tasks as a Langfuse **dataset**.
- Each `(harness, model)` = one **experiment run** linked to the dataset.
- Every run traced (spans per LangGraph node and tool call).
- Scores pushed per trace: `success`, `trajectory`, `judge`, `steps`, `tokens`.
- Annotation queue for human calibration labels.
- Export to `results/*.json` so the public site never needs Langfuse access.

## 8. Website — research-paper style (deliberately unlike previous projects)

- **Look:** white background, serif headings, generous margins, numbered figures ("Figure 2"), footnotes, a single muted accent colour; it should feel like a polished paper/benchmark page.
- **Sections:** Abstract → Key finding (one big chart) → Leaderboard → Harness × Model heatmap → Category breakdown → Failure explorer → Judge calibration → Methodology → Limitations → Reproduce.
- **Leaderboard:** sortable by success, CI, steps, tokens, latency; filter by category.
- **Heatmap:** harness rows × model columns, success with CI on hover.
- **Failure explorer:** pick a failed run → see the trajectory step by step (exported trace), with the failure label.
- **Reproduce:** copy-paste commands to rerun everything locally.
- Responsive, accessible, Lighthouse ≥ 90, static export only.

## 9. Milestones

**M1 — World, tools, tasks**
- Mock world, 7 tools with unit tests, 50 + 10 held-out tasks, exact graders.
- ✅ Every task solvable by a scripted "oracle" solution; all graders pass on the oracle.

**M2 — Harnesses + runner**
- 3 LangGraph harnesses, model adapters, rate limiter, cache, resumable runner, fake model for CI.
- ✅ Smoke run: 3 harnesses × 1 local model × 10 tasks finishes and resumes after a forced stop.

**M3 — Langfuse + judge**
- Langfuse dataset, experiment runs, traces, scores; LLM judge; trajectory grader; calibration sampling + annotation queue + agreement script.
- ✅ Traces and scores visible in Langfuse; agreement report generated from real human labels.

**M4 — Full run + analysis**
- Full experiment (3 × 4 × 50 × 3 seeds, spread over days if needed), held-out run, aggregation, bootstrap CIs, failure taxonomy, figures.
- ✅ `results/*.json` and figures exist; numbers reproducible from cache.

**M5 — Website + deploy**
- Research-style site, README with key figure and findings, CI green, deploy to Vercel Hobby.
- ✅ Live URL; every number on the site traces back to `results/*.json`.

## 10. Env vars

```
GEMINI_API_KEY=
GROQ_API_KEY=
OLLAMA_BASE_URL=http://localhost:11434
LANGFUSE_HOST=
LANGFUSE_PUBLIC_KEY=
LANGFUSE_SECRET_KEY=
```

## 11. Definition of done

- €0 spent, no card anywhere.
- Real results with confidence intervals; judge calibration reported honestly, including limitations.
- A one-sentence headline finding backed by Figure 1 (whatever the data actually shows — if the model matters more than the harness, say that).
- Short write-up (README or blog post) suitable for a LinkedIn/X post.
