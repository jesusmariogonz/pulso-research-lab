from __future__ import annotations

import numpy as np
import pandas as pd


def zscore_movil(spread: pd.Series, ventana: int) -> pd.Series:
    """Z-score móvil del spread con ventana completa.

    ``NaN`` antes de completar ``ventana``. Si la desviación móvil es 0.0
    (spread constante en la ventana), devuelve ``NaN`` en ese punto.
    """
    if ventana <= 0:
        raise ValueError("ventana debe ser > 0")

    media = spread.rolling(ventana, min_periods=ventana).mean()
    desv = spread.rolling(ventana, min_periods=ventana).std()

    # Evitar división por cero: std == 0.0 -> NaN en ese punto.
    desv_valida = desv.where(desv != 0.0)

    z = (spread - media) / desv_valida
    return z


def generar_posiciones(z: pd.Series, entrada_z: float) -> pd.Series:
    """Genera estados de posición {-1, 0, 1} a partir del z-score.

    Reglas:
    - Estado inicial 0.
    - z_t NaN: el estado no cambia.
    - Desde 0: abre +1 si z_t <= -entrada_z; abre -1 si z_t >= entrada_z.
    - Desde +1: cierra (0) si z_t >= 0.0; si no, mantiene +1.
    - Desde -1: cierra (0) si z_t <= 0.0; si no, mantiene -1.
    """
    if entrada_z <= 0:
        raise ValueError("entrada_z debe ser > 0")

    estados: list[int] = []
    estado = 0

    for z_t in z.to_numpy():
        if pd.isna(z_t):
            estados.append(estado)
            continue

        if estado == 0:
            if z_t <= -entrada_z:
                estado = 1
            elif z_t >= entrada_z:
                estado = -1
            else:
                estado = 0
        elif estado == 1:
            if z_t >= 0.0:
                estado = 0
        else:  # estado == -1
            if z_t <= 0.0:
                estado = 0

        estados.append(estado)

    return pd.Series(estados, index=z.index, dtype=int)


def pesos_del_par(
    posiciones: pd.Series,
    beta: float,
    activo_a: str,
    activo_b: str,
) -> pd.DataFrame:
    """Pesos dólar-neutral normalizados por el hedge ratio.

    ``denom = 1 + abs(beta)``
    ``peso_a = s_t / denom``
    ``peso_b = -s_t * beta / denom``
    """
    if activo_a == activo_b:
        raise ValueError("activo_a y activo_b no pueden ser iguales")

    denom = 1.0 + abs(float(beta))

    s = posiciones.astype(float)
    peso_a = s / denom
    peso_b = -s * float(beta) / denom

    return pd.DataFrame(
        {activo_a: peso_a, activo_b: peso_b},
        index=posiciones.index,
        columns=[activo_a, activo_b],
    )
