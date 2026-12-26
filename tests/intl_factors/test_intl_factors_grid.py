import pandas as pd
import pytest

from prl.intl_factors.grid import (
    COSTO_MENSUAL,
    GRID,
    N_TRIALS,
    REGIONES,
    construir_variantes,
    convertir_a_decimal_neto,
)


def test_grid_tiene_3_variantes_un_factor_cada_una():
    assert set(GRID.keys()) == {"momentum", "quality", "value"}
    assert GRID["momentum"] == "momentum"
    assert GRID["quality"] == "qmj"
    assert GRID["value"] == "be_me"


def test_n_trials_es_6():
    assert N_TRIALS == 6


def test_regiones_mapea_a_benchmark_correcto():
    assert REGIONES == {"world_ex_us": "EFA", "emerging": "EEM"}


def test_costo_mensual_es_020_porciento():
    assert COSTO_MENSUAL == pytest.approx(0.0020)


def test_convertir_a_decimal_neto():
    serie_decimal = pd.Series([0.01, -0.02, 0.0])  # ya en decimal, como JKP
    out = convertir_a_decimal_neto(serie_decimal)
    esperado = pd.Series([0.01 - 0.0020, -0.02 - 0.0020, 0.0 - 0.0020])
    pd.testing.assert_series_equal(out, esperado)


def test_construir_variantes_tres_columnas():
    idx = pd.date_range("2020-01-31", periods=3, freq="ME")
    series_por_factor = {
        "momentum": pd.Series([0.01, 0.02, 0.03], index=idx),
        "qmj": pd.Series([0.005, 0.005, 0.005], index=idx),
        "be_me": pd.Series([-0.01, 0.0, 0.01], index=idx),
    }
    out = construir_variantes(series_por_factor)
    assert list(out.columns) == ["momentum", "quality", "value"]
    assert out["momentum"].iloc[0] == pytest.approx(0.01 - 0.0020)
    assert out["quality"].iloc[0] == pytest.approx(0.005 - 0.0020)
    assert out["value"].iloc[0] == pytest.approx(-0.01 - 0.0020)


def test_construir_variantes_falta_un_factor_error():
    idx = pd.date_range("2020-01-31", periods=3, freq="ME")
    series_por_factor = {
        "momentum": pd.Series([0.01, 0.02, 0.03], index=idx),
        "qmj": pd.Series([0.005, 0.005, 0.005], index=idx),
    }
    with pytest.raises(KeyError):
        construir_variantes(series_por_factor)
