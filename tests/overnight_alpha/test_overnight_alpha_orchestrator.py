import json

import numpy as np
import pandas as pd
import pytest

from prl.overnight_alpha import orchestrator


def _precio_df(close, open_):
    close = np.asarray(close, dtype=float)
    open_ = np.asarray(open_, dtype=float)
    n = len(close)
    idx = pd.bdate_range("2019-01-02", periods=n)
    return pd.DataFrame(
        {
            "open": open_,
            "high": np.maximum(open_, close) * 1.001,
            "low": np.minimum(open_, close) * 0.999,
            "close": close,
            "adj_close": close,
            "volume": np.full(n, 1_000_000.0),
        },
        index=idx,
    )


def _fixture_senal_clara(n=400, seed=0):
    """10 simbolos con deriva overnight fija y distinta por simbolo
    (sin ruido en el tramo overnight, solo una onda COMUN a todos para
    dar varianza), y ruido intradia DISTINTO por simbolo que ensucia
    la señal tradicional (cierre-a-cierre) pero nunca la señal
    overnight pura. Un SPY con deriva mucho menor. Diseñado para que
    la variante ganadora (momentum overnight) supere claramente a SPY
    y al momentum tradicional en el locked-test."""
    syms = [f"A{i}" for i in range(10)]
    mu = np.linspace(-0.004, 0.004, 10)
    precios = {}
    for i, s in enumerate(syms):
        close = np.zeros(n)
        open_ = np.zeros(n)
        close[0] = 100.0
        open_[0] = 100.0
        for t in range(1, n):
            onda_comun = 0.01 * np.sin(2 * np.pi * t / 15)
            overnight = mu[i] + onda_comun
            o = close[t - 1] * (1 + overnight)
            ruido_intradia = 0.02 * np.sin(2 * np.pi * (t + i * 7) / 11)
            c = o * (1 + ruido_intradia)
            open_[t] = o
            close[t] = c
        precios[s] = _precio_df(close, open_)

    spy_close = np.zeros(n)
    spy_open = np.zeros(n)
    spy_close[0] = 100.0
    spy_open[0] = 100.0
    for t in range(1, n):
        spy_overnight = 0.0002 * np.sin(2 * np.pi * t / 40)
        o = spy_close[t - 1] * (1 + spy_overnight)
        c = o * (1 + 0.0001 * np.cos(2 * np.pi * t / 30))
        spy_open[t] = o
        spy_close[t] = c
    spy = _precio_df(spy_close, spy_open)
    return precios, spy


def _fixture_ruido_puro(n=400, seed=7):
    syms = [f"A{i}" for i in range(10)]
    rng = np.random.default_rng(seed)
    precios = {}
    for s in syms:
        close = np.zeros(n)
        open_ = np.zeros(n)
        close[0] = 100.0
        open_[0] = 100.0
        for t in range(1, n):
            overnight = rng.normal(0.0, 0.01)
            intradia = rng.normal(0.0, 0.01)
            o = close[t - 1] * (1 + overnight)
            c = o * (1 + intradia)
            open_[t] = o
            close[t] = c
        precios[s] = _precio_df(close, open_)

    spy_close = np.zeros(n)
    spy_open = np.zeros(n)
    spy_close[0] = 100.0
    spy_open[0] = 100.0
    for t in range(1, n):
        overnight = rng.normal(0.0, 0.005)
        o = spy_close[t - 1] * (1 + overnight)
        c = o * (1 + rng.normal(0.0, 0.005))
        spy_open[t] = o
        spy_close[t] = c
    spy = _precio_df(spy_close, spy_open)
    return precios, spy


def _fechas(precios):
    idx = next(iter(precios.values())).index
    discovery_start = idx[0]
    discovery_end = idx[249]
    validation_end = idx[319]
    locked_end = idx[-1]
    return discovery_start, discovery_end, validation_end, locked_end


