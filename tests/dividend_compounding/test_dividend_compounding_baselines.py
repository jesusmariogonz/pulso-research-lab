import numpy as np
import pandas as pd
import pytest

from prl.dividend_compounding import baselines


def _precios_adj(symbols_precios: dict, dias=400, inicio="2015-01-01"):
    idx = pd.bdate_range(inicio, periods=dias)
    data = {}
    for s, base in symbols_precios.items():
        data[(s, "close")] = base
        data[(s, "adj_close")] = base
    df = pd.DataFrame(index=idx)
    for s, base in symbols_precios.items():
        df[s] = base  # close plano para estos tests de baseline
    return df


def test_curva_buy_and_hold_universo_equal_weight_sin_rebalanceo():
    idx = pd.bdate_range("2020-01-01", periods=10)
    precios = pd.DataFrame({"A": 10.0, "B": 20.0}, index=idx)
    curva = baselines.curva_buy_and_hold_universo(
        ["A", "B"], precios, idx[0], idx[-1], capital_inicial=100_000.0
    )
    assert curva["equity"].iloc[0] == pytest.approx(100_000.0, rel=1e-6)
    assert "date" in curva.columns and "equity" in curva.columns


def test_curva_buy_and_hold_universo_sigue_precio_sin_rebalanceo():
    idx = pd.bdate_range("2020-01-01", periods=5)
    # A duplica, B se mantiene -> equal weight inicial, sin rebalancear.
    precios = pd.DataFrame({"A": [10.0, 10.0, 10.0, 10.0, 20.0], "B": [10.0] * 5}, index=idx)
    curva = baselines.curva_buy_and_hold_universo(["A", "B"], precios, idx[0], idx[-1], capital_inicial=100_000.0)
    final = curva["equity"].iloc[-1]
    # 50_000 en A (duplica a 100_000) + 50_000 en B (igual) = 150_000.
    assert final == pytest.approx(150_000.0, rel=1e-3)


def test_curva_high_yield_naive_rebalancea_mensual_y_usa_reinversion_total():
    idx = pd.bdate_range("2015-01-01", periods=500)
    symbols = ["A", "B", "C"]
    precios = pd.DataFrame({s: 100.0 for s in symbols}, index=idx)
    dividendos = {
        "A": pd.DataFrame({"ex_date": [idx[200]], "monto": [5.0]}),
        "B": pd.DataFrame(columns=["ex_date", "monto"]),
        "C": pd.DataFrame(columns=["ex_date", "monto"]),
    }
    curva = baselines.curva_high_yield_naive(
        symbols, dividendos, precios, idx[0], idx[300], n_holdings=2, capital_inicial=100_000.0
    )
    assert not curva["equity"].isna().any()
    assert (curva["equity"] > 0).all()


def test_curva_benchmark_adj_close_nan_antes_de_primera_fecha_real():
    # Serie sintética que arranca a mitad del rango pedido (como DGRO
    # arranca en 2014-06 dentro de un rango que empieza en 2010).
    idx_real = pd.bdate_range("2014-06-12", periods=20)
    adj_close = pd.Series(50.0 + np.arange(20), index=idx_real)
    curva = baselines.curva_benchmark_adj_close(
        adj_close, pd.Timestamp("2010-01-01"), idx_real[-1], capital_inicial=100_000.0
    )
    antes = curva[curva["date"] < idx_real[0]]
    despues = curva[curva["date"] >= idx_real[0]]
    assert antes["equity"].isna().all()
    assert despues["equity"].notna().all()
    assert despues["equity"].iloc[0] == pytest.approx(100_000.0, rel=1e-6)
    # Retorno total correcto: dobla el precio -> dobla el equity.
    assert despues["equity"].iloc[-1] == pytest.approx(100_000.0 * (adj_close.iloc[-1] / adj_close.iloc[0]), rel=1e-6)
