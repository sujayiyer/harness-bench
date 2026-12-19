"""Model adapters (Ollama, Gemini, Groq, fake) and a per-provider rate limiter.

Model names, providers and limits come from config/models.yaml (SPEC §0).
"""

from __future__ import annotations

import json
import os
import threading
import time
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from langchain_core.language_models.chat_models import BaseChatModel

from bench.fake_model import FakeOracleModel

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config" / "models.yaml"
CACHE = ROOT / "cache"
MAX_OUTPUT_TOKENS = 768  # caps runaway generations; same cap for every model
REQUEST_TIMEOUT_S = 180


@dataclass(frozen=True)
class ModelSpec:
    name: str
    provider: str
    model_id: str
    context: int = 0
    rpm: int | None = None
    rpd: int | None = None


@lru_cache(maxsize=1)
def _config() -> dict[str, Any]:
    return yaml.safe_load(CONFIG.read_text())


def model_specs() -> dict[str, ModelSpec]:
    cfg = _config()
    entries = cfg.get("models", []) + cfg.get("fake_models", [])
    return {m["name"]: ModelSpec(**m) for m in entries}


def get_spec(name: str) -> ModelSpec:
    specs = model_specs()
    if name not in specs:
        raise KeyError(f"unknown model {name!r}; known: {sorted(specs)}")
    return specs[name]


def defaults() -> dict[str, Any]:
    return _config().get("defaults", {"temperature": 0})


def make_chat_model(spec: ModelSpec, seed: int) -> BaseChatModel:
    """Build a LangChain chat model at temperature 0 (by default) with a fixed seed."""
    load_dotenv(ROOT / ".env")
    temp = defaults().get("temperature", 0)
    if spec.provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=spec.model_id, temperature=temp, seed=seed, num_ctx=8192, num_predict=MAX_OUTPUT_TOKENS,
                          base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
                          client_kwargs={"timeout": REQUEST_TIMEOUT_S})
    if spec.provider == "gemini":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(model=spec.model_id, temperature=temp, seed=seed, max_retries=0,
                                      max_output_tokens=MAX_OUTPUT_TOKENS, timeout=REQUEST_TIMEOUT_S,
                                      google_api_key=_require_env("GEMINI_API_KEY"))
    if spec.provider == "groq":
        from langchain_groq import ChatGroq
        return ChatGroq(model=spec.model_id, temperature=temp, max_retries=0, max_tokens=MAX_OUTPUT_TOKENS,
                        request_timeout=REQUEST_TIMEOUT_S, api_key=_require_env("GROQ_API_KEY"), model_kwargs={"seed": seed})
    if spec.provider == "fake":
        return FakeOracleModel()
    raise ValueError(f"unknown provider {spec.provider!r}")


def _require_env(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise RuntimeError(f"{key} is not set; add it to .env (see .env.example)")
    return value


class RateLimiter:
    """Blocks until a call is allowed under the model's rpm/rpd limits.

    Requests-per-day counts persist in cache/ratelimit.json so they survive restarts.
    """

    def __init__(self, spec: ModelSpec, state_file: Path = CACHE / "ratelimit.json"):
        self.spec, self.state_file = spec, state_file
        self._lock, self._recent = threading.Lock(), []

    def _load_day(self) -> dict[str, int]:
        if not self.state_file.exists():
            return {}
        return json.loads(self.state_file.read_text()).get(date.today().isoformat(), {})

    def _save_day(self, counts: dict[str, int]) -> None:
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(json.dumps({date.today().isoformat(): counts}))

    def acquire(self) -> None:
        with self._lock:
            counts = self._load_day()
            if self.spec.rpd is not None and counts.get(self.spec.name, 0) >= self.spec.rpd:
                raise DailyLimitReached(f"{self.spec.name}: {self.spec.rpd} requests/day used; resume tomorrow")
            if self.spec.rpm:
                self._wait_for_minute_slot()
            counts[self.spec.name] = counts.get(self.spec.name, 0) + 1
            self._save_day(counts)

    def _wait_for_minute_slot(self) -> None:
        now = time.monotonic()
        self._recent = [t for t in self._recent if now - t < 60]
        if len(self._recent) >= self.spec.rpm:
            time.sleep(60 - (now - self._recent[0]) + 0.05)
        self._recent.append(time.monotonic())


class DailyLimitReached(RuntimeError):
    """The provider's free-tier daily quota is used up; the run should stop and resume later."""
