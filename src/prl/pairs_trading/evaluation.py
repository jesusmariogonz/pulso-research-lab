from __future__ import annotations

import numpy as np
import pandas as pd

from prl.stats import deflated_sharpe_ratio, percentil_real_vs_placebo


def dsr_par(ret_neto: pd.Series, n_trials: int) -> float:
    """DSR del par vía `prl.stats.deflated_sharpe_ratio` (passthrough literal)."""
    return deflated_sharpe_ratio(ret_neto, n_trials)


def placebo_percentil(sharpe_real: float, sharpes_placebo: list[float]) -> dict:
    """Percentil del Sharpe real frente al pool de placebos.

    Pool vacío -> control no aplicable (declarado, no una excepción).
    """
    if len(sharpes_placebo) == 0:
        return {
            "n_placebos": 0,
            "percentil_real": float("nan"),
            "control_aplicable": False,
            "placebo_distingue": None,
        }

    percentil = percentil_real_vs_placebo(sharpe_real, np.array(sharpes_placebo))
    placebo_distingue = bool(percentil >= 0.95)
    return {
        "n_placebos": len(sharpes_placebo),
        "percentil_real": percentil,
        "control_aplicable": True,
        "placebo_distingue": placebo_distingue,
    }


def supera_benchmarks(
    cagr_real: float, cagr_benchmarks: dict[str, float]
) -> dict[str, bool]:
    """Compara el CAGR real (locked-test) contra cada benchmark.

    Un benchmark sin CAGR definido (`NaN`) nunca cuenta como superado.
    """
    resultado: dict[str, bool] = {}
    for nombre, valor in cagr_benchmarks.items():
        if pd.isna(valor):
            resultado[nombre] = False
        else:
            resultado[nombre] = bool(cagr_real > valor)
    return resultado


def etiqueta_par(
    cagr_real: float,
    cagr_benchmarks: dict[str, float],
    dsr: float,
    placebo: dict,
    cointegra_validation: bool | None,
    cointegra_locked: bool | None,
) -> dict:
    """Etiqueta del par ganador según los 3 criterios literales del pre-registro.

    - `REJECTED`: no supera algún benchmark, o `DSR < 0.5` (estricto), o la
      cointegración se rompe en validation o locked-test (`is False`).
    - `VALIDATED`: supera todos los benchmarks, `DSR > 0.95`, el placebo
      distingue (`placebo_distingue is True`) y la cointegración se sostiene
      en validation y locked-test (`is True` en ambos).
    - `INCONCLUSIVE`: cualquier otro caso (incluye `None` en cointegración,
      `DSR` `NaN` o placebo no aplicable).
    """
    supera = supera_benchmarks(cagr_real, cagr_benchmarks)
    todos_superados = all(supera.values())
    dsr_definido = not pd.isna(dsr)

    rechazado = (
        (not todos_superados)
        or (dsr_definido and dsr < 0.5)
        or (cointegra_validation is False)
        or (cointegra_locked is False)
    )

    if rechazado:
        label = "REJECTED"
    else:
        validado = (
            todos_superados
            and dsr_definido
            and dsr > 0.95
            and placebo.get("placebo_distingue") is True
            and cointegra_validation is True
            and cointegra_locked is True
        )
        label = "VALIDATED" if validado else "INCONCLUSIVE"

    return {"label": label, "supera_benchmarks": supera}
