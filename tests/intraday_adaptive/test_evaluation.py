import numpy as np
import pandas as pd
import pytest

from prl.intraday_adaptive import evaluation


def _idx(n):
    return pd.date_range("2025-03-03 09:30:00", periods=n, freq="15min", tz="America/New_York")


# --------------------------------------------------------------------------- #
# dsr_variante — debe invocar literalmente prl.stats.deflated_sharpe_ratio
# --------------------------------------------------------------------------- #


def test_dsr_variante_invoca_prl_stats_deflated_sharpe_ratio(monkeypatch):
    llamadas = {"n": 0, "args": None}
    original = evaluation.deflated_sharpe_ratio

    def envuelto(*args, **kwargs):
        llamadas["n"] += 1
        llamadas["args"] = (args, kwargs)
        return original(*args, **kwargs)

    monkeypatch.setattr(evaluation, "deflated_sharpe_ratio", envuelto)

    ret = pd.Series(np.random.default_rng(0).normal(0.0002, 0.001, 200))
    resultado = evaluation.dsr_variante(ret, n_trials=48)

    assert llamadas["n"] == 1
    args, kwargs = llamadas["args"]
    assert args[1] == 48 or kwargs.get("n_trials") == 48
    assert resultado == original(ret, 48)


# --------------------------------------------------------------------------- #
# contar_clusters_independientes
# --------------------------------------------------------------------------- #


def test_contar_clusters_dos_operaciones_separadas():
    idx = _idx(10)
    ops = pd.DataFrame(
        {"inicio": [idx[0], idx[5]], "fin": [idx[1], idx[6]]}
    )
    assert evaluation.contar_clusters_independientes(ops) == 2


def test_contar_clusters_dos_operaciones_solapadas():
    idx = _idx(10)
    ops = pd.DataFrame(
        {"inicio": [idx[0], idx[1]], "fin": [idx[3], idx[4]]}
    )
    assert evaluation.contar_clusters_independientes(ops) == 1


def test_contar_clusters_transitividad():
    idx = _idx(20)
    # A: [0,3], B: [2,6] (solapa A), C: [8,10] (NO solapa ni A ni B)
    ops = pd.DataFrame(
        {
            "inicio": [idx[0], idx[2], idx[8]],
            "fin": [idx[3], idx[6], idx[10]],
        }
    )
    assert evaluation.contar_clusters_independientes(ops) == 2


def test_contar_clusters_cero_filas():
    ops = pd.DataFrame({"inicio": [], "fin": []})
    assert evaluation.contar_clusters_independientes(ops) == 0


# --------------------------------------------------------------------------- #
# placebo_operaciones
# --------------------------------------------------------------------------- #


def test_placebo_operaciones_potencia_suficiente():
    pool = pd.Series(np.concatenate([np.full(50, 0.01), np.full(50, -0.005)]))
    resultado = evaluation.placebo_operaciones(pool, n_operaciones_reales=10, retorno_medio_real=0.01, n_placebos=200, seed=0)
    assert resultado["n_placebos_generados"] == 200
    assert 0.0 <= resultado["percentil_real"] <= 1.0
    assert resultado["placebo_distingue"] in (True, False)


def test_placebo_operaciones_potencia_insuficiente():
    pool = pd.Series([0.01, 0.02, 0.03])
    resultado = evaluation.placebo_operaciones(pool, n_operaciones_reales=10, retorno_medio_real=0.01, n_placebos=200, seed=0)
    assert resultado["n_placebos_generados"] == 0
    assert pd.isna(resultado["percentil_real"])
    assert resultado["placebo_distingue"] is None


# --------------------------------------------------------------------------- #
# desempeno_por_regimen
# --------------------------------------------------------------------------- #


def test_desempeno_por_regimen_agrupa_y_sin_clasificar():
    ops = pd.DataFrame({"retorno_operacion": [0.01, -0.01, 0.02, 0.03]})
    regimenes = pd.Series(["alcista_baja_vol", "alcista_baja_vol", None, "bajista_alta_vol"])
    r = evaluation.desempeno_por_regimen(ops, regimenes)
    assert r["alcista_baja_vol"]["n_operaciones"] == 2
    assert r["alcista_baja_vol"]["retorno_medio"] == pytest.approx(0.0)
    assert r["bajista_alta_vol"]["n_operaciones"] == 1
    assert r["sin_clasificar"]["n_operaciones"] == 1


def test_desempeno_por_regimen_cero_operaciones():
    ops = pd.DataFrame({"retorno_operacion": []})
    regimenes = pd.Series([], dtype=object)
    r = evaluation.desempeno_por_regimen(ops, regimenes)
    assert r == {}


# --------------------------------------------------------------------------- #
# etiqueta
# --------------------------------------------------------------------------- #


def test_etiqueta_rejected_no_supera_benchmark():
    assert evaluation.etiqueta(False, True, 0.99, True, 30) == "REJECTED"
    assert evaluation.etiqueta(True, False, 0.99, True, 30) == "REJECTED"


def test_etiqueta_rejected_dsr_bajo():
    assert evaluation.etiqueta(True, True, 0.4, True, 30) == "REJECTED"


def test_etiqueta_rejected_placebo_no_distingue():
    assert evaluation.etiqueta(True, True, 0.99, False, 30) == "REJECTED"


def test_etiqueta_validated():
    assert evaluation.etiqueta(True, True, 0.96, True, 30) == "VALIDATED"


def test_etiqueta_inconclusive_dsr_nan():
    assert evaluation.etiqueta(True, True, float("nan"), True, 30) == "INCONCLUSIVE"


def test_etiqueta_inconclusive_placebo_none():
    assert evaluation.etiqueta(True, True, 0.99, None, 30) == "INCONCLUSIVE"


def test_etiqueta_inconclusive_pocas_operaciones():
    assert evaluation.etiqueta(True, True, 0.99, True, 5) == "INCONCLUSIVE"


def test_etiqueta_inconclusive_dsr_medio():
    assert evaluation.etiqueta(True, True, 0.7, True, 30) == "INCONCLUSIVE"
