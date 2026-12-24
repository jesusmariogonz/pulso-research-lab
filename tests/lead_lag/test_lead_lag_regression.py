from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from prl.lead_lag import regression


def _fechas(n: int, start: str = "2010-01-04") -> pd.DatetimeIndex:
    return pd.bdate_range(start, periods=n)


def test_retorno_trailing_valores_a_mano():
    fechas = _fechas(10)
    precio = pd.Series([100, 101, 102, 103, 104, 105, 106, 107, 108, 109], index=fechas, dtype=float)
    out = regression.retorno_trailing(precio, 2)
    assert out.iloc[:2].isna().all()
    assert out.iloc[2] == pytest.approx(102 / 100 - 1)
    assert out.iloc[9] == pytest.approx(109 / 107 - 1)


def test_retorno_trailing_ventana_invalida():
    precio = pd.Series([1.0, 2.0], index=_fechas(2))
    with pytest.raises(ValueError):
        regression.retorno_trailing(precio, 0)
    with pytest.raises(ValueError):
        regression.retorno_trailing(precio, -1)


def test_retorno_forward_valores_a_mano():
    fechas = _fechas(5)
    precio = pd.Series([100, 110, 121, 100, 90], index=fechas, dtype=float)
    out = regression.retorno_forward(precio)
    assert out.iloc[0] == pytest.approx(110 / 100 - 1)
    assert out.iloc[1] == pytest.approx(121 / 110 - 1)
    assert out.iloc[3] == pytest.approx(90 / 100 - 1)
    assert pd.isna(out.iloc[4])  # último día: no hay "t+1"


def test_regresion_lead_lag_recupera_b1_conocido_por_construccion():
    rng = np.random.default_rng(0)
    n = 500
    fechas = _fechas(n)
    trail_lider = pd.Series(rng.normal(0, 0.02, n), index=fechas)
    trail_seguidor = pd.Series(rng.normal(0, 0.02, n), index=fechas)
    b1_real, b2_real, alpha_real = 0.8, 0.1, 0.0005
    ruido = rng.normal(0, 0.001, n)
    fwd = pd.Series(alpha_real + b1_real * trail_lider.to_numpy() + b2_real * trail_seguidor.to_numpy() + ruido, index=fechas)

    resultado = regression.regresion_lead_lag(trail_lider, trail_seguidor, fwd)
    assert resultado["n_obs"] == n
    assert resultado["b1"] == pytest.approx(b1_real, abs=0.05)
    assert resultado["b2"] == pytest.approx(b2_real, abs=0.05)
    assert resultado["significativo_p05"] is True
    assert resultado["pvalue_b1"] < 0.05


def test_regresion_lead_lag_sin_relacion_no_es_significativo():
    rng = np.random.default_rng(1)
    n = 500
    fechas = _fechas(n)
    trail_lider = pd.Series(rng.normal(0, 0.02, n), index=fechas)
    trail_seguidor = pd.Series(rng.normal(0, 0.02, n), index=fechas)
    fwd = pd.Series(rng.normal(0, 0.02, n), index=fechas)  # sin relación con nada

    resultado = regression.regresion_lead_lag(trail_lider, trail_seguidor, fwd)
    assert resultado["significativo_p05"] is False
    assert resultado["pvalue_b1"] >= 0.05


def test_regresion_lead_lag_descarta_nan_antes_de_ajustar():
    fechas = _fechas(40)
    trail_lider = pd.Series(np.linspace(-0.05, 0.05, 40), index=fechas)
    trail_seguidor = pd.Series(np.linspace(-0.02, 0.02, 40), index=fechas)
    fwd = pd.Series(np.linspace(-0.01, 0.01, 40), index=fechas)
    trail_lider.iloc[:15] = np.nan  # deja justo 25 filas válidas

    with pytest.raises(ValueError, match="30 observaciones"):
        regression.regresion_lead_lag(trail_lider, trail_seguidor, fwd)


def test_regresion_lead_lag_minimo_30_observaciones():
    fechas = _fechas(29)
    serie = pd.Series(np.linspace(-0.01, 0.01, 29), index=fechas)
    with pytest.raises(ValueError, match="30 observaciones"):
        regression.regresion_lead_lag(serie, serie, serie)


def test_regresion_lead_lag_disenio_singular():
    fechas = _fechas(40)
    constante = pd.Series(0.01, index=fechas)  # retorno trailing constante -> columna sin varianza
    fwd = pd.Series(np.linspace(-0.01, 0.01, 40), index=fechas)
    with pytest.raises(ValueError):
        regression.regresion_lead_lag(constante, constante, fwd)
