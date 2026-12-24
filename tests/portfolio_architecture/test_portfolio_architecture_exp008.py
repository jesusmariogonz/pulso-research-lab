from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from prl.portfolio_architecture import exp008
from prl.portfolio_architecture.exp008 import run, run_estudio_completo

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


# ===================== run_estudio_completo (adenda P3-P8 + overlay) =====================

def _agregar_overlay(data_dir, pesos_p0=None):
    """Agrega overlay_exposure_e.json y el peso de P0 al fixture ya escrito por _fabricar_datos."""
    rng = np.random.default_rng(7)
    f = pd.bdate_range("2022-06-01", "2026-06-01")
    # Exposicion mayormente 1.0, con algunos tramos reducidos para que el
    # overlay tenga un efecto medible y no sea un no-op trivial.
    exposure_vals = np.ones(len(f))
    exposure_vals[50:70] = 0.75
    exposure_vals[400:430] = 0.5
    serie = [
        {"date": str(d.date()), "score": 0.0, "level": 0, "exposure": float(e)}
        for d, e in zip(f, exposure_vals)
    ]
    payload = {"descripcion": "fixture de prueba", "parametros": {}, "serie": serie}
    (data_dir / "overlay_exposure_e.json").write_text(json.dumps(payload))

    baseline_json = json.loads((data_dir / "baseline_p0_full_period.json").read_text())
    baseline_json["pesos"] = pesos_p0 or {"largo_plazo": 0.4, "mediano_plazo": 0.35, "riesgo_alto": 0.25}
    (data_dir / "baseline_p0_full_period.json").write_text(json.dumps(baseline_json))


def _fabricar_datos_completo(tmp_path, boundaries_rotas: bool = False):
    data_dir = _fabricar_datos(tmp_path, boundaries_rotas=boundaries_rotas)
    _agregar_overlay(data_dir)
    return data_dir


def test_run_estudio_completo_300_configuraciones_en_orden(tmp_path):
    data_dir = _fabricar_datos_completo(tmp_path)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    resultado = run_estudio_completo(data_dir, run_dir)

    assert resultado["n_trials"] == 300
    assert len(resultado["configuraciones"]) == 300
    nombres = [c["nombre"] for c in resultado["configuraciones"]]
    assert nombres[0] == "grilla_000"
    assert nombres[145] == "grilla_145"
    assert nombres[146] == "grilla_overlay_000"
    assert nombres[291] == "grilla_overlay_145"
    assert nombres[292] == "P1_equal_weight"
    assert nombres[293] == "P2_volatility_weight"
    assert nombres[294:300] == [
        "P3_risk_parity",
        "P4_calmar_optimization",
        "P5_sharpe_optimization",
        "P6_minimum_drawdown",
        "P7_baseline_overlay",
        "P8_mejor_restringido_por_robustez",
    ]


def test_run_estudio_completo_tipos_y_forma(tmp_path):
    data_dir = _fabricar_datos_completo(tmp_path)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    resultado = run_estudio_completo(data_dir, run_dir)
    por_nombre = {c["nombre"]: c for c in resultado["configuraciones"]}

    for nombre in ("grilla_000", "grilla_overlay_000", "P1_equal_weight", "P2_volatility_weight", "P7_baseline_overlay"):
        cfg = por_nombre[nombre]
        assert cfg["tipo"] == "fijo"
        assert sum(cfg["pesos"].values()) == pytest.approx(1.0, abs=1e-6)
        assert len(cfg["ventanas_oos"]) == 5
        assert "oos_realizado" not in cfg

    for nombre in ("P3_risk_parity", "P4_calmar_optimization", "P5_sharpe_optimization", "P6_minimum_drawdown", "P8_mejor_restringido_por_robustez"):
        cfg = por_nombre[nombre]
        assert cfg["tipo"] == "seleccionado_por_ventana"
        assert cfg["metricas_periodo_completo_es_descriptivo"] is True
        assert len(cfg["pesos_por_ventana"]) == 5
        for pv in cfg["pesos_por_ventana"]:
            assert sum(pv["pesos"].values()) == pytest.approx(1.0, abs=1e-6)
            assert "respaldo_equal_weight" in pv
        assert len(cfg["ventanas_oos"]) == 5
        assert "oos_realizado" in cfg
        assert "metricas" in cfg["oos_realizado"]


