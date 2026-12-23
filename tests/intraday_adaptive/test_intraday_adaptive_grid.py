import pandas as pd
import pytest

from prl.intraday_adaptive.grid import (
    BARRAS_TENENCIA_A,
    BARRAS_TENENCIA_B,
    BARRAS_TENENCIA_C,
    BARRAS_TENENCIA_D,
    UMBRALES_COMPRESION_C,
    UMBRALES_MOMENTUM_A,
    UMBRALES_RECHAZO_D,
    UMBRALES_VOLUMEN_A,
    UMBRALES_VOLUMEN_B,
    UMBRALES_VOLUMEN_D,
    UMBRALES_ZSCORE_B,
    VENTANAS_AGOTAMIENTO_D,
    VENTANAS_CORTA_C,
    VENTANAS_LARGA_C,
    VENTANAS_MOMENTUM_A,
    VENTANAS_RUPTURA_C,
    VENTANAS_ZSCORE_B,
    aplicar_variante_a,
    aplicar_variante_b,
    aplicar_variante_c,
    aplicar_variante_d,
    build_grid_a,
    build_grid_b,
    build_grid_c,
    build_grid_d,
)


def _idx(n):
    return pd.date_range("2025-03-03 09:30:00", periods=n, freq="15min", tz="America/New_York")


# --------------------------------------------------------------------------- #
# build_grid_*
# --------------------------------------------------------------------------- #


def test_build_grid_a_tamano_y_unicidad():
    grid = build_grid_a()
    assert len(grid) == 3 * 3 * 3 * 3 == 81
    ids = [v["variant_id"] for v in grid]
    assert len(set(ids)) == 81
    assert grid[0]["ventana_momentum"] == VENTANAS_MOMENTUM_A[0]
    assert grid[0]["umbral_momentum"] == UMBRALES_MOMENTUM_A[0]
    assert grid[0]["umbral_volumen"] == UMBRALES_VOLUMEN_A[0]
    assert grid[0]["barras_de_tenencia"] == BARRAS_TENENCIA_A[0]
    assert grid[-1]["ventana_momentum"] == VENTANAS_MOMENTUM_A[-1]
    assert grid[-1]["umbral_momentum"] == UMBRALES_MOMENTUM_A[-1]
    assert grid[-1]["umbral_volumen"] == UMBRALES_VOLUMEN_A[-1]
    assert grid[-1]["barras_de_tenencia"] == BARRAS_TENENCIA_A[-1]


def test_build_grid_b_tamano_y_unicidad():
    grid = build_grid_b()
    assert len(grid) == len(VENTANAS_ZSCORE_B) * len(UMBRALES_ZSCORE_B) * len(UMBRALES_VOLUMEN_B) * len(BARRAS_TENENCIA_B)
    assert len(grid) == 54
    assert len({v["variant_id"] for v in grid}) == 54


def test_build_grid_c_tamano_y_unicidad():
    grid = build_grid_c()
    assert len(grid) == len(VENTANAS_CORTA_C) * len(VENTANAS_LARGA_C) * len(UMBRALES_COMPRESION_C) * len(VENTANAS_RUPTURA_C) * len(BARRAS_TENENCIA_C)
    assert len(grid) == 48
    assert len({v["variant_id"] for v in grid}) == 48


def test_build_grid_d_tamano_y_unicidad():
    grid = build_grid_d()
    assert len(grid) == len(VENTANAS_AGOTAMIENTO_D) * len(UMBRALES_RECHAZO_D) * len(UMBRALES_VOLUMEN_D) * len(BARRAS_TENENCIA_D)
    assert len(grid) == 36
    assert len({v["variant_id"] for v in grid}) == 36


# --------------------------------------------------------------------------- #
# aplicar_variante_a
# --------------------------------------------------------------------------- #


