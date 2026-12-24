import json

import numpy as np
import pandas as pd
import pytest

from prl.rate_regime import orchestrator


def _fixture(n=1500, seed=0, activos=("X", "Y", "Z", "W")):
    idx = pd.bdate_range("2010-01-04", periods=n)
    rng = np.random.default_rng(seed)
    precios = {}
    for i, a in enumerate(activos):
        ret = rng.normal(0.0003, 0.01, n)
        precios[a] = pd.Series(100.0 * np.cumprod(1.0 + ret), index=idx)
    # DGS10 sintetico: nivel con tendencia + ciclos, para generar variedad
    # de celdas de regimen a lo largo de la ventana.
    t = np.arange(n)
    dgs10_vals = 3.0 + 2.0 * np.sin(t / 250.0) + rng.normal(0, 0.05, n).cumsum() * 0.01
    dgs10 = pd.Series(dgs10_vals, index=idx)
    dtb3 = pd.Series(1.0 + 0.5 * np.sin(t / 300.0), index=idx)
    return idx, precios, dgs10, dtb3


def _fechas(idx):
    discovery_start = idx[0]
    discovery_end = idx[999]
    validation_end = idx[1299]
    locked_end = idx[-1]
    return discovery_start, discovery_end, validation_end, locked_end


def test_correr_modelo_b_resultado_completo(tmp_path):
    idx, precios, dgs10, dtb3 = _fixture()
    discovery_start, discovery_end, validation_end, locked_end = _fechas(idx)
    run_dir = tmp_path / "run1"
    out = orchestrator.correr_modelo_b(
        precios=precios, dgs10=dgs10, dtb3=dtb3,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        activos=list(precios.keys()), run_dir=run_dir,
        n_placebos=20, seed=0,
    )
    assert out["label_global"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}
    assert len(out["celdas"]) == 9
    for celda, info in out["celdas"].items():
        assert info["label"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}
        assert "n_episodios" in info
    assert (run_dir / "results.json").exists()
    contenido = json.loads((run_dir / "results.json").read_text())
    assert contenido["label_global"] == out["label_global"]


def test_correr_modelo_b_determinista(tmp_path):
    idx, precios, dgs10, dtb3 = _fixture()
    discovery_start, discovery_end, validation_end, locked_end = _fechas(idx)
    out1 = orchestrator.correr_modelo_b(
        precios=precios, dgs10=dgs10, dtb3=dtb3,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        activos=list(precios.keys()), run_dir=None, n_placebos=20, seed=0,
    )
    out2 = orchestrator.correr_modelo_b(
        precios=precios, dgs10=dgs10, dtb3=dtb3,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        activos=list(precios.keys()), run_dir=None, n_placebos=20, seed=0,
    )
    assert json.dumps(out1, sort_keys=True, default=str) == json.dumps(out2, sort_keys=True, default=str)


def test_correr_modelo_b_un_solo_activo(tmp_path):
    idx, precios, dgs10, dtb3 = _fixture(activos=("SOLO",))
    discovery_start, discovery_end, validation_end, locked_end = _fechas(idx)
    out = orchestrator.correr_modelo_b(
        precios=precios, dgs10=dgs10, dtb3=dtb3,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        activos=["SOLO"], run_dir=None, n_placebos=10, seed=0,
    )
    assert out["label_global"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}


def test_correr_modelo_b_reutiliza_backtest_y_evaluation_compartidos(monkeypatch):
    idx, precios, dgs10, dtb3 = _fixture(n=1500)
    discovery_start, discovery_end, validation_end, locked_end = _fechas(idx)

    llamadas_backtest = {"n": 0}
    original_backtest = orchestrator.ejecutar_backtest

    def backtest_envuelto(*args, **kwargs):
        llamadas_backtest["n"] += 1
        return original_backtest(*args, **kwargs)

    monkeypatch.setattr(orchestrator, "ejecutar_backtest", backtest_envuelto)

    llamadas_dsr = {"n": 0}
    original_dsr = orchestrator.dsr_modelo_b

    def dsr_envuelto(*args, **kwargs):
        llamadas_dsr["n"] += 1
        return original_dsr(*args, **kwargs)

    monkeypatch.setattr(orchestrator, "dsr_modelo_b", dsr_envuelto)

    orchestrator.correr_modelo_b(
        precios=precios, dgs10=dgs10, dtb3=dtb3,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        activos=list(precios.keys()), run_dir=None, n_placebos=10, seed=0,
    )
    assert llamadas_backtest["n"] > 0
    assert llamadas_dsr["n"] > 0


def test_correr_modelo_b_celda_sin_episodios_en_locked_no_lanza(tmp_path):
    # Ventana muy corta de locked-test (pocos meses) -> es probable que
    # varias de las 9 celdas no aparezcan nunca ahi; no debe lanzar excepcion
    # y esas celdas deben quedar INCONCLUSIVE con n_episodios=0.
    idx, precios, dgs10, dtb3 = _fixture(n=1100)
    discovery_start = idx[0]
    discovery_end = idx[899]
    validation_end = idx[1029]
    locked_end = idx[-1]  # locked-test de ~3 meses
    out = orchestrator.correr_modelo_b(
        precios=precios, dgs10=dgs10, dtb3=dtb3,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        activos=list(precios.keys()), run_dir=None, n_placebos=10, seed=0,
    )
    assert len(out["celdas"]) == 9
    for celda, info in out["celdas"].items():
        if info["n_episodios"] == 0:
            assert info["label"] == "INCONCLUSIVE"
