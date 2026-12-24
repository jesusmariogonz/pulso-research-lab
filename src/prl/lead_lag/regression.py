"""Infraestructura de regresión para EXP-024 (Cross-Asset Lead-Lag).
Escrito directamente (sin DeepSeek) porque es infraestructura de datos/
estadística — como `prl.pairs_trading.cointegration` — no lógica de
estrategia: retornos trailing/forward y una regresión OLS simple con su
prueba `t` de significancia. Ningún backtest ni regla de posición vive
aquí (eso es `prl.lead_lag.signals`/`orchestrator`).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import t as t_dist


def retorno_trailing(precio: pd.Series, ventana: int) -> pd.Series:
    """Retorno acumulado de `ventana` días hasta `t` inclusive:
    ``precio(t) / precio(t-ventana) - 1``. `NaN` antes de completar
    `ventana` observaciones (comportamiento nativo de
    `Series.pct_change(periods=ventana)`, que ya nunca mira hacia
    adelante). `ValueError` si `ventana <= 0`.
    """
    if ventana <= 0:
        raise ValueError("ventana debe ser > 0")
    return precio.pct_change(periods=ventana)


def retorno_forward(precio: pd.Series) -> pd.Series:
    """Retorno del día siguiente, alineado en `t`:
    ``precio(t+1) / precio(t) - 1``. Equivalente a
    ``precio.pct_change().shift(-1)``. Esta es la única cantidad del
    módulo que mira "hacia adelante" respecto a `t` — vive solo en el
    ajuste OLS de discovery (ver `regresion_lead_lag`), nunca en el
    backtest real (que aplica su propio rezago vía
    `prl.growth_max.backtest.ejecutar_backtest`).
    """
    return precio.pct_change().shift(-1)


def regresion_lead_lag(
    retorno_trail_lider: pd.Series,
    retorno_trail_seguidor: pd.Series,
    retorno_fwd_seguidor: pd.Series,
) -> dict:
    """OLS: ``retorno_fwd_seguidor = a + b1*retorno_trail_lider + b2*retorno_trail_seguidor + e``.

    Alinea las 3 series por índice común y descarta filas con cualquier
    `NaN` antes de ajustar (igual criterio que
    `prl.pairs_trading.cointegration.hedge_ratio_ols`: nunca propaga un
    `NaN` a la regresión). Devuelve
    ``{"alpha", "b1", "b2", "n_obs", "tstat_b1", "pvalue_b1",
    "significativo_p05"}``. ``pvalue_b1`` es un test de dos colas de
    ``H0: b1=0`` contra la distribución `t` con ``n_obs - 3`` grados de
    libertad (3 parámetros: `alpha`, `b1`, `b2`).

    ``ValueError`` si hay menos de 30 observaciones comunes válidas
    (umbral mayor que el de `engle_granger_test`, 20, porque aquí se
    estiman 3 parámetros en vez de 2) o si la matriz de diseño es
    singular (p. ej. `retorno_trail_lider` constante).
    """
    df = pd.DataFrame(
        {
            "trail_lider": retorno_trail_lider,
            "trail_seguidor": retorno_trail_seguidor,
            "fwd_seguidor": retorno_fwd_seguidor,
        }
    ).dropna()

    n = len(df)
    if n < 30:
        raise ValueError(
            f"Se requieren al menos 30 observaciones comunes válidas para la "
            f"regresión lead-lag (hay {n})"
        )

    y = df["fwd_seguidor"].to_numpy(dtype=float)
    x1 = df["trail_lider"].to_numpy(dtype=float)
    x2 = df["trail_seguidor"].to_numpy(dtype=float)
    disenio = np.column_stack([np.ones(n), x1, x2])

    k = disenio.shape[1]
    df_resid = n - k

    try:
        coef, *_ = np.linalg.lstsq(disenio, y, rcond=None)
    except np.linalg.LinAlgError as e:
        raise ValueError(f"matriz de diseño singular: {e}") from e

    alpha, b1, b2 = (float(c) for c in coef)

    residuos = y - disenio @ coef
    ssr = float(np.sum(residuos**2))
    if df_resid <= 0 or ssr <= 0.0:
        raise ValueError("grados de libertad insuficientes o residuos degenerados")

    sigma2 = ssr / df_resid
    try:
        xtx_inv = np.linalg.inv(disenio.T @ disenio)
    except np.linalg.LinAlgError as e:
        raise ValueError(f"matriz de diseño singular: {e}") from e

    var_b1 = sigma2 * xtx_inv[1, 1]
    if not np.isfinite(var_b1) or var_b1 <= 0.0:
        raise ValueError("varianza de b1 no finita o no positiva (diseño casi singular)")

    se_b1 = float(np.sqrt(var_b1))
    tstat_b1 = b1 / se_b1
    pvalue_b1 = float(2.0 * t_dist.sf(abs(tstat_b1), df_resid))

    return {
        "alpha": alpha,
        "b1": b1,
        "b2": b2,
        "n_obs": int(n),
        "tstat_b1": float(tstat_b1),
        "pvalue_b1": pvalue_b1,
        "significativo_p05": bool(pvalue_b1 < 0.05),
    }
