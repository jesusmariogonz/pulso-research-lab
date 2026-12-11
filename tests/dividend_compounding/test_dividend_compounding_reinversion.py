import numpy as np
import pandas as pd
import pytest

from prl.dividend_compounding import reinversion


def _precios_constantes(symbols, precio, dias=30, inicio="2020-01-01"):
    idx = pd.bdate_range(inicio, periods=dias)
    return pd.DataFrame({s: precio for s in symbols}, index=idx)


def _precios_variables(symbols_precios: dict, dias=30, inicio="2020-01-01"):
    idx = pd.bdate_range(inicio, periods=dias)
    data = {}
    for s, serie in symbols_precios.items():
        data[s] = pd.Series(serie, index=idx[: len(serie)]).reindex(idx, method="ffill")
    return pd.DataFrame(data, index=idx)


def _sin_dividendos(symbols):
    return {s: pd.DataFrame(columns=["ex_date", "monto"]) for s in symbols}


def test_sin_rebalanceos_cartera_queda_en_efectivo():
    precios = _precios_constantes(["A"], 10.0, dias=10)
    curva = reinversion.simular_cartera(
        precios=precios,
        pesos_por_rebalanceo={},
        dividendos=_sin_dividendos(["A"]),
        fecha_inicio=precios.index[0],
        fecha_fin=precios.index[-1],
        modo_reinversion="total",
        capital_inicial=100_000.0,
    )
    assert (curva["equity"] == 100_000.0).all()
    assert set(["date", "equity", "efectivo", "valor_posiciones", "dividendos_recibidos_dia", "n_holdings"]).issubset(curva.columns)


def test_modo_invalido_lanza_value_error():
    precios = _precios_constantes(["A"], 10.0, dias=10)
    with pytest.raises(ValueError):
        reinversion.simular_cartera(
            precios=precios,
            pesos_por_rebalanceo={precios.index[0]: {"A": 1.0}},
            dividendos=_sin_dividendos(["A"]),
            fecha_inicio=precios.index[0],
            fecha_fin=precios.index[-1],
            modo_reinversion="no_existe",
            capital_inicial=100_000.0,
        )


def test_condicional_sin_criterio_lanza_value_error():
    precios = _precios_constantes(["A"], 10.0, dias=10)
    with pytest.raises(ValueError):
        reinversion.simular_cartera(
            precios=precios,
            pesos_por_rebalanceo={precios.index[0]: {"A": 1.0}},
            dividendos=_sin_dividendos(["A"]),
            fecha_inicio=precios.index[0],
            fecha_fin=precios.index[-1],
            modo_reinversion="condicional",
            capital_inicial=100_000.0,
            criterio_condicional=None,
        )


def test_rebalanceo_unico_sin_friccion_sin_dividendo():
    precios = _precios_constantes(["A"], 10.0, dias=10)
    fecha0 = precios.index[0]
    curva = reinversion.simular_cartera(
        precios=precios,
        pesos_por_rebalanceo={fecha0: {"A": 1.0}},
        dividendos=_sin_dividendos(["A"]),
        fecha_inicio=fecha0,
        fecha_fin=precios.index[-1],
        modo_reinversion="total",
        capital_inicial=100_000.0,
        friccion_por_lado=0.0,
    )
    # Sin friccion ni dividendo ni cambio de precio: equity constante = capital inicial.
    assert curva["equity"].round(6).eq(100_000.0).all()
    assert curva.loc[curva["date"] == fecha0, "n_holdings"].iloc[0] == 1


def test_friccion_reduce_el_valor_comprado():
    precios = _precios_constantes(["A"], 10.0, dias=5)
    fecha0 = precios.index[0]
    curva = reinversion.simular_cartera(
        precios=precios,
        pesos_por_rebalanceo={fecha0: {"A": 1.0}},
        dividendos=_sin_dividendos(["A"]),
        fecha_inicio=fecha0,
        fecha_fin=precios.index[-1],
        modo_reinversion="total",
        capital_inicial=100_000.0,
        friccion_por_lado=0.001,
    )
    # Con friccion de compra, el valor efectivo invertido es 100_000*(1-0.001).
    valor_dia0 = curva.loc[curva["date"] == fecha0, "equity"].iloc[0]
    assert valor_dia0 == pytest.approx(100_000.0 * (1 - 0.001), rel=1e-6)


