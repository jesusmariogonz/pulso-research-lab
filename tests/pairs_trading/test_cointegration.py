from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from prl.pairs_trading.cointegration import engle_granger_test, hedge_ratio_ols, spread


def _fechas(n: int) -> pd.DatetimeIndex:
    return pd.bdate_range("2015-01-01", periods=n)


def test_engle_granger_detecta_cointegracion_en_serie_sintetica_cointegrada():
    rng = np.random.default_rng(0)
    n = 500
    fechas = _fechas(n)
    # B es un random walk; A = 2*B + ruido estacionario -> cointegrados por construcción.
    ruido_b = rng.normal(0, 1, n)
    b = pd.Series(100 + np.cumsum(ruido_b), index=fechas)
    ruido_estacionario = rng.normal(0, 0.5, n)
    a = pd.Series(10 + 2.0 * b.to_numpy() + ruido_estacionario, index=fechas)

    resultado = engle_granger_test(a, b)

    assert resultado["pvalue"] < 0.05
    assert resultado["cointegrado_p05"] is True
    assert resultado["n_obs"] == n
    assert set(resultado["crit_values"]) == {"1%", "5%", "10%"}


def test_engle_granger_no_detecta_cointegracion_en_dos_random_walks_independientes():
    rng = np.random.default_rng(1)
    n = 500
    fechas = _fechas(n)
    a = pd.Series(100 + np.cumsum(rng.normal(0, 1, n)), index=fechas)
    b = pd.Series(100 + np.cumsum(rng.normal(0, 1, n)), index=fechas)

    resultado = engle_granger_test(a, b)

    assert resultado["pvalue"] > 0.05
    assert resultado["cointegrado_p05"] is False


def test_engle_granger_alinea_por_indice_comun():
    rng = np.random.default_rng(2)
    n = 300
    fechas = _fechas(n)
    b = pd.Series(100 + np.cumsum(rng.normal(0, 1, n)), index=fechas)
    a = pd.Series(10 + 1.5 * b.to_numpy() + rng.normal(0, 0.3, n), index=fechas)

    # Desalinear: recortar `a` a la segunda mitad de fechas.
    a_recortada = a.iloc[150:]
    resultado = engle_granger_test(a_recortada, b)
    assert resultado["n_obs"] == 150


def test_engle_granger_requiere_al_menos_20_observaciones_comunes():
    fechas = _fechas(10)
    a = pd.Series(np.arange(10, dtype=float), index=fechas)
    b = pd.Series(np.arange(10, dtype=float), index=fechas)
    with pytest.raises(ValueError):
        engle_granger_test(a, b)


def test_hedge_ratio_ols_recupera_coeficientes_conocidos():
    rng = np.random.default_rng(3)
    n = 200
    fechas = _fechas(n)
    b = pd.Series(50 + np.cumsum(rng.normal(0, 0.5, n)), index=fechas)
    alpha_real, beta_real = 5.0, 1.8
    a = pd.Series(alpha_real + beta_real * b.to_numpy(), index=fechas)  # sin ruido

    resultado = hedge_ratio_ols(a, b)

    assert resultado["alpha"] == pytest.approx(alpha_real, abs=1e-6)
    assert resultado["beta"] == pytest.approx(beta_real, abs=1e-6)
    assert resultado["n_obs"] == n
    assert resultado["residual_std"] == pytest.approx(0.0, abs=1e-6)


def test_hedge_ratio_ols_alinea_por_indice_comun():
    fechas_a = _fechas(100)
    fechas_b = _fechas(100)[10:]
    a = pd.Series(np.arange(100, dtype=float), index=fechas_a)
    b = pd.Series(np.arange(90, dtype=float), index=fechas_b)
    resultado = hedge_ratio_ols(a, b)
    assert resultado["n_obs"] == 90


def test_hedge_ratio_ols_requiere_al_menos_2_observaciones():
    fechas = _fechas(1)
    a = pd.Series([1.0], index=fechas)
    b = pd.Series([2.0], index=fechas)
    with pytest.raises(ValueError):
        hedge_ratio_ols(a, b)


def test_spread_se_calcula_con_alpha_beta_dados():
    fechas = _fechas(5)
    a = pd.Series([10.0, 11.0, 12.0, 13.0, 14.0], index=fechas)
    b = pd.Series([1.0, 1.0, 2.0, 2.0, 3.0], index=fechas)
    resultado = spread(a, b, alpha=1.0, beta=2.0)
    esperado = pd.Series([10.0 - (1.0 + 2.0 * 1.0), 11.0 - (1.0 + 2.0 * 1.0),
                           12.0 - (1.0 + 2.0 * 2.0), 13.0 - (1.0 + 2.0 * 2.0),
                           14.0 - (1.0 + 2.0 * 3.0)], index=fechas, name="spread")
    pd.testing.assert_series_equal(resultado, esperado)


def test_spread_alinea_por_indice_comun():
    fechas_a = _fechas(10)
    fechas_b = _fechas(10)[3:]
    a = pd.Series(np.arange(10, dtype=float), index=fechas_a)
    b = pd.Series(np.zeros(7), index=fechas_b)
    resultado = spread(a, b, alpha=0.0, beta=0.0)
    assert len(resultado) == 7
    assert resultado.index.equals(fechas_b)
