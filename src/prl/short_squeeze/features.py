from __future__ import annotations

from typing import Optional

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Bloques base de precio
# ---------------------------------------------------------------------------


def momentum(precio: pd.Series, dias: int) -> pd.Series:
    """Retorno acumulado en `dias` sesiones: precio / precio(dias atrás) - 1."""
    s = precio.astype(float)
    return s / s.shift(dias) - 1.0


def volumen_relativo(volumen: pd.Series, ventana: int) -> pd.Series:
    """Volumen / media rolling de volumen. NaN si la media es 0 o falta ventana."""
    v = volumen.astype(float)
    media = v.rolling(ventana, min_periods=ventana).mean()
    return v / media.where(media != 0)


def zscore_nivel(serie: pd.Series, ventana: int) -> pd.Series:
    """(serie - media rolling) / sd rolling. NaN si sd es 0/NaN o falta ventana."""
    s = serie.astype(float)
    media = s.rolling(ventana, min_periods=ventana).mean()
    sd = s.rolling(ventana, min_periods=ventana).std()
    return (s - media) / sd.where(sd != 0)


# ---------------------------------------------------------------------------
# Short pressure point-in-time (FINRA)
# ---------------------------------------------------------------------------


def _vacio_float(index: pd.Index) -> pd.Series:
    return pd.Series(np.nan, index=index, dtype=float)


def short_volume_ratio_serie(
    short_volume_simbolo: pd.DataFrame,
    calendario: pd.DatetimeIndex,
) -> pd.Series:
    """Short volume ratio diario reindexado al calendario (mismo día de reporte)."""
    cal = pd.DatetimeIndex(calendario)
    if (
        short_volume_simbolo is None
        or short_volume_simbolo.empty
        or "date" not in short_volume_simbolo.columns
        or "short_volume_ratio" not in short_volume_simbolo.columns
    ):
        return _vacio_float(cal)

    tmp = short_volume_simbolo[["date", "short_volume_ratio"]].copy()
    tmp["date"] = pd.to_datetime(tmp["date"])
    tmp = tmp.dropna(subset=["date"])
    if tmp.empty:
        return _vacio_float(cal)
    tmp = tmp.sort_values("date").drop_duplicates("date", keep="last")
    serie = tmp.set_index("date")["short_volume_ratio"].astype(float)
    return serie.reindex(cal)


def _point_in_time(
    short_interest_simbolo: pd.DataFrame,
    calendario: pd.DatetimeIndex,
    columna: str,
) -> pd.Series:
    """Snapshot FINRA disponible cuando settlement_date + BDay(7) <= fecha."""
    cal = pd.DatetimeIndex(calendario)
    if (
        short_interest_simbolo is None
        or short_interest_simbolo.empty
        or "settlement_date" not in short_interest_simbolo.columns
        or columna not in short_interest_simbolo.columns
    ):
        return _vacio_float(cal)

    tmp = short_interest_simbolo[["settlement_date", columna]].copy()
    tmp["settlement_date"] = pd.to_datetime(tmp["settlement_date"])
    tmp = tmp.dropna(subset=["settlement_date", columna])
    if tmp.empty:
        return _vacio_float(cal)

    tmp["pub"] = tmp["settlement_date"] + pd.tseries.offsets.BDay(7)
    tmp = tmp.sort_values("pub").drop_duplicates("pub", keep="last")
    serie = tmp.set_index("pub")[columna].astype(float)

    union = serie.index.union(cal)
    rellena = serie.reindex(union).ffill()
    return rellena.reindex(cal)


def days_to_cover_serie(
    short_interest_simbolo: pd.DataFrame,
    calendario: pd.DatetimeIndex,
) -> pd.Series:
    return _point_in_time(short_interest_simbolo, calendario, "days_to_cover")


def short_interest_change_pct_serie(
    short_interest_simbolo: pd.DataFrame,
    calendario: pd.DatetimeIndex,
) -> pd.Series:
    return _point_in_time(
        short_interest_simbolo, calendario, "short_interest_change_pct"
    )


_COLUMNAS_SHORT_PRESSURE = [
    "short_volume_ratio",
    "short_volume_ratio_zscore_20d",
    "days_to_cover",
    "short_interest_change_pct",
]


def SHORT_PRESSURE_SCORE(tabla_percentil: pd.DataFrame) -> pd.Series:
    """Promedio simple de las 4 sub-features ya normalizadas a percentil."""
    return tabla_percentil[_COLUMNAS_SHORT_PRESSURE].mean(axis=1, skipna=False)


# ---------------------------------------------------------------------------
# DEMAND_TRIGGER
# ---------------------------------------------------------------------------


