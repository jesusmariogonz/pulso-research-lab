from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

# Regla no negociable: usar literalmente las funciones de prl.stats,
# nunca reimplementar las fórmulas.
from prl.stats import deflated_sharpe_ratio, percentil_real_vs_placebo


def dsr_modelo_b(ret_neto: pd.Series, n_trials: int) -> float:
    """Passthrough literal a ``prl.stats.deflated_sharpe_ratio``.

    Parameters
    ----------
    ret_neto:
        Serie de retornos netos diarios del modelo.
    n_trials:
        Número de intentos/variantes considerados (tamaño real de la grilla
        para el veredicto global; ``24 * 9`` para el veredicto por celda).
    """
    return deflated_sharpe_ratio(ret_neto, n_trials)


def control_placebo(sharpe_real: float, sharpes_placebo: list[float]) -> dict[str, Any]:
    """Control de reducción de exposición aleatoria (sección 18).

    Compara el Sharpe real (con el timing de cash dictado por régimen) contra
    la distribución de Sharpes obtenida reduciendo exposición en meses
    elegidos al azar. Usa literalmente ``prl.stats.percentil_real_vs_placebo``.
    """
    if not sharpes_placebo:
        return {
            "n_placebos": 0,
            "percentil_real": float("nan"),
            "control_aplicable": False,
            "regimen_distingue": None,
        }

    placebos_arr = np.asarray(sharpes_placebo, dtype=float)
    percentil = float(percentil_real_vs_placebo(sharpe_real, placebos_arr))
    regimen_distingue = bool(percentil >= 0.95)

    return {
        "n_placebos": len(sharpes_placebo),
        "percentil_real": percentil,
        "control_aplicable": True,
        "regimen_distingue": regimen_distingue,
    }


def etiqueta_global(
    cagr_modelo_b: float,
    cagr_modelo_a: float,
    dsr: float,
    control: dict[str, Any],
) -> str:
    """Etiqueta del veredicto global del Modelo B vs Modelo A.

    Reglas (en orden):
    1. ``REJECTED`` si no supera CAGR al Modelo A, o si el DSR es definido
       y ``<= 0.5``.
    2. ``VALIDATED`` si supera CAGR, DSR definido ``> 0.95``, el control de
       placebo es aplicable y el régimen distingue del azar.
    3. ``INCONCLUSIVE`` en cualquier otro caso.
    """
    dsr_definido = not pd.isna(dsr)

    if (not (cagr_modelo_b > cagr_modelo_a)) or (dsr_definido and dsr <= 0.5):
        return "REJECTED"

    if (
        cagr_modelo_b > cagr_modelo_a
        and dsr_definido
        and dsr > 0.95
        and control.get("control_aplicable") is True
        and control.get("regimen_distingue") is True
    ):
        return "VALIDATED"

    return "INCONCLUSIVE"


def etiqueta_celda(
    cagr_celda_b: float,
    cagr_celda_a: float,
    dsr_celda: float,
    placebo_distingue_celda: bool | None,
    n_episodios_celda: int,
    min_episodios_veredicto: int = 5,
) -> str:
    """Etiqueta del veredicto por celda de régimen.

    El mínimo de episodios independientes se evalúa ANTES que cualquier otra
    condición: una celda sin soporte nunca se etiqueta ``VALIDATED`` ni
    ``REJECTED``.
    """
    if n_episodios_celda < min_episodios_veredicto:
        return "INCONCLUSIVE"

    dsr_definido = not pd.isna(dsr_celda)

    if (not (cagr_celda_b > cagr_celda_a)) or (dsr_definido and dsr_celda <= 0.5):
        return "REJECTED"

    if (
        cagr_celda_b > cagr_celda_a
        and dsr_definido
        and dsr_celda > 0.95
        and placebo_distingue_celda is True
    ):
        return "VALIDATED"

    return "INCONCLUSIVE"
