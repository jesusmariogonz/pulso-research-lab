from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from prl.portfolio_architecture.baseline import (
    cagr,
    calmar,
    correlacion,
    cvar_historico,
    max_drawdown,
    sharpe,
    sortino,
    var_historico,
    volatilidad_anualizada,
)


def _curva(fechas: list[str], equity: list[float]) -> pd.DataFrame:
    return pd.DataFrame({"date": pd.to_datetime(fechas), "equity": equity})


# ---------- cagr ----------

def test_cagr_cuatro_anios_exactos():
    # 2024-01-01 -> 2028-01-01: 1461 dias = 365.25*4 exacto (incluye un bisiesto, 2024).
    curva = _curva(["2024-01-01", "2028-01-01"], [100.0, 1600.0])
    # 1600/100 = 16 = 2**4 -> cagr = 2**(4/4) - 1 = 1.0
    assert cagr(curva) == pytest.approx(1.0, rel=1e-6)


def test_cagr_una_sola_fila_es_nan():
    curva = _curva(["2024-01-01"], [100.0])
    assert np.isnan(cagr(curva))


# ---------- max_drawdown ----------

def test_max_drawdown_basico():
    fechas = pd.date_range("2024-01-01", periods=6, freq="D")
    curva = _curva([str(d.date()) for d in fechas], [100.0, 120.0, 90.0, 110.0, 80.0, 130.0])
    assert max_drawdown(curva) == pytest.approx((120.0 - 80.0) / 120.0)


def test_max_drawdown_una_fila_es_cero():
    curva = _curva(["2024-01-01"], [100.0])
    assert max_drawdown(curva) == 0.0


# ---------- volatilidad_anualizada ----------

def test_volatilidad_anualizada_basico():
    fechas = pd.date_range("2024-01-01", periods=6, freq="D")
    retornos = [0.01, -0.01, 0.02, -0.02, 0.01]
    equity = [100.0]
    for r in retornos:
        equity.append(equity[-1] * (1 + r))
    curva = _curva([str(d.date()) for d in fechas], equity)
    esperado = float(np.std(retornos, ddof=1) * np.sqrt(252))
    assert volatilidad_anualizada(curva) == pytest.approx(esperado, rel=1e-9)


def test_volatilidad_anualizada_menos_de_dos_retornos_es_nan():
    curva = _curva(["2024-01-01"], [100.0])
    assert np.isnan(volatilidad_anualizada(curva))


# ---------- sharpe ----------

def test_sharpe_basico_sin_rf():
    fechas = pd.date_range("2024-01-01", periods=6, freq="D")
    retornos = [0.01, -0.01, 0.02, -0.02, 0.01]
    equity = [100.0]
    for r in retornos:
        equity.append(equity[-1] * (1 + r))
    curva = _curva([str(d.date()) for d in fechas], equity)
    media = float(np.mean(retornos))
    std = float(np.std(retornos, ddof=1))
    esperado = media / std * np.sqrt(252)
    assert sharpe(curva) == pytest.approx(esperado, rel=1e-6)


def test_sharpe_con_rf_anual():
    fechas = pd.date_range("2024-01-01", periods=4, freq="D")
    retornos = [0.01, 0.02, -0.01]
    equity = [100.0]
    for r in retornos:
        equity.append(equity[-1] * (1 + r))
    curva = _curva([str(d.date()) for d in fechas], equity)
    rf_anual = 0.05
    rf_diario = rf_anual / 252
    exceso = [r - rf_diario for r in retornos]
    esperado = float(np.mean(exceso)) / float(np.std(retornos, ddof=1)) * np.sqrt(252)
    assert sharpe(curva, rf_anual=rf_anual) == pytest.approx(esperado, rel=1e-6)


def test_sharpe_sin_volatilidad_es_cero():
    fechas = pd.date_range("2024-01-01", periods=4, freq="D")
    equity = [100.0, 101.0, 102.01, 103.0301]  # retorno constante 1% diario
    curva = _curva([str(d.date()) for d in fechas], equity)
    assert sharpe(curva) == 0.0


# ---------- sortino ----------

def test_sortino_basico():
    fechas = pd.date_range("2024-01-01", periods=6, freq="D")
    retornos = [0.02, -0.01, 0.03, -0.02, 0.01]
    equity = [100.0]
    for r in retornos:
        equity.append(equity[-1] * (1 + r))
    curva = _curva([str(d.date()) for d in fechas], equity)
    exceso = np.array(retornos)
    downside = float(np.sqrt(np.mean(np.clip(exceso, a_min=None, a_max=0) ** 2)))
    esperado = float(np.mean(exceso)) / downside * np.sqrt(252)
    assert sortino(curva) == pytest.approx(esperado, rel=1e-6)


