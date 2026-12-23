"""Prueba de integración de H-E con datos e insumos SINTÉTICOS."""
import json

import numpy as np
import pandas as pd
import pytest

# `exp011_e` todavía no existe (bloqueado por saldo insuficiente de DeepSeek
# a mitad de la construcción de EXP-011, ver RESULTADOS.md) — `importorskip`
# en vez de un import directo para que esta ÚNICA suite se salte con
# "skipped", no que rompa la colección de TODO `pytest -q` del repositorio
# con un ImportError mientras el módulo siga sin construirse.
exp011_e = pytest.importorskip("prl.intraday_adaptive.exp011_e")


REGIMENES = ["alcista_alta_vol", "alcista_baja_vol", "bajista_alta_vol", "bajista_baja_vol"]


# --------------------------------------------------------------------------- #
# decidir_mapa_regimen
# --------------------------------------------------------------------------- #


def test_decidir_mapa_regimen_siempre_las_4_claves():
    desempeno = {
        "A": {"alcista_alta_vol": {"retorno_medio": 0.01, "n_clusters": 15}},
        "B": {},
        "C": {},
        "D": {},
    }
    mapa = exp011_e.decidir_mapa_regimen(desempeno, min_operaciones_independientes=10)
    assert set(mapa.keys()) == set(REGIMENES)


def test_decidir_mapa_regimen_elige_mejor_con_soporte():
    desempeno = {
        "A": {"alcista_alta_vol": {"retorno_medio": 0.01, "n_clusters": 15}},
        "B": {"alcista_alta_vol": {"retorno_medio": 0.03, "n_clusters": 20}},
        "C": {"alcista_alta_vol": {"retorno_medio": 0.05, "n_clusters": 2}},  # sin soporte suficiente
        "D": {},
    }
    mapa = exp011_e.decidir_mapa_regimen(desempeno, min_operaciones_independientes=10)
    assert mapa["alcista_alta_vol"] == "B"


def test_decidir_mapa_regimen_sin_soporte_es_cash():
    desempeno = {
        "A": {"bajista_baja_vol": {"retorno_medio": 0.02, "n_clusters": 2}},
        "B": {},
        "C": {},
        "D": {},
    }
    mapa = exp011_e.decidir_mapa_regimen(desempeno, min_operaciones_independientes=10)
    assert mapa["bajista_baja_vol"] == "cash"


def test_decidir_mapa_regimen_retorno_negativo_no_califica():
    desempeno = {
        "A": {"bajista_alta_vol": {"retorno_medio": -0.01, "n_clusters": 50}},
        "B": {},
        "C": {},
        "D": {},
    }
    mapa = exp011_e.decidir_mapa_regimen(desempeno, min_operaciones_independientes=10)
    assert mapa["bajista_alta_vol"] == "cash"


# --------------------------------------------------------------------------- #
# seleccionar_posicion_por_regimen
# --------------------------------------------------------------------------- #


def _idx(n):
    return pd.date_range("2025-03-03 09:30:00", periods=n, freq="15min", tz="America/New_York")


def test_seleccionar_posicion_por_regimen_regimen_none_es_cero():
    idx = _idx(4)
    posiciones = {"A": pd.Series([1, 1, 1, 1], index=idx)}
    regimen_vigente = pd.Series([None, "alcista_alta_vol", None, "bajista_baja_vol"], index=idx)
    mapa = {"alcista_alta_vol": "A", "bajista_baja_vol": "A", "alcista_baja_vol": "cash", "bajista_alta_vol": "cash"}
    out = exp011_e.seleccionar_posicion_por_regimen(posiciones, regimen_vigente, mapa)
    assert list(out) == [0, 1, 0, 1]


def test_seleccionar_posicion_por_regimen_mapeo_a_cash_es_cero():
    idx = _idx(3)
    posiciones = {"A": pd.Series([1, -1, 1], index=idx)}
    regimen_vigente = pd.Series(["alcista_baja_vol"] * 3, index=idx)
    mapa = {"alcista_baja_vol": "cash", "alcista_alta_vol": "cash", "bajista_alta_vol": "cash", "bajista_baja_vol": "cash"}
    out = exp011_e.seleccionar_posicion_por_regimen(posiciones, regimen_vigente, mapa)
    assert list(out) == [0, 0, 0]


