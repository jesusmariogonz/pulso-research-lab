import math

import numpy as np
import pandas as pd
import pytest

from prl.futures_alpha.evaluation import (
    bootstrap_comparacion,
    cagr,
    control_placebo,
    dsr_variante,
    etiqueta,
    sharpe_anualizado,
)


# --------------------------------------------------------------------------- #
# sharpe_anualizado
# --------------------------------------------------------------------------- #


def test_sharpe_anualizado_valor_conocido():
    ret = pd.Series([0.01, -0.005, 0.02, 0.0, 0.015])
    out = sharpe_anualizado(ret, periodos_por_anio=252.0)
    esperado = ret.mean() / ret.std(ddof=1) * math.sqrt(252.0)
    assert out == pytest.approx(esperado)


def test_sharpe_anualizado_periodos_distinto_intradia():
    ret = pd.Series([0.001, -0.0005, 0.002, 0.0, 0.0015])
    out = sharpe_anualizado(ret, periodos_por_anio=96.0 * 252.0)
    esperado = ret.mean() / ret.std(ddof=1) * math.sqrt(96.0 * 252.0)
    assert out == pytest.approx(esperado)


def test_sharpe_anualizado_std_cero_es_menos_infinito():
    ret = pd.Series([0.01, 0.01, 0.01])
    assert sharpe_anualizado(ret, periodos_por_anio=252.0) == float("-inf")


def test_sharpe_anualizado_una_observacion_es_menos_infinito():
    ret = pd.Series([0.01])
    assert sharpe_anualizado(ret, periodos_por_anio=252.0) == float("-inf")


# --------------------------------------------------------------------------- #
# dsr_variante — DEBE llamar literalmente a prl.stats.deflated_sharpe_ratio
# --------------------------------------------------------------------------- #


def test_dsr_variante_llama_a_prl_stats_literal(monkeypatch):
    import prl.futures_alpha.evaluation as ev

    llamadas = []

    def fake_dsr(returns, n_trials):
        llamadas.append((returns, n_trials))
        return 0.777

    monkeypatch.setattr(ev, "deflated_sharpe_ratio", fake_dsr)

    ret = pd.Series([0.01, -0.02, 0.03])
    out = dsr_variante(ret, n_trials=5)

    assert out == 0.777
    assert len(llamadas) == 1
    pd.testing.assert_series_equal(llamadas[0][0], ret)
    assert llamadas[0][1] == 5


# --------------------------------------------------------------------------- #
# bootstrap_comparacion — DEBE llamar literalmente a prl.stats.bootstrap_bloques
# --------------------------------------------------------------------------- #


def test_bootstrap_comparacion_llama_a_prl_stats_literal(monkeypatch):
    import prl.futures_alpha.evaluation as ev

    llamadas = []

    def fake_bootstrap(retornos, tamano_bloque, n_replicas, seed):
        llamadas.append((retornos, tamano_bloque, n_replicas, seed))
        arr = np.zeros((3, 4, 2))
        arr[0, :, 0] = 0.02
        arr[0, :, 1] = 0.01
        arr[1, :, 0] = 0.01
        arr[1, :, 1] = 0.02
        arr[2, :, 0] = 0.05
        arr[2, :, 1] = 0.00
        return arr

    monkeypatch.setattr(ev, "bootstrap_bloques", fake_bootstrap)

    idx = pd.bdate_range("2020-01-01", periods=4)
    ganador = pd.Series([0.01, 0.02, 0.01, 0.0], index=idx)
    benchmark = pd.Series([0.0, 0.01, 0.0, 0.01], index=idx)

    out = bootstrap_comparacion(ganador, benchmark, tamano_bloque=2, n_replicas=3, seed=0)

    assert len(llamadas) == 1
    _, tamano_bloque, n_replicas, seed = llamadas[0]
    assert tamano_bloque == 2
    assert n_replicas == 3
    assert seed == 0
    assert out["n_replicas"] == 3
    assert out["frac_supera_bootstrap"] == pytest.approx(2 / 3)


def test_bootstrap_comparacion_indices_distintos_error():
    idx1 = pd.bdate_range("2020-01-01", periods=3)
    idx2 = pd.bdate_range("2020-02-01", periods=3)
    ganador = pd.Series([0.01, 0.02, 0.01], index=idx1)
    benchmark = pd.Series([0.0, 0.01, 0.0], index=idx2)
    with pytest.raises(ValueError):
        bootstrap_comparacion(ganador, benchmark, tamano_bloque=1, n_replicas=10, seed=0)


# --------------------------------------------------------------------------- #
# control_placebo — DEBE llamar literalmente a placebo_aleatorio y percentil_real_vs_placebo
# --------------------------------------------------------------------------- #


