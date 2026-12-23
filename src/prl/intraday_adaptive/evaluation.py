from __future__ import annotations

from typing import Any, Optional

import numpy as np
import pandas as pd

from prl.stats import deflated_sharpe_ratio, placebo_aleatorio, percentil_real_vs_placebo


def dsr_variante(ret_neto_locked: pd.Series, n_trials: int) -> float:
    """Passthrough literal a prl.stats.deflated_sharpe_ratio."""
    return deflated_sharpe_ratio(ret_neto_locked, n_trials)


def contar_clusters_independientes(operaciones: pd.DataFrame) -> int:
    """Cuenta clusters de operaciones solapadas (transitividad incluida).

    Dos intervalos [inicio, fin] están en el mismo cluster si su intersección
    es no vacía (inclusive en los extremos); la relación se aplica de forma
    transitiva. Se implementa con un barrido sobre intervalos ordenados por
    inicio, equivalente a union-find para intervalos sobre una recta.
    """
    if operaciones is None or len(operaciones) == 0:
        return 0
    if "inicio" not in operaciones.columns or "fin" not in operaciones.columns:
        return 0

    ops = operaciones.loc[:, ["inicio", "fin"]].dropna()
    if len(ops) == 0:
        return 0

    ops_ordenadas = ops.sort_values("inicio", kind="mergesort")
    inicios = ops_ordenadas["inicio"].to_numpy()
    fines = ops_ordenadas["fin"].to_numpy()

    n_clusters = 0
    fin_actual = None

    for inicio, fin in zip(inicios, fines):
        if fin_actual is None or inicio > fin_actual:
            n_clusters += 1
            fin_actual = fin
        elif fin > fin_actual:
            fin_actual = fin

    return int(n_clusters)


def placebo_operaciones(
    pool_retornos_operacion: pd.Series,
    n_operaciones_reales: int,
    retorno_medio_real: float,
    n_placebos: int = 1000,
    seed: int = 0,
) -> dict[str, Any]:
    """Genera placebos de operaciones y evalúa el percentil real vs. placebo."""
    if pool_retornos_operacion is None:
        pool_limpio = pd.Series(dtype=float)
    else:
        pool_limpio = pool_retornos_operacion.dropna()

    if n_operaciones_reales <= 0 or len(pool_limpio) < n_operaciones_reales:
        return {
            "n_placebos_generados": 0,
            "percentil_real": float("nan"),
            "placebo_distingue": None,
        }

    placebos = placebo_aleatorio(
        pool_retornos_operacion,
        n_operaciones_reales,
        n_placebos,
        seed,
    )
    percentil = percentil_real_vs_placebo(retorno_medio_real, placebos)

    if percentil is None or pd.isna(percentil):
        placebo_distingue = False
    else:
        placebo_distingue = bool(percentil >= 0.95 or percentil <= 0.05)

    return {
        "n_placebos_generados": int(n_placebos),
        "percentil_real": percentil,
        "placebo_distingue": placebo_distingue,
    }


def desempeno_por_regimen(
    operaciones: pd.DataFrame,
    regimen_por_operacion: pd.Series,
) -> dict[str, dict[str, Any]]:
    """Agrupa retorno_operacion por régimen; NaN/None se agrupan como
    'sin_clasificar'. Devuelve {} si no hay operaciones.
    """
    if operaciones is None or len(operaciones) == 0:
        return {}
    if "retorno_operacion" not in operaciones.columns:
        return {}

    retornos = operaciones["retorno_operacion"]

    if regimen_por_operacion is None:
        regimenes = pd.Series(
            ["sin_clasificar"] * len(retornos),
            index=retornos.index,
            dtype=object,
        )
    elif len(regimen_por_operacion) == len(retornos):
        # Alineación posicional: robusta incluso si el índice tiene duplicados.
        regimenes = pd.Series(
            regimen_por_operacion.to_numpy(),
            index=retornos.index,
            dtype=object,
        )
    else:
        try:
            regimenes = regimen_por_operacion.reindex(retornos.index).astype(object)
        except (ValueError, KeyError):
            regimenes = pd.Series(
                ["sin_clasificar"] * len(retornos),
                index=retornos.index,
                dtype=object,
            )

    sin_clasificar = regimenes.isna()
    regimenes = regimenes.astype(object).where(~sin_clasificar, "sin_clasificar")

    resultado: dict[str, dict[str, Any]] = {}

    for regimen in pd.unique(regimenes):
        mascara = regimenes == regimen
        valores = retornos[mascara]
        n = int(len(valores))
        if n == 0:
            continue

        retorno_medio = float(valores.mean())
        win_rate = float((valores > 0).sum() / n)

        resultado[str(regimen)] = {
            "n_operaciones": n,
            "retorno_medio": retorno_medio,
            "win_rate": win_rate,
        }

    return resultado


def etiqueta(
    supera_bh_universo: bool,
    supera_spy: bool,
    dsr: float,
    placebo_distingue: Optional[bool],
    n_operaciones_independientes_locked: int,
    min_operaciones_requeridas: int = 20,
) -> str:
    """Etiqueta final: REJECTED / VALIDATED / INCONCLUSIVE."""
    dsr_nan = bool(pd.isna(dsr))

    if placebo_distingue is None:
        placebo_flag: Optional[bool] = None
    else:
        try:
            placebo_nan = bool(pd.isna(placebo_distingue))
        except (TypeError, ValueError):
            placebo_nan = False
        placebo_flag = None if placebo_nan else bool(placebo_distingue)

    # 1. Rechazo
    if (not bool(supera_bh_universo)) or (not bool(supera_spy)):
        return "REJECTED"
    if (not dsr_nan) and (dsr <= 0.5):
        return "REJECTED"
    if placebo_flag is False:
        return "REJECTED"

    # 2. Validación
    if (
        (not dsr_nan)
        and (dsr > 0.95)
        and (placebo_flag is True)
        and (n_operaciones_independientes_locked >= min_operaciones_requeridas)
    ):
        return "VALIDATED"

    # 3. Cualquier otro caso
    return "INCONCLUSIVE"
