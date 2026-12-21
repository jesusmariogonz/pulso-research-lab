"""Prueba de integración del orquestador con datos SINTÉTICOS (no son datos de mercado)."""
import json

import numpy as np
import pandas as pd
import pytest

from prl.short_squeeze import evaluation, exp017
from prl.short_squeeze.exp017 import ajustar_ohlc, retorno_forward


def test_ajustar_ohlc_factor_y_division_por_cero():
    df = pd.DataFrame({
        "open": [110.0, 50.0], "high": [115.0, 55.0], "low": [105.0, 45.0],
        "close": [100.0, 0.0], "adj_close": [90.0, 10.0], "volume": [1000, 2000],
    })
    out = ajustar_ohlc(df)
    assert out.loc[0, "close"] == 90.0
    assert out.loc[0, "open"] == pytest.approx(99.0)
    assert pd.isna(out.loc[1, "open"])


def test_retorno_forward():
    precio = pd.Series([100.0, 110.0, 121.0, 100.0])
    r = retorno_forward(precio, 1)
    assert r.iloc[0] == pytest.approx(0.10)
    assert pd.isna(r.iloc[-1])


UNIVERSO_SINTETICO = [f"T{i:02d}" for i in range(10)]
SIN_MASSIVE = "SIN_MASSIVE"


def _ohlcv_desde_close(idx, close):
    return pd.DataFrame({
        "open": close, "high": close * 1.01, "low": close * 0.99,
        "close": close, "adj_close": close, "volume": pd.Series(1_000_000.0, index=idx),
    }, index=idx)


def _precio(idx, seed, mu, sd=0.02, inicio=10.0):
    r = np.random.default_rng(seed).normal(mu, sd, len(idx))
    return pd.Series(inicio * np.exp(np.cumsum(r)), index=idx)


@pytest.fixture
def inputs(tmp_path):
    d = tmp_path / "inputs"
    d.mkdir()
    massive_dir = tmp_path / "massive"
    massive_dir.mkdir()
    # Ventana corta, como la real de EXP-017 (~22 meses), más margen previo
    # para min_historia.
    idx = pd.bdate_range("2024-11-01", "2026-11-30")

    todos = UNIVERSO_SINTETICO + [SIN_MASSIVE]
    sv_filas, si_filas = [], []
    for i, t in enumerate(todos):
        mu = -0.0003 + 0.0010 * (i / len(todos))
        precio = _precio(idx, seed=i, mu=mu, sd=0.015 + 0.001 * (i % 4), inicio=5.0 + i)
        df = _ohlcv_desde_close(idx, precio)
        df.index.name = "date"
        df.to_parquet(d / f"{t}.parquet")

        # Diario (como el Reg SHO real) y con variación día a día (no
        # constante) — si no, el rolling std de zscore_nivel(20) da 0 y
        # short_volume_ratio_zscore_20d (una de las 4 columnas exigidas
        # por SHORT_PRESSURE_SCORE) sale NaN siempre, sin importar la
        # densidad de datos.
        ruido_sv = np.random.default_rng(1000 + i).normal(0.0, 0.02, len(idx))
        sv_filas.append(pd.DataFrame({
            "date": idx, "symbol": t,
            "short_volume_ratio": np.clip(0.1 + 0.03 * i + ruido_sv, 0.01, 0.99),
        }))

        settlements = idx[::15]
        si_filas.append(pd.DataFrame({
            "symbol": t, "settlement_date": settlements,
            "days_to_cover": 1.0 + 0.2 * i, "short_interest_change_pct": 0.01 * i,
        }))

        if t == SIN_MASSIVE:
            continue  # a propósito, sin archivo de Massive — no debe lanzar excepción

        apertura = (precio * 1.02).rename("open")
        barras = pd.DataFrame({"open": apertura.values}, index=idx + pd.Timedelta(hours=9, minutes=30))
        barras.index = barras.index.tz_localize("America/New_York")
        barras.to_parquet(massive_dir / f"{t}_15min.parquet")

    sv_path = tmp_path / "short_volume.parquet"
    si_path = tmp_path / "short_interest.parquet"
    pd.concat(sv_filas, ignore_index=True).to_parquet(sv_path)
    pd.concat(si_filas, ignore_index=True).to_parquet(si_path)

    universo_path = tmp_path / "universo.txt"
    universo_path.write_text("\n".join(todos + ["SIN_DATOS"]))

    return d, sv_path, si_path, massive_dir, universo_path


def test_run_escribe_results_con_las_claves_esperadas(inputs, tmp_path):
    d, sv_path, si_path, massive_dir, universo_path = inputs
    out = tmp_path / "run"
    out.mkdir()
    r = exp017.run(
        d, sv_path, si_path, massive_dir, universo_path, out,
        discovery_start="2025-02-01", discovery_end="2025-09-30",
        validation_end="2026-03-31", locked_end="2026-11-30",
        n_boot=15, n_placebos=15, n_particiones_pbo=4, seed=0,
    )
    guardado = json.loads((out / "results.json").read_text())

    for k in [
        "experiment", "n_simbolos_universo", "n_simbolos_con_datos", "fechas_t0",
        "n_variantes_grid_total", "n_variantes_sobreviven_filtro_soporte",
        "variant_id_ganador", "motivo", "metricas_locked", "n_horizontes_superados",
        "mejor_baseline_10d", "comparacion_bootstrap_vs_mejor_baseline", "dsr",
        "n_trials_dsr", "pbo", "n_variantes_pbo", "concentracion",
        "leave_one_ticker_out", "sensibilidad_vecinos", "placebo", "label", "notes",
    ]:
        assert k in guardado, k

    assert guardado["experiment"] == "EXP-017"
    assert guardado["n_trials_dsr"] == 30
    assert guardado["n_variantes_grid_total"] == 30
    assert guardado["label"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}
    assert r["label"] == guardado["label"]
    assert any("SIN_DATOS" in n for n in guardado["notes"])

    if guardado["variant_id_ganador"] is not None:
        assert set(guardado["metricas_locked"]) == {
            "ganador", "baseline_buy_hold", "baseline_solo_short_pressure",
            "baseline_solo_demand_trigger", "baseline_combo_ingenuo",
        }
        for m in guardado["metricas_locked"].values():
            assert {"5", "10", "20"} <= set(m)


