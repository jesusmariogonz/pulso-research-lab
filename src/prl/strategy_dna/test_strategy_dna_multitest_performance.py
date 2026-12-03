import numpy as np
import pytest
from prl.strategy_dna.multitest import holm, benjamini_hochberg
from prl.strategy_dna import performance as pf


def test_holm_known_values():
    p = [0.01, 0.04, 0.03, 0.005]
    # orden: .005(x4)=.02, .01(x3)=.03, .03(x2)=.06, .04(x1)=.04 -> monótono: .06
    assert np.allclose(holm(p), [0.03, 0.06, 0.06, 0.02])


def test_holm_caps_at_one_and_rejects_nan():
    assert holm([0.6, 0.7])[1] == 1.0
    with pytest.raises(ValueError):
        holm([0.1, np.nan])


def test_bh_known_values():
    q = benjamini_hochberg([0.01, 0.04, 0.03, 0.005])
    assert np.allclose(q, [0.02, 0.04, 0.04, 0.02])


def test_performance_basics():
    r = np.array([0.1, -0.1, 0.1])
    assert np.isclose(pf.max_drawdown(r), -0.1)
    assert np.isclose(pf.ann_return(np.full(252, 0.001)), 1.001 ** 252 - 1)
    assert np.isclose(pf.sharpe(np.array([0.01, 0.03]), 0.0), (0.02 / np.std([0.01, 0.03], ddof=1)) * np.sqrt(252))
    assert np.isnan(pf.sharpe(np.zeros(5)))
    assert pf.sortino(np.array([0.01, 0.02, 0.03])) != pf.sortino(np.array([0.01, 0.02, -0.03]))
    assert np.isclose(pf.calmar(r), pf.ann_return(r) / 0.1)
