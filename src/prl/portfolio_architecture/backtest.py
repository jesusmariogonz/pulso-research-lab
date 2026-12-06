from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd


def dividir_train_oos(
    retornos: pd.Series,
    train_start: pd.Timestamp,
    test_start: pd.Timestamp,
    test_end: pd.Timestamp,
) -> tuple[pd.Series, pd.Series]:
    """Divide retornos diarios en tramos TRAIN y OOS por rango de fechas."""
    if test_start <= train_start:
        raise ValueError("test_start debe ser estrictamente posterior a train_start")
    if test_end < test_start:
        raise ValueError("test_end no puede ser anterior a test_start")

    train = retornos[
        (retornos.index >= train_start) & (retornos.index < test_start)
    ]
    oos = retornos[
        (retornos.index >= test_start) & (retornos.index <= test_end)
    ]
    return train, oos


def metricas_ventana(retornos: pd.Series) -> dict[str, Any]:
    """Calcula retorno, Sharpe y max drawdown de una ventana de retornos diarios."""
    n_observaciones = len(retornos)
    if n_observaciones < 2:
        return {
            "retorno_pct": None,
            "sharpe": None,
            "max_dd_pct": None,
            "n_observaciones": n_observaciones,
        }

    equity_relativo = (1.0 + retornos).cumprod()
    retorno_pct = (equity_relativo.iloc[-1] - 1.0) * 100.0

    std = retornos.std(ddof=1)
    if std == 0:
        sharpe = 0.0
    else:
        sharpe = retornos.mean() / std * np.sqrt(252.0)

    peak = equity_relativo.cummax()
    drawdown = (peak - equity_relativo) / peak
    max_dd_pct = drawdown.max() * 100.0

    return {
        "retorno_pct": round(float(retorno_pct), 4),
        "sharpe": round(float(sharpe), 4),
        "max_dd_pct": round(float(max_dd_pct), 4),
        "n_observaciones": n_observaciones,
    }


def ventanas_positivas(metricas_por_ventana: list[dict[str, Any]]) -> int:
    """Cuenta ventanas con Sharpe no nulo y estrictamente positivo."""
    return sum(
        1
        for metricas in metricas_por_ventana
        if metricas.get("sharpe") is not None and metricas["sharpe"] > 0
    )


def aporte_maximo_pct(
    metricas_por_ventana: list[dict[str, Any]],
) -> float | None:
    """Devuelve el aporte porcentual de la ventana dominante al retorno compuesto."""
    factores: list[float] = []
    for metricas in metricas_por_ventana:
        retorno_pct = metricas.get("retorno_pct")
        if retorno_pct is None:
            retorno_pct = 0.0
        factores.append(1.0 + float(retorno_pct) / 100.0)

    log_total = sum(math.log(factor) for factor in factores if factor > 0)
    if log_total <= 0:
        return None

    max_log = max(
        math.log(factor) if factor > 0 else 0.0 for factor in factores
    )
    return round(max_log / log_total * 100.0, 2)
