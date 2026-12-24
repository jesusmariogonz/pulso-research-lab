from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

import prl.lead_lag.evaluation as evaluation


def test_dsr_par_invoca_prl_stats_deflated_sharpe_ratio(monkeypatch):
    llamadas = []

    def fake_dsr(returns, n_trials):
        llamadas.append((returns, n_trials))
        return 0.42

    monkeypatch.setattr(evaluation, "deflated_sharpe_ratio", fake_dsr)
    ret = pd.Series([0.01, -0.02, 0.03])
    resultado = evaluation.dsr_par(ret, n_trials=15)
    assert resultado == 0.42
    assert len(llamadas) == 1
    pd.testing.assert_series_equal(llamadas[0][0], ret)
    assert llamadas[0][1] == 15


def test_placebo_percentil_lista_vacia():
    resultado = evaluation.placebo_percentil(1.0, [])
    assert resultado["n_placebos"] == 0
    assert resultado["potencia_confirmada"] is False
    assert resultado["placebo_distingue"] is None
    assert math.isnan(resultado["percentil_real"])


def test_placebo_percentil_calcula_a_mano():
    sharpes_placebo = [0.1, 0.2, 0.3, 0.4, 0.5]
    resultado = evaluation.placebo_percentil(0.35, sharpes_placebo)
    assert resultado["n_placebos"] == 5
    assert resultado["potencia_confirmada"] is True
    assert resultado["percentil_real"] == pytest.approx(0.6)
    assert resultado["placebo_distingue"] is False


def test_placebo_percentil_justo_en_umbral_distingue():
    sharpes_placebo = [0.0] * 19 + [10.0]
    resultado = evaluation.placebo_percentil(5.0, sharpes_placebo)
    assert resultado["percentil_real"] == pytest.approx(0.95)
    assert resultado["placebo_distingue"] is True


def test_placebo_percentil_potencia_no_confirmada_placebos_identicos():
    sharpes_placebo = [0.33] * 50
    resultado = evaluation.placebo_percentil(1.0, sharpes_placebo)
    assert resultado["potencia_confirmada"] is False
    assert resultado["placebo_distingue"] is None


def test_placebo_percentil_invoca_prl_stats_percentil_real_vs_placebo(monkeypatch):
    llamadas = []

    def fake_percentil(valor_real, placebos):
        llamadas.append((valor_real, tuple(placebos)))
        return 0.99

    monkeypatch.setattr(evaluation, "percentil_real_vs_placebo", fake_percentil)
    resultado = evaluation.placebo_percentil(1.23, [0.1, 0.2, 0.9])
    assert resultado["percentil_real"] == 0.99
    assert resultado["placebo_distingue"] is True
    assert len(llamadas) == 1
    assert llamadas[0][0] == 1.23


def test_comparacion_bootstrap_benchmarks_invoca_prl_stats_bootstrap_bloques(monkeypatch):
    llamadas = []
    fechas = pd.bdate_range("2020-01-01", periods=50)
    ganadora = pd.Series(np.linspace(0.001, 0.002, 50), index=fechas)
    bench = pd.Series(0.0005, index=fechas)

    def fake_boot(datos, tamano_bloque, n_replicas, seed):
        llamadas.append((list(datos.columns), tamano_bloque, n_replicas, seed))
        arr = np.repeat(datos.to_numpy()[None, :, :], n_replicas, axis=0)
        return arr

    monkeypatch.setattr(evaluation, "bootstrap_bloques", fake_boot)
    resultado = evaluation.comparacion_bootstrap_benchmarks(
        ganadora, {"SPY": bench}, tamano_bloque=10, n_replicas=5, seed=0,
    )
    assert len(llamadas) == 1
    assert llamadas[0][1:] == (10, 5, 0)
    assert resultado["SPY"] == pytest.approx(1.0)  # ganadora siempre > bench por construcción