def test_run_estudio_completo_grilla_sin_overlay_coincide_con_run(tmp_path):
    """La grilla SIN overlay debe dar métricas idénticas a `run()` original
    (mismos pesos fijos, mismos datos) — solo cambia `n_trials` (y por
    tanto `dsr`), nunca `metricas_periodo_completo` ni `ventanas_oos`."""
    data_dir = _fabricar_datos_completo(tmp_path)

    run_dir_v1 = tmp_path / "v1"
    run_dir_v1.mkdir()
    r1 = run(data_dir, run_dir_v1)

    run_dir_v2 = tmp_path / "v2"
    run_dir_v2.mkdir()
    r2 = run_estudio_completo(data_dir, run_dir_v2)

    por_nombre_v2 = {c["nombre"]: c for c in r2["configuraciones"]}
    for cfg1 in r1["configuraciones"]:
        if not cfg1["nombre"].startswith("grilla_") and cfg1["nombre"] not in ("P1_equal_weight", "P2_volatility_weight"):
            continue
        cfg2 = por_nombre_v2[cfg1["nombre"]]
        assert cfg2["pesos"] == cfg1["pesos"]
        assert cfg2["metricas_periodo_completo"] == cfg1["metricas_periodo_completo"]
        assert cfg2["ventanas_oos"] == cfg1["ventanas_oos"]
        assert cfg2["etiqueta_walkforward"] == cfg1["etiqueta_walkforward"]
        # dsr puede (y en general debe) diferir: n_trials distinto (148 vs 300).


def test_run_estudio_completo_overlay_no_cambia_pesos_pero_si_metricas(tmp_path):
    data_dir = _fabricar_datos_completo(tmp_path)
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    resultado = run_estudio_completo(data_dir, run_dir)
    por_nombre = {c["nombre"]: c for c in resultado["configuraciones"]}

    sin = por_nombre["grilla_010"]
    con = por_nombre["grilla_overlay_010"]
    assert sin["pesos"] == con["pesos"]
    # Con exposicion reducida en algun tramo, las metricas de periodo
    # completo no deberian ser identicas (el overlay recorta retorno en
    # los dias de exposicion < 1.0 dentro del rango de datos del fixture).
    assert sin["metricas_periodo_completo"] != con["metricas_periodo_completo"]


def test_run_estudio_completo_determinista(tmp_path):
    data_dir = _fabricar_datos_completo(tmp_path)
    run_dir1 = tmp_path / "run1"
    run_dir1.mkdir()
    run_dir2 = tmp_path / "run2"
    run_dir2.mkdir()
    r1 = run_estudio_completo(data_dir, run_dir1)
    r2 = run_estudio_completo(data_dir, run_dir2)
    assert (run_dir1 / "results.json").exists()
    assert json.loads((run_dir1 / "results.json").read_text()) == json.loads((run_dir2 / "results.json").read_text())
    assert r1 == r2


def test_curva_oos_realizada_sin_solape_y_cambia_de_pesos(tmp_path):
    """Prueba de caja blanca: la curva realizada no debe repetir fechas
    (las ventanas de test se solapan, la curva stitched no debe) y debe
    cubrir desde el test_start de la ventana 1 hasta el test_end de la
    ventana 5."""
    data_dir = _fabricar_datos_completo(tmp_path)
    with (data_dir / "rolling_windows_por_candidata.json").open() as f:
        rolling_json = json.load(f)
    candidatas = CANDIDATAS
    ventanas_meta = exp008._validar_ventanas(rolling_json, candidatas)

    pesos_por_ventana = [
        {"A_time_series_momentum": 0.25, "B_trend_following": 0.25, "C_momentum_breakout": 0.25, "D_mean_reversion_rsi2": 0.25}
        for _ in ventanas_meta
    ]
    curva = exp008._curva_oos_realizada(ventanas_meta, candidatas, pesos_por_ventana)
    assert curva.index.is_unique
    assert curva.index.min() == ventanas_meta[0]["test_start"]
    assert curva.index.max() == ventanas_meta[-1]["test_end"]


def test_seleccionar_pesos_ventana_usa_solo_train(tmp_path):
    """Si se le pasa una ventana de TRAIN manipulada artificialmente para
    favorecer una candidata, la selección debe reflejar ESE train, no el
    resto de los datos (confirma que no hay fuga hacia otras fechas)."""
    f = pd.bdate_range("2024-01-01", periods=300)
    rng = np.random.default_rng(1)
    candidatas = CANDIDATAS
    grilla = [
        {"A_time_series_momentum": 1.0, "B_trend_following": 0.0, "C_momentum_breakout": 0.0, "D_mean_reversion_rsi2": 0.0},
        {"A_time_series_momentum": 0.0, "B_trend_following": 1.0, "C_momentum_breakout": 0.0, "D_mean_reversion_rsi2": 0.0},
    ]
    # Grilla simplificada e invalida para `grilla_pesos` real (pesos de 100%),
    # pero valida para probar `_seleccionar_pesos_ventana` de forma aislada.
    train_dict_a_gana = {
        "A_time_series_momentum": pd.Series(np.full(50, 0.01), index=f[:50]),
        "B_trend_following": pd.Series(np.full(50, -0.01), index=f[:50]),
        "C_momentum_breakout": pd.Series(np.zeros(50), index=f[:50]),
        "D_mean_reversion_rsi2": pd.Series(np.zeros(50), index=f[:50]),
    }
    pesos, info = exp008._seleccionar_pesos_ventana("P5_sharpe_optimization", candidatas, train_dict_a_gana, grilla)
    assert pesos == grilla[0]  # A, con retorno positivo constante, gana en Sharpe
    assert info["respaldo_equal_weight"] is False
