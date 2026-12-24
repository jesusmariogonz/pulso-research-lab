import numpy as np
import pandas as pd
import pytest

from prl.rate_regime import evaluation


# --------------------------------------------------------------------------- #
# dsr_modelo_b — debe invocar literalmente prl.stats.deflated_sharpe_ratio
# --------------------------------------------------------------------------- #


def test_dsr_modelo_b_invoca_prl_stats_deflated_sharpe_ratio(monkeypatch):
    llamadas = {"n": 0, "args": None}
    original = evaluation.deflated_sharpe_ratio

    def envuelto(*args, **kwargs):
        llamadas["n"] += 1
        llamadas["args"] = (args, kwargs)
        return original(*args, **kwargs)

    monkeypatch.setattr(evaluation, "deflated_sharpe_ratio", envuelto)

    ret = pd.Series(np.random.default_rng(0).normal(0.0002, 0.001, 200))
    resultado = evaluation.dsr_modelo_b(ret, n_trials=24)

    assert llamadas["n"] == 1
    args, kwargs = llamadas["args"]
    assert args[1] == 24 or kwargs.get("n_trials") == 24
    assert resultado == original(ret, 24)


# --------------------------------------------------------------------------- #
# control_placebo
# --------------------------------------------------------------------------- #


def test_control_placebo_lista_vacia_no_aplicable():
    out = evaluation.control_placebo(1.5, [])
    assert out["n_placebos"] == 0
    assert pd.isna(out["percentil_real"])
    assert out["control_aplicable"] is False
    assert out["regimen_distingue"] is None


def test_control_placebo_con_potencia_a_mano():
    placebos = [0.0, 0.5, 1.0, 1.5, 2.0]
    # percentil_real_vs_placebo(valor_real=1.0, placebos) = fraccion de
    # placebos <= 1.0 = 3/5 = 0.6
    out = evaluation.control_placebo(1.0, placebos)
    assert out["n_placebos"] == 5
    assert out["percentil_real"] == pytest.approx(0.6)
    assert out["control_aplicable"] is True
    assert out["regimen_distingue"] is False  # 0.6 < 0.95


def test_control_placebo_percentil_exacto_0_95_distingue():
    # 19 placebos todos <= valor_real -> percentil = 19/20 = 0.95 exacto
    placebos = [0.0] * 19 + [100.0]
    out = evaluation.control_placebo(1.0, placebos)
    assert out["percentil_real"] == pytest.approx(0.95)
    assert out["regimen_distingue"] is True


# --------------------------------------------------------------------------- #
# etiqueta_global
# --------------------------------------------------------------------------- #


def _control(aplicable, distingue):
    return {"n_placebos": 10, "percentil_real": 0.5, "control_aplicable": aplicable, "regimen_distingue": distingue}


def test_etiqueta_global_rejected_no_supera_modelo_a():
    out = evaluation.etiqueta_global(cagr_modelo_b=0.05, cagr_modelo_a=0.08, dsr=0.9, control=_control(True, True))
    assert out == "REJECTED"


def test_etiqueta_global_rejected_dsr_bajo():
    out = evaluation.etiqueta_global(cagr_modelo_b=0.10, cagr_modelo_a=0.08, dsr=0.3, control=_control(True, True))
    assert out == "REJECTED"


def test_etiqueta_global_validated():
    out = evaluation.etiqueta_global(cagr_modelo_b=0.10, cagr_modelo_a=0.08, dsr=0.97, control=_control(True, True))
    assert out == "VALIDATED"


def test_etiqueta_global_inconclusive_dsr_nan():
    out = evaluation.etiqueta_global(cagr_modelo_b=0.10, cagr_modelo_a=0.08, dsr=float("nan"), control=_control(True, True))
    assert out == "INCONCLUSIVE"


def test_etiqueta_global_inconclusive_control_no_aplicable():
    out = evaluation.etiqueta_global(cagr_modelo_b=0.10, cagr_modelo_a=0.08, dsr=0.97, control=_control(False, None))
    assert out == "INCONCLUSIVE"


def test_etiqueta_global_inconclusive_regimen_no_distingue():
    out = evaluation.etiqueta_global(cagr_modelo_b=0.10, cagr_modelo_a=0.08, dsr=0.97, control=_control(True, False))
    assert out == "INCONCLUSIVE"


# --------------------------------------------------------------------------- #
# etiqueta_celda
# --------------------------------------------------------------------------- #


def test_etiqueta_celda_pocos_episodios_siempre_inconclusive():
    # aunque el resto de condiciones darian VALIDATED, pocos episodios manda
    out = evaluation.etiqueta_celda(
        cagr_celda_b=0.10, cagr_celda_a=0.05, dsr_celda=0.99, placebo_distingue_celda=True,
        n_episodios_celda=2, min_episodios_veredicto=5,
    )
    assert out == "INCONCLUSIVE"


def test_etiqueta_celda_validated_con_soporte_suficiente():
    out = evaluation.etiqueta_celda(
        cagr_celda_b=0.10, cagr_celda_a=0.05, dsr_celda=0.99, placebo_distingue_celda=True,
        n_episodios_celda=6, min_episodios_veredicto=5,
    )
    assert out == "VALIDATED"


def test_etiqueta_celda_rejected_con_soporte_suficiente():
    out = evaluation.etiqueta_celda(
        cagr_celda_b=0.01, cagr_celda_a=0.05, dsr_celda=0.99, placebo_distingue_celda=True,
        n_episodios_celda=6, min_episodios_veredicto=5,
    )
    assert out == "REJECTED"


def test_etiqueta_celda_inconclusive_dsr_nan_con_soporte():
    out = evaluation.etiqueta_celda(
        cagr_celda_b=0.10, cagr_celda_a=0.05, dsr_celda=float("nan"), placebo_distingue_celda=True,
        n_episodios_celda=6, min_episodios_veredicto=5,
    )
    assert out == "INCONCLUSIVE"
