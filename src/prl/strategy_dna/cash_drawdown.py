"""Efectivo activo y drawdown. Contrato: IMPLEMENTATION_SPEC.md, módulo `cash_drawdown`."""
from __future__ import annotations

import numpy as np
import pandas as pd


def equity_curve(gains: pd.Series) -> pd.Series:
    return (1.0 + gains).cumprod()


def drawdown(gains: pd.Series) -> pd.Series:
    e = equity_curve(gains)
    return e / e.cummax() - 1.0


def active_cash_change(cash: pd.Series, gains: pd.Series) -> pd.Series:
    """a_t = c_t - c_{t-1}/(1+g_t) sobre fechas comunes; NaN si la fecha previa no es exactamente 1 día antes."""
    idx = cash.index.intersection(gains.index)
    c, g = cash.loc[idx], gains.loc[idx]
    a = c - c.shift(1) / (1.0 + g)
    gap = pd.Series(idx, index=idx).diff().dt.days
    a[gap != 1] = np.nan
    return a


def forward_sum(a: pd.Series, h: int = 7) -> pd.Series:
    """A_t = suma de a en los h días de calendario siguientes; NaN si faltan, no son consecutivos o hay NaN."""
    out = pd.Series(np.nan, index=a.index)
    idx = a.index
    for k in range(len(idx) - h):
        fut = idx[k + 1: k + h + 1]
        if list((fut - idx[k]).days) != list(range(1, h + 1)):
            continue
        v = a.iloc[k + 1: k + h + 1].to_numpy(dtype=float)
        if not np.isnan(v).any():
            out.iloc[k] = v.sum()
    return out


def episodes(dd: pd.Series, enter: float = -0.10, exit_: float = -0.05) -> list:
    res, start = [], None
    for t, v in dd.items():
        if start is None:
            if v <= enter:
                start = t
        elif v >= exit_:
            res.append((start, t))
            start = None
    if start is not None:
        res.append((start, None))
    return res