def test_aplicar_variante_a_long_short_y_limite_inclusive():
    idx = _idx(5)
    features = pd.DataFrame(
        {
            "momentum": [0.0049, 0.005, -0.005, -0.0051, float("nan")],
            "volumen_relativo": [2.0, 2.0, 2.0, 2.0, 2.0],
        },
        index=idx,
    )
    variant = {"umbral_momentum": 0.005, "umbral_volumen": 1.5}
    entra_long, entra_short = aplicar_variante_a(variant, features)
    assert list(entra_long) == [False, True, False, False, False]
    assert list(entra_short) == [False, False, True, True, False]


def test_aplicar_variante_a_filtro_volumen():
    idx = _idx(2)
    features = pd.DataFrame({"momentum": [0.01, 0.01], "volumen_relativo": [1.0, 2.0]}, index=idx)
    variant = {"umbral_momentum": 0.005, "umbral_volumen": 1.5}
    entra_long, _ = aplicar_variante_a(variant, features)
    assert list(entra_long) == [False, True]


# --------------------------------------------------------------------------- #
# aplicar_variante_b
# --------------------------------------------------------------------------- #


def test_aplicar_variante_b_long_short_y_nan():
    idx = _idx(4)
    features = pd.DataFrame(
        {
            "zscore": [-2.0, 2.0, 0.0, float("nan")],
            "volumen_relativo": [1.0, 1.0, 1.0, 1.0],
        },
        index=idx,
    )
    variant = {"umbral_zscore": 1.5, "umbral_volumen": 0.0}
    entra_long, entra_short = aplicar_variante_b(variant, features)
    assert list(entra_long) == [True, False, False, False]
    assert list(entra_short) == [False, True, False, False]


# --------------------------------------------------------------------------- #
# aplicar_variante_c
# --------------------------------------------------------------------------- #


def test_aplicar_variante_c_usa_ratio_desplazado():
    idx = _idx(3)
    # ratio_volatilidad SIN desplazar daría True en la barra de ruptura (0.4),
    # pero shift(1) debe usar el valor de la barra ANTERIOR (0.9, no comprimido)
    features = pd.DataFrame(
        {
            "ratio_volatilidad": [0.9, 0.9, 0.4],
            "maximo_ruptura": [100.0, 100.0, 100.0],
            "minimo_ruptura": [90.0, 90.0, 90.0],
        },
        index=idx,
    )
    df = pd.DataFrame({"high": [95.0, 95.0, 105.0], "low": [92.0, 92.0, 92.0]}, index=idx)
    variant = {"umbral_compresion": 0.5}
    entra_long, _ = aplicar_variante_c(variant, features, df)
    assert list(entra_long) == [False, False, False]


def test_aplicar_variante_c_ruptura_real_con_compresion_previa():
    idx = _idx(3)
    features = pd.DataFrame(
        {
            "ratio_volatilidad": [0.9, 0.3, 0.3],
            "maximo_ruptura": [100.0, 100.0, 100.0],
            "minimo_ruptura": [90.0, 90.0, 90.0],
        },
        index=idx,
    )
    df = pd.DataFrame({"high": [95.0, 95.0, 105.0], "low": [92.0, 92.0, 80.0]}, index=idx)
    variant = {"umbral_compresion": 0.5}
    entra_long, entra_short = aplicar_variante_c(variant, features, df)
    assert list(entra_long) == [False, False, True]
    assert list(entra_short) == [False, False, True]


# --------------------------------------------------------------------------- #
# aplicar_variante_d
# --------------------------------------------------------------------------- #


def test_aplicar_variante_d_solo_direccion_corta():
    idx = _idx(3)
    features = pd.DataFrame(
        {
            "maximo_agotamiento": [100.0, 100.0, 100.0],
            "rechazo": [0.2, 0.5, 0.1],
            "volumen_relativo": [2.0, 2.0, 2.0],
        },
        index=idx,
    )
    df = pd.DataFrame({"high": [105.0, 105.0, 95.0]}, index=idx)
    variant = {"umbral_rechazo": 0.25, "umbral_volumen": 1.5}
    entra_long, entra_short = aplicar_variante_d(variant, features, df)
    assert list(entra_long) == [False, False, False]
    assert list(entra_short) == [True, False, False]