def test_run_senal_clara_estructura_y_supera_benchmarks(tmp_path):
    precios, spy = _fixture_senal_clara()
    discovery_start, discovery_end, validation_end, locked_end = _fechas(precios)
    run_dir = tmp_path / "clara"
    out = orchestrator.run(
        precios=precios, spy=spy, run_dir=run_dir,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        min_historia=30, n_placebos=200, seed=0,
    )
    assert out["experiment"] == "EXP-021"
    assert out["n_variantes_grid_total"] == 16
    assert len(out["sharpe_validation_por_variante"]) == 16
    assert out["variant_id_ganador"] in out["sharpe_validation_por_variante"]
    assert out["label"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}
    assert (run_dir / "results.json").exists()
    contenido = json.loads((run_dir / "results.json").read_text())
    assert contenido["label"] == out["label"]

    ganador = out["metricas_locked"]["ganador"]
    spy_m = out["metricas_locked"]["spy_buy_hold"]
    trad_m = out["metricas_locked"]["momentum_tradicional"]
    assert ganador["cagr"] > spy_m["cagr"]
    assert ganador["cagr"] > trad_m["cagr"]
    # señal limpia y persistente: nunca debería caer en rechazo por DSR bajo
    assert out["dsr"] > 0.5
    assert out["label"] != "REJECTED"


def test_run_ruido_puro_da_rejected(tmp_path):
    precios, spy = _fixture_ruido_puro()
    discovery_start, discovery_end, validation_end, locked_end = _fechas(precios)
    run_dir = tmp_path / "ruido"
    out = orchestrator.run(
        precios=precios, spy=spy, run_dir=run_dir,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        min_historia=30, n_placebos=200, seed=0,
    )
    assert out["label"] == "REJECTED"
    assert out["dsr"] < 0.5 or np.isnan(out["dsr"])


def test_run_determinista(tmp_path):
    precios, spy = _fixture_senal_clara()
    discovery_start, discovery_end, validation_end, locked_end = _fechas(precios)
    out1 = orchestrator.run(
        precios=precios, spy=spy, run_dir=None,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        min_historia=30, n_placebos=50, seed=1,
    )
    out2 = orchestrator.run(
        precios=precios, spy=spy, run_dir=None,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        min_historia=30, n_placebos=50, seed=1,
    )
    assert json.dumps(out1, sort_keys=True, default=str) == json.dumps(out2, sort_keys=True, default=str)


def test_run_dir_none_no_escribe_disco(tmp_path):
    precios, spy = _fixture_senal_clara(n=380)
    discovery_start, discovery_end, validation_end, locked_end = _fechas(precios)
    out = orchestrator.run(
        precios=precios, spy=spy, run_dir=None,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        min_historia=30, n_placebos=50, seed=0,
    )
    assert "label" in out
    assert list(tmp_path.iterdir()) == []


def test_run_simbolo_deslistado_a_medio_camino_no_rompe(tmp_path):
    precios, spy = _fixture_senal_clara()
    discovery_start, discovery_end, validation_end, locked_end = _fechas(precios)
    # A0 deja de cotizar (NaN) desde la mitad del calendario.
    idx = precios["A0"].index
    deslistado = precios["A0"].copy()
    corte = len(idx) // 2
    deslistado.loc[idx[corte]:, ["open", "high", "low", "close", "adj_close"]] = np.nan
    precios = dict(precios)
    precios["A0"] = deslistado
    run_dir = tmp_path / "deslistado"
    out = orchestrator.run(
        precios=precios, spy=spy, run_dir=run_dir,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        min_historia=30, n_placebos=20, seed=0,
    )
    assert out["label"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}


def test_construir_paneles_shapes_y_columnas():
    precios, spy = _fixture_senal_clara(n=60)
    calendario = spy.index
    paneles = orchestrator.construir_paneles(precios, calendario)
    for clave in ("open", "close", "retorno_overnight", "retorno_intradia", "retorno_cierre_a_cierre", "elegible"):
        assert clave in paneles
        assert list(paneles[clave].columns) == list(precios.keys())
        assert list(paneles[clave].index) == list(calendario)
    assert paneles["elegible"].dtypes.apply(lambda d: d == bool or str(d) == "boolean").all()
