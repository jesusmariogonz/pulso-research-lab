import numpy as np
import pandas as pd
import pytest
from prl.strategy_dna.entry_features import (FEATURES, feature_frame, percentile_rank, has_history,
                                            entry_percentiles, entry_clusters)


def _close(n=700, seed=0):
    r = np.random.default_rng(seed)
    idx = pd.bdate_range("2021-01-04", periods=n)
    return pd.Series(100 * np.exp(np.cumsum(r.normal(0, 0.01, n))), index=idx)


def test_features_definitions():
    c = _close()
    f = feature_frame(c)
    assert tuple(f.columns) == FEATURES and f.index.equals(c.index)
    t = 400
    v = c.values
    assert np.isclose(f["r21"].iloc[t], v[t] / v[t - 21] - 1)
    assert np.isclose(f["r63"].iloc[t], v[t] / v[t - 63] - 1)
    assert np.isclose(f["r252m21"].iloc[t], v[t - 21] / v[t - 252] - 1)
    assert np.isclose(f["dist52wHigh"].iloc[t], v[t] / v[t - 251:t + 1].max() - 1)
    assert np.isclose(f["distSMA200"].iloc[t], v[t] / v[t - 199:t + 1].mean() - 1)
    rets = v[t - 59:t + 1] / v[t - 60:t] - 1
    assert np.isclose(f["vol60"].iloc[t], rets.std(ddof=1))


def test_features_nan_without_history():
    f = feature_frame(_close())
    assert np.isnan(f["r21"].iloc[20]) and not np.isnan(f["r21"].iloc[21])
    assert np.isnan(f["r252m21"].iloc[251]) and not np.isnan(f["r252m21"].iloc[252])
    assert np.isnan(f["distSMA200"].iloc[198]) and not np.isnan(f["distSMA200"].iloc[199])
    assert np.isnan(f["vol60"].iloc[59]) and not np.isnan(f["vol60"].iloc[60])


def test_features_do_not_look_ahead():
    c = _close()
    f1 = feature_frame(c)
    c2 = c.copy(); c2.iloc[500:] *= 3.0
    f2 = feature_frame(c2)
    assert f1.iloc[:500].equals(f2.iloc[:500]) or np.allclose(f1.iloc[:500].values, f2.iloc[:500].values, equal_nan=True)


def test_percentile_rank_values():
    s = pd.Series(np.arange(10.0), index=pd.bdate_range("2022-01-03", periods=10))
    assert np.isclose(percentile_rank(s, s.index[9], window=10), (9 + 0.5) / 10)
    assert np.isclose(percentile_rank(s, s.index[0], window=1), 0.5)
    s2 = pd.Series([1.0, 1.0, 1.0, 1.0], index=pd.bdate_range("2022-01-03", periods=4))
    assert np.isclose(percentile_rank(s2, s2.index[3], window=4), 0.5)
    assert np.isnan(percentile_rank(s, s.index[3], window=10))


def test_input_validation():
    c = _close(50)
    with pytest.raises(ValueError):
        feature_frame(c.iloc[::-1])
    with pytest.raises(ValueError):
        feature_frame(pd.concat([c, c.iloc[:1]]))


def test_entry_percentiles_use_previous_day_only():
    c = _close()
    d = c.index[600]
    base = entry_percentiles(c, d)
    c2 = c.copy(); c2.iloc[600:] *= 10.0       # cambia desde la fecha de entrada en adelante
    assert base == entry_percentiles(c2, d)
    c3 = c.copy(); c3.iloc[599] *= 1.5           # cambia el día previo: sí debe cambiar algo
    assert base != entry_percentiles(c3, d)
    assert set(base) == set(FEATURES) and all(0.0 <= v <= 1.0 for v in base.values())


def test_entry_percentiles_nan_when_short_history():
    c = _close()
    out = entry_percentiles(c, c.index[300])
    assert np.isnan(out["r252m21"]) or np.isnan(out["dist52wHigh"])


def test_has_history_strictly_before():
    c = _close()
    assert has_history(c, c.index[504])
    assert not has_history(c, c.index[503])


def test_entry_clusters():
    e = pd.DataFrame({
        "subject": ["a"] * 5 + ["b"],
        "instrument": ["X"] * 5 + ["X"],
        "side": ["long"] * 6,
        "date": pd.to_datetime(["2026-01-01", "2026-01-04", "2026-01-06", "2026-01-07", "2026-02-01", "2026-01-02"]),
    })
    out = entry_clusters(e, gap_days=5)
    a = out[out.subject == "a"].reset_index(drop=True)
    assert list(a["date"]) == list(pd.to_datetime(["2026-01-01", "2026-01-07", "2026-02-01"]))
    assert list(a["n_entries"]) == [3, 1, 1]
    assert len(out[out.subject == "b"]) == 1
    assert set(out.columns) >= {"subject", "instrument", "side", "date", "n_entries"}
