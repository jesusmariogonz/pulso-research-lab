import numpy as np
import pandas as pd
import pytest

from prl.rate_regime.regime import CELDAS
from prl.rate_regime.rules import derivar_regla, retorno_adelantado_por_rebalanceo


# --------------------------------------------------------------------------- #
# retorno_adelantado_por_rebalanceo
# --------------------------------------------------------------------------- #


def test_retorno_adelantado_por_rebalanceo_a_mano():
    fechas = pd.to_datetime(["2020-01-31", "2020-02-29", "2020-03-31", "2020-04-30"])
    precios = pd.Series([100.0, 110.0, 99.0, 105.0], index=fechas)
    out = retorno_adelantado_por_rebalanceo(precios, fechas)
    assert list(out.index) == list(fechas[:-1])
    np.testing.assert_allclose(out.values, [110.0 / 100.0 - 1.0, 99.0 / 110.0 - 1.0, 105.0 / 99.0 - 1.0])


def test_retorno_adelantado_por_rebalanceo_fecha_fuera_del_indice_lanza():
    fechas_precios = pd.to_datetime(["2020-01-31", "2020-02-29"])
    precios = pd.Series([100.0, 110.0], index=fechas_precios)
    fechas_rebalanceo = pd.to_datetime(["2020-01-31", "2020-02-29", "2020-03-31"])
    with pytest.raises(ValueError):
        retorno_adelantado_por_rebalanceo(precios, fechas_rebalanceo)


# --------------------------------------------------------------------------- #
# derivar_regla
# --------------------------------------------------------------------------- #


def _idx5():
    return pd.to_datetime(["2020-01-31", "2020-02-29", "2020-03-31", "2020-04-30", "2020-05-31"])


def test_derivar_regla_celda_sin_suficientes_episodios_es_sin_regla():
    idx = _idx5()
    # "alto_subiendo" aparece una sola vez -> 1 episodio, con min_obs_cell=2
    # no alcanza.
    celdas = pd.Series(
        ["bajo_estable", "bajo_estable", "alto_subiendo", "bajo_estable", "bajo_estable"],
        index=idx,
    )
    retornos = {
        "X": pd.Series([0.02, 0.03, -0.5, 0.01, 0.04], index=idx),
        "Y": pd.Series([0.01, 0.00, -0.5, -0.02, -0.01], index=idx),
    }
    regla = derivar_regla(celdas, retornos, min_obs_cell=2, cash_trigger_umbral=-0.01, cash_fraction=0.2, tilt_amount=0.1)
    assert regla["alto_subiendo"] == {"tipo": "sin_regla"}


def test_derivar_regla_celda_con_ganador_claro_es_tilt():
    idx = _idx5()
    celdas = pd.Series(
        ["bajo_estable", "bajo_estable", "alto_subiendo", "bajo_estable", "bajo_estable"],
        index=idx,
    )
    retornos = {
        "X": pd.Series([0.02, 0.03, -0.5, 0.01, 0.04], index=idx),
        "Y": pd.Series([0.01, 0.00, -0.5, -0.02, -0.01], index=idx),
    }
    # "bajo_estable": 2 episodios (filas 0-1 y 3-4), media X = (0.02+0.03+0.01+0.04)/4 = 0.025
    # media Y = (0.01+0.00-0.02-0.01)/4 = -0.005 -> gana X, 0.025 >= umbral (-0.01) -> tilt
    regla = derivar_regla(celdas, retornos, min_obs_cell=2, cash_trigger_umbral=-0.01, cash_fraction=0.2, tilt_amount=0.1)
    assert regla["bajo_estable"] == {"tipo": "tilt", "activo": "X", "tilt_amount": 0.1}


def test_derivar_regla_celda_todos_bajo_umbral_es_cash():
    idx = _idx5()
    celdas = pd.Series(
        ["bajo_bajando", "bajo_bajando", "alto_subiendo", "bajo_bajando", "bajo_bajando"],
        index=idx,
    )
    retornos = {
        "X": pd.Series([-0.05, -0.04, 0.0, -0.06, -0.03], index=idx),
        "Y": pd.Series([-0.06, -0.05, 0.0, -0.07, -0.04], index=idx),
    }
    # "bajo_bajando": 2 episodios, media X = (-0.05-0.04-0.06-0.03)/4 = -0.045
    # media Y = (-0.06-0.05-0.07-0.04)/4 = -0.055 -> gana X con -0.045, que es
    # MENOR que cash_trigger_umbral=-0.01 -> cash
    regla = derivar_regla(celdas, retornos, min_obs_cell=2, cash_trigger_umbral=-0.01, cash_fraction=0.2, tilt_amount=0.1)
    assert regla["bajo_bajando"] == {"tipo": "cash", "cash_fraction": 0.2}


def test_derivar_regla_empate_exacto_gana_alfabeticamente():
    idx = _idx5()
    celdas = pd.Series(
        ["medio_estable", "medio_estable", "alto_subiendo", "medio_estable", "medio_estable"],
        index=idx,
    )
    retornos = {
        "Y": pd.Series([0.02, 0.02, 0.0, 0.02, 0.02], index=idx),
        "X": pd.Series([0.02, 0.02, 0.0, 0.02, 0.02], index=idx),
    }
    regla = derivar_regla(celdas, retornos, min_obs_cell=2, cash_trigger_umbral=-0.01, cash_fraction=0.2, tilt_amount=0.1)
    # empate exacto entre X y Y -> gana "X" (primero alfabeticamente)
    assert regla["medio_estable"] == {"tipo": "tilt", "activo": "X", "tilt_amount": 0.1}


def test_derivar_regla_siempre_devuelve_las_9_claves():
    idx = _idx5()
    celdas = pd.Series(["bajo_estable"] * 5, index=idx)
    retornos = {
        "X": pd.Series([0.01] * 5, index=idx),
        "Y": pd.Series([0.0] * 5, index=idx),
    }
    regla = derivar_regla(celdas, retornos, min_obs_cell=2, cash_trigger_umbral=-0.01, cash_fraction=0.2, tilt_amount=0.1)
    assert set(regla.keys()) == set(CELDAS)
    assert len(regla) == 9
