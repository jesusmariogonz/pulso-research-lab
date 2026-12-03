"""Corrección por pruebas múltiples (Holm y Benjamini-Hochberg)."""
from __future__ import annotations

import numpy as np


def holm(pvals) -> np.ndarray:
    """p ajustados de Holm (escalonado descendente, monótonos, tope 1). Entradas NaN no permitidas."""
    p = np.asarray(pvals, dtype=float)
    if np.isnan(p).any():
        raise ValueError("NaN en p; asigna 1.0 a las pruebas no evaluables antes de corregir")
    m = len(p)
    order = np.argsort(p, kind="stable")
    adj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * p[i])
        adj[i] = min(1.0, run)
    return adj


def benjamini_hochberg(pvals) -> np.ndarray:
    """q-values de Benjamini-Hochberg."""
    p = np.asarray(pvals, dtype=float)
    if np.isnan(p).any():
        raise ValueError("NaN en p")
    m = len(p)
    order = np.argsort(p, kind="stable")
    q = np.empty(m)
    prev = 1.0
    for rank in range(m - 1, -1, -1):
        i = order[rank]
        prev = min(prev, p[i] * m / (rank + 1))
        q[i] = prev
    return q
