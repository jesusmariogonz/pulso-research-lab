from __future__ import annotations

import math
from datetime import date, datetime
from typing import Any

import numpy as np
import pandas as pd


_NAN = float("nan")


def _a_fecha(valor: Any) -> date | None:
    if valor is None:
        return None
    if isinstance(valor, pd.Timestamp):
        return valor.date()
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    try:
        return pd.Timestamp(valor).date()
    except Exception:
        return None


def _flotante_seguro(valor: Any) -> float:
    try:
        v = float(valor)
    except Exception:
        return _NAN
    if not math.isfinite(v):
        return _NAN
    return v


def extraer_cierres_diarios(df_15min_regular: pd.DataFrame) -> pd.Series:
    """
    Extrae el cierre de la última barra de 15 min de cada día calendario.
    Devuelve una Serie indexada por fecha (sin hora), ascendente.
    """
    if df_15min_regular is None or df_15min_regular.empty:
        return pd.Series(dtype="float64", name="close")

    df = df_15min_regular.sort_index()
    close = df["close"].astype(float)

    indice = close.index
    if isinstance(indice, pd.DatetimeIndex):
        fechas = pd.Index(indice.date)
    else:
        fechas_lista: list[date | None] = []
        for valor in indice:
            fechas_lista.append(_a_fecha(valor))
        fechas = pd.Index(fechas_lista)

    cierres = close.groupby(fechas, sort=True).last()
    cierres = cierres.sort_index()
    cierres.name = "close"
    return cierres


def _metricas_vacias_buy_hold(n_dias: int) -> dict[str, Any]:
    return {
        "retorno_neto_total": _NAN,
        "cagr": _NAN,
        "max_drawdown": _NAN,
        "sharpe": _NAN,
        "sortino": _NAN,
        "n_barras": int(n_dias),
        "n_dias": int(n_dias),
    }


def _sharpe_sortino_diarios(retornos: pd.Series) -> tuple[float, float]:
    ret = retornos.replace([np.inf, -np.inf], np.nan).dropna()
    if len(ret) == 0:
        return _NAN, _NAN

    media = _flotante_seguro(ret.mean())
    if not math.isfinite(media):
        return _NAN, _NAN

    raiz = math.sqrt(252.0)

    desv = _flotante_seguro(ret.std(ddof=1))
    if math.isfinite(desv) and desv != 0.0:
        sharpe = _flotante_seguro((media / desv) * raiz)
    else:
        sharpe = _NAN

    negativos = ret[ret < 0.0]
    if len(negativos) >= 2:
        desv_neg = _flotante_seguro(negativos.std(ddof=1))
        if math.isfinite(desv_neg) and desv_neg != 0.0:
            sortino = _flotante_seguro((media / desv_neg) * raiz)
        else:
            sortino = _NAN
    else:
        sortino = _NAN

    return sharpe, sortino


def metricas_buy_hold(
    cierres_diarios: pd.Series,
    fecha_inicio: Any,
    fecha_fin: Any,
    costo_por_lado: float = 0.001,
) -> dict[str, Any]:
    """
    Métricas Buy & Hold sobre una serie diaria de cierres.

    - Retorno neto total: dos costos puntuales (entrada + salida).
    - CAGR: calculado sobre el retorno neto total y días calendario reales.
    - Max drawdown: sobre el equity bruto diario.
    - Sharpe/Sortino: brutos, anualizados con sqrt(252).
    """
    if cierres_diarios is None:
        return _metricas_vacias_buy_hold(0)

    serie = cierres_diarios.copy()

    inicio = _a_fecha(fecha_inicio)
    fin = _a_fecha(fecha_fin)

    indice = serie.index
    if isinstance(indice, pd.DatetimeIndex):
        fechas_indice = pd.Index(indice.date)
    else:
        fechas_indice = pd.Index([_a_fecha(v) for v in indice])

    mascara = np.ones(len(serie), dtype=bool)
    for pos, fecha in enumerate(fechas_indice):
        if fecha is None:
            mascara[pos] = False
            continue
        if inicio is not None and fecha < inicio:
            mascara[pos] = False
        if fin is not None and fecha > fin:
            mascara[pos] = False

    recortada = serie.loc[mascara].sort_index()
    n_dias = int(len(recortada))

    if n_dias < 2:
        return _metricas_vacias_buy_hold(n_dias)

    precios = recortada.astype(float)
    primer_precio = _flotante_seguro(precios.iloc[0])
    ultimo_precio = _flotante_seguro(precios.iloc[-1])

    if (
        not math.isfinite(primer_precio)
        or not math.isfinite(ultimo_precio)
        or primer_precio == 0.0
    ):
        return _metricas_vacias_buy_hold(n_dias)

    retorno_bruto_total = ultimo_precio / primer_precio - 1.0
    factor_costos = (1.0 - float(costo_por_lado)) ** 2
    retorno_neto_total = (1.0 + retorno_bruto_total) * factor_costos - 1.0

    fecha_primera = _a_fecha(recortada.index[0])
    fecha_ultima = _a_fecha(recortada.index[-1])
    if fecha_primera is not None and fecha_ultima is not None:
        dias_calendario = (fecha_ultima - fecha_primera).days
    else:
        dias_calendario = 0

    base_cagr = 1.0 + retorno_neto_total
    if dias_calendario > 0 and base_cagr > 0.0:
        cagr = _flotante_seguro(base_cagr ** (365.0 / float(dias_calendario)) - 1.0)
    else:
        cagr = _NAN

    equity_bruto = precios / primer_precio
    maximos = equity_bruto.cummax()
    drawdown = equity_bruto / maximos - 1.0
    max_drawdown = _flotante_seguro(drawdown.min())

    retornos_diarios = precios.pct_change().dropna()
    sharpe, sortino = _sharpe_sortino_diarios(retornos_diarios)

    return {
        "retorno_neto_total": _flotante_seguro(retorno_neto_total),
        "cagr": cagr,
        "max_drawdown": max_drawdown,
        "sharpe": sharpe,
        "sortino": sortino,
        "n_barras": n_dias,
        "n_dias": n_dias,
    }


def metricas_cash(n_barras: int) -> dict[str, Any]:
    """
    Métricas de una posición 100% cash: todo retorno y riesgo nulo.
    Convención explícita: Sharpe/Sortino = 0.0 (no NaN).
    """
    return {
        "retorno_neto_total": 0.0,
        "cagr": 0.0,
        "max_drawdown": 0.0,
        "sharpe": 0.0,
        "sortino": 0.0,
        "n_barras": int(n_barras),
    }
