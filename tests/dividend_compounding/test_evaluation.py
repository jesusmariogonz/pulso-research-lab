import numpy as np
import pandas as pd
import pytest

from prl.dividend_compounding import evaluation


def _curva(equity_values, dividendos_dia=None, inicio="2020-01-01"):
    idx = pd.bdate_range(inicio, periods=len(equity_values))
    df = pd.DataFrame({"date": idx, "equity": equity_values})
    if dividendos_dia is not None:
        df["dividendos_recibidos_dia"] = dividendos_dia
    else:
        df["dividendos_recibidos_dia"] = 0.0
    return df


def test_metricas_curva_devuelve_claves_esperadas():
    equity = [100_000.0 * (1.0005 ** i) for i in range(300)]
    curva = _curva(equity)
    m = evaluation.metricas_curva(curva)
    for clave in ("cagr", "max_drawdown", "sharpe", "sortino", "calmar", "volatilidad_anualizada"):
        assert clave in m
    assert m["cagr"] > 0


def test_ingreso_por_dividendos_agrega_por_anio():
    idx = pd.bdate_range("2021-01-01", periods=500)
    dividendos_dia = pd.Series(0.0, index=range(len(idx)))
    # un pago de 100 en 2021, dos pagos de 50 cada uno en 2022.
    dividendos_dia.iloc[10] = 100.0
    dividendos_dia.iloc[300] = 50.0
    dividendos_dia.iloc[350] = 50.0
    curva = pd.DataFrame({"date": idx, "equity": 100_000.0, "dividendos_recibidos_dia": dividendos_dia.values})
    resultado = evaluation.ingreso_por_dividendos(curva)
    assert "ingreso_anual" in resultado
    assert resultado["ingreso_anual"].get(2021) == pytest.approx(100.0)
    assert resultado["ingreso_anual"].get(2022) == pytest.approx(100.0)
    assert "ingreso_mensual_equivalente" in resultado


def test_yield_on_cost_vs_rendimiento_real_son_distintos_y_declarados():
    idx = pd.bdate_range("2021-01-01", periods=300)
    dividendos_dia = [0.0] * 300
    dividendos_dia[100] = 1_000.0
    curva = pd.DataFrame({"date": idx, "equity": [200_000.0] * 300, "dividendos_recibidos_dia": dividendos_dia})
    resultado = evaluation.yield_on_cost_vs_rendimiento_real(curva, capital_inicial=100_000.0)
    assert "yield_on_cost" in resultado and "yield_actual" in resultado
    # Mismo ingreso, denominadores distintos (costo original vs valor de mercado actual) -> cifras distintas.
    assert resultado["yield_on_cost"] != resultado["yield_actual"]
    assert resultado["yield_on_cost"] == pytest.approx(1_000.0 / 100_000.0, rel=1e-3)
    assert resultado["yield_actual"] == pytest.approx(1_000.0 / 200_000.0, rel=1e-3)


def test_dsr_variante_usa_prl_stats_sin_reimplementar():
    from prl import stats as prl_stats
    rng = np.random.default_rng(0)
    retornos = pd.Series(rng.normal(0.001, 0.01, 60))
    esperado = prl_stats.deflated_sharpe_ratio(retornos, n_trials=48)
    obtenido = evaluation.dsr_variante(retornos, n_variantes_grilla=48)
    assert obtenido == pytest.approx(esperado, abs=1e-9)


def test_bootstrap_comparacion_fraccion_entre_0_y_1():
    rng = np.random.default_rng(0)
    idx = pd.bdate_range("2020-01-01", periods=200)
    variante = pd.Series(rng.normal(0.001, 0.01, 200), index=idx)
    benchmark = pd.Series(rng.normal(0.0005, 0.01, 200), index=idx)
    resultado = evaluation.bootstrap_comparacion(variante, benchmark, tamano_bloque=20, n_replicas=200, seed=0)
    assert "fraccion_replicas_a_favor" in resultado
    assert 0.0 <= resultado["fraccion_replicas_a_favor"] <= 1.0


def test_placebo_variante_usa_prl_stats():
    rng = np.random.default_rng(0)
    pool = pd.Series(rng.normal(0.0, 0.01, 500))
    resultado = evaluation.placebo_variante(pool, n_senales=20, valor_real=0.05, n_placebos=200, seed=0)
    assert "percentil" in resultado
    assert 0.0 <= resultado["percentil"] <= 1.0
