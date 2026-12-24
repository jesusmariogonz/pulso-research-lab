from __future__ import annotations

import numpy as np
import pandas as pd


def ajustar_ohlc(df: pd.DataFrame) -> pd.DataFrame:
    """Ajusta OHLC por splits/dividendos usando ``adj_close / close``.

    El factor se aplica a ``open``, ``high``, ``low`` y ``close``. Donde
    ``close`` es 0 o NaN, el resultado es NaN en las cuatro columnas.
    ``volume`` y ``adj_close`` se conservan tal cual.
    """
    out = df.copy()
    close = df["close"].astype(float)
    adj_close = df["adj_close"].astype(float)
    factor = adj_close / close
    valido = (close != 0.0) & close.notna()
    factor = factor.where(valido, np.nan)
    for col in ("open", "high", "low", "close"):
        if col in out.columns:
            out[col] = out[col].astype(float) * factor
    return out


def retorno_overnight(apertura: pd.Series, cierre: pd.Series) -> pd.Series:
    """Retorno overnight: ``apertura(t) / cierre(t-1) - 1``."""
    prev = cierre.shift(1)
    denom = prev.where((prev != 0.0) & prev.notna(), np.nan)
    return apertura / denom - 1.0


def retorno_intradia(apertura: pd.Series, cierre: pd.Series) -> pd.Series:
    """Retorno intradía: ``cierre(t) / apertura(t) - 1``."""
    denom = apertura.where((apertura != 0.0) & apertura.notna(), np.nan)
    return cierre / denom - 1.0


def retorno_cierre_a_cierre(cierre: pd.Series) -> pd.Series:
    """Retorno cierre-a-cierre estándar."""
    return cierre.pct_change()


def momentum_overnight(retorno_overnight: pd.Series, ventana: int) -> pd.Series:
    """Suma rolling de retornos overnight, incluyendo el día actual."""
    return retorno_overnight.rolling(ventana, min_periods=ventana).sum()


def momentum_tradicional(
    retorno_cierre_a_cierre: pd.Series, ventana: int
) -> pd.Series:
    """Suma rolling de retornos cierre-a-cierre (misma forma funcional)."""
    return retorno_cierre_a_cierre.rolling(ventana, min_periods=ventana).sum()


def ema(precio: pd.Series, ventana: int) -> pd.Series:
    """EMA con ``ewm(span=ventana, adjust=False, min_periods=ventana)``."""
    return precio.ewm(span=ventana, adjust=False, min_periods=ventana).mean()


def filtro_tendencia_spy(
    spy_cierre: pd.Series, ventana: int = 50
) -> pd.Series:
    """``spy_cierre > EMA(spy_cierre, ventana)`` con dtype ``boolean`` nullable.

    Antes de completar la ventana de la EMA (o si falta el precio) el
    resultado es ``pd.NA``, nunca ``False`` por defecto. La comparación
    es estricta: el empate exacto cuenta como ``False``.
    """
    e = ema(spy_cierre, ventana)
    res = (spy_cierre > e).astype("boolean")
    mask = e.isna() | spy_cierre.isna()
    res = res.copy()
    res[mask] = pd.NA
    return res


def elegible(cierre: pd.Series, min_historia: int = 252) -> pd.Series:
    """Elegibilidad por historia mínima contada sobre filas con dato.

    Un símbolo es elegible en una fecha si cotiza ese día y acumula al
    menos ``min_historia`` observaciones no-NaN hasta esa fecha inclusive.
    """
    notna = cierre.notna()
    return (notna.cumsum() >= min_historia) & notna
