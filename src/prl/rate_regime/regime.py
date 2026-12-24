from __future__ import annotations

import pandas as pd


CELDAS: list[str] = [
    f"{nivel}_{direccion}"
    for nivel in ("bajo", "medio", "alto")
    for direccion in ("subiendo", "bajando", "estable")
]


def _es_nulo(valor: object) -> bool:
    if valor is None:
        return True
    try:
        return bool(pd.isna(valor))
    except (TypeError, ValueError):
        return False


def alinear_serie_a_calendario(
    serie: pd.Series,
    calendario: pd.DatetimeIndex,
) -> pd.Series:
    cal = pd.DatetimeIndex(calendario)
    if len(cal) == 0:
        return pd.Series(index=cal, dtype=float, name=serie.name)

    alineada = serie.copy()
    alineada.index = pd.to_datetime(alineada.index)
    alineada = alineada.sort_index()
    alineada = alineada[~alineada.index.duplicated(keep="last")]

    if len(alineada) == 0:
        return pd.Series(index=cal, dtype=float, name=serie.name)

    union = alineada.index.union(cal)
    return alineada.reindex(union).ffill().reindex(cal)


def clasificar_nivel(
    dgs10_alineado: pd.Series,
    ventana_minima: int = 756,
) -> pd.Series:
    serie = pd.to_numeric(dgs10_alineado, errors="coerce")
    q1 = serie.expanding(min_periods=ventana_minima).quantile(1.0 / 3.0)
    q2 = serie.expanding(min_periods=ventana_minima).quantile(2.0 / 3.0)

    resultado: list[object] = []
    for valor, q1_i, q2_i in zip(serie.values, q1.values, q2.values):
        if _es_nulo(valor) or _es_nulo(q1_i) or _es_nulo(q2_i):
            resultado.append(None)
        elif valor <= q1_i:
            resultado.append("bajo")
        elif valor > q2_i:
            resultado.append("alto")
        else:
            resultado.append("medio")

    return pd.Series(resultado, index=dgs10_alineado.index, dtype=object)


def clasificar_direccion(
    dgs10_alineado: pd.Series,
    ventana: int = 126,
    banda_muerta_pp: float = 0.25,
) -> pd.Series:
    serie = pd.to_numeric(dgs10_alineado, errors="coerce")
    cambio = serie - serie.shift(ventana)

    resultado: list[object] = []
    for valor in cambio.values:
        if _es_nulo(valor):
            resultado.append(None)
        elif valor > banda_muerta_pp:
            resultado.append("subiendo")
        elif valor < -banda_muerta_pp:
            resultado.append("bajando")
        else:
            resultado.append("estable")

    return pd.Series(resultado, index=dgs10_alineado.index, dtype=object)


def clasificar_celda(
    nivel: pd.Series,
    direccion: pd.Series,
) -> pd.Series:
    resultado: list[object] = []
    for n, d in zip(nivel.values, direccion.values):
        if _es_nulo(n) or _es_nulo(d):
            resultado.append(None)
        else:
            resultado.append(f"{n}_{d}")

    return pd.Series(resultado, index=nivel.index, dtype=object)


def episodios_independientes(celdas: pd.Series) -> dict[str, int]:
    if len(celdas) == 0:
        return {}

    ordenada = celdas.sort_index()
    conteo: dict[str, int] = {}
    previo: object = None

    for valor in ordenada.values:
        if _es_nulo(valor):
            previo = None
            continue

        if previo is None or valor != previo:
            clave = str(valor)
            conteo[clave] = conteo.get(clave, 0) + 1

        previo = valor

    return conteo
