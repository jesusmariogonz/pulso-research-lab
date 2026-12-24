from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

import prl.pairs_trading.evaluation as evaluation


def test_dsr_par_invoca_prl_stats_deflated_sharpe_ratio(monkeypatch):
    llamadas = []

    def fake_dsr(returns, n_trials):
        llamadas.append((returns, n_trials))
        return 0.42

    monkeypatch.setattr(evaluation, "deflated_sharpe_ratio", fake_dsr)
    ret = pd.Series([0.01, -0.02, 0.03])
    resultado = evaluation.dsr_par(ret, n_trials=4)
    assert resultado == 0.42
    assert len(llamadas) == 1
    pd.testing.assert_series_equal(llamadas[0][0], ret)
    assert llamadas[0][1] == 4


def test_placebo_percentil_lista_vacia():
    resultado = evaluation.placebo_percentil(1.0, [])
    assert resultado["n_placebos"] == 0
    assert resultado["control_aplicable"] is False
    assert resultado["placebo_distingue"] is None
    assert math.isnan(resultado["percentil_real"])


def test_placebo_percentil_calcula_a_mano():
    sharpes_placebo = [0.1, 0.2, 0.3, 0.4, 0.5]
    resultado = evaluation.placebo_percentil(0.35, sharpes_placebo)
    assert resultado["n_placebos"] == 5
    assert resultado["control_aplicable"] is True
    assert resultado["percentil_real"] == pytest.approx(0.6)
    assert resultado["placebo_distingue"] is False


def test_placebo_percentil_justo_en_umbral_distingue():
    sharpes_placebo = [0.0] * 19 + [10.0]
    # percentil = fraccion de placebos <= valor_real
    resultado = evaluation.placebo_percentil(5.0, sharpes_placebo)
    assert resultado["percentil_real"] == pytest.approx(0.95)
    assert resultado["placebo_distingue"] is True


def test_placebo_percentil_invoca_prl_stats_percentil_real_vs_placebo(monkeypatch):
    llamadas = []

    def fake_percentil(valor_real, placebos):
        llamadas.append((valor_real, tuple(placebos)))
        return 0.99

    monkeypatch.setattr(evaluation, "percentil_real_vs_placebo", fake_percentil)
    resultado = evaluation.placebo_percentil(1.23, [0.1, 0.2])
    assert resultado["percentil_real"] == 0.99
    assert resultado["placebo_distingue"] is True
    assert len(llamadas) == 1
    assert llamadas[0][0] == 1.23


def test_supera_benchmarks_mezcla():
    resultado = evaluation.supera_benchmarks(0.10, {"a": 0.05, "b": 0.20, "c": float("nan")})
    assert resultado == {"a": True, "b": False, "c": False}


def test_etiqueta_par_rejected_por_benchmark_no_superado():
    cagr_benchmarks = {"a": 0.20}  # no se supera
    placebo = {"n_placebos": 10, "percentil_real": 0.99, "control_aplicable": True, "placebo_distingue": True}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=0.99, placebo=placebo,
                                         cointegra_validation=True, cointegra_locked=True)
    assert resultado["label"] == "REJECTED"


def test_etiqueta_par_rejected_por_dsr_bajo():
    cagr_benchmarks = {"a": 0.05}
    placebo = {"n_placebos": 10, "percentil_real": 0.99, "control_aplicable": True, "placebo_distingue": True}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=0.49, placebo=placebo,
                                         cointegra_validation=True, cointegra_locked=True)
    assert resultado["label"] == "REJECTED"


def test_etiqueta_par_rejected_por_cointegracion_rota_en_validation():
    cagr_benchmarks = {"a": 0.05}
    placebo = {"n_placebos": 10, "percentil_real": 0.99, "control_aplicable": True, "placebo_distingue": True}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=0.99, placebo=placebo,
                                         cointegra_validation=False, cointegra_locked=True)
    assert resultado["label"] == "REJECTED"


def test_etiqueta_par_rejected_por_cointegracion_rota_en_locked():
    cagr_benchmarks = {"a": 0.05}
    placebo = {"n_placebos": 10, "percentil_real": 0.99, "control_aplicable": True, "placebo_distingue": True}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=0.99, placebo=placebo,
                                         cointegra_validation=True, cointegra_locked=False)
    assert resultado["label"] == "REJECTED"


def test_etiqueta_par_validated_cuando_todo_se_cumple():
    cagr_benchmarks = {"a": 0.05, "b": 0.02}
    placebo = {"n_placebos": 20, "percentil_real": 0.97, "control_aplicable": True, "placebo_distingue": True}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=0.97, placebo=placebo,
                                         cointegra_validation=True, cointegra_locked=True)
    assert resultado["label"] == "VALIDATED"
    assert resultado["supera_benchmarks"] == {"a": True, "b": True}


def test_etiqueta_par_inconclusive_cointegracion_none():
    cagr_benchmarks = {"a": 0.05}
    placebo = {"n_placebos": 20, "percentil_real": 0.97, "control_aplicable": True, "placebo_distingue": True}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=0.97, placebo=placebo,
                                         cointegra_validation=None, cointegra_locked=True)
    assert resultado["label"] == "INCONCLUSIVE"


def test_etiqueta_par_inconclusive_dsr_nan():
    cagr_benchmarks = {"a": 0.05}
    placebo = {"n_placebos": 0, "percentil_real": float("nan"), "control_aplicable": False, "placebo_distingue": None}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=float("nan"), placebo=placebo,
                                         cointegra_validation=True, cointegra_locked=True)
    assert resultado["label"] == "INCONCLUSIVE"
