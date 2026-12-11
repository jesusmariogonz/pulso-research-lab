import pandas as pd
import pytest

from prl.dividend_compounding import grid


def test_construir_grilla_tamano_cerrado_48():
    variantes = grid.construir_grilla()
    assert len(variantes) == 48
    ids = [v["id"] for v in variantes]
    assert len(set(ids)) == 48  # todos los ids son únicos
    for v in variantes:
        assert v["criterio_seleccion"] in ("dividend_growth", "yield_naive")
        assert v["filtro_momentum"] in (True, False)
        assert v["frecuencia_rebalanceo"] in ("M", "Q", "S", "A")
        assert v["modo_reinversion"] in ("total", "efectivo", "condicional")


def _dividendos(symbols_pagos: dict) -> dict:
    out = {}
    for s, pagos in symbols_pagos.items():
        if not pagos:
            out[s] = pd.DataFrame(columns=["ex_date", "monto"])
        else:
            out[s] = pd.DataFrame(
                {"ex_date": pd.to_datetime(list(pagos.keys())), "monto": list(pagos.values())}
            ).sort_values("ex_date").reset_index(drop=True)
    return out


def _precios(symbols, dias=400, inicio="2015-01-01"):
    idx = pd.bdate_range(inicio, periods=dias)
    return pd.DataFrame({s: 100.0 + i for i, s in enumerate(symbols)}, index=idx)


def test_seleccionar_cartera_excluye_no_elegibles_por_historia_corta():
    fecha = pd.Timestamp("2022-01-01")
    pagos_largos = {f"{y}-06-01": 1.0 for y in range(2010, 2022)}
    pagos_cortos = {f"{y}-06-01": 1.0 for y in range(2021, 2022)}
    dividendos = _dividendos({"VIEJO": pagos_largos, "NUEVO": pagos_cortos})
    precios = _precios(["VIEJO", "NUEVO"], inicio="2010-01-01")
    variante = {"criterio_seleccion": "dividend_growth", "filtro_momentum": False, "frecuencia_rebalanceo": "M", "modo_reinversion": "total"}
    pesos = grid.seleccionar_cartera(fecha, ["VIEJO", "NUEVO"], dividendos, precios, variante, n_holdings=20)
    assert "VIEJO" in pesos
    assert "NUEVO" not in pesos


def test_seleccionar_cartera_excluye_recorte_reciente():
    fecha = pd.Timestamp("2023-01-01")
    pagos_estable = {f"{y}-06-01": 1.0 for y in range(2015, 2023)}
    pagos_recorto = {f"{y}-06-01": 1.0 for y in range(2015, 2022)}
    pagos_recorto["2022-06-01"] = 0.2  # recorte >20%
    dividendos = _dividendos({"ESTABLE": pagos_estable, "RECORTO": pagos_recorto})
    precios = _precios(["ESTABLE", "RECORTO"], inicio="2015-01-01")
    variante = {"criterio_seleccion": "dividend_growth", "filtro_momentum": False, "frecuencia_rebalanceo": "M", "modo_reinversion": "total"}
    pesos = grid.seleccionar_cartera(fecha, ["ESTABLE", "RECORTO"], dividendos, precios, variante, n_holdings=20)
    assert "ESTABLE" in pesos
    assert "RECORTO" not in pesos


def test_seleccionar_cartera_pesos_suman_uno_y_respetan_n_holdings():
    fecha = pd.Timestamp("2023-01-01")
    symbols = [f"S{i}" for i in range(30)]
    pagos = {s: {f"{y}-06-01": 1.0 + 0.01 * i for y in range(2015, 2023)} for i, s in enumerate(symbols)}
    dividendos = _dividendos(pagos)
    precios = _precios(symbols, inicio="2015-01-01")
    variante = {"criterio_seleccion": "dividend_growth", "filtro_momentum": False, "frecuencia_rebalanceo": "M", "modo_reinversion": "total"}
    pesos = grid.seleccionar_cartera(fecha, symbols, dividendos, precios, variante, n_holdings=10)
    assert len(pesos) == 10
    assert sum(pesos.values()) == pytest.approx(1.0, abs=1e-6)


def test_seleccionar_cartera_vacio_si_nadie_elegible():
    fecha = pd.Timestamp("2016-01-01")
    dividendos = _dividendos({"A": {"2015-06-01": 1.0}})
    precios = _precios(["A"], inicio="2015-01-01")
    variante = {"criterio_seleccion": "dividend_growth", "filtro_momentum": False, "frecuencia_rebalanceo": "M", "modo_reinversion": "total"}
    pesos = grid.seleccionar_cartera(fecha, ["A"], dividendos, precios, variante, n_holdings=10)
    assert pesos == {}


def test_fechas_rebalanceo_frecuencias():
    inicio, fin = pd.Timestamp("2022-01-01"), pd.Timestamp("2022-12-31")
    mensual = grid.fechas_rebalanceo(inicio, fin, "M")
    trimestral = grid.fechas_rebalanceo(inicio, fin, "Q")
    semestral = grid.fechas_rebalanceo(inicio, fin, "S")
    anual = grid.fechas_rebalanceo(inicio, fin, "A")
    assert len(mensual) == 12
    assert len(trimestral) == 4
    assert len(semestral) == 2
    assert len(anual) == 1
    for fechas in (mensual, trimestral, semestral, anual):
        assert all(inicio <= f <= fin for f in fechas)
        assert fechas == sorted(fechas)
