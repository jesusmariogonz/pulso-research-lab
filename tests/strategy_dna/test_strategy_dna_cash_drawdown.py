import numpy as np
import pandas as pd
from prl.strategy_dna.cash_drawdown import equity_curve, drawdown, active_cash_change, forward_sum, episodes


def _s(vals, start="2026-01-01"):
    return pd.Series(vals, index=pd.date_range(start, periods=len(vals), freq="D"), dtype=float)


def test_equity_and_drawdown():
    g = _s([0.1, -0.1, 0.05])
    assert np.allclose(equity_curve(g).values, [1.1, 0.99, 1.0395])
    assert np.allclose(drawdown(g).values, [0.0, -0.1, 1.0395 / 1.1 - 1])


def test_active_cash_change():
    c = _s([0.20, 0.20, 0.25])
    g = _s([0.0, 0.10, 0.0])
    a = active_cash_change(c, g)
    assert np.isnan(a.iloc[0])
    assert np.isclose(a.iloc[1], 0.20 - 0.20 / 1.10)
    assert np.isclose(a.iloc[2], 0.25 - 0.20 / 1.0)


def test_active_cash_change_gap_gives_nan_and_common_dates():
    c = _s([0.2, 0.2, 0.2, 0.2])
    g = _s([0.0, 0.0, 0.0, 0.0])
    c = c.drop(c.index[1])                       # hueco de calendario
    a = active_cash_change(c, g)
    assert list(a.index) == list(c.index)
    assert np.isnan(a.iloc[1])                   # 2026-01-03 vs previa 2026-01-01
    assert not np.isnan(a.iloc[2])


def test_forward_sum():
    a = _s([np.nan, 1.0, 2.0, 3.0, 4.0, 5.0])
    f = forward_sum(a, h=2)
    assert np.isclose(f.iloc[0], 3.0) and np.isclose(f.iloc[1], 5.0) and np.isclose(f.iloc[3], 9.0)
    assert np.isnan(f.iloc[4]) and np.isnan(f.iloc[5])
    b = _s([1.0, 2.0, np.nan, 4.0, 5.0])
    fb = forward_sum(b, h=2)
    assert np.isnan(fb.iloc[0]) and np.isnan(fb.iloc[1]) and np.isclose(fb.iloc[2], 9.0)


def test_forward_sum_requires_consecutive_days():
    a = _s([1.0, 1.0, 1.0, 1.0, 1.0])
    a = a.drop(a.index[2])
    f = forward_sum(a, h=2)
    assert np.isnan(f.iloc[0]) and np.isnan(f.iloc[1])


def test_episodes():
    dd = _s([0.0, -0.05, -0.11, -0.2, -0.06, -0.04, -0.12, -0.3])
    ep = episodes(dd)
    assert len(ep) == 2
    assert ep[0] == (dd.index[2], dd.index[5])
    assert ep[1] == (dd.index[6], None)


def test_episodes_none_when_shallow():
    assert episodes(_s([0.0, -0.09, -0.099, -0.02])) == []
