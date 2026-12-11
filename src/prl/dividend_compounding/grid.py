from __future__ import annotations

import math

import pandas as pd
from pandas.tseries.offsets import (
    BMonthEnd,
    BQuarterEnd,
    BYearEnd,
)

from prl.dividend_compounding.features import (
    pagador_elegible,
    dividend_growth_rate,
    dividend_yield_historico,
    recorte_o_suspension,
)
from prl.reverse_winners.features import momentum


CRITERIOS_SELECCION = ("dividend_growth", "yield_naive")
FILTROS_MOMENTUM = (True, False)
FRECUENCIAS_REBALANCEO = ("M", "Q", "S", "A")
MODOS_REINVERSION = ("total", "efectivo", "condicional")


def _abrev_criterio(criterio: str) -> str:
    if criterio == "dividend_growth":
        return "dg"
    if criterio == "yield_naive":
        return "yn"
    raise ValueError(f"criterio_seleccion desconocido: {criterio}")


def _abrev_mom(filtro: bool) -> str:
    return "mom" if filtro else "nomom"


def construir_grilla() -> list[dict]:
    """Grilla CERRADA de 48 variantes (2*2*4*3) del programa EXP-010.

    Cada variante es un dict con las claves
    `criterio_seleccion`, `filtro_momentum`, `frecuencia_rebalanceo`,
    `modo_reinversion` y un `id` determinístico.
    """
    grid: list[dict] = []
    for criterio in CRITERIOS_SELECCION:
        for filtro in FILTROS_MOMENTUM:
            for frec in FRECUENCIAS_REBALANCEO:
                for modo in MODOS_REINVERSION:
                    vid = f"{_abrev_criterio(criterio)}_{_abrev_mom(filtro)}_{frec}_{modo}"
                    grid.append(
                        {
                            "id": vid,
                            "criterio_seleccion": criterio,
                            "filtro_momentum": bool(filtro),
                            "frecuencia_rebalanceo": frec,
                            "modo_reinversion": modo,
                        }
                    )
    return grid


def _score_candidato(
    symbol: str,
    criterio: str,
    dividendos: dict[str, pd.DataFrame],
    precios: pd.DataFrame,
    fecha: pd.Timestamp,
) -> float | None:
    """Calcula el score de ranking de un símbolo en `fecha`, sin look-ahead.

    Devuelve `None` si no se puede calcular un score finito (p.ej. nan).
    """
    divs = dividendos.get(symbol)
    if divs is None or len(divs) == 0:
        return None

    if criterio == "dividend_growth":
        score = dividend_growth_rate(divs, fecha, anios=5)
    elif criterio == "yield_naive":
        if symbol not in precios.columns:
            return None
        precio = precios[symbol].asof(fecha)
        if precio is None or not math.isfinite(float(precio)):
            return None
        score = dividend_yield_historico(divs, float(precio), fecha)
    else:
        raise ValueError(f"criterio_seleccion desconocido: {criterio}")

    try:
        score_f = float(score)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(score_f):
        return None
    return score_f


def seleccionar_cartera(
    fecha: pd.Timestamp,
    universo: list[str],
    dividendos: dict[str, pd.DataFrame],
    precios: pd.DataFrame,
    variante: dict,
    n_holdings: int = 20,
    peso_maximo: float = 0.10,
) -> dict[str, float]:
    """Aplica el filtro de elegibilidad y ranking de una variante en `fecha`.

    Flujo:
      1. `pagador_elegible(min_anios=5)` (sin look-ahead).
      2. Excluye símbolos con `recorte_o_suspension(...) == True`.
      3. Rankea por `dividend_growth_rate(anios=5)` o
         `dividend_yield_historico` descendente según el criterio.
      4. Si `filtro_momentum`, excluye del ranking a símbolos con
         `momentum(precio, 60) <= 0` ANTES de truncar a Top N.
      5. Toma Top `n_holdings` y asigna pesos iguales `1/len(top)`.

    Devuelve `{}` si ningún símbolo es elegible. `peso_maximo` se conserva
    en la firma por compatibilidad con el contrato; los pesos resultantes
    son siempre iguales y suman 1 cuando hay al menos un nombre.
    """
    fecha = pd.Timestamp(fecha)
    criterio = variante["criterio_seleccion"]
    filtro_mom = bool(variante.get("filtro_momentum", False))

    candidatos: list[tuple[str, float]] = []
    for sym in universo:
        divs = dividendos.get(sym)
        if divs is None or len(divs) == 0:
            continue

        if not pagador_elegible(divs, fecha, min_anios=5):
            continue
        if recorte_o_suspension(divs, fecha):
            continue

        score = _score_candidato(sym, criterio, dividendos, precios, fecha)
        if score is None:
            continue

        if filtro_mom:
            if sym not in precios.columns:
                continue
            mom = momentum(precios[sym], 60).asof(fecha)
            if mom is None or pd.isna(mom) or float(mom) <= 0:
                continue

        candidatos.append((sym, score))

    if not candidatos:
        return {}

    candidatos.sort(key=lambda kv: kv[1], reverse=True)
    n_tomar = max(0, int(n_holdings))
    top = [s for s, _ in candidatos[:n_tomar]]
    if not top:
        return {}

    # `peso_maximo` se mantiene en la firma por compatibilidad con el
    # contrato; no se aplica cap aquí para preservar la condición de
    # pesos iguales que suman 1 cuando hay al menos un nombre elegible.
    _ = peso_maximo

    w = 1.0 / len(top)
    return {s: w for s in top}


def fechas_rebalanceo(
    fecha_inicio: pd.Timestamp,
    fecha_fin: pd.Timestamp,
    frecuencia: str,
) -> list[pd.Timestamp]:
    """Últimos días hábiles de cada periodo dentro de [fecha_inicio, fecha_fin].

    - "M": cierre hábil de cada mes.
    - "Q": cierre hábil de cada trimestre calendario.
    - "S": cierre hábil de cada semestre calendario (Jun y Dic).
    - "A": cierre hábil de cada año calendario.
    """
    inicio = pd.Timestamp(fecha_inicio)
    fin = pd.Timestamp(fecha_fin)
    if inicio > fin:
        return []

    if frecuencia == "M":
        idx = pd.date_range(inicio, fin, freq=BMonthEnd())
    elif frecuencia == "Q":
        idx = pd.date_range(inicio, fin, freq=BQuarterEnd())
    elif frecuencia == "A":
        idx = pd.date_range(inicio, fin, freq=BYearEnd())
    elif frecuencia == "S":
        q = pd.date_range(inicio, fin, freq=BQuarterEnd())
        idx = [d for d in q if pd.Timestamp(d).month in (6, 12)]
    else:
        raise ValueError(f"frecuencia_rebalanceo desconocida: {frecuencia}")

    return [pd.Timestamp(d) for d in idx if inicio <= d <= fin]


__all__ = [
    "construir_grilla",
    "seleccionar_cartera",
    "fechas_rebalanceo",
]