def test_comparacion_bootstrap_benchmarks_omite_benchmark_con_pocas_obs():
    fechas = pd.bdate_range("2020-01-01", periods=50)
    ganadora = pd.Series(0.001, index=fechas)
    bench_corto = pd.Series(0.0005, index=fechas[:5])  # menos que tamano_bloque=10
    resultado = evaluation.comparacion_bootstrap_benchmarks(
        ganadora, {"corto": bench_corto}, tamano_bloque=10, n_replicas=5, seed=0,
    )
    assert "corto" not in resultado


def test_supera_benchmarks_mezcla():
    resultado = evaluation.supera_benchmarks(0.10, {"a": 0.05, "b": 0.20, "c": float("nan")})
    assert resultado == {"a": True, "b": False, "c": False}


def test_relacion_sostenida():
    assert evaluation.relacion_sostenida(None) is None
    assert evaluation.relacion_sostenida(0.03) is True
    assert evaluation.relacion_sostenida(0.5) is False


def test_etiqueta_par_rejected_por_benchmark_no_superado():
    cagr_benchmarks = {"a": 0.20}
    placebo = {"n_placebos": 1000, "percentil_real": 0.99, "potencia_confirmada": True, "placebo_distingue": True}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=0.99, placebo=placebo,
                                         relacion_sostenida_validation=True, relacion_sostenida_locked=True)
    assert resultado["label"] == "REJECTED"


def test_etiqueta_par_rejected_por_dsr_bajo():
    cagr_benchmarks = {"a": 0.05}
    placebo = {"n_placebos": 1000, "percentil_real": 0.99, "potencia_confirmada": True, "placebo_distingue": True}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=0.49, placebo=placebo,
                                         relacion_sostenida_validation=True, relacion_sostenida_locked=True)
    assert resultado["label"] == "REJECTED"


def test_etiqueta_par_rejected_por_relacion_rota_en_validation():
    cagr_benchmarks = {"a": 0.05}
    placebo = {"n_placebos": 1000, "percentil_real": 0.99, "potencia_confirmada": True, "placebo_distingue": True}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=0.99, placebo=placebo,
                                         relacion_sostenida_validation=False, relacion_sostenida_locked=True)
    assert resultado["label"] == "REJECTED"


def test_etiqueta_par_rejected_por_relacion_rota_en_locked():
    cagr_benchmarks = {"a": 0.05}
    placebo = {"n_placebos": 1000, "percentil_real": 0.99, "potencia_confirmada": True, "placebo_distingue": True}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=0.99, placebo=placebo,
                                         relacion_sostenida_validation=True, relacion_sostenida_locked=False)
    assert resultado["label"] == "REJECTED"


def test_etiqueta_par_validated_cuando_todo_se_cumple():
    cagr_benchmarks = {"a": 0.05, "b": 0.02}
    placebo = {"n_placebos": 1000, "percentil_real": 0.97, "potencia_confirmada": True, "placebo_distingue": True}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=0.97, placebo=placebo,
                                         relacion_sostenida_validation=True, relacion_sostenida_locked=True)
    assert resultado["label"] == "VALIDATED"
    assert resultado["supera_benchmarks"] == {"a": True, "b": True}


def test_etiqueta_par_inconclusive_relacion_none():
    cagr_benchmarks = {"a": 0.05}
    placebo = {"n_placebos": 1000, "percentil_real": 0.97, "potencia_confirmada": True, "placebo_distingue": True}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=0.97, placebo=placebo,
                                         relacion_sostenida_validation=None, relacion_sostenida_locked=True)
    assert resultado["label"] == "INCONCLUSIVE"


def test_etiqueta_par_inconclusive_dsr_nan():
    cagr_benchmarks = {"a": 0.05}
    placebo = {"n_placebos": 0, "percentil_real": float("nan"), "potencia_confirmada": False, "placebo_distingue": None}
    resultado = evaluation.etiqueta_par(0.10, cagr_benchmarks, dsr=float("nan"), placebo=placebo,
                                         relacion_sostenida_validation=True, relacion_sostenida_locked=True)
    assert resultado["label"] == "INCONCLUSIVE"