def test_seleccionar_posicion_por_regimen_barra_ausente_es_cero():
    idx = _idx(3)
    posiciones = {"A": pd.Series([1, 1], index=idx[:2])}
    regimen_vigente = pd.Series(["alcista_baja_vol"] * 3, index=idx)
    mapa = {"alcista_baja_vol": "A", "alcista_alta_vol": "cash", "bajista_alta_vol": "cash", "bajista_baja_vol": "cash"}
    out = exp011_e.seleccionar_posicion_por_regimen(posiciones, regimen_vigente, mapa)
    assert list(out) == [1, 1, 0]


# --------------------------------------------------------------------------- #
# run — fixture sintética con los 4 "ganadores" ya armados a mano
# --------------------------------------------------------------------------- #


BARRAS_POR_DIA = 20


def _indice_dias(n_dias, barras_por_dia=BARRAS_POR_DIA, inicio="2025-01-02"):
    dias = pd.bdate_range(inicio, periods=n_dias)
    partes = [
        pd.date_range(f"{d.date()} 09:30:00", periods=barras_por_dia, freq="15min", tz="America/New_York")
        for d in dias
    ]
    return partes[0].append(partes[1:]) if len(partes) > 1 else partes[0]


N_DIAS = 90
IDX = _indice_dias(N_DIAS)
N = len(IDX)

DISCOVERY_START = str(IDX[0].date())
DISCOVERY_END = str(IDX[(40 * BARRAS_POR_DIA) - 1].date())
VALIDATION_END = str(IDX[(65 * BARRAS_POR_DIA) - 1].date())
LOCKED_END = str(IDX[-1].date())


def _df_base(closes, highs, lows, vols):
    return pd.DataFrame({"open": closes, "high": highs, "low": lows, "close": closes, "volume": vols}, index=IDX)


def _simbolo_momentum():
    precios = [100.0]
    for i in range(1, N):
        dia = i // 8
        paso = 0.004 if (dia % 2 == 0) else -0.004
        precios.append(precios[-1] * (1 + paso))
    cierres = pd.Series(precios, index=IDX)
    return _df_base(cierres, cierres * 1.001, cierres * 0.999, pd.Series(1000.0, index=IDX))


def _simbolo_mercado():
    cierres = pd.Series([100.0 + i * 0.001 for i in range(N)], index=IDX)
    return _df_base(cierres, cierres * 1.0003, cierres * 0.9997, pd.Series(500.0, index=IDX))


@pytest.fixture
def datos_dir(tmp_path):
    d = tmp_path / "datos"
    d.mkdir()
    _simbolo_momentum().to_parquet(d / "MOM_15min.parquet")
    _simbolo_mercado().to_parquet(d / "MKT_15min.parquet")
    return d


def test_run_escribe_results_con_claves_esperadas(datos_dir, tmp_path):
    out = tmp_path / "run_e"
    out.mkdir()
    parametros_ganadores = {
        "A": {"ventana_momentum": 2, "umbral_momentum": 0.0015, "umbral_volumen": 0.0, "barras_de_tenencia": 2},
        "B": {"ventana_zscore": 8, "umbral_zscore": 1.5, "umbral_volumen": 0.0, "barras_de_tenencia": 2},
        "C": {"ventana_corta": 8, "ventana_larga": 78, "umbral_compresion": 0.7, "ventana_ruptura": 8, "barras_de_tenencia": 2},
        "D": {"ventana_agotamiento": 8, "umbral_rechazo": 0.35, "umbral_volumen": 1.5, "barras_de_tenencia": 2},
    }
    r = exp011_e.run(
        datos_dir, ["MOM", "MKT"], "MKT", parametros_ganadores,
        discovery_start=DISCOVERY_START, discovery_end=DISCOVERY_END,
        validation_end=VALIDATION_END, locked_end=LOCKED_END,
        run_dir=out, costo_por_lado=0.001, n_trials_conservador=625,
        n_placebos=20, seed=0, min_operaciones_independientes_regimen=10,
    )
    guardado = json.loads((out / "results.json").read_text())
    for k in [
        "mapa_regimen", "candidatos_insumo", "metricas_locked_ganadora", "metricas_bh_universo",
        "metricas_bh_spy", "metricas_cash", "dsr", "n_trials_dsr", "placebo", "label", "notes",
    ]:
        assert k in guardado, k
    assert set(guardado["mapa_regimen"].keys()) == set(REGIMENES)
    assert guardado["n_trials_dsr"] == 625
    assert guardado["label"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}
    assert r["label"] == guardado["label"]
