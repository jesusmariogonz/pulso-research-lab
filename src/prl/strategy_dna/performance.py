"""Métricas de desempeño diarias (252 periodos/año). Entradas: retornos simples diarios."""
from __future__ import annotations

import numpy as np


def max_drawdown(r) -> float:
    e = np.cumprod(1.0 + np.asarray(r, dtype=float))
    return float((e / np.maximum.accumulate(e) - 1.0).min())


def ann_return(r, periods: int = 252) -> float:
    r = np.asarray(r, dtype=float)
    return float(np.prod(1.0 + r) ** (periods / len(r)) - 1.0)


def ann_vol(r, periods: int = 252) -> float:
    return float(np.std(np.asarray(r, dtype=float), ddof=1) * np.sqrt(periods))


def sharpe(r, rf=0.0, periods: int = 252) -> float:
    x = np.asarray(r, dtype=float) - rf
    s = np.std(x, ddof=1)
    return float("nan") if s == 0 else float(np.mean(x) / s * np.sqrt(periods))


def sortino(r, rf=0.0, periods: int = 252) -> float:
    x = np.asarray(r, dtype=float) - rf
    dd = np.sqrt(np.mean(np.minimum(x, 0.0) ** 2))
    return float("nan") if dd == 0 else float(np.mean(x) / dd * np.sqrt(periods))


def calmar(r, periods: int = 252) -> float:
    mdd = max_drawdown(r)
    return float("nan") if mdd == 0 else float(ann_return(r, periods) / abs(mdd))


def summary(r, rf=0.0) -> dict:
    return {"ann_return": ann_return(r), "ann_vol": ann_vol(r), "sharpe": sharpe(r, rf), "sortino": sortino(r, rf),
            "calmar": calmar(r), "max_drawdown": max_drawdown(r), "n": int(len(np.asarray(r)))}
