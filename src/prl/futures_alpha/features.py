from __future__ import annotations

import numpy as np
import pandas as pd

__all__ = [
    "retorno_precio",
    "retorno_trailing",
    "momentum_signal",
    "elegible",
]


def retorno_precio(precio: pd.Series) -> pd.Series:
    """Retorno simple de precio: ``precio.pct_change()`` (decisión 2)."""
    return precio.pct_change()


def retorno_trailing(precio: pd.Series, ventana: int) -> pd.Series:
    """Retorno trailing de ``ventana`` períodos (decisión 3).

    ``precio / precio.shift(ventana) - 1``: ``NaN`` hasta completar
    ``ventana + 1`` filas válidas de historia.
    """
    return precio / precio.shift(ventana) - 1.0


def momentum_signal(precio: pd.Series, ventana: int) -> pd.Series:
    """Señal de momentum de series de tiempo: -1/0/+1 (decisión 3).

    ``+1.0`` si el retorno trailing es positivo, ``-1.0`` si es negativo,
    ``0.0`` si es exactamente cero o ``NaN`` (historia insuficiente).
    Nunca devuelve ``NaN``.
    """
    trailing = retorno_trailing(precio, ventana)
    senal = np.sign(trailing)
    return senal.fillna(0.0).astype(float)


def elegible(precio: pd.Series, min_historia: int) -> pd.Series:
    """Elegibilidad por historia mínima de cotizaciones válidas (decisión 4).

    ``(precio.notna().cumsum() >= min_historia) & precio.notna()``.
    """
    return (precio.notna().cumsum() >= min_historia) & precio.notna()
