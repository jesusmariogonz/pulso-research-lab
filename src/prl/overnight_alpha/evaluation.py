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


def sharpe_anualizado(ret_neto: pd.Series) -> float:
    """Sharpe anualizado: media / std(ddof=1) * sqrt(252).

    Devuelve ``-inf`` cuando el Sharpe no está definido (menos de 2
    observaciones válidas o desviación típica nula/no finita), de modo que
    una variante sin Sharpe definido nunca gana una comparación de máximo.
    """
    serie = pd.Series(ret_neto, dtype=float).dropna()
    if len(serie) < 2:
        return float("-inf")

    media = float(serie.mean())
    std = float(serie.std(ddof=1))
    if not np.isfinite(std) or std == 0.0:
        return float("-inf")
    if not np.isfinite(media):
        return float("-inf")

    return float(media / std * math.sqrt(252.0))


def dsr_variante(ret_neto: pd.Series, n_trials: int) -> float:
    """Passthrough literal a ``prl.stats.deflated_sharpe_ratio``."""
    return deflated_sharpe_ratio(ret_neto, n_trials)


def bootstrap_comparacion(
    ret_neto_ganador: pd.Series,
    ret_neto_benchmark: pd.Series,
    tamano_bloque: int,
    n_replicas: int,
    seed: int,
) -> dict[str, Any]:
    """Bootstrap de bloques pareado ganador vs. benchmark.

    Construye el DataFrame de dos columnas ``["ganador", "benchmark"]`` y lo
    pasa literalmente a ``prl.stats.bootstrap_bloques``. El array devuelto
    tiene forma ``(n_replicas, n, 2)``; se compara la media de la columna 0
    contra la media de la columna 1 en cada réplica.
    """
    if not ret_neto_ganador.index.equals(ret_neto_benchmark.index):
        raise ValueError(
            "ret_neto_ganador y ret_neto_benchmark deben compartir exactamente "
            "el mismo índice"
        )

    df = pd.DataFrame(
        {
            "ganador": ret_neto_ganador,
            "benchmark": ret_neto_benchmark,
        }
    )

    arr = bootstrap_bloques(df, tamano_bloque, n_replicas, seed)
    arr = np.asarray(arr, dtype=float)

    if arr.ndim != 3 or arr.shape[2] < 2:
        raise ValueError(
            "bootstrap_bloques debe devolver un array de forma (n_replicas, n, 2)"
        )

    medias_ganador = np.nanmean(arr[:, :, 0], axis=1)
    medias_benchmark = np.nanmean(arr[:, :, 1], axis=1)
    supera = medias_ganador > medias_benchmark
    frac_supera = float(np.nanmean(supera.astype(float)))

    return {
        "frac_supera_bootstrap": frac_supera,
        "n_replicas": int(n_replicas),
    }


def control_placebo(
    pool_retornos: pd.Series,
    n_senales: int,
    media_real_bruta: float,
    n_placebos: int = 1000,
    seed: int = 0,
) -> dict[str, Any]:
    """Placebo aleatorio frente al retorno bruto medio seleccionado.

    Llama literalmente a ``prl.stats.placebo_aleatorio`` y
    ``prl.stats.percentil_real_vs_placebo``.
    """
    pool = pd.Series(pool_retornos, dtype=float)
    n_validos = int(pool.dropna().shape[0])

    if n_senales <= 0 or n_validos < n_senales:
        return {
            "n_placebos": 0,
            "percentil_real": float("nan"),
            "potencia_confirmada": False,
            "placebo_distingue": None,
        }

    placebos = placebo_aleatorio(pool_retornos, n_senales, n_placebos, seed)
    placebos_arr = np.asarray(placebos, dtype=float)

    potencia_confirmada = bool(np.std(placebos_arr) > 1e-8)
    percentil = percentil_real_vs_placebo(media_real_bruta, placebos)

    if potencia_confirmada:
        placebo_distingue: bool | None = bool(percentil >= 0.95)
    else:
        placebo_distingue = None

    return {
        "n_placebos": int(n_placebos),
        "percentil_real": percentil,
        "potencia_confirmada": potencia_confirmada,
        "placebo_distingue": placebo_distingue,
    }


def cagr(ret_neto: pd.Series, dias_por_anio: int = 252) -> float:
    """CAGR a partir de una serie de retornos diarios netos."""
    serie = pd.Series(ret_neto, dtype=float)
    n = len(serie)
    if n == 0:
        return float("nan")

    capital = float((1.0 + serie.fillna(0.0)).prod())
    exponente = float(dias_por_anio) / float(n)
    return float(capital ** exponente - 1.0)


def etiqueta(
    cagr_ganador: float,
    cagr_spy: float,
    cagr_momentum_tradicional: float,
    dsr: float,
    placebo_distingue: bool | None,
) -> tuple[str, str]:
    """Aplica la regla de decisión del pre-registro en orden exacto."""
    dsr_es_nan = bool(math.isnan(dsr)) if isinstance(dsr, (int, float, np.floating)) else True
    if dsr_es_nan or dsr < 0.5:
        return "REJECTED", "dsr_bajo_umbral_rechazo"

    if cagr_ganador <= cagr_spy or cagr_ganador <= cagr_momentum_tradicional:
        return "REJECTED", "no_supera_benchmarks"

    if placebo_distingue is False:
        return "REJECTED", "placebo_no_distingue"

    if dsr > 0.95 and placebo_distingue is True:
        return "VALIDATED", "criterios_completos"

    return "INCONCLUSIVE", "dsr_o_placebo_insuficiente"
