import pandas as pd
import pytest

from prl.quality_value_openap.grid import (
    COSTO_MENSUAL,
    GRID,
    N_TRIALS,
    PREDICTORES_GRID,
    construir_variantes,
    convertir_a_decimal_neto,
)


def test_constantes_del_grid():
    assert PREDICTORES_GRID == ["BM", "GP", "PS", "AssetGrowth"]
    assert N_TRIALS == 4
    assert GRID == {
        "value": ["BM"],
        "quality": ["GP", "PS"],
        "investment": ["AssetGrowth"],
        "quality_value_combinado": ["BM", "GP", "PS", "AssetGrowth"],
    }
    # BM/GP/AssetGrowth: rebalanceo anual, costo repartido mensual.
    assert COSTO_MENSUAL["BM"] == pytest.approx(0.10 / 100 / 12 * 2)
    assert COSTO_MENSUAL["GP"] == pytest.approx(0.10 / 100 / 12 * 2)
    assert COSTO_MENSUAL["AssetGrowth"] == pytest.approx(0.10 / 100 / 12 * 2)
    # PS: rebalanceo mensual, costo completo cada mes.
    assert COSTO_MENSUAL["PS"] == pytest.approx(0.10 / 100 * 2)


def test_convertir_a_decimal_neto_resta_costo_y_divide_entre_100():
    idx = pd.date_range("2020-01-31", periods=3, freq="ME")
    df_pct = pd.DataFrame({"BM": [1.0, 2.0, -1.0], "PS": [0.5, 0.5, 0.5], "Otra": [9.0, 9.0, 9.0]}, index=idx)

    out = convertir_a_decimal_neto(df_pct, ["BM", "PS"])

    assert list(out.columns) == ["BM", "PS"]
    assert out.index.equals(idx)
    esperado_bm = pd.Series([1.0 / 100, 2.0 / 100, -1.0 / 100], index=idx) - COSTO_MENSUAL["BM"]
    esperado_ps = pd.Series([0.5 / 100] * 3, index=idx) - COSTO_MENSUAL["PS"]
    pd.testing.assert_series_equal(out["BM"], esperado_bm, check_names=False)
    pd.testing.assert_series_equal(out["PS"], esperado_ps, check_names=False)


def test_construir_variantes_promedio_simple():
    idx = pd.date_range("2020-01-31", periods=2, freq="ME")
    df_neto = pd.DataFrame(
        {
            "BM": [0.01, 0.02],
            "GP": [0.03, -0.01],
            "PS": [0.05, 0.01],
            "AssetGrowth": [-0.02, 0.04],
        },
        index=idx,
    )

    variantes = construir_variantes(df_neto)

    assert set(variantes.columns) == set(GRID.keys())
    pd.testing.assert_series_equal(variantes["value"], df_neto["BM"], check_names=False)
    esperado_quality = (df_neto["GP"] + df_neto["PS"]) / 2
    pd.testing.assert_series_equal(variantes["quality"], esperado_quality, check_names=False)
    esperado_combinado = df_neto[["BM", "GP", "PS", "AssetGrowth"]].mean(axis=1)
    pd.testing.assert_series_equal(variantes["quality_value_combinado"], esperado_combinado, check_names=False)


def test_construir_variantes_falla_si_falta_columna():
    idx = pd.date_range("2020-01-31", periods=2, freq="ME")
    df_neto = pd.DataFrame({"BM": [0.01, 0.02]}, index=idx)  # faltan GP/PS/AssetGrowth

    with pytest.raises(KeyError):
        construir_variantes(df_neto)
