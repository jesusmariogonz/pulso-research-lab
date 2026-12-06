from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from prl.portfolio_architecture.backtest import (
    aporte_maximo_pct,
    dividir_train_oos,
    metricas_ventana,
    ventanas_positivas,
)


def _fechas(n: int, inicio: str = "2024-01-01") -> pd.DatetimeIndex:
    return pd.date_range(inicio, periods=n, freq="D")


# ---------- dividir_train_oos ----------

def test_dividir_train_oos_basico():
    f = _fechas(10)
    retornos = pd.Series(np.arange(10) * 0.01, index=f)
    train_start, test_start, test_end = f[0], f[5], f[8]
    train, oos = dividir_train_oos(retornos, train_start, test_start, test_end)
    assert list(train.index) == list(f[0:5])
    assert list(oos.index) == list(f[5:9])


def test_dividir_train_oos_rangos_invalidos_lanzan():
    f = _fechas(5)
    retornos = pd.Series(np.arange(5) * 0.01, index=f)
    with pytest.raises(ValueError):
        dividir_train_oos(retornos, f[2], f[2], f[4])  # test_start <= train_start
    with pytest.raises(ValueError):
        dividir_train_oos(retornos, f[0], f[3], f[2])  # test_end < test_start


def test_dividir_train_oos_fuera_de_rango_devuelve_vacio():
    f = _fechas(5)
    retornos = pd.Series(np.arange(5) * 0.01, index=f)
    train, oos = dividir_train_oos(retornos, pd.Timestamp("2099-01-01"), pd.Timestamp("2099-02-01"), pd.Timestamp("2099-03-01"))
    assert len(train) == 0
    assert len(oos) == 0


# ---------- metricas_ventana ----------

def test_metricas_ventana_menos_de_dos_observaciones():
    m = metricas_ventana(pd.Series([0.01], index=_fechas(1)))
    assert m == {"retorno_pct": None, "sharpe": None, "max_dd_pct": None, "n_observaciones": 1}
    m0 = metricas_ventana(pd.Series([], dtype=float))
    assert m0["n_observaciones"] == 0
    assert m0["retorno_pct"] is None


def test_metricas_ventana_basico():
    f = _fechas(4)
    retornos = pd.Series([0.1, -0.1, 0.2], index=f[:3])
    m = metricas_ventana(retornos)
    # equity_relativo = [1.1, 0.99, 1.188]; retorno_pct = (1.188-1)*100 = 18.8
    assert m["retorno_pct"] == pytest.approx(18.8, abs=1e-3)
    media, std = retornos.mean(), retornos.std(ddof=1)
    esperado_sharpe = media / std * np.sqrt(252)
    assert m["sharpe"] == pytest.approx(esperado_sharpe, rel=1e-3)
    # peak=[1.1,1.1,1.188]; dd=[0, (1.1-0.99)/1.1, 0] -> max_dd=0.11/1.1=0.1 -> 10%
    assert m["max_dd_pct"] == pytest.approx(10.0, abs=1e-3)
    assert m["n_observaciones"] == 3


def test_metricas_ventana_sin_volatilidad_sharpe_cero():
    f = _fechas(3)
    retornos = pd.Series([0.01, 0.01], index=f[:2])
    m = metricas_ventana(retornos)
    assert m["sharpe"] == 0.0


# ---------- ventanas_positivas ----------

def test_ventanas_positivas_cuenta_solo_sharpe_mayor_a_cero():
    ventanas = [
        {"sharpe": 0.5}, {"sharpe": -0.2}, {"sharpe": None}, {"sharpe": 1.2}, {"sharpe": 0.0},
    ]
    assert ventanas_positivas(ventanas) == 2


# ---------- aporte_maximo_pct ----------

def test_aporte_maximo_pct_basico():
    # factores: 1.10, 1.20, 0.95 -> log_total = ln(1.10*1.20*0.95)
    ventanas = [{"retorno_pct": 10.0}, {"retorno_pct": 20.0}, {"retorno_pct": -5.0}]
    factores = [1.10, 1.20, 0.95]
    log_total = sum(np.log(f) for f in factores if f > 0)
    logs = [np.log(f) if f > 0 else 0.0 for f in factores]
    esperado = round(max(logs) / log_total * 100, 2)
    assert aporte_maximo_pct(ventanas) == pytest.approx(esperado)


def test_aporte_maximo_pct_none_se_trata_como_cero():
    ventanas = [{"retorno_pct": 10.0}, {"retorno_pct": None}]
    factores = [1.10, 1.0]
    log_total = sum(np.log(f) for f in factores if f > 0)
    logs = [np.log(f) if f > 0 else 0.0 for f in factores]
    esperado = round(max(logs) / log_total * 100, 2)
    assert aporte_maximo_pct(ventanas) == pytest.approx(esperado)


def test_aporte_maximo_pct_log_total_no_positivo_es_none():
    ventanas = [{"retorno_pct": -50.0}, {"retorno_pct": -30.0}]
    assert aporte_maximo_pct(ventanas) is None
