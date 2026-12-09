import math

import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm

from prl import stats


def test_deflated_sharpe_ratio_n_trials_1_y_monotonia():
    rng = np.random.default_rng(0)
    returns = pd.Series(rng.normal(0.001, 0.01, 60))

    n = len(returns)
    mu = returns.mean()
    sd = returns.std(ddof=1)
    sr = mu / sd
    g3 = returns.skew()
    g4 = returns.kurt() + 3.0
    sr_std = math.sqrt((1.0 - g3 * sr + (g4 - 1.0) / 4.0 * sr**2) / (n - 1))
    esperado = float(norm.cdf(sr / sr_std))

    dsr_1 = stats.deflated_sharpe_ratio(returns, n_trials=1)
    assert dsr_1 == pytest.approx(esperado, abs=1e-9)

    dsr_grande = stats.deflated_sharpe_ratio(returns, n_trials=140)
    assert dsr_grande <= dsr_1


def test_deflated_sharpe_ratio_pocas_observaciones_da_nan():
    assert math.isnan(stats.deflated_sharpe_ratio(pd.Series([0.01]), n_trials=1))
    assert math.isnan(stats.deflated_sharpe_ratio(pd.Series([], dtype=float), n_trials=1))


def test_deflated_sharpe_ratio_desviacion_cero_da_nan():
    assert math.isnan(stats.deflated_sharpe_ratio(pd.Series([0.01, 0.01, 0.01]), n_trials=1))


def test_deflated_sharpe_ratio_ignora_nan():
    rng = np.random.default_rng(1)
    base = pd.Series(rng.normal(0.001, 0.01, 60))
    con_nan = pd.concat([base, pd.Series([float("nan")] * 5)], ignore_index=True)
    assert stats.deflated_sharpe_ratio(con_nan, n_trials=1) == pytest.approx(
        stats.deflated_sharpe_ratio(base, n_trials=1), abs=1e-9
    )
