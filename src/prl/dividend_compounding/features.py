from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

# Reutilizados desde EXP-005. No se reimplementan aquí.
from prl.reverse_winners.features import (
    distancia_sma,
    drawdown_previo,
    fuerza_relativa,
    momentum,
    rsi,
    volatilidad_realizada,
)

_DIVIDEND_COLUMNS = ("ex_date", "monto")


def _to_timestamp(value: Any) -> pd.Timestamp:
    return pd.Timestamp(value)


def _empty_series() -> pd.Series:
    return pd.Series(dtype="float64")


def _dividendos_normalizados(dividendos: pd.DataFrame) -> pd.DataFrame:
    """Copia normalizada de dividendos con columnas ex_date/monto."""
    if dividendos is None or not isinstance(dividendos, pd.DataFrame):
        return pd.DataFrame(columns=list(_DIVIDEND_COLUMNS))
    if dividendos.empty:
        return pd.DataFrame(columns=list(_DIVIDEND_COLUMNS))
    if "ex_date" not in dividendos.columns or "monto" not in dividendos.columns:
        return pd.DataFrame(columns=list(_DIVIDEND_COLUMNS))

    df = dividendos.loc[:, ["ex_date", "monto"]].copy()
    df["ex_date"] = pd.to_datetime(df["ex_date"], errors="coerce")
    df["monto"] = pd.to_numeric(df["monto"], errors="coerce")
    df = df.dropna(subset=["ex_date"])
    return df


def _asof_float(series: pd.Series | None, fecha: pd.Timestamp) -> float:
    """Valor asof tolerante a series vacías, NaN o índices no ordenados."""
    if series is None or not isinstance(series, pd.Series) or series.empty:
        return float("nan")

    ts = pd.Timestamp(fecha)
    try:
        value = series.asof(ts)
    except (TypeError, ValueError):
        try:
            value = series.sort_index().asof(ts)
        except Exception:
            return float("nan")
    except Exception:
        return float("nan")

    if pd.isna(value):
        return float("nan")
    try:
        return float(value)
    except (TypeError, ValueError):
        return float("nan")


def pagos_anuales(dividendos: pd.DataFrame, hasta: pd.Timestamp) -> pd.Series:
    """Suma de montos por año calendario, solo con ex_date <= hasta."""
    df = _dividendos_normalizados(dividendos)
    if df.empty:
        return _empty_series()

    hasta_ts = _to_timestamp(hasta)
    df = df[df["ex_date"] <= hasta_ts]
    if df.empty:
        return _empty_series()

    serie = df.groupby(df["ex_date"].dt.year)["monto"].sum()
    serie.index = pd.Index(serie.index.astype(int))
    return serie.sort_index().astype(float)


def dividend_growth_rate(
    dividendos: pd.DataFrame,
    fecha_corte: pd.Timestamp,
    anios: int,
) -> float:
    """CAGR del dividendo anual total entre dos años calendario completos.

    Usa como año final el último año calendario completo antes de
    ``fecha_corte`` (``fecha_corte.year - 1``), nunca el año en curso.
    """
    anios_int = int(anios)
    if anios_int <= 0:
        return float("nan")

    fecha = _to_timestamp(fecha_corte)
    fin = fecha.year - 1
    inicio = fin - anios_int

    serie = pagos_anuales(dividendos, fecha)
    if fin not in serie.index or inicio not in serie.index:
        return float("nan")

    pago_fin = float(serie.loc[fin])
    pago_inicio = float(serie.loc[inicio])

    if not math.isfinite(pago_inicio) or pago_inicio <= 0.0:
        return float("nan")
    if not math.isfinite(pago_fin) or pago_fin < 0.0:
        return float("nan")

    return float((pago_fin / pago_inicio) ** (1.0 / anios_int) - 1.0)


def anios_consecutivos_incremento(
    dividendos: pd.DataFrame,
    fecha_corte: pd.Timestamp,
) -> int:
    """Años consecutivos de incremento en el dividendo anual total."""
    fecha = _to_timestamp(fecha_corte)
    fin = fecha.year - 1
    serie = pagos_anuales(dividendos, fecha)

    if fin not in serie.index:
        return 0

    consecutivos = 0
    anio = fin
    while (anio - 1) in serie.index:
        actual = float(serie.loc[anio])
        anterior = float(serie.loc[anio - 1])
        if (
            math.isfinite(actual)
            and math.isfinite(anterior)
            and actual > anterior
        ):
            consecutivos += 1
            anio -= 1
        else:
            break

    return int(consecutivos)


