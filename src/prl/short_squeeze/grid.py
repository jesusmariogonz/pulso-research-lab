from __future__ import annotations

import itertools
from typing import Any

import pandas as pd

UMBRALES_SHORT_PRESSURE: list[float] = [0.75, 0.80, 0.85, 0.90, 0.95]
CONFIGURACIONES_DEMAND_TRIGGER: list[tuple[str, ...]] = [
    (),
    ("a",),
    ("a", "b"),
    ("a", "c"),
    ("a", "b", "c"),
    ("a", "b", "c", "d"),
]


def build_grid() -> list[dict[str, Any]]:
    """Construye la grilla fija de 30 variantes del pre-registro."""
    grid: list[dict[str, Any]] = []
    for umbral, demand_trigger in itertools.product(
        UMBRALES_SHORT_PRESSURE, CONFIGURACIONES_DEMAND_TRIGGER
    ):
        sufijo_dt = "".join(demand_trigger) if demand_trigger else "ninguna"
        variant_id = f"sp{int(umbral * 100)}_dt{sufijo_dt}"
        grid.append(
            {
                "variant_id": variant_id,
                "umbral_short_pressure": umbral,
                "demand_trigger": demand_trigger,
            }
        )
    return grid


def _serie_bool_sin_na(serie: pd.Series) -> pd.Series:
    """Convierte una máscara potencialmente nullable en bool plano, NA -> False."""
    return serie.astype("boolean").fillna(False).astype(bool)


def aplicar_bucket(variant: dict[str, Any], tabla_percentil: pd.DataFrame) -> pd.Series:
    """Aplica una variante de la grilla a una tabla cross-sectional.

    Condición:
      SHORT_PRESSURE_SCORE >= umbral_short_pressure
      y, para cada letra en demand_trigger, disparador_<letra> == True.

    Cualquier NaN/pd.NA en una columna usada se interpreta como False.
    """
    umbral = float(variant["umbral_short_pressure"])
    demand_trigger = tuple(variant["demand_trigger"])

    score = pd.to_numeric(
        tabla_percentil["SHORT_PRESSURE_SCORE"], errors="coerce"
    )
    mascara = score.notna() & (score >= umbral)
    mascara = mascara.fillna(False)

    for letra in demand_trigger:
        columna = tabla_percentil[f"disparador_{letra}"]
        condicion = columna.eq(True)
        mascara = mascara & condicion.fillna(False)

    return _serie_bool_sin_na(mascara)
