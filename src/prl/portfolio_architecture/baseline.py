"""Métricas puras de retorno/riesgo sobre curvas de equity.

Este módulo implementa la sección ``portfolio_architecture_baseline`` del
contrato de EXP-008. Trabaja exclusivamente sobre curvas con formato
``["date", "equity"]`` (el que producen ``adapters.serie_a_dataframe`` y
``adapters.equity_desde_retornos``) y **no importa** ``adapters``: la
composición (combinar candidatas -> curva -> métricas) vive en el orquestador
``exp008.py``.

Pendiente (adenda posterior de este mismo archivo, antes de ``evaluation``):
las métricas de la sección "Métricas obligatorias" de ``PROPUESTA.md`` que
dependen de agrupar por calendario (mejor/peor año, tasa de aciertos mensual)
o de clasificar régimen de mercado. Se documentan aquí como pendientes, no se
omiten en silencio. Todas las métricas de esta versión calculan, salvo donde
se indique lo contrario, los retornos diarios internamente:

    retornos = curva.set_index("date")["equity"].pct_change().dropna()

Repetir esa línea en cada función es intencional (sin imports entre módulos de
bajo nivel). Sin look-ahead: cada función usa solo información de la curva que
recibe.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


_DIAS_POR_ANIO: float = 365.25
_DIAS_HABILES: int = 252


def _retornos_diarios(curva: pd.DataFrame) -> pd.Series:
    """Retornos diarios ``pct_change`` sin la primera fila ``NaN``."""
    return curva.set_index("date")["equity"].pct_change().dropna()


def cagr(curva: pd.DataFrame) -> float:
    """CAGR en fracción (``0.21`` == 21%).

    ``NaN`` si el tramo temporal es no positivo (una fila o fechas no
    estrictamente crecientes).
    """
    if len(curva) < 2:
        return float("nan")
    dias = (curva["date"].iloc[-1] - curva["date"].iloc[0]).days
    anios = dias / _DIAS_POR_ANIO
    if anios <= 0:
        return float("nan")
    return float(
        (curva["equity"].iloc[-1] / curva["equity"].iloc[0]) ** (1.0 / anios) - 1.0
    )


def max_drawdown(curva: pd.DataFrame) -> float:
    """Máxima caída como fracción positiva (``0.13`` == 13%).

    Una sola fila devuelve ``0.0`` (no hay caída posible).
    """
    peak = curva["equity"].cummax()
    dd = (peak - curva["equity"]) / peak
    return float(dd.max())


def volatilidad_anualizada(curva: pd.DataFrame) -> float:
    """Desviación estándar anualizada de retornos diarios (ddof=1, 252)."""
    retornos = _retornos_diarios(curva)
    if len(retornos) < 2:
        return float("nan")
    return float(retornos.std(ddof=1) * np.sqrt(_DIAS_HABILES))


def sharpe(curva: pd.DataFrame, rf_anual: float = 0.0) -> float:
    """Sharpe anualizado con ``rf_anual`` simple / 252.

    ``0.0`` si hay <2 retornos o volatilidad nula (neutral, no ``inf``/``NaN``).
    """
    retornos = _retornos_diarios(curva)
    if len(retornos) < 2:
        return 0.0
    std = retornos.std(ddof=1)
    if std == 0:
        return 0.0
    rf_diario = rf_anual / _DIAS_HABILES
    exceso = retornos - rf_diario
    return float(exceso.mean() / std * np.sqrt(_DIAS_HABILES))


def sortino(curva: pd.DataFrame, rf_anual: float = 0.0) -> float:
    """Sortino anualizado usando downside deviation sobre todas las obs.

    ``downside = sqrt(mean(clip(exceso, upper=0)**2))``. ``0.0`` si hay <2
    retornos o ``downside == 0`` (sin riesgo a la baja).
    """
    retornos = _retornos_diarios(curva)
    if len(retornos) < 2:
        return 0.0
    rf_diario = rf_anual / _DIAS_HABILES
    exceso = retornos - rf_diario
    downside = float(np.sqrt((exceso.clip(upper=0) ** 2).mean()))
    if downside == 0:
        return 0.0
    return float(exceso.mean() / downside * np.sqrt(_DIAS_HABILES))


def calmar(curva: pd.DataFrame) -> float:
    """``cagr / max_drawdown``; ``NaN`` si ``max_drawdown == 0`` (indefinido)."""
    dd = max_drawdown(curva)
    if dd == 0:
        return float("nan")
    return float(cagr(curva) / dd)


def var_historico(curva: pd.DataFrame, nivel: float = 0.95) -> float:
    """VaR histórico como pérdida positiva en el percentil ``1 - nivel``."""
    if not (0 < nivel < 1):
        raise ValueError(f"nivel debe estar estrictamente entre 0 y 1 (recibido {nivel})")
    retornos = _retornos_diarios(curva)
    if len(retornos) < 2:
        return float("nan")
    umbral = retornos.quantile(1 - nivel, interpolation="linear")
    return float(-umbral)


def cvar_historico(curva: pd.DataFrame, nivel: float = 0.95) -> float:
    """CVaR histórico: pérdida media positiva de la cola bajo el VaR."""
    if not (0 < nivel < 1):
        raise ValueError(f"nivel debe estar estrictamente entre 0 y 1 (recibido {nivel})")
    retornos = _retornos_diarios(curva)
    if len(retornos) < 2:
        return float("nan")
    umbral = retornos.quantile(1 - nivel, interpolation="linear")
    cola = retornos[retornos <= umbral]
    if len(cola) == 0:
        return float("nan")
    return float(-cola.mean())


def correlacion(retornos_a: pd.Series, retornos_b: pd.Series) -> float:
    """Correlación de Pearson alineada por intersección de fechas.

    Descarta ``NaN`` tras alinear y devuelve ``NaN`` si quedan <2 pares o si
    alguna serie tiene desviación estándar ``0`` (correlación indefinida).
    """
    idx = retornos_a.index.intersection(retornos_b.index)
    a = retornos_a.reindex(idx)
    b = retornos_b.reindex(idx)
    mascara = a.notna() & b.notna()
    a = a[mascara]
    b = b[mascara]
    if len(a) < 2:
        return float("nan")
    if a.std(ddof=1) == 0 or b.std(ddof=1) == 0:
        return float("nan")
    valores = np.corrcoef(
        a.to_numpy(dtype=float), b.to_numpy(dtype=float)
    )
    return float(valores[0, 1])
