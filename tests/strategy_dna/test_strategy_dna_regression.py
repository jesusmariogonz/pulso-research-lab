import numpy as np
import pytest
from prl.strategy_dna.regression import ols_hac, linear_combination


def _data(n=200, seed=1):
    r = np.random.default_rng(seed)
    X = r.normal(size=(n, 2))
    u = r.normal(size=n)
    y = 0.5 + X @ np.array([1.5, -0.7]) + u
    return y, X


def test_coef_matches_lstsq():
    y, X = _data()
    res = ols_hac(y, X, lags=3)
    Z = np.column_stack([np.ones(len(y)), X])
    assert np.allclose(res["coef"], np.linalg.lstsq(Z, y, rcond=None)[0])
    assert res["nobs"] == len(y) and res["coef"].shape == (3,)


def test_lags0_equals_white_hc0():
    y, X = _data()
    res = ols_hac(y, X, lags=0)
    Z = np.column_stack([np.ones(len(y)), X])
    b = np.linalg.solve(Z.T @ Z, Z.T @ y)
    u = y - Z @ b
    bread = np.linalg.inv(Z.T @ Z)
    meat = (Z * u[:, None]).T @ (Z * u[:, None])
    assert np.allclose(res["cov"], bread @ meat @ bread)
    assert np.allclose(res["se"], np.sqrt(np.diag(bread @ meat @ bread)))


def test_newey_west_bartlett_matches_manual_loop():
    y, X = _data(60, 2)
    L = 2
    res = ols_hac(y, X, lags=L)
    Z = np.column_stack([np.ones(len(y)), X])
    b = np.linalg.solve(Z.T @ Z, Z.T @ y)
    u = y - Z @ b
    g = Z * u[:, None]
    S = g.T @ g
    for l in range(1, L + 1):
        G = sum(np.outer(g[t], g[t - l]) for t in range(l, len(y)))
        S = S + (1 - l / (L + 1)) * (G + G.T)
    bread = np.linalg.inv(Z.T @ Z)
    assert np.allclose(res["cov"], bread @ S @ bread)


def test_t_and_p_consistent_and_strong_effect_significant():
    y, X = _data(400, 3)
    res = ols_hac(y, X, lags=5)
    assert np.allclose(res["t"], res["coef"] / res["se"])
    assert res["p"][1] < 1e-6 and res["p"][2] < 1e-6
    assert np.all((res["p"] >= 0) & (res["p"] <= 1))


def test_no_const():
    y, X = _data()
    res = ols_hac(y, X, lags=2, add_const=False)
    assert res["coef"].shape == (2,)
    assert np.allclose(res["coef"], np.linalg.lstsq(X, y, rcond=None)[0])


def test_linear_combination():
    y, X = _data()
    res = ols_hac(y, X, lags=2)
    w = np.array([0.0, 1.0, 1.0])
    lc = linear_combination(res, w)
    assert np.isclose(lc["value"], res["coef"][1] + res["coef"][2])
    assert np.isclose(lc["se"], np.sqrt(w @ res["cov"] @ w))
    assert np.isclose(lc["t"], lc["value"] / lc["se"])


def test_invalid_inputs_raise():
    y, X = _data(50)
    y2 = y.copy(); y2[3] = np.nan
    with pytest.raises(ValueError):
        ols_hac(y2, X)
    with pytest.raises(ValueError):
        ols_hac(y[:2], X[:2])
    with pytest.raises(ValueError):
        ols_hac(y[:10], X)
