from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from prl.portfolio_architecture.adapters import (
    aplicar_overlay,
    combinar_portafolio,
    equity_desde_retornos,
    recortar_y_rebasar,
    retornos_diarios,
    serie_a_dataframe,
)


def _fechas(n: int) -> list[str]:
    return [str(d.date()) for d in pd.date_range("2024-01-02", periods=n, freq="D")]


# ---------- serie_a_dataframe ----------

def test_serie_a_dataframe_basico():
    serie = [{"date": "2024-01-02", "equity": 100.0}, {"date": "2024-01-03", "equity": 101.5}]
    df = serie_a_dataframe(serie)
    assert list(df.columns) == ["date", "equity"]
    assert pd.api.types.is_datetime64_any_dtype(df["date"])
    assert list(df["equity"]) == [100.0, 101.5]
    assert list(df.index) == [0, 1]


def test_serie_a_dataframe_ordena_por_fecha():
    serie = [{"date": "2024-01-03", "equity": 101.5}, {"date": "2024-01-02", "equity": 100.0}]
    df = serie_a_dataframe(serie)
    assert list(df["date"]) == list(pd.to_datetime(["2024-01-02", "2024-01-03"]))
    assert list(df["equity"]) == [100.0, 101.5]


def test_serie_a_dataframe_vacia():
    df = serie_a_dataframe([])
    assert list(df.columns) == ["date", "equity"]
    assert len(df) == 0


# ---------- retornos_diarios ----------

def test_retornos_diarios_basico():
    serie = [{"date": f, "equity": e} for f, e in zip(_fechas(4), [100.0, 110.0, 99.0, 118.8])]
    curva = serie_a_dataframe(serie)
    r = retornos_diarios(curva)
    assert r.index.name == "date"
    assert pd.isna(r.iloc[0])
    assert r.iloc[1] == pytest.approx(0.10)
    assert r.iloc[2] == pytest.approx(-0.10)
    assert r.iloc[3] == pytest.approx(0.20)


# ---------- combinar_portafolio ----------

def test_combinar_portafolio_pondera_y_excluye_nan():
    f = pd.to_datetime(_fechas(4))
    retA = pd.Series([np.nan, 0.02, 0.03, 0.04], index=f, name="date")
    retB = pd.Series([np.nan, 0.01, -0.01, 0.02], index=f, name="date")
    out = combinar_portafolio({"A": retA, "B": retB}, {"A": 0.5, "B": 0.5})
    assert list(out.index) == list(f[1:])
    assert out.iloc[0] == pytest.approx(0.015)
    assert out.iloc[1] == pytest.approx(0.01)
    assert out.iloc[2] == pytest.approx(0.03)


def test_combinar_portafolio_interseccion_de_fechas():
    f = pd.to_datetime(_fechas(4))
    retA = pd.Series([0.01, 0.02, 0.03, 0.04], index=f)
    retB = pd.Series([0.05, 0.06, 0.07], index=[f[0], f[1], f[3]])  # falta f[2] por completo
    out = combinar_portafolio({"A": retA, "B": retB}, {"A": 0.5, "B": 0.5})
    assert list(out.index) == [f[0], f[1], f[3]]
    assert out.iloc[0] == pytest.approx(0.03)
    assert out.iloc[1] == pytest.approx(0.04)
    assert out.iloc[2] == pytest.approx(0.055)


def test_combinar_portafolio_sin_fechas_comunes_devuelve_vacio():
    f = pd.to_datetime(_fechas(4))
    retA = pd.Series([0.01, 0.02], index=f[:2])
    retB = pd.Series([0.03, 0.04], index=f[2:])
    out = combinar_portafolio({"A": retA, "B": retB}, {"A": 0.5, "B": 0.5})
    assert len(out) == 0


def test_combinar_portafolio_peso_sin_serie_lanza():
    retA = pd.Series([0.01, 0.02], index=pd.to_datetime(_fechas(2)))
    with pytest.raises(ValueError):
        combinar_portafolio({"A": retA}, {"C": 1.0})


def test_combinar_portafolio_pesos_no_suman_uno_lanza():
    f = pd.to_datetime(_fechas(2))
    retA = pd.Series([0.01, 0.02], index=f)
    retB = pd.Series([0.01, 0.02], index=f)
    with pytest.raises(ValueError):
        combinar_portafolio({"A": retA, "B": retB}, {"A": 0.5, "B": 0.3})


# ---------- equity_desde_retornos ----------

def test_equity_desde_retornos_basico():
    f = pd.to_datetime(_fechas(3))
    retornos = pd.Series([0.1, -0.1, 0.2], index=f)
    curva = equity_desde_retornos(retornos, 100.0)
    assert list(curva.columns) == ["date", "equity"]
    assert curva["equity"].iloc[0] == pytest.approx(110.0)
    assert curva["equity"].iloc[1] == pytest.approx(99.0)
    assert curva["equity"].iloc[2] == pytest.approx(118.8)


