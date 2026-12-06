from __future__ import annotations

import math

import pandas as pd
from scipy.stats import norm


_GAMMA = 0.5772156649015329


def etiqueta_walkforward(
    ventanas_positivas: int,
    total_ventanas: int,
    aporte_maximo_pct: float | None,
    alguna_ventana_insuficiente: bool,
) -> str:
    """Aplica la etiqueta walk-forward adaptada del criterio de EXP-003 Capa 1."""
    if total_ventanas != 5:
        raise ValueError("total_ventanas debe ser exactamente 5")

    if ventanas_positivas < 0 or ventanas_positivas > total_ventanas:
        raise ValueError("ventanas_positivas debe estar entre 0 y total_ventanas")

    if alguna_ventana_insuficiente:
        return "INCONCLUSIVE (ventana con datos insuficientes)"

    if ventanas_positivas == 3:
        return "INCONCLUSIVE (exactamente 3/5 ventanas positivas)"

    if ventanas_positivas >= 4:
        if aporte_maximo_pct is not None and aporte_maximo_pct > 60:
            return (
                "INCONCLUSIVE (>=4/5 positivas pero una ventana aporta más del "
                "60% del retorno compuesto)"
            )
        return "VALIDATED"

    return "REJECTED"


def deflated_sharpe_ratio(retornos: pd.Series, n_trials: int) -> float:
    """Calcula el Deflated Sharpe Ratio de Bailey y López de Prado."""
    n = len(retornos)
    sr = retornos.mean() / retornos.std(ddof=1)
    g3 = retornos.skew()
    g4 = retornos.kurt() + 3.0

    sr_std = math.sqrt(
        (1.0 - g3 * sr + (g4 - 1.0) / 4.0 * sr**2) / (n - 1)
    )

    if n_trials <= 1:
        sr0 = 0.0
    else:
        sr0 = sr_std * (
            (1.0 - _GAMMA) * norm.ppf(1.0 - 1.0 / n_trials)
            + _GAMMA * norm.ppf(1.0 - 1.0 / (n_trials * math.e))
        )

    return float(norm.cdf((sr - sr0) / sr_std))
