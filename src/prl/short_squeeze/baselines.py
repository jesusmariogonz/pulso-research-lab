from __future__ import annotations

import pandas as pd


def _serie_bool(serie: pd.Series) -> pd.Series:
    """Convierte a boolean numpy rellenando NaN/pd.NA con False."""
    return serie.fillna(False).astype(bool)


def baseline_buy_hold(simbolos_elegibles: list[str]) -> pd.Series:
    """Baseline trivial: estar largo en todos los símbolos elegibles.

    Devuelve `True` para cada símbolo del universo pasado.
    """
    return pd.Series(True, index=list(simbolos_elegibles), dtype=bool)


def baseline_solo_short_pressure(tabla_percentil: pd.DataFrame) -> pd.Series:
    """Baseline: solo presión short alta (`>= 0.90`).

    `NaN` en `SHORT_PRESSURE_SCORE` devuelve `False` para esa fila.
    """
    score = tabla_percentil["SHORT_PRESSURE_SCORE"]
    condicion = _serie_bool(score >= 0.90)
    condicion.index = tabla_percentil.index
    return condicion


def baseline_solo_demand_trigger(tabla_percentil: pd.DataFrame) -> pd.Series:
    """Baseline: solo DEMAND_TRIGGER completo (A y B y C).

    `NaN`/`pd.NA` en cualquiera de las tres columnas devuelve `False`.
    """
    a = _serie_bool(tabla_percentil["disparador_a"].eq(True))
    b = _serie_bool(tabla_percentil["disparador_b"].eq(True))
    c = _serie_bool(tabla_percentil["disparador_c"].eq(True))
    resultado = a & b & c
    resultado.index = tabla_percentil.index
    return resultado


def baseline_combo_ingenuo(tabla_percentil: pd.DataFrame) -> pd.Series:
    """Baseline: combinación ingenua con umbrales fijos de referencia.

    `SHORT_PRESSURE_SCORE >= 0.90` y disparadores A y B activos.
    Umbrales fijos, nunca elegidos por la grilla de búsqueda.
    """
    score = tabla_percentil["SHORT_PRESSURE_SCORE"]
    sp_ok = _serie_bool(score >= 0.90)
    a = _serie_bool(tabla_percentil["disparador_a"].eq(True))
    b = _serie_bool(tabla_percentil["disparador_b"].eq(True))
    resultado = sp_ok & a & b
    resultado.index = tabla_percentil.index
    return resultado
