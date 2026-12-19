# HarnessBench

Does the agent design matter more than the model? See [SPEC.md](SPEC.md).

> Note: free-tier API data may be used by providers; only synthetic benchmark data is sent.

## Setup

```bash
uv sync
cp .env.example .env   # fill in keys
cd langfuse && docker compose up -d
```
