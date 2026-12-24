from __future__ import annotations

from typing import Mapping

import numpy as np
import pandas as pd

from prl.rate_regime.regime import CELDAS, episodios_independientes


def retorno_adelantado_por_rebalanceo(
    precios: pd.Series,
    fechas_rebalanceo: pd.DatetimeIndex,
) -> pd.Series:
    """Retorno bruto entre cada fecha de rebalanceo y la siguiente.

    La última fecha de rebalanceo no tiene retorno adelantado y no
    aparece en el resultado. Lanza ``ValueError`` si alguna fecha de
    rebalanceo no está en el índice de ``precios``.
    """
    fechas = pd.DatetimeIndex(fechas_rebalanceo)
    indice_precios = pd.DatetimeIndex(precios.index)

    faltantes = fechas.difference(indice_precios)
    if len(faltantes) > 0:
        raise ValueError(
            "Fechas de rebalanceo ausentes en el índice de precios: "
            f"{list(faltantes)}"
        )

    if len(fechas) <= 1:
        return pd.Series(dtype=float, index=fechas[:-1])

    valores: list[float] = []
    for i in range(len(fechas) - 1):
        t_actual = fechas[i]
        t_siguiente = fechas[i + 1]
        precio_actual = float(precios.loc[t_actual])
        precio_siguiente = float(precios.loc[t_siguiente])
        valores.append(precio_siguiente / precio_actual - 1.0)

    return pd.Series(valores, index=fechas[:-1], dtype=float)


def derivar_regla(
    celda_en_rebalanceo: pd.Series,
    retornos_adelantados_por_activo: Mapping[str, pd.Series],
    min_obs_cell: int,
    cash_trigger_umbral: float,
    cash_fraction: float,
    tilt_amount: float,
) -> dict[str, dict]:
    """Deriva la regla de Modelo B por celda usando solo discovery.

    Devuelve un dict con las 9 claves de ``CELDAS``. Para cada celda,
    la regla es una de:
      - ``{"tipo": "sin_regla"}``
      - ``{"tipo": "cash", "cash_fraction": ...}``
      - ``{"tipo": "tilt", "activo": ..., "tilt_amount": ...}``
    """
    episodios_por_celda = episodios_independientes(celda_en_rebalanceo)
    activos_ordenados = sorted(retornos_adelantados_por_activo.keys())
    regla: dict[str, dict] = {}

    for celda in CELDAS:
        n_episodios = int(episodios_por_celda.get(celda, 0))
        if n_episodios < min_obs_cell:
            regla[celda] = {"tipo": "sin_regla"}
            continue

        mascara = celda_en_rebalanceo == celda
        medias: dict[str, float] = {}
        for activo in activos_ordenados:
            serie_ret = retornos_adelantados_por_activo[activo]
            media = float(serie_ret[mascara].mean())
            medias[activo] = media

        # argmax determinista: NaN se trata como -inf; empate exacto
        # se resuelve por orden alfabético (se recorre ordenado y solo
        # se actualiza con strictly greater).
        ganador: str | None = None
        mejor_efectivo: float = float("-inf")
        for activo in activos_ordenados:
            media = medias[activo]
            efectivo = float("-inf") if pd.isna(media) else media
            if ganador is None or efectivo > mejor_efectivo:
                ganador = activo
                mejor_efectivo = efectivo

        if ganador is None:
            regla[celda] = {"tipo": "sin_regla"}
            continue

        if mejor_efectivo < cash_trigger_umbral:
            regla[celda] = {
                "tipo": "cash",
                "cash_fraction": float(cash_fraction),
            }
        else:
            regla[celda] = {
                "tipo": "tilt",
                "activo": ganador,
                "tilt_amount": float(tilt_amount),
            }

    return regla