def test_sortino_sin_caidas_es_cero():
    fechas = pd.date_range("2024-01-01", periods=4, freq="D")
    equity = [100.0, 101.0, 102.01, 103.0301]  # solo retornos positivos
    curva = _curva([str(d.date()) for d in fechas], equity)
    assert sortino(curva) == 0.0


# ---------- calmar ----------

def test_calmar_basico():
    curva = _curva(["2024-01-01", "2028-01-01"], [100.0, 1600.0])
    # cagr=1.0 (ver test de cagr); max_dd sobre solo 2 puntos crecientes = 0 -> calmar indefinido
    assert np.isnan(calmar(curva))


def test_calmar_con_drawdown():
    fechas = pd.date_range("2024-01-01", periods=3, freq="D")
    curva = _curva([str(d.date()) for d in fechas], [100.0, 150.0, 120.0])
    esperado = cagr(curva) / max_drawdown(curva)
    assert calmar(curva) == pytest.approx(esperado, rel=1e-9)
    assert not np.isnan(calmar(curva))


# ---------- var_historico / cvar_historico ----------

def test_var_cvar_historico_basico():
    fechas = pd.date_range("2024-01-01", periods=11, freq="D")
    retornos = [0.05, 0.04, 0.03, 0.02, 0.01, 0.0, -0.01, -0.02, -0.03, -0.04]
    equity = [100.0]
    for r in retornos:
        equity.append(equity[-1] * (1 + r))
    curva = _curva([str(d.date()) for d in fechas], equity)
    serie = pd.Series(retornos)
    umbral = serie.quantile(0.05, interpolation="linear")
    var_esperado = -umbral
    cola = serie[serie <= umbral]
    cvar_esperado = -cola.mean()
    assert var_historico(curva, nivel=0.95) == pytest.approx(var_esperado, rel=1e-9)
    assert cvar_historico(curva, nivel=0.95) == pytest.approx(cvar_esperado, rel=1e-9)


def test_var_historico_nivel_invalido_lanza():
    curva = _curva(["2024-01-01", "2024-01-02"], [100.0, 101.0])
    with pytest.raises(ValueError):
        var_historico(curva, nivel=1.0)
    with pytest.raises(ValueError):
        var_historico(curva, nivel=0.0)


def test_cvar_historico_nivel_invalido_lanza():
    curva = _curva(["2024-01-01", "2024-01-02"], [100.0, 101.0])
    with pytest.raises(ValueError):
        cvar_historico(curva, nivel=1.5)


# ---------- correlacion ----------

def test_correlacion_basico():
    f = pd.to_datetime([str(d.date()) for d in pd.date_range("2024-01-02", periods=5, freq="D")])
    a = pd.Series([0.01, 0.02, -0.01, 0.03, 0.0], index=f)
    b = pd.Series([0.02, 0.01, -0.02, 0.01, 0.01], index=f)
    esperado = float(np.corrcoef(a.values, b.values)[0, 1])
    assert correlacion(a, b) == pytest.approx(esperado, rel=1e-9)


def test_correlacion_excluye_nan_tras_alinear():
    f = pd.to_datetime([str(d.date()) for d in pd.date_range("2024-01-02", periods=4, freq="D")])
    a = pd.Series([np.nan, 0.02, -0.01, 0.03], index=f)
    b = pd.Series([np.nan, 0.01, -0.02, 0.01], index=f)
    esperado = float(np.corrcoef([0.02, -0.01, 0.03], [0.01, -0.02, 0.01])[0, 1])
    assert correlacion(a, b) == pytest.approx(esperado, rel=1e-9)


def test_correlacion_sin_suficientes_pares_es_nan():
    f = pd.to_datetime([str(d.date()) for d in pd.date_range("2024-01-02", periods=1, freq="D")])
    a = pd.Series([0.01], index=f)
    b = pd.Series([0.02], index=f)
    assert np.isnan(correlacion(a, b))


def test_correlacion_desviacion_cero_es_nan():
    f = pd.to_datetime([str(d.date()) for d in pd.date_range("2024-01-02", periods=4, freq="D")])
    a = pd.Series([0.01, 0.01, 0.01, 0.01], index=f)
    b = pd.Series([0.02, -0.01, 0.03, 0.0], index=f)
    assert np.isnan(correlacion(a, b))
