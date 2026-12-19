# HarnessBench

Does the agent design matter more than the model? See [SPEC.md](SPEC.md).

> Note: free-tier API data may be used by providers; only synthetic benchmark data is sent.

## Setup

```bash
uv sync
cp .env.example .env   # fill in keys
cd langfuse && docker compose up -d
```

## Run it

```bash
uv run python -m bench.oracle                       # every task solvable (60/60)
uv run python -m bench.runner --models llama3.2-3b --seeds 0 --limit 10   # cached + resumable
uv run python -m analysis.aggregate                 # results/*.json for the site
cd site && npm install && npm run dev
```

Langfuse runs locally on http://localhost:3100 (`cd langfuse && docker compose up -d`).
Results on the site are **preliminary** until the full run (SPEC §9 M4) is done.