def test_dividendo_modo_total_compra_mas_acciones_mismo_symbol():
    precios = _precios_constantes(["A"], 10.0, dias=10)
    fecha0 = precios.index[0]
    fecha_div = precios.index[3]
    dividendos = {"A": pd.DataFrame({"ex_date": [fecha_div], "monto": [0.50]})}
    curva = reinversion.simular_cartera(
        precios=precios,
        pesos_por_rebalanceo={fecha0: {"A": 1.0}},
        dividendos=dividendos,
        fecha_inicio=fecha0,
        fecha_fin=precios.index[-1],
        modo_reinversion="total",
        capital_inicial=100_000.0,
        friccion_por_lado=0.0,
    )
    fila_div = curva.loc[curva["date"] == fecha_div].iloc[0]
    fila_antes = curva.loc[curva["date"] == precios.index[2]].iloc[0]
    acciones_iniciales = 100_000.0 / 10.0
    efectivo_recibido = acciones_iniciales * 0.50
    # Precio sintético CONSTANTE a propósito (no modela la caída real del
    # precio en la fecha ex-dividendo): con precio fijo, el efectivo del
    # dividendo es riqueza genuinamente nueva en esta simulación, y en
    # modo "total" se reinvierte de inmediato al mismo precio -> el
    # equity sube por el monto del dividendo y el efectivo vuelve a 0
    # (no queda ni un peso sin invertir).
    assert fila_div["equity"] == pytest.approx(fila_antes["equity"] + efectivo_recibido, rel=1e-6)
    assert fila_div["dividendos_recibidos_dia"] == pytest.approx(efectivo_recibido, rel=1e-6)
    assert fila_div["efectivo"] == pytest.approx(0.0, abs=1e-6)


def test_dividendo_modo_efectivo_se_acumula_sin_reinvertir():
    precios = _precios_constantes(["A"], 10.0, dias=10)
    fecha0 = precios.index[0]
    fecha_div = precios.index[3]
    dividendos = {"A": pd.DataFrame({"ex_date": [fecha_div], "monto": [0.50]})}
    curva = reinversion.simular_cartera(
        precios=precios,
        pesos_por_rebalanceo={fecha0: {"A": 1.0}},
        dividendos=dividendos,
        fecha_inicio=fecha0,
        fecha_fin=precios.index[-1],
        modo_reinversion="efectivo",
        capital_inicial=100_000.0,
        friccion_por_lado=0.0,
    )
    fila_div = curva.loc[curva["date"] == fecha_div].iloc[0]
    fila_siguiente = curva.loc[curva["date"] == precios.index[4]].iloc[0]
    acciones_iniciales = 100_000.0 / 10.0
    efectivo_esperado = acciones_iniciales * 0.50
    assert fila_div["efectivo"] == pytest.approx(efectivo_esperado, rel=1e-6)
    # Sin nuevo rebalanceo, el efectivo sigue acumulado al día siguiente.
    assert fila_siguiente["efectivo"] == pytest.approx(efectivo_esperado, rel=1e-6)
    # equity total = valor_posiciones (sin cambios, precio constante) + efectivo nuevo.
    assert fila_div["equity"] == pytest.approx(100_000.0 + efectivo_esperado, rel=1e-6)


def test_dividendo_modo_condicional_usa_callback():
    precios = _precios_constantes(["A", "B"], 10.0, dias=10)
    fecha0 = precios.index[0]
    fecha_div = precios.index[3]
    dividendos = {
        "A": pd.DataFrame({"ex_date": [fecha_div], "monto": [0.50]}),
        "B": pd.DataFrame({"ex_date": [fecha_div], "monto": [0.50]}),
    }

    def criterio(symbol, fecha):
        return symbol == "A"

    curva = reinversion.simular_cartera(
        precios=precios,
        pesos_por_rebalanceo={fecha0: {"A": 0.5, "B": 0.5}},
        dividendos=dividendos,
        fecha_inicio=fecha0,
        fecha_fin=precios.index[-1],
        modo_reinversion="condicional",
        capital_inicial=100_000.0,
        friccion_por_lado=0.0,
        criterio_condicional=criterio,
    )
    fila_div = curva.loc[curva["date"] == fecha_div].iloc[0]
    # A se reinvierte (criterio True) -> no deja efectivo por A.
    # B no se reinvierte (criterio False) -> deja efectivo por B.
    acciones_b = 50_000.0 / 10.0
    efectivo_esperado = acciones_b * 0.50
    assert fila_div["efectivo"] == pytest.approx(efectivo_esperado, rel=1e-6)


