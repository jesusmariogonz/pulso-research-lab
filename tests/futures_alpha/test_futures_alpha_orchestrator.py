import numpy as np
import pandas as pd
import pytest

from prl.futures_alpha.orchestrator import run


def _idx(n, inicio="2020-01-01"):
    return pd.bdate_range(inicio, periods=n)


def _especificaciones(nombres):
    return {
        n: {"multiplicador": 1.0, "margen_placeholder_usd": 100.0, "comision_redondo_usd": 1.0}
        for n in nombres
    }


def _precios_base(n_dias=140, seed=0):
    rng = np.random.default_rng(seed)
    idx = _idx(n_dias)
    precios = {}
    # A: tendencia alcista persistente
    precios["A"] = pd.Series(100.0 * np.cumprod(1.0 + 0.004 + rng.normal(0, 0.002, n_dias)), index=idx)
    # B: tendencia bajista persistente
    precios["B"] = pd.Series(100.0 * np.cumprod(1.0 - 0.004 + rng.normal(0, 0.002, n_dias)), index=idx)
    # C: ruido puro alrededor de un nivel plano
    precios["C"] = pd.Series(100.0 * np.cumprod(1.0 + rng.normal(0, 0.006, n_dias)), index=idx)
    # D: ruido puro, otra semilla
    precios["D"] = pd.Series(50.0 * np.cumprod(1.0 + rng.normal(0, 0.006, n_dias)), index=idx)
    return precios


def _args_base():
    precios = _precios_base()
    idx = precios["A"].index
    return dict(
        precios=precios,
        especificaciones=_especificaciones(precios.keys()),
        ventanas=(5, 10, 20),
        discovery_start=idx[0],
        discovery_end=idx[59],
        validation_end=idx[99],
        locked_end=idx[-1],
        periodos_por_anio=252.0,
        min_historia=10,
        n_trials_dsr=3,
        tamano_bloque_bootstrap=5,
        n_replicas_bootstrap=200,
        n_placebos=200,
        seed=0,
    )


# --------------------------------------------------------------------------- #
# 1. Corrida sintetica basica
# --------------------------------------------------------------------------- #


def test_run_no_lanza_y_resultado_tiene_todas_las_variantes():
    out = run(**_args_base())
    assert set(out["sharpe_validation_por_variante"].keys()) == {"w5", "w10", "w20"}
    assert out["variant_id_ganador"] in {"w5", "w10", "w20"}
    assert out["label"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}
    assert "dsr" in out
    assert "placebo" in out
    assert "bootstrap_vs_buy_hold" in out


def test_run_escribe_results_json(tmp_path):
    args = _args_base()
    args["run_dir"] = tmp_path / "corrida"
    run(**args)
    assert (tmp_path / "corrida" / "results.json").exists()


# --------------------------------------------------------------------------- #
# 2. Instrumento deslistado a medio camino
# --------------------------------------------------------------------------- #


def test_run_instrumento_deslistado_no_rompe():
    args = _args_base()
    precios = dict(args["precios"])
    serie = precios["D"].copy()
    serie.iloc[80:] = np.nan
    precios["D"] = serie
    args["precios"] = precios
    out = run(**args)
    assert out["variant_id_ganador"] in {"w5", "w10", "w20"}


# --------------------------------------------------------------------------- #
# 3. Ventanas mas largas que el tramo -> retorno de portafolio 0.0 exacto
# --------------------------------------------------------------------------- #


def test_run_ventana_mayor_que_todo_el_tramo_da_cero_sin_senal():
    precios = _precios_base(n_dias=60)
    idx = precios["A"].index
    especificaciones = _especificaciones(precios.keys())
    out = run(
        precios=precios,
        especificaciones=especificaciones,
        ventanas=(1000,),
        discovery_start=idx[0],
        discovery_end=idx[19],
        validation_end=idx[39],
        locked_end=idx[-1],
        periodos_por_anio=252.0,
        min_historia=10,
        n_trials_dsr=1,
        tamano_bloque_bootstrap=5,
        n_replicas_bootstrap=50,
        n_placebos=50,
        seed=0,
    )
    # con ventana=1000 nunca se completa la ventana rolling -> nunca hay señal
    assert out["sharpe_validation_por_variante"]["w1000"] == float("-inf")


# --------------------------------------------------------------------------- #
# 4. Debe llamar a evaluation.*, no reimplementar las formulas
# --------------------------------------------------------------------------- #


def test_run_llama_a_evaluation_dsr_bootstrap_placebo(monkeypatch):
    import prl.futures_alpha.evaluation as ev

    llamadas = {"dsr": 0, "bootstrap": 0, "placebo": 0}

    dsr_real = ev.dsr_variante
    bootstrap_real = ev.bootstrap_comparacion
    placebo_real = ev.control_placebo

    def fake_dsr(*a, **k):
        llamadas["dsr"] += 1
        return dsr_real(*a, **k)

    def fake_bootstrap(*a, **k):
        llamadas["bootstrap"] += 1
        return bootstrap_real(*a, **k)

    def fake_placebo(*a, **k):
        llamadas["placebo"] += 1
        return placebo_real(*a, **k)

    monkeypatch.setattr(ev, "dsr_variante", fake_dsr)
    monkeypatch.setattr(ev, "bootstrap_comparacion", fake_bootstrap)
    monkeypatch.setattr(ev, "control_placebo", fake_placebo)

    run(**_args_base())

    assert llamadas["dsr"] == 1
    assert llamadas["bootstrap"] == 1
    assert llamadas["placebo"] == 1


# --------------------------------------------------------------------------- #
# 5. Casos diseñados para VALIDATED y REJECTED
# --------------------------------------------------------------------------- #


def test_run_caso_disenado_rejected_todo_ruido():
    n_dias = 140
    idx = _idx(n_dias)
    rng = np.random.default_rng(1)
    precios = {
        n: pd.Series(100.0 * np.cumprod(1.0 + rng.normal(0, 0.01, n_dias)), index=idx)
        for n in ("A", "B", "C", "D")
    }
    args = _args_base()
    args["precios"] = precios
    args["especificaciones"] = _especificaciones(precios.keys())
    out = run(**args)
    assert out["label"] in {"REJECTED", "INCONCLUSIVE"}


def test_run_caso_disenado_validated_tendencia_fuerte_y_barata():
    n_dias = 300
    idx = _idx(n_dias)
    rng = np.random.default_rng(2)
    precios = {}
    for i, n in enumerate(("A", "B", "C", "D")):
        drift = 0.006 if i % 2 == 0 else -0.006
        precios[n] = pd.Series(
            100.0 * np.cumprod(1.0 + drift + rng.normal(0, 0.0005, n_dias)), index=idx
        )
    especificaciones = {
        n: {"multiplicador": 1.0, "margen_placeholder_usd": 100.0, "comision_redondo_usd": 0.0}
        for n in precios
    }
    out = run(
        precios=precios,
        especificaciones=especificaciones,
        ventanas=(5, 10, 20),
        discovery_start=idx[0],
        discovery_end=idx[99],
        validation_end=idx[199],
        locked_end=idx[-1],
        periodos_por_anio=252.0,
        min_historia=10,
        n_trials_dsr=3,
        tamano_bloque_bootstrap=5,
        n_replicas_bootstrap=500,
        n_placebos=500,
        seed=0,
    )
    assert out["label"] == "VALIDATED"
