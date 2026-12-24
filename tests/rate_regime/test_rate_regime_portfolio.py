import numpy as np
import pandas as pd
import pytest

from prl.rate_regime.portfolio import (
    aplicar_pesos_diarios,
    control_exposicion_aleatoria,
    fechas_de_rebalanceo,
    pesos_con_mascara_cash,
    pesos_modelo_a,
    pesos_modelo_b,
)


# --------------------------------------------------------------------------- #
# fechas_de_rebalanceo
# --------------------------------------------------------------------------- #


def test_fechas_de_rebalanceo_toma_ultimo_dia_de_cada_mes():
    calendario = pd.bdate_range("2020-01-01", periods=70)  # cubre ene-mar y parte de abr
    out = fechas_de_rebalanceo(calendario)
    assert pd.Timestamp("2020-01-31") in out
    assert pd.Timestamp("2020-02-28") in out
    assert pd.Timestamp("2020-03-31") in out
    # abril solo llega hasta el 7, el ultimo dia disponible de abril en la
    # ventana es 2020-04-07
    assert pd.Timestamp("2020-04-07") in out
    assert list(out) == sorted(out)
    assert len(out) == len(set(out))


# --------------------------------------------------------------------------- #
# pesos_modelo_a
# --------------------------------------------------------------------------- #


def test_pesos_modelo_a_cuatro_activos_25_cada_uno():
    fechas = pd.to_datetime(["2020-01-31", "2020-02-29"])
    out = pesos_modelo_a(fechas, ["VOO", "QQQ", "BND", "GLD"])
    assert list(out.columns) == ["VOO", "QQQ", "BND", "GLD"]
    assert (out.to_numpy() == 0.25).all()


def test_pesos_modelo_a_lista_vacia_lanza():
    fechas = pd.to_datetime(["2020-01-31"])
    with pytest.raises(ValueError):
        pesos_modelo_a(fechas, [])


# --------------------------------------------------------------------------- #
# pesos_modelo_b
# --------------------------------------------------------------------------- #


def test_pesos_modelo_b_sin_regla_es_igual_a_modelo_a():
    idx = pd.to_datetime(["2020-01-31"])
    celdas = pd.Series(["bajo_estable"], index=idx)
    regla = {"bajo_estable": {"tipo": "sin_regla"}}
    out = pesos_modelo_b(celdas, regla, ["VOO", "QQQ", "BND", "GLD"])
    assert out.loc[idx[0], "VOO"] == 0.25
    assert out.loc[idx[0], "cash"] == 0.0


def test_pesos_modelo_b_cash():
    idx = pd.to_datetime(["2020-01-31"])
    celdas = pd.Series(["bajo_bajando"], index=idx)
    regla = {"bajo_bajando": {"tipo": "cash", "cash_fraction": 0.2}}
    out = pesos_modelo_b(celdas, regla, ["VOO", "QQQ", "BND", "GLD"])
    assert out.loc[idx[0], "VOO"] == pytest.approx(0.25 * 0.8)
    assert out.loc[idx[0], "cash"] == pytest.approx(0.2)
    assert out.loc[idx[0], [c for c in out.columns if c != "cash"]].sum() == pytest.approx(0.8)


def test_pesos_modelo_b_tilt():
    idx = pd.to_datetime(["2020-01-31"])
    celdas = pd.Series(["alto_subiendo"], index=idx)
    regla = {"alto_subiendo": {"tipo": "tilt", "activo": "QQQ", "tilt_amount": 0.1}}
    out = pesos_modelo_b(celdas, regla, ["VOO", "QQQ", "BND", "GLD"])
    assert out.loc[idx[0], "QQQ"] == pytest.approx(0.35)
    assert out.loc[idx[0], "VOO"] == pytest.approx((1 - 0.35) / 3)
    assert out.loc[idx[0], "cash"] == 0.0


def test_pesos_modelo_b_celda_none_es_modelo_a():
    idx = pd.to_datetime(["2020-01-31"])
    celdas = pd.Series([None], index=idx)
    regla = {}
    out = pesos_modelo_b(celdas, regla, ["VOO", "QQQ", "BND", "GLD"])
    assert out.loc[idx[0], "VOO"] == 0.25


def test_pesos_modelo_b_tilt_activo_fuera_de_lista_lanza():
    idx = pd.to_datetime(["2020-01-31"])
    celdas = pd.Series(["alto_subiendo"], index=idx)
    regla = {"alto_subiendo": {"tipo": "tilt", "activo": "NOEXISTE", "tilt_amount": 0.1}}
    with pytest.raises(ValueError):
        pesos_modelo_b(celdas, regla, ["VOO", "QQQ", "BND", "GLD"])


# --------------------------------------------------------------------------- #
# aplicar_pesos_diarios
# --------------------------------------------------------------------------- #


