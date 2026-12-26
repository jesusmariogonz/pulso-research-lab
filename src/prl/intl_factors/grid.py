from __future__ import annotations

import pandas as pd

# Factor -> nombre del archivo JKP congelado en data/raw_jkp_exp026/
GRID: dict[str, str] = {
    "momentum": "momentum",
    "quality": "qmj",
    "value": "be_me",
}

# Costo mensual constante (comisión 0.05% + slippage 0.05%, por lado,
# 2 patas larga+corta) = 0.20%/mes. JKP republica estos factores con
# rebalanceo mensual por construcción -- no hay variación por factor,
# a diferencia de EXP-025 donde distintos predictores tenían distinto
# "Portfolio Period".
COSTO_MENSUAL: float = 0.10 / 100 * 2

N_TRIALS: int = 6

REGIONES: dict[str, str] = {
    "world_ex_us": "EFA",
    "emerging": "EEM",
}

POOL_PLACEBO: list[str] = [
    "investment",
    "low_risk",
    "short_term_reversal",
    "profitability",
    "seasonality",
]


def convertir_a_decimal_neto(serie_decimal: pd.Series) -> pd.Series:
    """Resta el costo mensual a una serie JKP ya en decimal (no en puntos porcentuales).

    A diferencia de OpenAP (EXP-025), cuyo ``PredictorLSretWide`` viene en
    puntos porcentuales, el campo ``ret`` de JKP ya viene en decimal
    (verificado: media real ~0.004, std ~0.019 para `momentum`/`world_ex_us`)
    -- dividir por 100 aquí sería un error de escala que casi anularía la
    señal real. Ver `IMPLEMENTATION_SPEC.md`, sección "Hallazgo real".
    """
    return serie_decimal - COSTO_MENSUAL


def construir_variantes(series_por_factor: dict[str, pd.Series]) -> pd.DataFrame:
    """Arma un DataFrame con una columna por variante del GRID, ya neta de costo.

    ``series_por_factor`` debe traer una serie (en puntos porcentuales,
    bruta) por cada clave de ``GRID`` (p.ej. ``{"momentum": ..., "qmj": ...,
    "be_me": ...}``), todas ya alineadas al mismo índice de fechas.
    """
    variantes: dict[str, pd.Series] = {}
    for nombre, archivo in GRID.items():
        if archivo not in series_por_factor:
            raise KeyError(archivo)
        variantes[nombre] = convertir_a_decimal_neto(series_por_factor[archivo])
    return pd.DataFrame(variantes)
