from __future__ import annotations

import pandas as pd


def _serie_con_none(serie: pd.Series) -> pd.Series:
    """Devuelve una Series de dtype object reemplazando NA por None."""
    valores = [None if bool(pd.isna(v)) else v for v in serie]
    return pd.Series(valores, index=serie.index, dtype=object)


def clasificar_regimen_diario(
    cierre_diario: pd.Series,
    ventana_tendencia: int = 50,
    ventana_vol: int = 20,
    umbral_vol_anual: float = 0.15,
) -> pd.Series:
    """Clasifica cada día en uno de 4 regímenes o None si faltan ventanas.

    No aplica shift de look-ahead; el llamador debe usar `regimen_vigente`
    para obtener el régimen operable en t.
    """
    if not isinstance(cierre_diario, pd.Series):
        cierre_diario = pd.Series(cierre_diario)

    cierre = pd.to_numeric(cierre_diario, errors="coerce")

    if len(cierre) == 0:
        return pd.Series([], index=cierre.index, dtype=object)

    if ventana_tendencia <= 0 or ventana_vol <= 0:
        return pd.Series([None] * len(cierre), index=cierre.index, dtype=object)

    tendencia = cierre.rolling(
        ventana_tendencia,
        min_periods=ventana_tendencia,
    ).mean()
    alcista = cierre > tendencia

    retornos = cierre.pct_change()
    vol_realizada = (
        retornos.rolling(ventana_vol, min_periods=ventana_vol).std(ddof=1)
        * (252 ** 0.5)
    )
    alta_vol = vol_realizada > umbral_vol_anual

    ventanas_completas = (
        tendencia.notna() & vol_realizada.notna() & cierre.notna()
    )

    etiquetas: list[str | None] = []
    for i in range(len(cierre)):
        if not bool(ventanas_completas.iloc[i]):
            etiquetas.append(None)
            continue

        es_alcista = bool(alcista.iloc[i])
        es_alta_vol = bool(alta_vol.iloc[i])

        if es_alcista and es_alta_vol:
            etiquetas.append("alcista_alta_vol")
        elif es_alcista and not es_alta_vol:
            etiquetas.append("alcista_baja_vol")
        elif not es_alcista and es_alta_vol:
            etiquetas.append("bajista_alta_vol")
        else:
            etiquetas.append("bajista_baja_vol")

    return pd.Series(etiquetas, index=cierre.index, dtype=object)


def regimen_vigente(regimen_calculado: pd.Series) -> pd.Series:
    """Desplaza el régimen calculado 1 día para evitar look-ahead."""
    if not isinstance(regimen_calculado, pd.Series):
        regimen_calculado = pd.Series(regimen_calculado)
    vigente = regimen_calculado.shift(1)
    return _serie_con_none(vigente)


def asignar_regimen_a_barras(
    regimen_vigente_diario: pd.Series,
    dia_de_cada_barra: pd.Series,
) -> pd.Series:
    """Asigna el régimen vigente a cada barra según su fecha calendario."""
    if not isinstance(regimen_vigente_diario, pd.Series):
        regimen_vigente_diario = pd.Series(regimen_vigente_diario)
    if not isinstance(dia_de_cada_barra, pd.Series):
        dia_de_cada_barra = pd.Series(dia_de_cada_barra)

    asignado = dia_de_cada_barra.map(regimen_vigente_diario)
    return _serie_con_none(asignado)