def test_control_placebo_llama_a_prl_stats_literal(monkeypatch):
    import prl.futures_alpha.evaluation as ev

    llamadas_placebo = []
    llamadas_percentil = []

    def fake_placebo(pool_retornos, n_senales, n_placebos=1000, seed=0):
        llamadas_placebo.append((pool_retornos, n_senales, n_placebos, seed))
        return np.array([0.001, 0.002, 0.003, 0.004, 0.005])

    def fake_percentil(valor_real, placebos):
        llamadas_percentil.append((valor_real, placebos))
        return 0.97

    monkeypatch.setattr(ev, "placebo_aleatorio", fake_placebo)
    monkeypatch.setattr(ev, "percentil_real_vs_placebo", fake_percentil)

    pool = pd.Series(np.linspace(-0.02, 0.02, 50))
    out = control_placebo(pool, n_senales=5, media_real_bruta=0.01, n_placebos=1000, seed=42)

    assert len(llamadas_placebo) == 1
    assert llamadas_placebo[0][1] == 5
    assert llamadas_placebo[0][2] == 1000
    assert llamadas_placebo[0][3] == 42
    assert len(llamadas_percentil) == 1
    assert llamadas_percentil[0][0] == 0.01

    assert out["n_placebos"] == 1000
    assert out["potencia_confirmada"] is True
    assert out["placebo_distingue"] is True
    assert out["percentil_real"] == 0.97


def test_control_placebo_n_senales_cero_no_aplicable():
    pool = pd.Series(np.linspace(-0.02, 0.02, 50))
    out = control_placebo(pool, n_senales=0, media_real_bruta=0.01)
    assert out["n_placebos"] == 0
    assert math.isnan(out["percentil_real"])
    assert out["potencia_confirmada"] is False
    assert out["placebo_distingue"] is None


def test_control_placebo_pool_insuficiente_no_aplicable():
    pool = pd.Series([0.01, 0.02, 0.03])
    out = control_placebo(pool, n_senales=10, media_real_bruta=0.01)
    assert out["n_placebos"] == 0
    assert out["placebo_distingue"] is None


def test_control_placebo_potencia_insuficiente(monkeypatch):
    import prl.futures_alpha.evaluation as ev

    def fake_placebo(pool_retornos, n_senales, n_placebos=1000, seed=0):
        return np.array([0.01, 0.01, 0.01, 0.01])

    monkeypatch.setattr(ev, "placebo_aleatorio", fake_placebo)

    pool = pd.Series(np.linspace(-0.02, 0.02, 50))
    out = control_placebo(pool, n_senales=5, media_real_bruta=0.01)
    assert out["potencia_confirmada"] is False
    assert out["placebo_distingue"] is None


# --------------------------------------------------------------------------- #
# cagr
# --------------------------------------------------------------------------- #


def test_cagr_valor_conocido():
    ret = pd.Series([0.0] * 251 + [0.01])
    out = cagr(ret, periodos_por_anio=252.0)
    esperado = (1.01) ** (252.0 / 252.0) - 1.0
    assert out == pytest.approx(esperado)


def test_cagr_serie_vacia_es_nan():
    assert math.isnan(cagr(pd.Series([], dtype=float), periodos_por_anio=252.0))


# --------------------------------------------------------------------------- #
# etiqueta
# --------------------------------------------------------------------------- #


def test_etiqueta_rejected_por_dsr_bajo():
    label, motivo = etiqueta(0.20, 0.10, dsr=0.3, placebo_distingue=True)
    assert label == "REJECTED"
    assert motivo == "dsr_bajo_umbral_rechazo"


def test_etiqueta_rejected_por_dsr_nan():
    label, motivo = etiqueta(0.20, 0.10, dsr=float("nan"), placebo_distingue=True)
    assert label == "REJECTED"
    assert motivo == "dsr_bajo_umbral_rechazo"


def test_etiqueta_rejected_por_no_superar_benchmark():
    label, motivo = etiqueta(0.05, 0.10, dsr=0.98, placebo_distingue=True)
    assert label == "REJECTED"
    assert motivo == "no_supera_benchmarks"


def test_etiqueta_rejected_por_placebo():
    label, motivo = etiqueta(0.20, 0.10, dsr=0.98, placebo_distingue=False)
    assert label == "REJECTED"
    assert motivo == "placebo_no_distingue"


def test_etiqueta_validated():
    label, motivo = etiqueta(0.20, 0.10, dsr=0.98, placebo_distingue=True)
    assert label == "VALIDATED"
    assert motivo == "criterios_completos"


def test_etiqueta_inconclusive_dsr_medio_sin_placebo():
    label, motivo = etiqueta(0.20, 0.10, dsr=0.70, placebo_distingue=None)
    assert label == "INCONCLUSIVE"
    assert motivo == "dsr_o_placebo_insuficiente"