def test_equity_desde_retornos_capital_invalido_lanza():
    retornos = pd.Series([0.1], index=pd.to_datetime(_fechas(1)))
    with pytest.raises(ValueError):
        equity_desde_retornos(retornos, 0.0)
    with pytest.raises(ValueError):
        equity_desde_retornos(retornos, -5.0)


def test_equity_desde_retornos_vacio():
    curva = equity_desde_retornos(pd.Series([], dtype=float), 100.0)
    assert list(curva.columns) == ["date", "equity"]
    assert len(curva) == 0


# ---------- recortar_y_rebasar ----------

def test_recortar_y_rebasar_basico():
    serie = [{"date": f, "equity": e} for f, e in zip(_fechas(5), [100.0, 110.0, 90.0, 120.0, 130.0])]
    curva = serie_a_dataframe(serie)
    inicio, fin = curva["date"].iloc[1], curva["date"].iloc[3]
    out = recortar_y_rebasar(curva, inicio, fin, 1000.0)
    assert len(out) == 3
    assert out["equity"].iloc[0] == pytest.approx(1000.0)
    assert out["equity"].iloc[1] == pytest.approx(90.0 * 1000.0 / 110.0)
    assert out["equity"].iloc[2] == pytest.approx(120.0 * 1000.0 / 110.0)


def test_recortar_y_rebasar_rango_vacio_lanza():
    serie = [{"date": f, "equity": e} for f, e in zip(_fechas(3), [100.0, 110.0, 120.0])]
    curva = serie_a_dataframe(serie)
    fuera = pd.Timestamp("2099-01-01")
    with pytest.raises(ValueError):
        recortar_y_rebasar(curva, fuera, fuera + pd.Timedelta(days=1), 1000.0)


# ---------- aplicar_overlay ----------

def test_aplicar_overlay_desplaza_un_dia_sin_look_ahead():
    f = pd.to_datetime(_fechas(5))
    retornos = pd.Series([0.01, 0.02, 0.03, 0.04, 0.05], index=f)
    # exposicion baja a 0.5 justo en el dia 2 (indice 2); el recorte de
    # retorno debe verse hasta el dia 3 (aplicado = exposure.shift(1)).
    exposure = pd.Series([1.0, 1.0, 0.5, 0.5, 1.0], index=f)
    out = aplicar_overlay(retornos, exposure)
    assert out.iloc[0] == pytest.approx(0.01)  # dia 0: usa su propia exposicion (1.0)
    assert out.iloc[1] == pytest.approx(0.02)  # exposicion de ayer (dia0=1.0) sigue en 1.0
    assert out.iloc[2] == pytest.approx(0.03)  # exposicion de ayer (dia1=1.0) -> sin recorte todavia
    assert out.iloc[3] == pytest.approx(0.04 * 0.5)  # exposicion de ayer (dia2=0.5) -> SI recorta
    assert out.iloc[4] == pytest.approx(0.05 * 0.5)  # exposicion de ayer (dia3=0.5) -> SI recorta


def test_aplicar_overlay_exposicion_plena_no_cambia_nada():
    f = pd.to_datetime(_fechas(4))
    retornos = pd.Series([0.01, -0.02, 0.03, 0.04], index=f)
    exposure = pd.Series([1.0, 1.0, 1.0, 1.0], index=f)
    out = aplicar_overlay(retornos, exposure)
    pd.testing.assert_series_equal(out, retornos, check_names=False)


def test_aplicar_overlay_exposicion_incompleta_lanza():
    f = pd.to_datetime(_fechas(4))
    retornos = pd.Series([0.01, 0.02, 0.03, 0.04], index=f)
    exposure = pd.Series([1.0, 1.0], index=f[:2])  # faltan 2 fechas
    with pytest.raises(ValueError):
        aplicar_overlay(retornos, exposure)


@pytest.mark.parametrize("valor", [-0.1, 1.1])
def test_aplicar_overlay_fuera_de_rango_lanza(valor):
    f = pd.to_datetime(_fechas(3))
    retornos = pd.Series([0.01, 0.02, 0.03], index=f)
    exposure = pd.Series([1.0, valor, 1.0], index=f)
    with pytest.raises(ValueError):
        aplicar_overlay(retornos, exposure)


def test_aplicar_overlay_resultado_mismo_indice_y_nombre():
    f = pd.to_datetime(_fechas(3))
    retornos = pd.Series([0.01, 0.02, 0.03], index=f, name="foo")
    exposure = pd.Series([1.0, 0.75, 1.0], index=f)
    out = aplicar_overlay(retornos, exposure)
    assert list(out.index) == list(f)
    assert out.index.name == "date"
    assert out.name is None
