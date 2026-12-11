from __future__ import annotations

from typing import Callable

import numpy as np
import pandas as pd


_MODOS_VALIDOS = ("total", "efectivo", "condicional")

_COLUMNAS = [
    "date",
    "equity",
    "efectivo",
    "valor_posiciones",
    "dividendos_recibidos_dia",
    "n_holdings",
]


def _precio_disponible(precios_ff: pd.DataFrame, symbol: str, fecha: pd.Timestamp) -> float | None:
    """Precio forward-filled disponible para ``symbol`` en ``fecha``.

    Devuelve ``None`` si el símbolo no existe, si no hay precio previo
    (sin look-ahead: solo se usa forward-fill, nunca un precio futuro) o
    si el valor no es finito.
    """
    if symbol not in precios_ff.columns:
        return None
    try:
        valor = precios_ff.at[fecha, symbol]
    except KeyError:
        return None
    if valor is None or not np.isfinite(valor):
        return None
    return float(valor)


def _lookup_dividendos(dividendos: dict[str, pd.DataFrame] | None) -> dict[str, dict[pd.Timestamp, float]]:
    """Convierte ``{symbol: DataFrame['ex_date','monto']}`` en
    ``{symbol: {Timestamp: monto_total}}`` sumando pagos duplicados."""
    salida: dict[str, dict[pd.Timestamp, float]] = {}
    for symbol, df in (dividendos or {}).items():
        mapa: dict[pd.Timestamp, float] = {}
        if df is not None and len(df) > 0 and "ex_date" in df.columns and "monto" in df.columns:
            for ex_date, monto in zip(df["ex_date"], df["monto"]):
                if pd.isna(monto):
                    continue
                try:
                    ts = pd.Timestamp(ex_date)
                except (TypeError, ValueError):
                    continue
                mapa[ts] = mapa.get(ts, 0.0) + float(monto)
        salida[symbol] = mapa
    return salida


