"""Bootstrap confidence intervals and paired harness comparisons."""

from __future__ import annotations

import numpy as np

N_BOOT = 5000
SEED = 0


def bootstrap_ci(values: list[float], level: float = 0.95) -> tuple[float, float]:
    """Percentile bootstrap CI of the mean, resampling tasks."""
    if not values:
        return (float("nan"), float("nan"))
    arr = np.asarray(values, dtype=float)
    rng = np.random.default_rng(SEED)
    means = rng.choice(arr, size=(N_BOOT, len(arr)), replace=True).mean(axis=1)
    alpha = (1 - level) / 2
    return float(np.quantile(means, alpha)), float(np.quantile(means, 1 - alpha))


def paired_difference(a: dict[str, float], b: dict[str, float]) -> dict[str, float]:
    """Mean success difference A - B on shared tasks, with a bootstrap CI."""
    shared = sorted(set(a) & set(b))
    diffs = [a[t] - b[t] for t in shared]
    lo, hi = bootstrap_ci(diffs)
    return {"tasks": len(shared), "diff": float(np.mean(diffs)) if diffs else float("nan"), "ci_low": lo, "ci_high": hi}
