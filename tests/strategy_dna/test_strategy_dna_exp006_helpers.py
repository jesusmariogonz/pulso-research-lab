import numpy as np
import pandas as pd
from prl.strategy_dna import exp006 as X


def _F(n=400, seed=0):
    r = np.random.default_rng(seed)
    idx = pd.bdate_range("2022-01-03", periods=n)
    spy = pd.Series(100 * np.exp(np.cumsum(r.normal(0, 0.01, n))), index=idx)
    d = pd.DataFrame({"SPY": spy, "IWM": spy * 1.0, "VLUE": spy * 1.0, "MTUM": spy * 1.0, "QUAL": spy * 1.0, "USMV": spy * 1.0, "EFA": spy * 1.0, "QQQ": spy * 1.0,
                      "DTB3": 4.0, "VIX": 20.0})
    return d


def test_regimes_use_previous_day_only():
    F = _F()
    rg = X.regimes(F)
    F2 = F.copy(); F2.iloc[300:, :8] *= 5.0       # cambia desde el día 300
    rg2 = X.regimes(F2)
    a, b = rg.iloc[:301], rg2.iloc[:301]           # el día 300 usa solo hasta el 299
    pd.testing.assert_frame_equal(a, b)


def test_factor_frame_lags_and_rf_shift():
    F = _F(50)
    ff = X.factor_frame(F)
    assert np.isclose(ff["rf"].iloc[5], 4.0 / 100 / 252)
    assert np.isnan(ff["rf"].iloc[0])
    assert np.isclose(ff["MKT_lag"].iloc[5], ff["MKT"].iloc[4])
    assert np.allclose(ff["SIZE"].dropna(), 0.0)    # IWM == SPY en esta serie sintética
