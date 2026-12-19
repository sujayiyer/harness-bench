"""Harness registry: name -> run(task, spec, model, seed, callbacks=None, limiter=None) -> RunResult."""

from bench.harnesses import plan_execute, react, reflection

HARNESSES = {m.NAME: m.run for m in (react, plan_execute, reflection)}
