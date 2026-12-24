from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from prl.stats import (
    bootstrap_bloques,
    deflated_sharpe_ratio,
    percentil_real_vs_placebo,
    placebo_aleatorio,
)

_RAIZ_12 = math.sqrt(12.0)
_MESES_POR_ANIO = 12


def sharpe_anualizado(ret_neto: pd.Series) -> float:
    s = pd.Series(ret_neto, dtype=float).dropna()
    if len(s) < 2:
        return float("-inf")

    media = float(s.mean())
    std = float(s.std(ddof=1))

    if not math.isfinite(media) or not math.isfinite(std) or std == 0.0:
        return float("-inf")

    return media / std * _RAIZ_12


def cagr(ret_neto: pd.Series, periodos_por_anio: int = 12) -> float:
    s = pd.Series(ret_neto, dtype=float).fillna(0.0)
    n = len(s)
    if n == 0:
        return float("nan")

    producto = float((1.0 + s).prod())
    if not math.isfinite(producto):
        return float("nan")
    if producto < 0.0:
        return float("nan")

    return float(producto ** (periodos_por_anio / n) - 1.0)


def sortino_anualizado(ret_neto: pd.Series) -> float:
    s = pd.Series(ret_neto, dtype=float).dropna()
    if len(s) < 2:
        return float("-inf")

    media = float(s.mean())
    if not math.isfinite(media):
        return float("-inf")

    downside = s[s < 0.0]
    if len(downside) == 0:
        return float("-inf")

    std_downside = float(downside.std(ddof=1))
    if not math.isfinite(std_downside) or std_downside == 0.0:
        return float("-inf")

    return float(
        media * _MESES_POR_ANIO / (std_downside * _RAIZ_12)
    )


def calmar(ret_neto: pd.Series) -> float:
    s = pd.Series(ret_neto, dtype=float).fillna(0.0)
    if len(s) == 0:
        return float("-inf")

    curva = (1.0 + s).cumprod()
    mdd = float((curva / curva.cummax() - 1.0).min())

    if not math.isfinite(mdd) or mdd == 0.0:
        return float("-inf")

    c = cagr(ret_neto)
    if not math.isfinite(c):
        return float("-inf")

    return float(c / abs(mdd))


def dsr_variante(ret_neto: pd.Series, n_trials: int) -> float:
    return float(deflated_sharpe_ratio(ret_neto, n_trials))


def bootstrap_comparacion(
    ret_neto_ganador: pd.Series,
    ret_neto_benchmark: pd.Series,
    tamano_bloque: int,
    n_replicas: int,
    seed: int,
) -> dict[str, Any]:
    if not ret_neto_ganador.index.equals(ret_neto_benchmark.index):
        raise ValueError(
            "Los índices de la variante ganadora y del benchmark deben coincidir"
        )

    df = pd.DataFrame(
        {
            "ganador": ret_neto_ganador,
            "benchmark": ret_neto_benchmark,
        }
    )

    replicas = bootstrap_bloques(
        df,
        tamano_bloque=tamano_bloque,
        n_replicas=n_replicas,
        seed=seed,
    )
    arr = np.asarray(replicas, dtype=float)

    if arr.ndim == 3:
        ganador_boot = arr[:, :, 0]
        benchmark_boot = arr[:, :, 1]
        capital_ganador = np.prod(1.0 + ganador_boot, axis=1)
        capital_benchmark = np.prod(1.0 + benchmark_boot, axis=1)
    elif arr.ndim == 2 and arr.shape[1] >= 2:
        capital_ganador = arr[:, 0]
        capital_benchmark = arr[:, 1]
    else:
        raise ValueError("Forma inesperada de la salida de bootstrap_bloques")

    frac_supera = float(np.mean(capital_ganador > capital_benchmark))

    return {
        "frac_supera_bootstrap": frac_supera,
        "n_replicas": int(n_replicas),
    }


def control_placebo(
    pool_medias: pd.Series,
    n_senales: int,
    media_real_bruta: float,
    n_placebos: int = 1000,
    seed: int = 0,
) -> dict[str, Any]:
    pool = pd.Series(pool_medias, dtype=float).dropna()

    if n_senales <= 0 or len(pool) < n_senales:
        return {
            "n_placebos": 0,
            "percentil_real": float("nan"),
            "potencia_confirmada": False,
            "placebo_distingue": None,
        }

    placebos = placebo_aleatorio(pool, n_senales, n_placebos, seed)
    placebos_arr = np.asarray(placebos, dtype=float)

    percentil = float(
        percentil_real_vs_placebo(media_real_bruta, placebos_arr)
    )

    if placebos_arr.size > 0:
        std_placebos = float(np.std(placebos_arr))
    else:
        std_placebos = float("nan")

    potencia = bool(
        math.isfinite(std_placebos) and std_placebos > 1e-8
    )

    if potencia:
        placebo_distingue = bool(percentil >= 0.95)
    else:
        placebo_distingue = None

    return {
        "n_placebos": int(n_placebos),
        "percentil_real": percentil,
        "potencia_confirmada": potencia,
        "placebo_distingue": placebo_distingue,
    }


def etiqueta(
    cagr_ganador: float,
    cagr_spy: float,
    cagr_cash: float,
    dsr: float,
    placebo_distingue: bool | None,
) -> tuple[str, str]:
    if dsr is None:
        return ("REJECTED", "dsr_bajo_umbral_rechazo")

    dsr_valor = float(dsr)
    if math.isnan(dsr_valor) or dsr_valor < 0.5:
        return ("REJECTED", "dsr_bajo_umbral_rechazo")

    if cagr_ganador <= cagr_spy or cagr_ganador <= cagr_cash:
        return ("REJECTED", "no_supera_benchmarks")

    if placebo_distingue is False:
        return ("REJECTED", "placebo_no_distingue")

    if dsr_valor > 0.95 and placebo_distingue is True:
        return ("VALIDATED", "criterios_completos")

    return ("INCONCLUSIVE", "dsr_o_placebo_insuficiente")
