from __future__ import annotations

import pandas as pd

PREDICTORES_GRID: list[str] = ["BM", "GP", "PS", "AssetGrowth"]

COSTO_MENSUAL: dict[str, float] = {
    "BM": 0.10 / 100 / 12 * 2,
    "GP": 0.10 / 100 / 12 * 2,
    "AssetGrowth": 0.10 / 100 / 12 * 2,
    "PS": 0.10 / 100 * 2,
}

GRID: dict[str, list[str]] = {
    "value": ["BM"],
    "quality": ["GP", "PS"],
    "investment": ["AssetGrowth"],
    "quality_value_combinado": ["BM", "GP", "PS", "AssetGrowth"],
}

N_TRIALS: int = 4


def convertir_a_decimal_neto(
    df_pct: pd.DataFrame,
    predictores: list[str],
) -> pd.DataFrame:
    """Convierte columnas de predictores de puntos porcentuales a decimal neto.

    Para cada columna en ``predictores`` devuelve
    ``(df_pct[col] / 100.0) - COSTO_MENSUAL[col]``. Las columnas fuera de
    ``predictores`` se ignoran y el índice de entrada se preserva tal cual.
    """
    if not predictores:
        return pd.DataFrame(index=df_pct.index)

    columnas: dict[str, pd.Series] = {}
    for col in predictores:
        if col not in COSTO_MENSUAL:
            raise KeyError(col)
        columnas[col] = (df_pct[col] / 100.0) - COSTO_MENSUAL[col]

    return pd.DataFrame(columnas, index=df_pct.index)


def construir_variantes(df_neto: pd.DataFrame) -> pd.DataFrame:
    """Construye una columna por variante de ``GRID`` como promedio simple.

    Levanta ``KeyError`` si falta alguna columna requerida por una variante.
    """
    variantes: dict[str, pd.Series] = {}
    for nombre, cols in GRID.items():
        variantes[nombre] = df_neto[cols].mean(axis=1)

    return pd.DataFrame(variantes, index=df_neto.index)
