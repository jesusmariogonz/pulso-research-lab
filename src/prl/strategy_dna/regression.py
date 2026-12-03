"""OLS con errores estándar Newey-West (Bartlett). Contrato: IMPLEMENTATION_SPEC.md, módulo `regression`."""
from __future__ import annotations

from math import erfc, sqrt

import numpy as np


def _p_normal(t) -> np.ndarray:
    """p bilateral de una normal estándar."""
    return np.array([erfc(abs(float(x)) / sqrt(2.0)) for x in np.atleast_1d(t)])


def ols_hac(y, X, lags: int = 5, add_const: bool = True) -> dict:
    y = np.asarray(y, dtype=float)
    X = np.asarray(X, dtype=float)
    if X.ndim == 1:
        X = X[:, None]
    if len(y) != len(X):
        raise ValueError("y y X tienen longitudes distintas")
    if not (np.isfinite(y).all() and np.isfinite(X).all()):
        raise ValueError("hay valores no finitos; no se imputa")
    Z = np.column_stack([np.ones(len(y)), X]) if add_const else X
    n, k = Z.shape
    if n <= k:
        raise ValueError("nobs <= k")
    b = np.linalg.solve(Z.T @ Z, Z.T @ y)
    u = y - Z @ b
    g = Z * u[:, None]
    S = g.T @ g
    for l in range(1, int(lags) + 1):
        G = g[l:].T @ g[:-l]
        S = S + (1.0 - l / (lags + 1.0)) * (G + G.T)
    bread = np.linalg.inv(Z.T @ Z)
    cov = bread @ S @ bread
    se = np.sqrt(np.diag(cov))
    t = b / se
    return {"coef": b, "se": se, "t": t, "p": _p_normal(t), "cov": cov, "nobs": n}


def linear_combination(res: dict, weights) -> dict:
    w = np.asarray(weights, dtype=float)
    value = float(w @ res["coef"])
    se = float(np.sqrt(w @ res["cov"] @ w))
    t = value / se
    return {"value": value, "se": se, "t": t, "p": float(_p_normal(t)[0])}
