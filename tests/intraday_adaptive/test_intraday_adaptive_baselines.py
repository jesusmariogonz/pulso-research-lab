import numpy as np
import pandas as pd
import pytest

from prl.intraday_adaptive.baselines import (
    extraer_cierres_diarios,
    metricas_buy_hold,
    metricas_cash,
)


def _df_dia(fecha, n_barras, cierres):
    idx = pd.date_range(f"{fecha} 09:30:00", periods=n_barras, freq="15min", tz="America/New_York")
    return pd.DataFrame({"close": cierres}, index=idx)


def test_extraer_cierres_diarios_toma_ultima_barra():
    d1 = _df_dia("2025-03-03", 3, [100.0, 101.0, 102.0])
    d2 = _df_dia("2025-03-04", 2, [103.0, 104.5])
    df = pd.concat([d1, d2])
    cierres = extraer_cierres_diarios(df)
    assert len(cierres) == 2
    assert cierres.iloc[0] == pytest.approx(102.0)
    assert cierres.iloc[1] == pytest.approx(104.5)


def test_metricas_buy_hold_valor_a_mano():
    fechas = pd.date_range("2025-03-03", periods=6, freq="B")
    cierres = pd.Series([100.0, 101.0, 102.0, 103.0, 104.0, 110.0], index=fechas.date)
    m = metricas_buy_hold(cierres, fechas[0].date(), fechas[-1].date(), costo_por_lado=0.001)
    retorno_bruto = 110.0 / 100.0 - 1.0
    retorno_neto_esperado = (1 + retorno_bruto) * (1 - 0.001) ** 2 - 1
    assert m["retorno_neto_total"] == pytest.approx(retorno_neto_esperado)
    assert m["n_dias"] == 6
    assert not pd.isna(m["cagr"])
    assert not pd.isna(m["sharpe"])


def test_metricas_buy_hold_pocos_dias_es_nan():
    fechas = pd.date_range("2025-03-03", periods=1, freq="B")
    cierres = pd.Series([100.0], index=fechas.date)
    m = metricas_buy_hold(cierres, fechas[0].date(), fechas[0].date(), costo_por_lado=0.001)
    assert pd.isna(m["retorno_neto_total"])
    assert pd.isna(m["cagr"])
    assert m["n_dias"] == 1


def test_metricas_cash():
    m = metricas_cash(100)
    assert m["retorno_neto_total"] == 0.0
    assert m["cagr"] == 0.0
    assert m["max_drawdown"] == 0.0
    assert m["sharpe"] == 0.0
    assert m["sortino"] == 0.0
    assert m["n_barras"] == 100
