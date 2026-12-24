from __future__ import annotations

import pandas as pd


def serie_a_dataframe(serie: list[dict]) -> pd.DataFrame:
    """Convierte una lista de {date, equity} en un DataFrame ordenado por fecha."""
    if not serie:
        return pd.DataFrame(
            {
                "date": pd.to_datetime([]),
                "equity": pd.Series([], dtype=float),
            }
        )

    df = pd.DataFrame(serie)
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    return df[["date", "equity"]]


def retornos_diarios(curva: pd.DataFrame) -> pd.Series:
    """Retornos diarios (pct_change) de la curva de equity, indexados por fecha."""
    retornos = curva.set_index("date")["equity"].pct_change()
    retornos.name = None
    retornos.index.name = "date"
    return retornos


def combinar_portafolio(
    retornos: dict[str, pd.Series],
    pesos: dict[str, float],
) -> pd.Series:
    """Combina retornos diarios con pesos fijos sobre la intersección de fechas válidas."""
    for clave in pesos:
        if clave not in retornos:
            raise ValueError(
                f"peso para '{clave}' sin serie de retornos correspondiente"
            )

    suma = float(sum(pesos.values()))
    if abs(suma - 1.0) > 1e-6:
        raise ValueError(f"los pesos deben sumar 1.0 (suman {suma})")

    claves_activas = [clave for clave, peso in pesos.items() if peso > 0]
    indice_vacio = pd.DatetimeIndex([], name="date")

    if not claves_activas:
        return pd.Series([], dtype="float64", index=indice_vacio, name=None)

    indice = retornos[claves_activas[0]].index
    for clave in claves_activas[1:]:
        indice = indice.intersection(retornos[clave].index)

    if len(indice) == 0:
        return pd.Series([], dtype="float64", index=indice_vacio, name=None)

    alineado = pd.concat(
        {clave: retornos[clave] for clave in claves_activas}, axis=1
    ).loc[indice]
    alineado = alineado.dropna(how="any")

    if len(alineado) == 0:
        return pd.Series([], dtype="float64", index=indice_vacio, name=None)

    indice_final = alineado.index

    resultado = pd.Series(0.0, index=indice_final, name=None)
    for clave, peso in pesos.items():
        if peso == 0:
            continue
        serie = retornos[clave].reindex(indice_final)
        resultado = resultado + peso * serie

    resultado.index.name = "date"
    resultado.name = None
    return resultado


def equity_desde_retornos(
    retornos: pd.Series,
    capital_inicial: float,
) -> pd.DataFrame:
    """Convierte retornos diarios en una curva de equity con capital inicial dado."""
    if capital_inicial <= 0:
        raise ValueError(
            f"capital_inicial debe ser estrictamente positivo (recibido {capital_inicial})"
        )

    if len(retornos) == 0:
        return pd.DataFrame(
            {
                "date": pd.to_datetime([]),
                "equity": pd.Series([], dtype=float),
            }
        )

    equity = capital_inicial * (1 + retornos).cumprod(skipna=False)
    return pd.DataFrame(
        {
            "date": equity.index,
            "equity": equity.to_numpy(dtype=float),
        }
    ).reset_index(drop=True)


def recortar_y_rebasar(
    curva: pd.DataFrame,
    inicio: pd.Timestamp,
    fin: pd.Timestamp,
    capital_inicial: float,
) -> pd.DataFrame:
    """Recorta la curva a [inicio, fin] y rebasa su primer equity a capital_inicial."""
    mascara = (curva["date"] >= inicio) & (curva["date"] <= fin)
    recortada = curva.loc[mascara].reset_index(drop=True)

    if len(recortada) == 0:
        raise ValueError(f"sin datos en el rango {inicio}..{fin}")

    recortada = recortada.copy()
    base = recortada["equity"].iloc[0]
    recortada["equity"] = recortada["equity"] * (capital_inicial / base)
    return recortada


def aplicar_overlay(retornos: pd.Series, exposure: pd.Series) -> pd.Series:
    """Aplica una exposición objetivo [0, 1] como interruptor sin look-ahead."""
    if len(retornos) == 0:
        resultado = pd.Series(
            [], dtype="float64", index=retornos.index.copy(), name=None
        )
        resultado.index.name = "date"
        return resultado

    exposicion_alineada = exposure.reindex(retornos.index)

    if exposicion_alineada.isna().any():
        raise ValueError("exposure no cubre todas las fechas de retornos")

    if (exposicion_alineada < 0).any() or (exposicion_alineada > 1).any():
        raise ValueError("exposure debe estar en [0, 1]")

    aplicado = exposicion_alineada.shift(1)
    aplicado.iloc[0] = exposicion_alineada.iloc[0]

    resultado = aplicado * retornos
    resultado.name = None
    resultado.index.name = "date"
    return resultado
