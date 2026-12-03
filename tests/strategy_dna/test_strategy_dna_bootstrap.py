import numpy as np
import pytest
from prl.strategy_dna.bootstrap import block_indices, bootstrap_slope, cluster_bootstrap_mean


def test_block_indices_shape_and_contiguity():
    rng = np.random.default_rng(0)
    idx = block_indices(100, 7, rng)
    assert len(idx) == 100 and idx.min() >= 0 and idx.max() <= 99
    for i in range(1, 100):
        if i % 7 != 0:
            assert idx[i] - idx[i - 1] == 1


def test_block_indices_block1_and_errors():
    idx = block_indices(50, 1, np.random.default_rng(1))
    assert len(idx) == 50
    with pytest.raises(ValueError):
        block_indices(10, 0, np.random.default_rng(1))
    with pytest.raises(ValueError):
        block_indices(10, 11, np.random.default_rng(1))


def test_slope_strong_negative_relation():
    r = np.random.default_rng(5)
    x = r.normal(size=300)
    y = -2.0 * x + 0.1 * r.normal(size=300)
    out = bootstrap_slope(x, y, block=10, B=500, seed=1)
    assert abs(out["beta"] + 2.0) < 0.05
    assert out["ci"][1] < 0 and out["p"] < 0.01 and out["n"] == 300 and out["B"] == 500


def test_slope_no_relation_not_extreme_and_deterministic():
    r = np.random.default_rng(6)
    x, y = r.normal(size=400), r.normal(size=400)
    a = bootstrap_slope(x, y, block=7, B=500, seed=3)
    b = bootstrap_slope(x, y, block=7, B=500, seed=3)
    assert a == b
    assert a["p"] > 0.001 and a["ci"][0] < a["beta"] < a["ci"][1]


def test_slope_constant_x_raises():
    with pytest.raises(ValueError):
        bootstrap_slope(np.ones(50), np.arange(50.0))
    with pytest.raises(ValueError):
        bootstrap_slope(np.arange(2.0), np.arange(2.0))


def test_cluster_mean_constant_positive():
    out = cluster_bootstrap_mean(np.full(20, 0.3), B=300, seed=1)
    assert np.isclose(out["mean"], 0.3) and np.isclose(out["ci"][0], 0.3) and np.isclose(out["ci"][1], 0.3)
    assert out["p"] == 0.0 and out["n"] == 20


def test_cluster_mean_symmetric_zero():
    v = np.array([1.0, -1.0] * 30)
    out = cluster_bootstrap_mean(v, B=1000, seed=2)
    assert abs(out["mean"]) < 1e-12 and out["p"] > 0.3 and out["ci"][0] < 0 < out["ci"][1]


def test_cluster_mean_errors_and_determinism():
    with pytest.raises(ValueError):
        cluster_bootstrap_mean(np.array([1.0]))
    with pytest.raises(ValueError):
        cluster_bootstrap_mean(np.array([1.0, np.nan]))
    v = np.random.default_rng(9).normal(size=40)
    assert cluster_bootstrap_mean(v, B=200, seed=4) == cluster_bootstrap_mean(v, B=200, seed=4)
