from __future__ import annotations

from typing import Any, Optional

import numpy as np
import pandas as pd

__all__ = [
    "curva_buy_and_hold_universo",
    "curva_high_yield_naive",
    "curva_benchmark_adj_close",
]


def _es_finito_positivo(x: Any) -> bool:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return False
    return bool(np.isfinite(v) and v > 0.0)


def _extraer_serie_precio(
    precios: pd.DataFrame,
    symbol: str,
    prefer: str = "adj_close",
) -> Optional[pd.Series]:
    """Extrae la serie de precio de un símbolo.

    Soporta tanto DataFrames de columnas simples (`symbol`) como
    MultiIndex (`(symbol, "close"/"adj_close")` o variantes). El test
    de este módulo usa columnas simples; el orquestador puede usar
    MultiIndex.
    """
    if not isinstance(precios, pd.DataFrame):
        return None

    orden = ["adj_close", "close"] if prefer == "adj_close" else ["close", "adj_close"]

    if isinstance(precios.columns, pd.MultiIndex):
        # Formato (symbol, campo)
        for campo in orden:
            clave = (symbol, campo)
            if clave in precios.columns:
                return precios[clave]

        # Formato (campo, symbol)
        for campo in orden:
            clave = (campo, symbol)
            if clave in precios.columns:
                return precios[clave]

        # symbol en el primer nivel
        if symbol in precios.columns.get_level_values(0):
            sub = precios[symbol]
            if isinstance(sub, pd.DataFrame):
                for campo in orden:
                    if campo in sub.columns:
                        return sub[campo]
                if sub.shape[1] == 1:
                    return sub.iloc[:, 0]

        # symbol en el último nivel
        if symbol in precios.columns.get_level_values(-1):
            for clave in precios.columns:
                if isinstance(clave, tuple) and clave[-1] == symbol:
                    if len(clave) >= 2 and clave[0] in orden:
                        return precios[clave]

    if symbol in precios.columns:
        return precios[symbol]

    return None


def _serie_en_fechas(serie: pd.Series, fechas: pd.DatetimeIndex) -> pd.Series:
    """Alinea una serie a `fechas` usando forward-fill solo con datos
    pasados (sin look-ahead)."""
    s = pd.to_numeric(serie, errors="coerce").dropna().sort_index()
    if s.empty:
        return pd.Series(np.nan, index=fechas, dtype=float)
    union = s.index.union(fechas)
    return s.reindex(union).sort_index().ffill().reindex(fechas)


def _fechas_ultimo_dia_habil_por_mes(
    indice: pd.Index,
    fecha_inicio: pd.Timestamp,
    fecha_fin: pd.Timestamp,
) -> list[pd.Timestamp]:
    """Última fecha disponible de cada mes calendario dentro del rango.

    Se usan las fechas realmente presentes en `indice` (por ejemplo,
    sesiones de bolsa), no días calendario inventados.
    """
    idx = pd.DatetimeIndex(indice).sort_values()
    idx = idx[(idx >= fecha_inicio) & (idx <= fecha_fin)]
    if len(idx) == 0:
        return []

    s = pd.Series(idx, index=idx)
    ultimos = s.groupby(idx.to_period("M")).max().sort_index()
    return [pd.Timestamp(x) for x in ultimos.values]


def curva_buy_and_hold_universo(
    universo_elegible_inicial: list[str],
    precios: pd.DataFrame,
    fecha_inicio: pd.Timestamp,
    fecha_fin: pd.Timestamp,
    capital_inicial: float = 100_000.0,
) -> pd.DataFrame:
    """Baseline buy-and-hold equal-weight del universo inicial.

    Compra equal-weight en `fecha_inicio` usando `adj_close` (retorno
    total correcto), mantiene sin rebalancear y devuelve una curva
    estándar `date`/`equity`. No simula reinversión discreta de
    dividendos: es una referencia, no una variante de la grilla.
    """
    fecha_inicio = pd.Timestamp(fecha_inicio)
    fecha_fin = pd.Timestamp(fecha_fin)

    if fecha_inicio > fecha_fin or len(precios.index) == 0:
        return pd.DataFrame(columns=["date", "equity"])

    indice = pd.DatetimeIndex(precios.index).sort_values()
    fechas = indice[(indice >= fecha_inicio) & (indice <= fecha_fin)]
    if len(fechas) == 0:
        return pd.DataFrame(columns=["date", "equity"])

    # Primero identificar símbolos con precio válido en la fecha de compra.
    series: dict[str, pd.Series] = {}
    precios_compra: dict[str, float] = {}

    for symbol in universo_elegible_inicial:
        serie = _extraer_serie_precio(precios, symbol, prefer="adj_close")
        if serie is None:
            continue

        serie = pd.to_numeric(serie, errors="coerce").sort_index()
        p0 = serie.asof(fecha_inicio)
        if not _es_finito_positivo(p0):
            continue

        series[symbol] = serie
        precios_compra[symbol] = float(p0)

    n_validos = len(series)
    if n_validos == 0:
        return pd.DataFrame({"date": fechas, "equity": float(capital_inicial)})

    equity = pd.Series(0.0, index=fechas, dtype=float)

    for symbol, serie in series.items():
        p0 = precios_compra[symbol]
        acciones = (float(capital_inicial) / n_validos) / p0
        precios_fecha = _serie_en_fechas(serie, fechas)
        equity = equity.add(acciones * precios_fecha, fill_value=np.nan)

    return pd.DataFrame(
        {
            "date": fechas,
            "equity": equity.to_numpy(dtype=float),
        }
    )


