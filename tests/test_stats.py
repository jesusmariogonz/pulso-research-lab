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


def test_bootstrap_bloques_forma_y_tamano_bloque_invalido():
    rng = np.random.default_rng(0)
    retornos = pd.DataFrame(rng.normal(0, 0.01, (40, 2)))
    salida = stats.bootstrap_bloques(retornos, tamano_bloque=5, n_replicas=10, seed=1)
    assert salida.shape == (10, 40, 2)
    with pytest.raises(ValueError):
        stats.bootstrap_bloques(retornos, tamano_bloque=0, n_replicas=10, seed=1)
    with pytest.raises(ValueError):
        stats.bootstrap_bloques(retornos, tamano_bloque=50, n_replicas=10, seed=1)


def test_bootstrap_bloques_reproducible_con_misma_seed():
    rng = np.random.default_rng(0)
    retornos = pd.DataFrame(rng.normal(0, 0.01, (30, 1)))
    a = stats.bootstrap_bloques(retornos, tamano_bloque=5, n_replicas=5, seed=42)
    b = stats.bootstrap_bloques(retornos, tamano_bloque=5, n_replicas=5, seed=42)
    np.testing.assert_array_equal(a, b)


def test_placebo_aleatorio_tamano_y_errores():
    pool = pd.Series(np.arange(100, dtype=float))
    placebos = stats.placebo_aleatorio(pool, n_senales=10, n_placebos=50, seed=0)
    assert placebos.shape == (50,)
    with pytest.raises(ValueError):
        stats.placebo_aleatorio(pool, n_senales=0, n_placebos=50)
    with pytest.raises(ValueError):
        stats.placebo_aleatorio(pool, n_senales=1000, n_placebos=50)
    assert stats.placebo_aleatorio(pool, n_senales=10, n_placebos=0, seed=0).shape == (0,)


def test_percentil_real_vs_placebo():
    placebos = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    assert stats.percentil_real_vs_placebo(3.0, placebos) == pytest.approx(0.6)
    assert stats.percentil_real_vs_placebo(10.0, placebos) == pytest.approx(1.0)
    assert math.isnan(stats.percentil_real_vs_placebo(1.0, np.array([])))
