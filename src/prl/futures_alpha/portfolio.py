"""Funciones de P&L, costos y agregación de portafolio para EXP-012.

Trabaja en términos de margen (nunca nocional) y asume series ya alineadas
por el llamador. Sin look-ahead: cualquier rezago lo introduce quien llama.
"""

from __future__ import annotations

import pandas as pd


def pnl_dolares_bruto(precio: pd.Series, multiplicador: float) -> pd.Series:
    """P&L bruto en dólares de 1 contrato mantenido todo el periodo.

    ``multiplicador * precio.diff()``. La primera observación es ``NaN``.
    """
    return multiplicador * precio.diff()


def retorno_margen_bruto(
    precio: pd.Series,
    multiplicador: float,
    margen: float,
) -> pd.Series:
    """P&L bruto expresado como retorno sobre el margen placeholder."""
    return pnl_dolares_bruto(precio, multiplicador) / margen


def costo_si_cambio(
    posicion: pd.Series,
    comision_redondo_usd: float,
    margen: float,
) -> pd.Series:
    """Costo de transacción en unidades de margen cuando la posición cambia.

    Se paga ``comision_redondo_usd / margen`` una sola vez por cada evento en
    que la posición (``-1/0/+1``) difiere de la del periodo anterior. La
    primera fila se compara contra una posición previa implícita de ``0.0``.
    Invertir de ``-1`` a ``+1`` cuenta como UN solo cambio.
    """
    posicion_previa = posicion.shift(1).fillna(0.0)
    cambio = (posicion != posicion_previa).astype(float)
    return cambio * (comision_redondo_usd / margen)


def retorno_neto_instrumento(
    signo_rezagado: pd.Series,
    retorno_margen_bruto_fwd: pd.Series,
    costo: pd.Series,
) -> pd.Series:
    """Retorno neto de un instrumento: ``signo * bruto_fwd - costo``.

    El llamador ya entregó ``signo_rezagado`` y ``costo`` alineados y
    rezagados; aquí no se aplica ningún ``shift``.
    """
    return signo_rezagado * retorno_margen_bruto_fwd - costo


def retorno_portafolio(
    retornos_netos: pd.DataFrame,
    activo: pd.DataFrame,
) -> pd.Series:
    """Media igual-ponderada por fila de los instrumentos activos.

    ``activo`` (booleano, misma forma que ``retornos_netos``) marca qué
    instrumentos cuentan en cada periodo. Las filas sin ningún instrumento
    activo devuelven ``0.0`` exacto (nunca ``NaN``).
    """
    conteo = activo.fillna(False).sum(axis=1)
    media = retornos_netos.where(activo).mean(axis=1)
    return media.where(conteo > 0, 0.0).fillna(0.0)