def recorte_o_suspension(
    dividendos: pd.DataFrame,
    fecha_corte: pd.Timestamp,
    umbral: float = 0.20,
) -> bool:
    """Detecta recorte > umbral o suspensión total en el último año completo."""
    fecha = _to_timestamp(fecha_corte)
    fin = fecha.year - 1
    anterior = fin - 1
    serie = pagos_anuales(dividendos, fecha)

    if anterior not in serie.index:
        return False

    pago_anterior = float(serie.loc[anterior])
    if not math.isfinite(pago_anterior) or pago_anterior <= 0.0:
        return False

    if fin not in serie.index:
        return True

    pago_fin = float(serie.loc[fin])
    if not math.isfinite(pago_fin):
        return True

    caida = (pago_anterior - pago_fin) / pago_anterior
    return bool(caida > float(umbral))


def dividend_yield_historico(
    dividendos: pd.DataFrame,
    precio_en_fecha: float,
    fecha_corte: pd.Timestamp,
) -> float:
    """Dividend yield trailing 12m / precio en fecha de corte."""
    try:
        precio = float(precio_en_fecha)
    except (TypeError, ValueError):
        return float("nan")

    if not math.isfinite(precio) or precio <= 0.0:
        return float("nan")

    fecha = _to_timestamp(fecha_corte)
    df = _dividendos_normalizados(dividendos)
    if df.empty:
        return 0.0

    corte_inferior = fecha - pd.Timedelta(days=365)
    mask = (df["ex_date"] > corte_inferior) & (df["ex_date"] <= fecha)
    pagos = df.loc[mask, "monto"].sum()
    if pd.isna(pagos):
        pagos = 0.0

    return float(pagos / precio)


def pagador_elegible(
    dividendos: pd.DataFrame,
    fecha_corte: pd.Timestamp,
    min_anios: int = 5,
) -> bool:
    """True si pagó en cada uno de los min_anios años completos previos."""
    min_anios_int = int(min_anios)
    if min_anios_int <= 0:
        return True

    fecha = _to_timestamp(fecha_corte)
    fin = fecha.year - 1
    inicio = fin - min_anios_int + 1

    serie = pagos_anuales(dividendos, fecha)
    return bool(all(anio in serie.index for anio in range(inicio, fin + 1)))


def calcular_features_dividendo_simbolo(
    dividendos: pd.DataFrame,
    precio_symbol: pd.Series,
    fecha_corte: pd.Timestamp,
    precio_spy: pd.Series,
) -> dict:
    """Combina las features de dividendo y momento para un símbolo."""
    fecha = _to_timestamp(fecha_corte)

    precio_actual = _asof_float(precio_symbol, fecha)

    try:
        momentum_serie = (
            momentum(precio_symbol, 60)
            if isinstance(precio_symbol, pd.Series) and not precio_symbol.empty
            else None
        )
    except Exception:
        momentum_serie = None

    try:
        fuerza_relativa_serie = (
            fuerza_relativa(precio_symbol, precio_spy, 60)
            if isinstance(precio_symbol, pd.Series) and not precio_symbol.empty
            else None
        )
    except Exception:
        fuerza_relativa_serie = None

    return {
        "dividend_growth_rate_5y": dividend_growth_rate(
            dividendos, fecha, anios=5
        ),
        "anios_consecutivos_incremento": anios_consecutivos_incremento(
            dividendos, fecha
        ),
        "pagador_elegible": bool(
            pagador_elegible(dividendos, fecha, min_anios=5)
        ),
        "dividend_yield_historico": dividend_yield_historico(
            dividendos, precio_actual, fecha
        ),
        "recorte_o_suspension": bool(
            recorte_o_suspension(dividendos, fecha)
        ),
        "momentum_60": _asof_float(momentum_serie, fecha),
        "fuerza_relativa_60": _asof_float(fuerza_relativa_serie, fecha),
    }