def test_run_es_determinista(inputs, tmp_path):
    d, sv_path, si_path, massive_dir, universo_path = inputs
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    kwargs = dict(
        discovery_start="2025-02-01", discovery_end="2025-09-30",
        validation_end="2026-03-31", locked_end="2026-11-30",
        n_boot=10, n_placebos=10, n_particiones_pbo=4, seed=0,
    )
    exp017.run(d, sv_path, si_path, massive_dir, universo_path, a, **kwargs)
    exp017.run(d, sv_path, si_path, massive_dir, universo_path, b, **kwargs)
    assert (a / "results.json").read_text() == (b / "results.json").read_text()


def test_run_sin_variante_sobreviviente(inputs, tmp_path):
    d, sv_path, si_path, massive_dir, universo_path = inputs
    out = tmp_path / "run_sin_soporte"
    out.mkdir()
    r = exp017.run(
        d, sv_path, si_path, massive_dir, universo_path, out,
        discovery_start="2025-02-01", discovery_end="2025-09-30",
        validation_end="2026-03-31", locked_end="2026-11-30",
        min_senales_discovery=1_000_000,  # imposible de alcanzar -> ninguna variante sobrevive
        n_boot=10, n_placebos=10, n_particiones_pbo=4, seed=0,
    )
    assert r["label"] == "INCONCLUSIVE"
    assert r["motivo"] == "ninguna_variante_pasa_el_filtro_de_soporte"
    assert r["variant_id_ganador"] is None


def test_run_simbolo_sin_massive_no_lanza_excepcion(inputs, tmp_path):
    d, sv_path, si_path, massive_dir, universo_path = inputs
    out = tmp_path / "run_sin_massive"
    out.mkdir()
    r = exp017.run(
        d, sv_path, si_path, massive_dir, universo_path, out,
        discovery_start="2025-02-01", discovery_end="2025-09-30",
        validation_end="2026-03-31", locked_end="2026-11-30",
        n_boot=10, n_placebos=10, n_particiones_pbo=4, seed=0,
    )
    assert r["label"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}
    guardado = json.loads((out / "results.json").read_text())
    assert guardado["n_simbolos_con_massive"] == len(UNIVERSO_SINTETICO)


def test_run_usa_las_funciones_reales_de_evaluation_no_reimplementaciones_locales(inputs, tmp_path, monkeypatch):
    """El orquestador debe llamar a prl.short_squeeze.evaluation para toda
    la estadística (DSR, bootstrap, PBO, concentración, leave-one-out,
    placebo) — nunca reimplementar sus propias versiones simplificadas.
    Se verifica con monkeypatch: cada función real se envuelve para
    registrar que fue invocada; si el orquestador tiene una
    reimplementación local en su lugar, estos contadores quedan en 0."""
    d, sv_path, si_path, massive_dir, universo_path = inputs
    out = tmp_path / "run_llamadas"
    out.mkdir()

    llamadas = {"dsr": 0, "bootstrap": 0, "concentracion": 0, "leave_one_out": 0}

    original_dsr = evaluation.deflated_sharpe_ratio
    original_boot = evaluation.comparacion_bootstrap
    original_conc = evaluation.concentracion_maxima
    original_lto = evaluation.leave_one_ticker_out_signo

    def dsr_envuelto(*args, **kwargs):
        llamadas["dsr"] += 1
        return original_dsr(*args, **kwargs)

    def boot_envuelto(*args, **kwargs):
        llamadas["bootstrap"] += 1
        return original_boot(*args, **kwargs)

    def conc_envuelto(*args, **kwargs):
        llamadas["concentracion"] += 1
        return original_conc(*args, **kwargs)

    def lto_envuelto(*args, **kwargs):
        llamadas["leave_one_out"] += 1
        return original_lto(*args, **kwargs)

    monkeypatch.setattr(evaluation, "deflated_sharpe_ratio", dsr_envuelto)
    monkeypatch.setattr(evaluation, "comparacion_bootstrap", boot_envuelto)
    monkeypatch.setattr(evaluation, "concentracion_maxima", conc_envuelto)
    monkeypatch.setattr(evaluation, "leave_one_ticker_out_signo", lto_envuelto)

    r = exp017.run(
        d, sv_path, si_path, massive_dir, universo_path, out,
        discovery_start="2025-02-01", discovery_end="2025-09-30",
        validation_end="2026-03-31", locked_end="2026-11-30",
        n_boot=10, n_placebos=10, n_particiones_pbo=4, seed=0,
    )
    assert r["variant_id_ganador"] is not None, "la fixture debe producir un ganador para que esta prueba sea significativa"
    assert llamadas["dsr"] >= 1, "el DSR debe calcularse con evaluation.deflated_sharpe_ratio, no una reimplementación local"
    assert llamadas["concentracion"] >= 1, "la concentración debe calcularse con evaluation.concentracion_maxima"
    assert llamadas["leave_one_out"] >= 1, "leave-one-ticker-out debe calcularse con evaluation.leave_one_ticker_out_signo"
    assert llamadas["bootstrap"] >= 1, "el bootstrap pareado debe calcularse con evaluation.comparacion_bootstrap"
