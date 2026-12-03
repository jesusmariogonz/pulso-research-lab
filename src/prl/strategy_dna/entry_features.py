"""Variables de precio previas a la entrada y agrupamiento de entradas. Contrato: IMPLEMENTATION_SPEC.md, módulo `entry_features`."""
from __future__ import annotations

import numpy as np
import pandas as pd

FEATURES = ("r21", "r63", "r252m21", "dist52wHigh", "distSMA200", "vol60")


def _check(close: pd.Series) -> None:
    if not isinstance(close.index, pd.DatetimeIndex) or close.index.has_duplicates or not close.index.is_monotonic_increasing:
        raise ValueError("close requiere DatetimeIndex ascendente y sin duplicados")


def feature_frame(close: pd.Series) -> pd.DataFrame:
    """Valores en t con cierres hasta t inclusive (rezagos en filas)."""
    _check(close)
    c = close.astype(float)
    ret = c.pct_change()
    f = pd.DataFrame({
        "r21": c / c.shift(21) - 1,
        "r63": c / c.shift(63) - 1,
        "r252m21": c.shift(21) / c.shift(252) - 1,
        "dist52wHigh": c / c.rolling(252).max() - 1,
        "distSMA200": c / c.rolling(200).mean() - 1,
        "vol60": ret.rolling(60).std(ddof=1),
    }, index=c.index)
    return f[list(FEATURES)]


def percentile_rank(series: pd.Series, t, window: int = 252) -> float:
    pos = series.index.get_loc(t)
    if pos + 1 < window:
        return float("nan")
    w = series.iloc[pos + 1 - window: pos + 1].to_numpy(dtype=float)
    if np.isnan(w).any():
        return float("nan")
    x = w[-1]
    return float(((w < x).sum() + 0.5 * (w == x).sum()) / window)


def has_history(close: pd.Series, entry_date, min_obs: int = 504) -> bool:
    return bool((close.index < entry_date).sum() >= min_obs)


def entry_percentiles(close: pd.Series, entry_date, window: int = 252) -> dict:
    """Usa como t el último día estrictamente anterior a `entry_date` (sin look-ahead)."""
    frame = feature_frame(close)
    prev = close.index[close.index < entry_date]
    if len(prev) == 0:
        return {k: float("nan") for k in FEATURES}
    t = prev[-1]
    return {k: percentile_rank(frame[k], t, window) for k in FEATURES}


def entry_clusters(entries: pd.DataFrame, gap_days: int = 5) -> pd.DataFrame:
    """Agrupa entradas a <= gap_days de la PRIMERA fecha del grupo (sin encadenar)."""
    rows = []
    for (subject, instrument, side), g in entries.sort_values("date").groupby(["subject", "instrument", "side"]):
        first, n = None, 0
        for d in g["date"]:
            if first is None or (d - first).days > gap_days:
                if first is not None:
                    rows.append((subject, instrument, side, first, n))
                first, n = d, 1
            else:
                n += 1
        rows.append((subject, instrument, side, first, n))
    out = pd.DataFrame(rows, columns=["subject", "instrument", "side", "date", "n_entries"])
    return out.sort_values(["subject", "instrument", "side", "date"]).reset_index(drop=True)
