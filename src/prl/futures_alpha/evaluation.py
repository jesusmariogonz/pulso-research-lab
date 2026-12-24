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


def sharpe_anualizado(ret_neto: pd.Series, periodos_por_anio: float) -> float:
    if ret_neto is None:
        return float("-inf")

    serie = pd.Series(ret_neto, dtype=float)
    valores = serie.to_numpy(dtype=float)
    valores = valores[np.isfinite(valores)]

    if valores.size < 2:
        return float("-inf")

    desvio = float(np.std(valores, ddof=1))
    if not np.isfinite(desvio) or desvio == 0.0:
        return float("-inf")

    media = float(np.mean(valores))
    if not np.isfinite(media):
        return float("-inf")

    try:
        resultado = media / desvio * math.sqrt(float(periodos_por_anio))
    except (ValueError, OverflowError):
        return float("-inf")

    if not np.isfinite(resultado):
        return float("-inf")

    return float(resultado)


def dsr_variante(ret_neto: pd.Series, n_trials: int) -> float:
    return float(deflated_sharpe_ratio(ret_neto, n_trials))


def bootstrap_comparacion(
    ret_neto_ganador: pd.Series,
    ret_neto_benchmark: pd.Series,
    tamano_bloque: int,
    n_replicas: int,
    seed: int,
) -> dict[str, Any]:
    ganador = pd.Series(ret_neto_ganador, dtype=float)
    benchmark = pd.Series(ret_neto_benchmark, dtype=float)

    if not ganador.index.equals(benchmark.index):
        raise ValueError("Los índices de ganador y benchmark deben coincidir")

    datos = pd.DataFrame({"ganador": ganador, "benchmark": benchmark})

    resultado = bootstrap_bloques(
        datos,
        int(tamano_bloque),
        int(n_replicas),
        int(seed),
    )
    arreglo = np.asarray(resultado, dtype=float)

    n_columnas = datos.shape[1]

    if arreglo.ndim == 3:
        if arreglo.shape[2] == n_columnas:
            medias = np.nanmean(arreglo, axis=1)
        elif arreglo.shape[1] == n_columnas:
            medias = np.nanmean(arreglo, axis=2)
        else:
            medias = np.nanmean(arreglo, axis=1)
    elif arreglo.ndim == 2:
        if arreglo.shape[1] == n_columnas:
            medias = arreglo
        elif arreglo.shape[0] == n_columnas:
            medias = arreglo.T
        else:
            medias = arreglo.reshape(1, -1)
    elif arreglo.ndim == 4:
        if arreglo.shape[-1] == n_columnas:
            medias = np.nanmean(arreglo, axis=(1, 2))
        else:
            medias = np.nanmean(arreglo, axis=1).reshape(arreglo.shape[0], -1)
    else:
        medias = arreglo.reshape(1, -1)

    if medias.ndim == 2 and medias.shape[1] >= 2 and medias.shape[0] > 0:
        comparacion = medias[:, 0] > medias[:, 1]
        fraccion = float(np.mean(comparacion))
    else:
        fraccion = float("nan")

    if medias.ndim >= 1 and medias.shape[0] > 0:
        replicas_efectivas = int(medias.shape[0])
    else:
        replicas_efectivas = int(n_replicas)

    return {
        "frac_supera_bootstrap": fraccion,
        "n_replicas": replicas_efectivas,
    }


def control_placebo(
    pool_retornos: pd.Series,
    n_senales: int,
    media_real_bruta: float,
    n_placebos: int = 1000,
    seed: int = 0,
) -> dict[str, Any]:
    if n_senales <= 0:
        return {
            "n_placebos": 0,
            "percentil_real": float("nan"),
            "potencia_confirmada": False,
            "placebo_distingue": None,
        }

    if pool_retornos is None or len(pool_retornos) < n_senales:
        return {
            "n_placebos": 0,
            "percentil_real": float("nan"),
            "potencia_confirmada": False,
            "placebo_distingue": None,
        }

    placebos = placebo_aleatorio(
        pool_retornos,
        int(n_senales),
        int(n_placebos),
        int(seed),
    )
    arreglo_placebos = np.asarray(placebos, dtype=float)

    if arreglo_placebos.size == 0:
        potencia_confirmada = False
        percentil_real = float("nan")
    else:
        desvio = float(np.std(arreglo_placebos))
        potencia_confirmada = bool(np.isfinite(desvio) and desvio > 1e-8)
        percentil_real = float(
            percentil_real_vs_placebo(media_real_bruta, placebos)
        )

    if potencia_confirmada:
        placebo_distingue: bool | None = bool(percentil_real >= 0.95)
    else:
        placebo_distingue = None

    return {
        "n_placebos": int(n_placebos),
        "percentil_real": percentil_real,
        "potencia_confirmada": potencia_confirmada,
        "placebo_distingue": placebo_distingue,
    }


def cagr(ret_neto: pd.Series, periodos_por_anio: float) -> float:
    if ret_neto is None:
        return float("nan")

    n = len(ret_neto)
    if n == 0:
        return float("nan")

    serie = pd.Series(ret_neto, dtype=float).fillna(0.0)
    producto = float(np.prod(1.0 + serie.to_numpy(dtype=float)))

    if not np.isfinite(producto) or producto < 0.0:
        return float("nan")

    try:
        exponente = float(periodos_por_anio) / float(n)
        resultado = producto ** exponente - 1.0
    except (ValueError, OverflowError):
        return float("nan")

    if not np.isfinite(resultado):
        return float("nan")

    return float(resultado)


def etiqueta(
    cagr_ganador: float,
    cagr_buy_hold: float,
    dsr: float,
    placebo_distingue: bool | None,
) -> tuple[str, str]:
    if dsr is None or math.isnan(float(dsr)) or float(dsr) < 0.5:
        return ("REJECTED", "dsr_bajo_umbral_rechazo")

    if cagr_ganador <= cagr_buy_hold:
        return ("REJECTED", "no_supera_benchmarks")

    if placebo_distingue is False:
        return ("REJECTED", "placebo_no_distingue")

    if float(dsr) > 0.95 and placebo_distingue is True:
        return ("VALIDATED", "criterios_completos")

    return ("INCONCLUSIVE", "dsr_o_placebo_insuficiente")