def test_rebalanceo_reconstituye_cartera_y_usa_efectivo_acumulado():
    precios = _precios_constantes(["A"], 10.0, dias=10)
    fecha0 = precios.index[0]
    fecha_div = precios.index[2]
    fecha_rebal2 = precios.index[5]
    dividendos = {"A": pd.DataFrame({"ex_date": [fecha_div], "monto": [1.0]})}
    curva = reinversion.simular_cartera(
        precios=precios,
        pesos_por_rebalanceo={fecha0: {"A": 1.0}, fecha_rebal2: {"A": 1.0}},
        dividendos=dividendos,
        fecha_inicio=fecha0,
        fecha_fin=precios.index[-1],
        modo_reinversion="efectivo",
        capital_inicial=100_000.0,
        friccion_por_lado=0.0,
    )
    fila_rebal2 = curva.loc[curva["date"] == fecha_rebal2].iloc[0]
    # Tras el 2do rebalanceo, el efectivo acumulado se reinvierte -> efectivo vuelve a 0.
    assert fila_rebal2["efectivo"] == pytest.approx(0.0, abs=1e-6)
    assert fila_rebal2["equity"] == pytest.approx(fila_rebal2["valor_posiciones"], rel=1e-6)


def test_simbolo_sin_precio_en_fecha_rebalanceo_se_excluye_y_renormaliza():
    idx = pd.bdate_range("2020-01-01", periods=10)
    precios = pd.DataFrame({"A": 10.0, "B": np.nan}, index=idx)
    fecha0 = idx[0]
    curva = reinversion.simular_cartera(
        precios=precios,
        pesos_por_rebalanceo={fecha0: {"A": 0.5, "B": 0.5}},
        dividendos=_sin_dividendos(["A", "B"]),
        fecha_inicio=fecha0,
        fecha_fin=idx[-1],
        modo_reinversion="total",
        capital_inicial=100_000.0,
        friccion_por_lado=0.0,
    )
    fila0 = curva.loc[curva["date"] == fecha0].iloc[0]
    # B no tiene precio -> todo el capital termina en A.
    assert fila0["equity"] == pytest.approx(100_000.0, rel=1e-6)
    assert fila0["n_holdings"] == 1


def test_sin_holdings_nunca_divide_por_cero_al_calcular_equity():
    precios = _precios_constantes(["A"], 10.0, dias=5)
    curva = reinversion.simular_cartera(
        precios=precios,
        pesos_por_rebalanceo={precios.index[0]: {}},
        dividendos=_sin_dividendos(["A"]),
        fecha_inicio=precios.index[0],
        fecha_fin=precios.index[-1],
        modo_reinversion="total",
        capital_inicial=100_000.0,
    )
    assert not curva["equity"].isna().any()
    assert (curva["equity"] == 100_000.0).all()


def test_precio_faltante_mid_holding_usa_forward_fill():
    idx = pd.bdate_range("2020-01-01", periods=6)
    precios = pd.DataFrame({"A": [10.0, 10.0, np.nan, 10.0, 11.0, 11.0]}, index=idx)
    fecha0 = idx[0]
    curva = reinversion.simular_cartera(
        precios=precios,
        pesos_por_rebalanceo={fecha0: {"A": 1.0}},
        dividendos=_sin_dividendos(["A"]),
        fecha_inicio=fecha0,
        fecha_fin=idx[-1],
        modo_reinversion="total",
        capital_inicial=100_000.0,
        friccion_por_lado=0.0,
    )
    assert not curva["equity"].isna().any()
    # El hueco (índice 2) debe valuarse con el último precio disponible (10.0),
    # no con NaN ni con el precio futuro.
    fila_hueco = curva.loc[curva["date"] == idx[2]].iloc[0]
    assert fila_hueco["equity"] == pytest.approx(100_000.0, rel=1e-6)
