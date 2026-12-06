from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from prl.portfolio_architecture.exp008 import run

CANDIDATAS = ["A_time_series_momentum", "B_trend_following", "C_momentum_breakout", "D_mean_reversion_rsi2"]


def _serie(fechas: pd.DatetimeIndex, retornos: np.ndarray, capital: float = 100_000.0) -> list[dict]:
    equity = capital * (1 + retornos).cumprod()
    equity = np.concatenate([[capital], equity])  # fila 0 = capital inicial, sin retorno aplicado todavia
    fechas_completas = pd.DatetimeIndex([fechas[0] - pd.Timedelta(days=1)]).append(fechas)
    return [{"date": str(f.date()), "equity": round(float(e), 4)} for f, e in zip(fechas_completas, equity)]


def _fabricar_datos(tmp_path, boundaries_rotas: bool = False):
    rng = np.random.default_rng(42)
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    # --- curvas de periodo completo: 300 dias habiles por candidata ---
    fechas_full = pd.bdate_range("2023-01-02", periods=300)
    candidatas_json = {}
    for i, c in enumerate(CANDIDATAS):
        retornos = rng.normal(0.0005 + i * 0.0001, 0.01, len(fechas_full))
        serie = _serie(fechas_full, retornos)
        candidatas_json[c] = {"resumen": {}, "serie": serie}

    baseline_json = {"capital_total": 100000.0, "pesos": {}, "friccion_por_lado_pct": 0.1,
                      "p0": {"resumen": {}, "serie": candidatas_json[CANDIDATAS[0]]["serie"]},
                      "buckets": {}, "candidatas_a_d_capital_pleno": candidatas_json}
    (data_dir / "baseline_p0_full_period.json").write_text(json.dumps(baseline_json))

    # --- 5 ventanas rolling, limites iguales entre candidatas (salvo si boundaries_rotas) ---
    windows_meta = []
    ancla = pd.Timestamp("2024-01-02")
    for w in range(1, 6):
        test_end = ancla + pd.DateOffset(months=4 * (w - 1))
        test_start = test_end - pd.DateOffset(months=3)
        train_start = test_start - pd.DateOffset(months=6)
        windows_meta.append((w, train_start, test_start, test_end))

    rolling_json = {}
    for ci, c in enumerate(CANDIDATAS):
        ventanas = []
        for (w, train_start, test_start, test_end) in windows_meta:
            ts = test_start
            te = test_end
            if boundaries_rotas and c == CANDIDATAS[-1] and w == 1:
                te = te + pd.Timedelta(days=5)  # rompe la consistencia a propósito
            fechas_v = pd.bdate_range(train_start, te)
            retornos_v = rng.normal(0.0003, 0.01, len(fechas_v))
            serie_v = _serie(fechas_v, retornos_v)
            ventanas.append({
                "window": w, "train_start": str(train_start.date()), "test_start": str(ts.date()), "test_end": str(te.date()),
                "metricas_oos": {}, "curva_train_a_test": serie_v,
            })
        rolling_json[c] = ventanas
    (data_dir / "rolling_windows_por_candidata.json").write_text(json.dumps(rolling_json))

    return data_dir


def test_run_produce_148_configuraciones_en_orden(tmp_path):
    data_dir = _fabricar_datos(tmp_path)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    resultado = run(data_dir, run_dir)

    assert resultado["n_trials"] == 148
    assert len(resultado["configuraciones"]) == 148
    nombres = [c["nombre"] for c in resultado["configuraciones"]]
    assert nombres[0] == "grilla_000"
    assert nombres[145] == "grilla_145"
    assert nombres[146] == "P1_equal_weight"
    assert nombres[147] == "P2_volatility_weight"


def test_run_pesos_suman_uno_y_etiqueta_valida(tmp_path):
    data_dir = _fabricar_datos(tmp_path)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    resultado = run(data_dir, run_dir)
    etiquetas_validas = {
        "VALIDATED", "REJECTED",
        "INCONCLUSIVE (ventana con datos insuficientes)",
        "INCONCLUSIVE (exactamente 3/5 ventanas positivas)",
        "INCONCLUSIVE (>=4/5 positivas pero una ventana aporta más del 60% del retorno compuesto)",
    }
    for cfg in resultado["configuraciones"]:
        assert sum(cfg["pesos"].values()) == pytest.approx(1.0, abs=1e-6)
        assert cfg["etiqueta_walkforward"] in etiquetas_validas
        assert len(cfg["ventanas_oos"]) == 5


def test_run_escribe_results_json_determinista(tmp_path):
    data_dir = _fabricar_datos(tmp_path)
    run_dir1 = tmp_path / "run1"
    run_dir1.mkdir()
    run_dir2 = tmp_path / "run2"
    run_dir2.mkdir()
    r1 = run(data_dir, run_dir1)
    r2 = run(data_dir, run_dir2)
    assert (run_dir1 / "results.json").exists()
    assert json.loads((run_dir1 / "results.json").read_text()) == json.loads((run_dir2 / "results.json").read_text())
    assert r1 == r2


def test_run_ventanas_inconsistentes_lanza(tmp_path):
    data_dir = _fabricar_datos(tmp_path, boundaries_rotas=True)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    with pytest.raises(ValueError):
        run(data_dir, run_dir)
