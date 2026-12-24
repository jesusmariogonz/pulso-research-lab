from __future__ import annotations

import itertools
from typing import Any

import pandas as pd

VENTANAS: tuple[int, ...] = (5, 20, 60, 126)
FILTRO_SPY: tuple[bool, ...] = (True, False)
DIRECCION: tuple[str, ...] = ("long_only", "long_short")


def build_grid() -> list[dict[str, Any]]:
    """Grilla cerrada de 16 variantes (decisión 14).

    Orden lexicográfico de ``itertools.product`` sobre
    (VENTANAS, FILTRO_SPY, DIRECCION).
    """
    grid: list[dict[str, Any]] = []
    for ventana, filtro_spy, direccion in itertools.product(
        VENTANAS, FILTRO_SPY, DIRECCION
    ):
        variant_id = f"w{ventana}_spy{int(filtro_spy)}_{direccion}"
        grid.append(
            {
                "variant_id": variant_id,
                "ventana": ventana,
                "filtro_spy": filtro_spy,
                "direccion": direccion,
            }
        )
    return grid


def _index_vacio() -> pd.Index:
    return pd.Index([])


def seleccionar_decil(
    senal_del_dia: pd.Series,
    elegibles: pd.Series,
) -> tuple[pd.Index, pd.Index]:
    """Top/bottom decil entre elegibles con señal no-NaN (decisión 11).

    ``n = max(1, round(len(elegibles_con_senal) * 0.10))`` cuando hay
    al menos un elegible con señal; si no, ambos vacíos. Empates
    resueltos por ``nlargest``/``nsmallest`` de pandas.
    """
    mask_elegible = elegibles.fillna(False).astype(bool)
    mask_senal = senal_del_dia.notna()
    elegibles_con_senal = senal_del_dia[mask_elegible & mask_senal]

    n_elegibles = len(elegibles_con_senal)
    if n_elegibles == 0:
        return _index_vacio(), _index_vacio()

    n = max(1, round(n_elegibles * 0.10))
    top = elegibles_con_senal.nlargest(n).index
    bottom = elegibles_con_senal.nsmallest(n).index
    return top, bottom


def _tendencia_ok(filtro_tendencia_hoy: Any) -> bool:
    """True solo si la tendencia SPY está confirmada (no None/NA/False)."""
    if filtro_tendencia_hoy is None:
        return False
    try:
        if pd.isna(filtro_tendencia_hoy):
            return False
    except (TypeError, ValueError):
        return False
    return bool(filtro_tendencia_hoy)


def aplicar_variante(
    variant: dict[str, Any],
    senal_del_dia: pd.Series,
    elegibles: pd.Series,
    filtro_tendencia_hoy: bool | None,
) -> dict[str, pd.Index]:
    """Aplica una variante en una fecha (decisión 12).

    Si ``variant["filtro_spy"]`` es True y la tendencia SPY de hoy es
    False/None/NA → noche en efectivo (long/short vacíos). En caso
    contrario aplica la selección por decil; ``short`` solo se llena
    para ``direccion == "long_short"``.
    """
    if variant["filtro_spy"] and not _tendencia_ok(filtro_tendencia_hoy):
        return {"long": _index_vacio(), "short": _index_vacio()}

    top, bottom = seleccionar_decil(senal_del_dia, elegibles)

    if variant["direccion"] == "long_short":
        short = bottom
    else:
        short = _index_vacio()

    return {"long": top, "short": short}
