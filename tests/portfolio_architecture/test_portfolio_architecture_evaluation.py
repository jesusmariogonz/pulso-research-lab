from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm

from prl.portfolio_architecture.evaluation import (
    deflated_sharpe_ratio,
    etiqueta_walkforward,
)


# ---------- etiqueta_walkforward ----------

def test_etiqueta_datos_insuficientes():
    assert etiqueta_walkforward(4, 5, 30.0, True) == "INCONCLUSIVE (ventana con datos insuficientes)"


def test_etiqueta_exactamente_tres_positivas():
    assert etiqueta_walkforward(3, 5, 30.0, False) == "INCONCLUSIVE (exactamente 3/5 ventanas positivas)"


def test_etiqueta_validated():
    assert etiqueta_walkforward(4, 5, 50.0, False) == "VALIDATED"
    assert etiqueta_walkforward(5, 5, 59.9, False) == "VALIDATED"


def test_etiqueta_dominancia_de_ventana():
    assert etiqueta_walkforward(4, 5, 60.1, False) == "INCONCLUSIVE (>=4/5 positivas pero una ventana aporta más del 60% del retorno compuesto)"


def test_etiqueta_rejected():
    assert etiqueta_walkforward(2, 5, None, False) == "REJECTED"
    assert etiqueta_walkforward(0, 5, None, False) == "REJECTED"


def test_etiqueta_total_ventanas_invalido_lanza():
    with pytest.raises(ValueError):
        etiqueta_walkforward(3, 4, None, False)


def test_etiqueta_ventanas_positivas_fuera_de_rango_lanza():
    with pytest.raises(ValueError):
        etiqueta_walkforward(-1, 5, None, False)
    with pytest.raises(ValueError):
        etiqueta_walkforward(6, 5, None, False)


# ---------- deflated_sharpe_ratio ----------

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

    dsr_1 = deflated_sharpe_ratio(returns, n_trials=1)
    assert dsr_1 == pytest.approx(esperado, abs=1e-9)

    dsr_grande = deflated_sharpe_ratio(returns, n_trials=292)
    assert dsr_grande <= dsr_1
