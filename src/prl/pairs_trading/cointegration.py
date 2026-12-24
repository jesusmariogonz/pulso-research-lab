"""Infraestructura de cointegración para EXP-023 (Statistical Arbitrage / Pairs
Trading). Escrito directamente (sin DeepSeek) porque es infraestructura de
datos/estadística — como `prl.stats` — no lógica de estrategia: envuelve
`statsmodels.tsa.stattools.coint` (valores críticos de MacKinnon para la
prueba de Engle-Granger, no los de una ADF genérica) y una regresión OLS
simple para el hedge ratio estático. Ningún backtest ni regla de entrada/
salida vive aquí.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import coint


def engle_granger_test(precio_a: pd.Series, precio_b: pd.Series, trend: str = "c") -> dict:
    """Prueba de cointegración de Engle-Granger entre dos series de precio.

    Alinea ambas series por índice común (intersección de fechas) antes de
    correr la prueba. Usa `statsmodels.tsa.stattools.coint`, que internamente
    corre la regresión OLS de ``precio_a`` sobre ``precio_b`` y aplica una
    prueba ADF a los residuos con los valores críticos correctos de
    MacKinnon para cointegración (distintos de los de una ADF genérica).

    Devuelve ``{"tstat", "pvalue", "crit_values" (dict "1%"/"5%"/"10%"),
    "n_obs", "cointegrado_p05"}``. ``ValueError`` si hay menos de 20
    observaciones comunes (muestra demasiado chica para una prueba de raíz
    unitaria confiable).
    """
    comunes = precio_a.index.intersection(precio_b.index)
    if len(comunes) < 20:
        raise ValueError(
            f"Se requieren al menos 20 observaciones comunes para Engle-Granger "
            f"(hay {len(comunes)})"
        )
    a = precio_a.loc[comunes].astype(float).to_numpy()
    b = precio_b.loc[comunes].astype(float).to_numpy()

    tstat, pvalue, crit_values = coint(a, b, trend=trend)

    return {
        "tstat": float(tstat),
        "pvalue": float(pvalue),
        "crit_values": {
            "1%": float(crit_values[0]),
            "5%": float(crit_values[1]),
            "10%": float(crit_values[2]),
        },
        "n_obs": int(len(comunes)),
        "cointegrado_p05": bool(pvalue < 0.05),
    }


def hedge_ratio_ols(precio_a: pd.Series, precio_b: pd.Series) -> dict:
    """Hedge ratio estático: OLS de ``precio_a`` sobre ``precio_b`` con
    intercepto — ``precio_a = alpha + beta * precio_b + residuo``.

    ``beta`` es el hedge ratio estático que se usa en todo el experimento
    (calculado una sola vez sobre el periodo de discovery, nunca
    recalculado en validation/locked-test — ver `PREREGISTRATION.md`,
    "Fuera de alcance de v1": sin Kalman filter ni hedge ratio dinámico).

    Devuelve ``{"alpha", "beta", "n_obs", "residual_std"}``. ``ValueError``
    si hay menos de 2 observaciones comunes.
    """
    comunes = precio_a.index.intersection(precio_b.index)
    if len(comunes) < 2:
        raise ValueError(
            f"Se requieren al menos 2 observaciones comunes (hay {len(comunes)})"
        )
    a = precio_a.loc[comunes].astype(float).to_numpy()
    b = precio_b.loc[comunes].astype(float).to_numpy()

    disenio = np.column_stack([np.ones_like(b), b])
    coef, *_ = np.linalg.lstsq(disenio, a, rcond=None)
    alpha, beta = float(coef[0]), float(coef[1])
    residuos = a - (alpha + beta * b)

    residual_std = float(np.std(residuos, ddof=1)) if len(comunes) > 2 else float("nan")

    return {"alpha": alpha, "beta": beta, "n_obs": int(len(comunes)), "residual_std": residual_std}


def spread(precio_a: pd.Series, precio_b: pd.Series, alpha: float, beta: float) -> pd.Series:
    """Spread = ``precio_a - (alpha + beta * precio_b)``, sobre el índice
    común de ambas series (intersección de fechas). ``alpha``/``beta`` se
    pasan explícitos (no se recalculan aquí) para que el mismo hedge ratio
    de discovery se pueda aplicar, sin cambios, a validation y locked-test.
    """
    comunes = precio_a.index.intersection(precio_b.index)
    a = precio_a.loc[comunes].astype(float)
    b = precio_b.loc[comunes].astype(float)
    return (a - (alpha + beta * b)).rename("spread")
