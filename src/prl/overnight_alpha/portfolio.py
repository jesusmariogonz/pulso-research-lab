from __future__ import annotations

from typing import Mapping

import pandas as pd

_DIRECCIONES_VALIDAS = ("long_only", "long_short")


def retorno_variante_noche(
    long: pd.Index,
    short: pd.Index,
    retorno_fwd: pd.Series,
    direccion: str,
    costo_por_lado: float = 0.001,
) -> float:
    """Retorno neto de una variante en una noche concreta.

    La posición se decide con la señal del cierre de ``t`` y se liquida en
    la apertura de ``t+1``; ``retorno_fwd`` son los retornos overnight de
    ``t+1`` para cada símbolo.
    """
    if direccion not in _DIRECCIONES_VALIDAS:
        raise ValueError(
            f"direccion inválida: {direccion!r}; "
            f"esperado una de {_DIRECCIONES_VALIDAS}"
        )

    if len(long) > 0:
        media_long = float(retorno_fwd.loc[long].dropna().mean())
    else:
        media_long = 0.0

    if len(short) > 0:
        media_short = float(retorno_fwd.loc[short].dropna().mean())
    else:
        media_short = 0.0

    if direccion == "long_short":
        peso_long = 0.5
        peso_short = 0.5
    else:
        peso_long = 1.0
        peso_short = 0.0

    bruto = peso_long * media_long - peso_short * media_short

    exposicion_efectiva = (
        (peso_long if len(long) > 0 else 0.0)
        + (peso_short if len(short) > 0 else 0.0)
    )
    costo = 2.0 * costo_por_lado * exposicion_efectiva

    return float(bruto - costo)


def retorno_variante_serie(
    seleccion_por_fecha: Mapping[pd.Timestamp, Mapping[str, pd.Index]],
    retorno_fwd_por_fecha: pd.DataFrame,
    direccion: str,
    costo_por_lado: float = 0.001,
) -> pd.Series:
    """Aplica ``retorno_variante_noche`` fecha por fecha.

    ``retorno_fwd_por_fecha`` es el panel ancho (índice=fecha,
    columnas=símbolos) de retornos forward ya alineados. El resultado usa
    exactamente las fechas de ``seleccion_por_fecha`` (ordenadas),
    ignorando fechas adicionales del panel.
    """
    if direccion not in _DIRECCIONES_VALIDAS:
        raise ValueError(
            f"direccion inválida: {direccion!r}; "
            f"esperado una de {_DIRECCIONES_VALIDAS}"
        )

    fechas = sorted(seleccion_por_fecha.keys())
    valores: list[float] = []

    for fecha in fechas:
        seleccion = seleccion_por_fecha[fecha]
        retorno_fwd = retorno_fwd_por_fecha.loc[fecha]
        valores.append(
            retorno_variante_noche(
                seleccion["long"],
                seleccion["short"],
                retorno_fwd,
                direccion,
                costo_por_lado=costo_por_lado,
            )
        )

    return pd.Series(valores, index=pd.Index(fechas), dtype=float)