def curva_high_yield_naive(
    universo: list[str],
    dividendos: dict[str, pd.DataFrame],
    precios: pd.DataFrame,
    fecha_inicio: pd.Timestamp,
    fecha_fin: pd.Timestamp,
    n_holdings: int = 20,
    capital_inicial: float = 100_000.0,
) -> pd.DataFrame:
    """Baseline naive de alto yield, rebalanceo mensual fijo.

    Selecciona Top `n_holdings` por `dividend_yield_historico`, sin
    crecimiento, sin momentum y sin excluir recortes. Es una
    referencia de contraste honesta, no una variante a optimizar.
    Usa `reinversion.simular_cartera` con reinversión total para que
    la mecánica sea comparable con las variantes de la grilla.
    """
    from prl.dividend_compounding import reinversion
    from prl.dividend_compounding.features import dividend_yield_historico

    fecha_inicio = pd.Timestamp(fecha_inicio)
    fecha_fin = pd.Timestamp(fecha_fin)

    fechas_reb = _fechas_ultimo_dia_habil_por_mes(
        precios.index, fecha_inicio, fecha_fin
    )

    pesos_por_rebalanceo: dict[pd.Timestamp, dict[str, float]] = {}

    for fecha in fechas_reb:
        candidatos: list[tuple[str, float]] = []

        for symbol in universo:
            serie = _extraer_serie_precio(precios, symbol, prefer="close")
            if serie is None:
                continue

            serie = pd.to_numeric(serie, errors="coerce").sort_index()
            precio = serie.asof(fecha)
            if not _es_finito_positivo(precio):
                continue

            div = dividendos.get(symbol)
            if div is None:
                div = pd.DataFrame(columns=["ex_date", "monto"])

            dy = dividend_yield_historico(div, float(precio), fecha)
            if np.isfinite(dy):
                candidatos.append((symbol, float(dy)))

        # Orden descendente estable; a igualdad de yield se respeta el
        # orden del universo recibido.
        candidatos.sort(key=lambda x: x[1], reverse=True)
        seleccionados = [s for s, _ in candidatos[:n_holdings]]

        if seleccionados:
            peso = 1.0 / len(seleccionados)
            pesos_por_rebalanceo[fecha] = {s: peso for s in seleccionados}
        else:
            pesos_por_rebalanceo[fecha] = {}

    return reinversion.simular_cartera(
        precios=precios,
        pesos_por_rebalanceo=pesos_por_rebalanceo,
        dividendos=dividendos,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        modo_reinversion="total",
        capital_inicial=capital_inicial,
    )


def curva_benchmark_adj_close(
    adj_close: pd.Series,
    fecha_inicio: pd.Timestamp,
    fecha_fin: pd.Timestamp,
    capital_inicial: float = 100_000.0,
) -> pd.DataFrame:
    """Curva buy-and-hold de un benchmark usando su `adj_close`.

    La serie viene ya cargada por el llamador; este módulo no toca el
    disco. Las fechas del rango anteriores al primer dato real de
    `adj_close` quedan en `nan`: no se extrapola ni se rellena historia
    inexistente.
    """
    fecha_inicio = pd.Timestamp(fecha_inicio)
    fecha_fin = pd.Timestamp(fecha_fin)

    if fecha_inicio > fecha_fin:
        return pd.DataFrame(columns=["date", "equity"])

    fechas = pd.bdate_range(start=fecha_inicio, end=fecha_fin)
    if len(fechas) == 0:
        return pd.DataFrame(columns=["date", "equity"])

    serie = pd.to_numeric(adj_close, errors="coerce").dropna().sort_index()
    if serie.empty:
        equity = pd.Series(np.nan, index=fechas, dtype=float)
    else:
        union = serie.index.union(fechas)
        alineada = serie.reindex(union).sort_index().ffill().reindex(fechas)

        validas = alineada.dropna()
        if validas.empty:
            equity = pd.Series(np.nan, index=fechas, dtype=float)
        else:
            base = float(validas.iloc[0])
            if not _es_finito_positivo(base):
                equity = pd.Series(np.nan, index=fechas, dtype=float)
            else:
                equity = float(capital_inicial) * alineada / base

    return pd.DataFrame(
        {
            "date": fechas,
            "equity": equity.to_numpy(dtype=float),
        }
    )