def simular_cartera(
    precios: pd.DataFrame,
    pesos_por_rebalanceo: dict[pd.Timestamp, dict[str, float]],
    dividendos: dict[str, pd.DataFrame],
    fecha_inicio: pd.Timestamp,
    fecha_fin: pd.Timestamp,
    modo_reinversion: str,
    capital_inicial: float = 100_000.0,
    friccion_por_lado: float = 0.0005,
    criterio_condicional: Callable[[str, pd.Timestamp], bool] | None = None,
) -> pd.DataFrame:
    """Simula una cartera con holdings discretos (acciones) y reinversión
    de dividendos.

    Se usa el precio SIN ajustar (``close``) para toda la mecánica de
    acciones/efectivo: ``adj_close`` ya descuenta el dividendo del precio
    retroactivamente y usarlo aquí duplicaría el efecto. La valuación de
    un símbolo holded en una fecha sin precio usa el último precio
    disponible (forward-fill, sin look-ahead); un símbolo del target de
    rebalanceo sin precio disponible en esa fecha se excluye y se
    re-normalizan los pesos restantes.
    """
    if modo_reinversion not in _MODOS_VALIDOS:
        raise ValueError(
            f"modo_reinversion inválido: {modo_reinversion!r}. "
            f"Use uno de {_MODOS_VALIDOS}."
        )
    if modo_reinversion == "condicional" and criterio_condicional is None:
        raise ValueError(
            "modo_reinversion='condicional' requiere 'criterio_condicional'."
        )

    fecha_inicio = pd.Timestamp(fecha_inicio)
    fecha_fin = pd.Timestamp(fecha_fin)

    if precios is None or precios.empty:
        return pd.DataFrame(columns=_COLUMNAS)

    idx = precios.index
    fechas = idx[(idx >= fecha_inicio) & (idx <= fecha_fin)]
    if len(fechas) == 0:
        return pd.DataFrame(columns=_COLUMNAS)

    # Precios forward-filled (sin look-ahead) para valuación y transacción.
    precios_ff = precios.ffill()

    div_lookup = _lookup_dividendos(dividendos)

    pesos_norm: dict[pd.Timestamp, dict[str, float]] = {
        pd.Timestamp(k): dict(v) for k, v in (pesos_por_rebalanceo or {}).items()
    }
    rebal_dates = set(pesos_norm.keys())

    holdings: dict[str, float] = {}
    cash: float = float(capital_inicial)
    friccion = float(friccion_por_lado)

    filas: list[dict] = []

    for fecha in fechas:
        fecha = pd.Timestamp(fecha)

        # 1. Rebalanceo: liquidar todo y comprar el nuevo target.
        if fecha in rebal_dates:
            target = pesos_norm.get(fecha, {}) or {}

            # Liquidar holdings actuales (con fricción sobre lo vendido).
            if holdings:
                for symbol, acciones in list(holdings.items()):
                    if acciones <= 0:
                        continue
                    precio = _precio_disponible(precios_ff, symbol, fecha)
                    if precio is None or precio <= 0:
                        # Sin precio para liquidar: no se genera caja por
                        # este símbolo (no se inventa precio).
                        continue
                    cash += acciones * precio * (1.0 - friccion)
                holdings = {}

            # Comprar nuevo target (re-normalizando pesos con precio).
            validos: dict[str, float] = {}
            for symbol, peso in target.items():
                if peso is None or peso <= 0:
                    continue
                precio = _precio_disponible(precios_ff, symbol, fecha)
                if precio is None or precio <= 0:
                    continue
                validos[symbol] = float(peso)

            suma_pesos = sum(validos.values())
            if suma_pesos > 0 and cash > 0:
                for symbol, peso in validos.items():
                    precio = _precio_disponible(precios_ff, symbol, fecha)
                    if precio is None or precio <= 0:
                        continue
                    peso_renorm = peso / suma_pesos
                    gasto = peso_renorm * cash
                    valor_comprado = gasto * (1.0 - friccion)
                    holdings[symbol] = holdings.get(symbol, 0.0) + valor_comprado / precio
                # Todo el efectivo se destinó al target re-normalizado.
                cash = 0.0

        # 2. Dividendos con ex_date == fecha para símbolos holded — se
        #    procesan ANTES de valuar la posición del día (bug corregido:
        #    la versión original valuaba con las acciones pre-dividendo y
        #    nunca recalculaba tras la reinversión en modo "total"/
        #    "condicional", subvaluando el equity ese mismo día).
        dividendos_dia = 0.0
        for symbol in list(holdings.keys()):
            acciones = holdings.get(symbol, 0.0)
            if acciones <= 0:
                continue
            mapa = div_lookup.get(symbol)
            if not mapa or fecha not in mapa:
                continue
            monto = mapa[fecha]
            if monto is None or not np.isfinite(monto):
                continue
            recibido = acciones * float(monto)
            if recibido <= 0:
                continue

            dividendos_dia += recibido

            if modo_reinversion == "total":
                precio = _precio_disponible(precios_ff, symbol, fecha)
                if precio is not None and precio > 0:
                    holdings[symbol] = acciones + recibido / precio
                else:
                    cash += recibido
            elif modo_reinversion == "efectivo":
                cash += recibido
            else:  # condicional
                reinvertir = bool(criterio_condicional(symbol, fecha))
                if reinvertir:
                    precio = _precio_disponible(precios_ff, symbol, fecha)
                    if precio is not None and precio > 0:
                        holdings[symbol] = acciones + recibido / precio
                    else:
                        cash += recibido
                else:
                    cash += recibido

        # 3. Valor de mercado de las posiciones, calculado DESPUÉS de
        #    procesar los dividendos del día (holdings ya reflejan
        #    cualquier reinversión del paso anterior).
        valor_posiciones = 0.0
        for symbol, acciones in holdings.items():
            if acciones <= 0:
                continue
            precio = _precio_disponible(precios_ff, symbol, fecha)
            if precio is None:
                continue
            valor_posiciones += acciones * precio

        # 4. Equity total del día.
        equity = valor_posiciones + cash
        n_holdings = sum(1 for acciones in holdings.values() if acciones > 0)

        filas.append(
            {
                "date": fecha,
                "equity": float(equity),
                "efectivo": float(cash),
                "valor_posiciones": float(valor_posiciones),
                "dividendos_recibidos_dia": float(dividendos_dia),
                "n_holdings": int(n_holdings),
            }
        )

    return pd.DataFrame(filas, columns=_COLUMNAS)