def test_aplicar_pesos_diarios_forward_fill():
    calendario = pd.bdate_range("2020-01-30", periods=5)
    pesos_reb = pd.DataFrame({"VOO": [0.5]}, index=[calendario[1]])
    out = aplicar_pesos_diarios(pesos_reb, calendario)
    assert out.loc[calendario[0], "VOO"] == 0.0  # antes del primer rebalanceo
    assert out.loc[calendario[1], "VOO"] == 0.5
    assert out.loc[calendario[-1], "VOO"] == 0.5


# --------------------------------------------------------------------------- #
# control_exposicion_aleatoria
# --------------------------------------------------------------------------- #


def test_control_exposicion_aleatoria_sin_celdas_cash_todo_falso():
    idx = pd.to_datetime(["2020-01-31", "2020-02-29", "2020-03-31"])
    celdas = pd.Series(["bajo_estable"] * 3, index=idx)
    regla = {"bajo_estable": {"tipo": "sin_regla"}}
    out = control_exposicion_aleatoria(celdas, regla, seed=0)
    assert not out.any()
    assert list(out.index) == list(idx)


def test_control_exposicion_aleatoria_misma_cantidad_de_true():
    idx = pd.to_datetime(["2020-01-31", "2020-02-29", "2020-03-31", "2020-04-30", "2020-05-31"])
    celdas = pd.Series(
        ["bajo_bajando", "bajo_bajando", "alto_subiendo", "bajo_estable", "bajo_bajando"],
        index=idx,
    )
    regla = {
        "bajo_bajando": {"tipo": "cash", "cash_fraction": 0.2},
        "alto_subiendo": {"tipo": "sin_regla"},
        "bajo_estable": {"tipo": "sin_regla"},
    }
    out = control_exposicion_aleatoria(celdas, regla, seed=0)
    assert out.sum() == 3  # las 3 fechas "bajo_bajando"


def test_control_exposicion_aleatoria_determinista():
    idx = pd.to_datetime(["2020-01-31", "2020-02-29", "2020-03-31", "2020-04-30"])
    celdas = pd.Series(["bajo_bajando", "alto_subiendo", "bajo_bajando", "alto_subiendo"], index=idx)
    regla = {
        "bajo_bajando": {"tipo": "cash", "cash_fraction": 0.2},
        "alto_subiendo": {"tipo": "sin_regla"},
    }
    out1 = control_exposicion_aleatoria(celdas, regla, seed=7)
    out2 = control_exposicion_aleatoria(celdas, regla, seed=7)
    pd.testing.assert_series_equal(out1, out2)


# --------------------------------------------------------------------------- #
# pesos_con_mascara_cash
# --------------------------------------------------------------------------- #


def test_pesos_con_mascara_cash_false_en_celda_cash_usa_modelo_a():
    idx = pd.to_datetime(["2020-01-31"])
    celdas = pd.Series(["bajo_bajando"], index=idx)
    regla = {"bajo_bajando": {"tipo": "cash", "cash_fraction": 0.2}}
    mascara = pd.Series([False], index=idx)
    out = pesos_con_mascara_cash(celdas, regla, mascara, cash_fraction=0.2, activos=["VOO", "QQQ", "BND", "GLD"])
    assert out.loc[idx[0], "VOO"] == 0.25
    assert out.loc[idx[0], "cash"] == 0.0


def test_pesos_con_mascara_cash_true_fuerza_cash_en_celda_tilt():
    idx = pd.to_datetime(["2020-01-31"])
    celdas = pd.Series(["alto_subiendo"], index=idx)
    regla = {"alto_subiendo": {"tipo": "tilt", "activo": "QQQ", "tilt_amount": 0.1}}
    mascara = pd.Series([True], index=idx)
    out = pesos_con_mascara_cash(celdas, regla, mascara, cash_fraction=0.3, activos=["VOO", "QQQ", "BND", "GLD"])
    # la mascara manda: aunque la celda vigente es "tilt", esta fecha
    # aplica cash_fraction=0.3 (el parametro explicito, no el de la regla)
    assert out.loc[idx[0], "cash"] == pytest.approx(0.3)
    assert out.loc[idx[0], "QQQ"] == pytest.approx(0.25 * 0.7)


def test_pesos_con_mascara_cash_false_en_celda_tilt_mantiene_tilt():
    idx = pd.to_datetime(["2020-01-31"])
    celdas = pd.Series(["alto_subiendo"], index=idx)
    regla = {"alto_subiendo": {"tipo": "tilt", "activo": "QQQ", "tilt_amount": 0.1}}
    mascara = pd.Series([False], index=idx)
    out = pesos_con_mascara_cash(celdas, regla, mascara, cash_fraction=0.3, activos=["VOO", "QQQ", "BND", "GLD"])
    assert out.loc[idx[0], "QQQ"] == pytest.approx(0.35)
    assert out.loc[idx[0], "cash"] == 0.0