def gap_premarket_pct(
    apertura_regular: pd.Series,
    cierre_premarket_o_previo: pd.Series,
) -> pd.Series:
    """apertura_regular / cierre_previo - 1. NaN si falta alguno de los dos."""
    ap = pd.Series(apertura_regular, dtype=float)
    ci = pd.Series(cierre_premarket_o_previo, dtype=float)
    if not ap.index.equals(ci.index):
        ci = ci.reindex(ap.index)
    res = ap / ci - 1.0
    return res.where(ap.notna() & ci.notna())


def _comparar_bool(serie: pd.Series, umbral: float, estricto: bool) -> pd.Series:
    s = serie.astype(float) if isinstance(serie, pd.Series) else pd.Series(serie, dtype=float)
    res = (s > umbral) if estricto else (s >= umbral)
    out = res.astype("boolean")
    out[s.isna()] = pd.NA
    return out


def disparador_a(gap_pct: pd.Series, umbral: float = 0.02) -> pd.Series:
    """gap_pct >= umbral. NaN -> pd.NA (boolean nullable)."""
    return _comparar_bool(gap_pct, umbral, estricto=False)


def disparador_b(rel_volume: pd.Series, umbral: float = 1.5) -> pd.Series:
    """rel_volume >= umbral. NaN -> pd.NA."""
    return _comparar_bool(rel_volume, umbral, estricto=False)


def disparador_c(
    cierre: pd.Series,
    alto: pd.Series,
    bajo: pd.Series,
) -> pd.Series:
    """Cierre fuerte en rango (>= 75%) y cierre > cierre previo. rango == 0 -> False."""
    c = pd.Series(cierre, dtype=float)
    h = pd.Series(alto, dtype=float)
    l = pd.Series(bajo, dtype=float)
    if not h.index.equals(c.index):
        h = h.reindex(c.index)
    if not l.index.equals(c.index):
        l = l.reindex(c.index)

    prev = c.shift(1)
    rango = h - l
    ratio = (c - l) / rango.where(rango > 0)
    cond = (ratio >= 0.75) & (c > prev)

    out = pd.Series(pd.NA, index=c.index, dtype="boolean")
    datos_ok = c.notna() & h.notna() & l.notna() & prev.notna()
    rango_no_positivo = rango.notna() & (rango <= 0)

    mask_cero = datos_ok & rango_no_positivo
    if mask_cero.any():
        out.loc[mask_cero] = False

    mask_valida = datos_ok & (rango > 0)
    if mask_valida.any():
        out.loc[mask_valida] = cond.loc[mask_valida].astype("boolean")

    return out


def disparador_d(ret_5d: pd.Series) -> pd.Series:
    """ret_5d > 0 estricto. NaN -> pd.NA."""
    return _comparar_bool(ret_5d, 0.0, estricto=True)


# ---------------------------------------------------------------------------
# Ensamblador
# ---------------------------------------------------------------------------


def calcular_features_simbolo(
    df: pd.DataFrame,
    short_volume_simbolo: pd.DataFrame,
    short_interest_simbolo: pd.DataFrame,
    apertura_massive: pd.Series,
) -> pd.DataFrame:
    """Calcula las 11 columnas de features para un símbolo, sobre todo su historia."""
    idx = df.index

    close = df["close"].astype(float)
    high = df["high"].astype(float)
    low = df["low"].astype(float)
    volume = df["volume"].astype(float)

    # Presión short (crudas, point-in-time)
    short_volume_ratio = short_volume_ratio_serie(short_volume_simbolo, idx)
    short_volume_ratio_zscore = zscore_nivel(short_volume_ratio, 20)
    days_to_cover = days_to_cover_serie(short_interest_simbolo, idx)
    short_interest_change_pct = short_interest_change_pct_serie(
        short_interest_simbolo, idx
    )

    # Base del disparador de demanda
    ret_5d = momentum(close, 5)
    rel_volume = volumen_relativo(volume, 20)

    if apertura_massive is None:
        apertura = _vacio_float(idx)
    else:
        apertura = pd.Series(apertura_massive, dtype=float)
        if apertura.index.has_duplicates:
            apertura = apertura.groupby(level=0).last()
        if not apertura.index.equals(idx):
            apertura = apertura.reindex(idx)

    cierre_previo = close.shift(1)
    gap = gap_premarket_pct(apertura, cierre_previo)

    # Disparadores binarios
    da = disparador_a(gap)
    db = disparador_b(rel_volume)
    dc = disparador_c(close, high, low)
    dd = disparador_d(ret_5d)

    return pd.DataFrame(
        {
            "short_volume_ratio": short_volume_ratio,
            "short_volume_ratio_zscore_20d": short_volume_ratio_zscore,
            "days_to_cover": days_to_cover,
            "short_interest_change_pct": short_interest_change_pct,
            "ret_5d": ret_5d,
            "rel_volume": rel_volume,
            "gap_premarket_pct": gap,
            "disparador_a": da,
            "disparador_b": db,
            "disparador_c": dc,
            "disparador_d": dd,
        },
        index=idx,
    )
