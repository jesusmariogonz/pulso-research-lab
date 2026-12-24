from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from prl.stats import deflated_sharpe_ratio, percentil_real_vs_placebo


def dsr_par(ret_neto: pd.Series, n_trials: int) -> float:
    """Passthrough literal a ``prl.stats.deflated_sharpe_ratio``."""
    return deflated_sharpe_ratio(ret_neto, n_trials)


def placebo_percentil(
    sharpe_real: float,
    sharpes_placebo: List[float],
) -> Dict[str, object]:
    """Compara el Sharpe real contra el pool de Sharpes placebo."""
    if len(sharpes_placebo) == 0:
        return {
            "n_placebos": 0,
            "percentil_real": float("nan"),
            "potencia_confirmada": False,
            "placebo_distingue": None,
        }

    array_placebos = np.array(sharpes_placebo)
    potencia_confirmada = bool(np.std(array_placebos) > 1e-8)

    percentil = percentil_real_vs_placebo(sharpe_real, array_placebos)
    placebo_distingue = bool(percentil >= 0.95) if potencia_confirmada else None

    return {
        "n_placebos": len(sharpes_placebo),
        "percentil_real": percentil,
        "potencia_confirmada": potencia_confirmada,
        "placebo_distingue": placebo_distingue,
    }


def supera_benchmarks(
    cagr_real: float,
    cagr_benchmarks: Dict[str, float],
) -> Dict[str, bool]:
    """Indica, por benchmark, si el CAGR real lo supera estrictamente.

    Un benchmark con ``NaN`` nunca cuenta como superado.
    """
    resultado: Dict[str, bool] = {}
    for nombre, cagr_bench in cagr_benchmarks.items():
        if pd.isna(cagr_bench):
            resultado[nombre] = False
        elif pd.isna(cagr_real):
            resultado[nombre] = False
        else:
            resultado[nombre] = bool(cagr_real > cagr_bench)
    return resultado


def relacion_sostenida(pvalue: Optional[float]) -> Optional[bool]:
    """True si hay evidencia significativa (p < 0.05); None si no evaluable."""
    if pvalue is None:
        return None
    return bool(pvalue < 0.05)


def etiqueta_par(
    cagr_real: float,
    cagr_benchmarks: Dict[str, float],
    dsr: float,
    placebo: Dict[str, object],
    relacion_sostenida_validation: Optional[bool],
    relacion_sostenida_locked: Optional[bool],
) -> Dict[str, object]:
    """Asigna la etiqueta REJECTED / VALIDATED / INCONCLUSIVE al par."""
    supera = supera_benchmarks(cagr_real, cagr_benchmarks)

    dsr_no_nan = not pd.isna(dsr)

    rechazado = (
        (not all(supera.values()))
        or (dsr_no_nan and dsr < 0.5)
        or (relacion_sostenida_validation is False)
        or (relacion_sostenida_locked is False)
    )

    if rechazado:
        label = "REJECTED"
    else:
        validado = (
            all(supera.values())
            and dsr_no_nan
            and (dsr > 0.95)
            and (placebo.get("placebo_distingue") is True)
            and (relacion_sostenida_validation is True)
            and (relacion_sostenida_locked is True)
        )
        label = "VALIDATED" if validado else "INCONCLUSIVE"

    return {
        "label": label,
        "supera_benchmarks": supera,
    }
