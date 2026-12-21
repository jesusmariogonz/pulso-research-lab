import numpy as np
import pandas as pd
import pytest

from prl.short_squeeze.grid import (
    CONFIGURACIONES_DEMAND_TRIGGER,
    UMBRALES_SHORT_PRESSURE,
    aplicar_bucket,
    build_grid,
)


def test_build_grid_30_variantes_unicas():
    grid = build_grid()
    assert len(grid) == 30
    ids = [v["variant_id"] for v in grid]
    assert len(set(ids)) == 30


def test_build_grid_primer_y_ultimo_elemento():
    grid = build_grid()
    primero = grid[0]
    assert primero["umbral_short_pressure"] == pytest.approx(0.75)
    assert primero["demand_trigger"] == ()

    ultimo = grid[-1]
    assert ultimo["umbral_short_pressure"] == pytest.approx(0.95)
    assert ultimo["demand_trigger"] == ("a", "b", "c", "d")


def test_umbrales_y_configuraciones_constantes():
    assert UMBRALES_SHORT_PRESSURE == [0.75, 0.80, 0.85, 0.90, 0.95]
    assert CONFIGURACIONES_DEMAND_TRIGGER == [
        (), ("a",), ("a", "b"), ("a", "c"), ("a", "b", "c"), ("a", "b", "c", "d"),
    ]


def _tabla():
    return pd.DataFrame({
        "SHORT_PRESSURE_SCORE": [0.95, 0.80, 0.70, np.nan, 0.90],
        "disparador_a": [True, False, True, True, True],
        "disparador_b": [True, True, False, True, True],
        "disparador_c": [True, True, True, True, True],
        "disparador_d": [True, True, True, True, True],
    }, index=["AAA", "BBB", "CCC", "DDD", "EEE"])


def test_aplicar_bucket_sin_disparador():
    variant = {"umbral_short_pressure": 0.80, "demand_trigger": ()}
    r = aplicar_bucket(variant, _tabla())
    # AAA, BBB (límite inclusivo) y EEE pasan el filtro de score; CCC falla
    # por SHORT_PRESSURE_SCORE y DDD por NaN.
    assert list(r[r].index) == ["AAA", "BBB", "EEE"]


def test_aplicar_bucket_una_letra():
    variant = {"umbral_short_pressure": 0.80, "demand_trigger": ("a",)}
    r = aplicar_bucket(variant, _tabla())
    # BBB pasa el filtro de score pero disparador_a es False.
    assert list(r[r].index) == ["AAA", "EEE"]


def test_aplicar_bucket_todas_las_letras_y_nan():
    variant = {"umbral_short_pressure": 0.80, "demand_trigger": ("a", "b", "c", "d")}
    r = aplicar_bucket(variant, _tabla())
    assert list(r[r].index) == ["AAA", "EEE"]
    assert r.loc["DDD"] == False  # SHORT_PRESSURE_SCORE NaN -> False, nunca excepción
