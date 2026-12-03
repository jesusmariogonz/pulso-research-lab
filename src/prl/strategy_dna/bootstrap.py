"""Bootstrap por bloques móviles y por grupos. Contrato: IMPLEMENTATION_SPEC.md, módulo `bootstrap`."""
from __future__ import annotations

import numpy as np


def block_indices(n: int, block: int, rng: np.random.Generator) -> np.ndarray:
    if block < 1 or block > n:
        raise ValueError("block debe estar en [1, n]")
    m = -(-n // block)
    starts = rng.integers(0, n - block + 1, size=m)
    return np.concatenate([np.arange(s, s + block) for s in starts])[:n]


def _p(b: np.ndarray) -> float:
    return float(min(1.0, 2.0 * min(np.mean(b <= 0), np.mean(b >= 0))))


def _slope(x: np.ndarray, y: np.ndarray) -> float:
    xc = x - x.mean()
    d = float((xc ** 2).sum())
    return float("nan") if d == 0 else float((xc * (y - y.mean())).sum() / d)


def bootstrap_slope(x, y, block: int = 28, B: int = 5000, seed: int = 20261202) -> dict:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    n = len(x)
    if n < 3 or len(y) != n or np.ptp(x) == 0:
        raise ValueError("x constante, n<3 o longitudes distintas")
    rng = np.random.default_rng(seed)
    draws, dropped = [], 0
    for _ in range(B):
        i = block_indices(n, block, rng)
        s = _slope(x[i], y[i])
        if np.isnan(s):
            dropped += 1
        else:
            draws.append(s)
    bs = np.array(draws)
    return {"beta": _slope(x, y), "ci": (float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))),
            "p": _p(bs), "n": n, "B": B, "dropped": dropped}


def cluster_bootstrap_mean(values, B: int = 5000, seed: int = 20261202) -> dict:
    v = np.asarray(values, dtype=float)
    if len(v) < 2 or not np.isfinite(v).all():
        raise ValueError("se requieren >=2 valores finitos")
    rng = np.random.default_rng(seed)
    bs = np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(B)])
    return {"mean": float(v.mean()), "ci": (float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))),
            "p": _p(bs), "n": len(v), "B": B}
