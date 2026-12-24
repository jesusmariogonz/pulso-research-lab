from __future__ import annotations

import pandas as pd


def generar_posicion(retorno_trail_lider: pd.Series, direccion: int) -> pd.Series:
    """Genera la posición {-1.0, 0.0, 1.0} a partir del retorno trailing del líder.

    posicion(t) = direccion * signo(retorno_trail_lider(t)), con
    signo(x) = 1.0 si x > 0, -1.0 si x < 0, 0.0 si x == 0 o NaN.
    """
    if direccion not in (1, -1):
        raise ValueError(f"direccion debe ser 1 o -1, recibido: {direccion}")

    retorno = retorno_trail_lider.astype(float)
    signo = pd.Series(0.0, index=retorno.index, dtype=float)
    signo = signo.mask(retorno > 0.0, 1.0)
    signo = signo.mask(retorno < 0.0, -1.0)
    # NaN y ceros exactos permanecen en 0.0 (comparaciones con NaN son False).

    posicion = signo * float(direccion)
    return posicion.astype(float)


def pesos_seguidor(posicion: pd.Series, nombre_seguidor: str) -> pd.DataFrame:
    """Envuelve la posición como DataFrame de una sola columna (peso del seguidor)."""
    return pd.DataFrame(
        {nombre_seguidor: posicion.astype(float)},
        index=posicion.index,
    )
