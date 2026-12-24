import pandas as pd
import pytest

from prl.overnight_alpha.baselines import (
    baseline_cash,
    baseline_intradia_noche,
    baseline_momentum_tradicional_noche,
    baseline_spy_buy_hold,
)


def test_baseline_spy_buy_hold_es_pct_change():
    idx = pd.bdate_range("2020-01-01", periods=5)
    spy = pd.Series([100.0, 101.0, 99.0, 99.0, 102.0], index=idx)
    out = baseline_spy_buy_hold(spy)
    pd.testing.assert_series_equal(out, spy.pct_change(), check_names=False)


def test_baseline_cash_es_cero_en_todo_el_calendario():
    idx = pd.bdate_range("2020-01-01", periods=7)
    out = baseline_cash(idx)
    assert len(out) == 7
    assert (out == 0.0).all()
    assert list(out.index) == list(idx)


def test_baseline_momentum_tradicional_noche_llama_a_portfolio(monkeypatch):
    import prl.overnight_alpha.baselines as baselines_mod

    llamadas = []

    def fake(long, short, retorno_fwd, direccion, costo_por_lado=0.001):
        llamadas.append((long, short, retorno_fwd, direccion, costo_por_lado))
        return 0.1234

    monkeypatch.setattr(baselines_mod, "retorno_variante_noche", fake)

    long = pd.Index(["A"])
    short = pd.Index(["B"])
    retorno_fwd = pd.Series([0.01, -0.02], index=["A", "B"])
    out = baseline_momentum_tradicional_noche(long, short, retorno_fwd, "long_short", costo_por_lado=0.002)

    assert out == 0.1234
    assert len(llamadas) == 1
    args = llamadas[0]
    assert list(args[0]) == list(long)
    assert list(args[1]) == list(short)
    pd.testing.assert_series_equal(args[2], retorno_fwd)
    assert args[3] == "long_short"
    assert args[4] == 0.002


def test_baseline_intradia_noche_llama_a_portfolio(monkeypatch):
    import prl.overnight_alpha.baselines as baselines_mod

    llamadas = []

    def fake(long, short, retorno_fwd, direccion, costo_por_lado=0.001):
        llamadas.append((long, short, retorno_fwd, direccion, costo_por_lado))
        return -0.05

    monkeypatch.setattr(baselines_mod, "retorno_variante_noche", fake)

    long = pd.Index(["A", "C"])
    short = pd.Index([])
    retorno_intradia_fwd = pd.Series([0.02, 0.0, -0.01], index=["A", "B", "C"])
    out = baseline_intradia_noche(long, short, retorno_intradia_fwd, "long_only", costo_por_lado=0.001)

    assert out == -0.05
    assert len(llamadas) == 1
    args = llamadas[0]
    pd.testing.assert_series_equal(args[2], retorno_intradia_fwd)
    assert args[3] == "long_only"
