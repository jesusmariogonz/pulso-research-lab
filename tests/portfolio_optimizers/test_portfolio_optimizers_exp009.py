from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from prl.portfolio_optimizers import exp009_portfolios as exp009
from prl.portfolio_optimizers import markowitz


# --------------------------------------------------------------------------- #
# ventanas_walkforward
# --------------------------------------------------------------------------- #


def test_ventanas_walkforward_caso_exacto_8_ventanas():
    fecha_inicio = pd.Timestamp("2020-01-01")
    fecha_fin = pd.Timestamp("2023-01-01")
    ventanas = exp009.ventanas_walkforward(
        fecha_inicio, fecha_fin, train_meses=12, test_meses=3, paso_meses=3
    )
    assert len(ventanas) == 8
    for k, v in enumerate(ventanas, start=1):
        train_start_esperado = fecha_inicio + pd.DateOffset(months=3 * (k - 1))
        test_start_esperado = train_start_esperado + pd.DateOffset(months=12)
        test_end_esperado = test_start_esperado + pd.DateOffset(months=3)
        assert v["window"] == k
        assert v["train_start"] == train_start_esperado
        assert v["test_start"] == test_start_esperado
        assert v["test_end"] == test_end_esperado
    assert ventanas[-1]["test_end"] == fecha_fin


def test_ventanas_walkforward_ultima_ventana_truncada_pero_suficiente():
    fecha_inicio = pd.Timestamp("2020-01-01")
    test_start_1 = fecha_inicio + pd.DateOffset(months=12)
    fecha_fin = pd.bdate_range(start=test_start_1, periods=26)[-1]  # 25 dias habiles despues

    ventanas = exp009.ventanas_walkforward(
        fecha_inicio, fecha_fin, train_meses=12, test_meses=3, paso_meses=3
    )
    assert len(ventanas) == 1
    assert ventanas[0]["test_start"] == test_start_1
    assert ventanas[0]["test_end"] == fecha_fin  # truncada a fecha_fin


def test_ventanas_walkforward_ultima_ventana_descartada_si_muy_corta():
    fecha_inicio = pd.Timestamp("2020-01-01")
    test_start_1 = fecha_inicio + pd.DateOffset(months=12)
    fecha_fin = pd.bdate_range(start=test_start_1, periods=11)[-1]  # 10 dias habiles: <20

    ventanas = exp009.ventanas_walkforward(
        fecha_inicio, fecha_fin, train_meses=12, test_meses=3, paso_meses=3
    )
    assert ventanas == []


def test_ventanas_walkforward_fecha_fin_antes_de_primera_ventana():
    fecha_inicio = pd.Timestamp("2020-01-01")
    fecha_fin = pd.Timestamp("2020-06-01")  # antes de completar 12 meses de train
    ventanas = exp009.ventanas_walkforward(
        fecha_inicio, fecha_fin, train_meses=12, test_meses=3, paso_meses=3
    )
    assert ventanas == []


# --------------------------------------------------------------------------- #
# cargar_precios
# --------------------------------------------------------------------------- #


def _escribir_parquet(data_dir, ticker, fechas, precios):
    df = pd.DataFrame({"adj_close": precios}, index=pd.DatetimeIndex(fechas, name="date"))
    df.to_parquet(data_dir / f"{ticker}.parquet")


def test_cargar_precios_inner_join_y_recorte(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()

    fechas_t1 = pd.bdate_range("2020-01-01", "2020-03-31")
    fechas_t2 = pd.bdate_range("2020-02-01", "2020-04-30")  # no cubre enero

    _escribir_parquet(data_dir, "T1", fechas_t1, np.arange(len(fechas_t1), dtype=float) + 100.0)
    _escribir_parquet(data_dir, "T2", fechas_t2, np.arange(len(fechas_t2), dtype=float) + 50.0)

    precios = exp009.cargar_precios(data_dir, ["T1", "T2"], "2020-01-01", "2020-04-30")

    assert list(precios.columns) == ["T1", "T2"] or set(precios.columns) == {"T1", "T2"}
    # Solo fechas comunes a T1 y T2 (desde 2020-02-01, que es cuando ambos tienen dato)
    assert precios.index.min() >= pd.Timestamp("2020-02-01")
    assert precios.index.max() <= pd.Timestamp("2020-03-31")
    # Valor exacto en una fecha conocida
    fecha_prueba = pd.Timestamp("2020-02-03")
    fila = precios.loc[fecha_prueba]
    valor_t1_esperado = float(fechas_t1.get_loc(fecha_prueba)) + 100.0
    valor_t2_esperado = float(fechas_t2.get_loc(fecha_prueba)) + 50.0
    assert fila["T1"] == pytest.approx(valor_t1_esperado)
    assert fila["T2"] == pytest.approx(valor_t2_esperado)


def test_cargar_precios_lanza_si_falta_archivo(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    fechas = pd.bdate_range("2020-01-01", "2020-03-31")
    _escribir_parquet(data_dir, "T1", fechas, np.full(len(fechas), 100.0))
    with pytest.raises(ValueError):
        exp009.cargar_precios(data_dir, ["T1", "NOEXISTE"], "2020-01-01", "2020-03-31")


def test_cargar_precios_lanza_si_sin_datos_en_rango(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    fechas = pd.bdate_range("2020-01-01", "2020-03-31")
    _escribir_parquet(data_dir, "T1", fechas, np.full(len(fechas), 100.0))
    with pytest.raises(ValueError):
        exp009.cargar_precios(data_dir, ["T1"], "2021-01-01", "2021-03-31")


# --------------------------------------------------------------------------- #
# run() — prueba de humo end-to-end con universo pequeño pero realista
# (monkeypatch del UNIVERSO del módulo para no requerir los 65 tickers reales)
# --------------------------------------------------------------------------- #


#  peso_maximo real de la orquestación es 0.15; con solo 6 activos
# 6*0.15=0.9 < 1.0 es infactible (ver test de markowitz). Se agregan 2
# "rellenos" (GLD, VNQ) para que 8*0.15=1.2 sea holgadamente factible,
# sin afectar la fórmula exacta de Growth60 (que solo pesa los 6 de
# siempre; GLD/VNQ quedan en 0% ahí).
UNIVERSO_PRUEBA = ["SPY", "EFA", "EEM", "TLT", "IEF", "LQD", "GLD", "VNQ"]


def _fabricar_universo_sintetico(tmp_path, meses=45, seed=0):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    fechas = pd.bdate_range("2015-01-02", periods=22 * meses)  # ~22 dias habiles/mes
    rng = np.random.default_rng(seed)
    for i, t in enumerate(UNIVERSO_PRUEBA):
        drift = 0.0002 + i * 0.00005
        vol = 0.006 + i * 0.001
        precios = 100.0 * np.cumprod(1 + rng.normal(drift, vol, len(fechas)))
        _escribir_parquet(data_dir, t, fechas, precios)
    return data_dir, fechas


def test_run_estructura_y_pesos_benchmarks_exactos(tmp_path, monkeypatch):
    monkeypatch.setattr(exp009, "UNIVERSO", UNIVERSO_PRUEBA)
    monkeypatch.setattr(exp009, "MC_N_ESCENARIOS", 20)  # 1000 es el valor real; 20 basta para una prueba de humo
    data_dir, fechas = _fabricar_universo_sintetico(tmp_path, meses=45, seed=1)
    run_dir = tmp_path / "run"

    resultado = exp009.run(data_dir=data_dir, run_dir=run_dir)

    assert (run_dir / "resultados.json").exists()
    with open(run_dir / "resultados.json") as f:
        en_disco = json.load(f)
    assert en_disco == resultado or en_disco == json.loads(json.dumps(resultado, default=str))

    assert resultado["n_trials"] == 3
    assert len(resultado["ventanas"]) >= 1

    candidatos = resultado["candidatos"]
    for nombre in ["markowitz", "monte_carlo", "cvar", "equal_weight", "growth60"]:
        assert nombre in candidatos
        assert "pesos_ultimo_rebalanceo" in candidatos[nombre]
        assert "metricas_ventanas" in candidatos[nombre]
        assert "metricas_promedio" in candidatos[nombre]

    for nombre in ["markowitz", "monte_carlo", "cvar"]:
        assert "dsr" in candidatos[nombre]
        assert "cumple_criterio_exito" in candidatos[nombre]

    # Equal Weight: pesos exactos 1/n por activo.
    n = len(UNIVERSO_PRUEBA)
    pesos_ew = candidatos["equal_weight"]["pesos_ultimo_rebalanceo"]
    for t in UNIVERSO_PRUEBA:
        assert pesos_ew[t] == pytest.approx(1.0 / n, abs=1e-9)

    # Growth60: 60% equal-weight {SPY,EFA,EEM} + 40% equal-weight {TLT,IEF,LQD}.
    pesos_g60 = candidatos["growth60"]["pesos_ultimo_rebalanceo"]
    for t in ["SPY", "EFA", "EEM"]:
        assert pesos_g60[t] == pytest.approx(0.20, abs=1e-9)
    for t in ["TLT", "IEF", "LQD"]:
        assert pesos_g60[t] == pytest.approx(0.4 / 3.0, abs=1e-9)


# --------------------------------------------------------------------------- #
# Corrección de diseño #1 (PREREGISTRATION.md): _opt_markowitz y
# _opt_monte_carlo deben usar la restricción de retorno mínimo = retorno de
# Equal Weight de la ventana, no el portafolio tangente / mínima varianza
# pura sin ancla de retorno.
# --------------------------------------------------------------------------- #


def _retornos_con_artefacto_cash_like(n=800, seed=0):
    # Diseñado para reproducir el artefacto documentado en RESULTADOS.md:
    # un activo "cash-like" (CASH) con retorno bajo pero varianza mínima, y
    # otros activos con retorno mucho mayor pero más volátiles. Sin piso de
    # retorno, mínima varianza pura concentra todo en CASH.
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2015-01-01", periods=n, freq="B")
    cash = rng.normal(0.0001 / 252, np.sqrt(0.0001 / 252), n)
    riesgo_a = rng.normal(0.12 / 252, np.sqrt(0.04 / 252), n)
    riesgo_b = rng.normal(0.10 / 252, np.sqrt(0.03 / 252), n)
    return pd.DataFrame({"CASH": cash, "A": riesgo_a, "B": riesgo_b}, index=idx)


def test_opt_markowitz_respeta_piso_de_retorno_equal_weight():
    retornos = _retornos_con_artefacto_cash_like()
    exp009.PESO_MAXIMO, peso_max_anterior = 0.6, exp009.PESO_MAXIMO
    try:
        res = exp009._opt_markowitz(retornos)
    finally:
        exp009.PESO_MAXIMO = peso_max_anterior

    mu = markowitz.retornos_esperados(retornos)
    retorno_equal_weight = float(mu.mean())
    pesos = res["pesos"]
    retorno_logrado = sum(pesos[a] * float(mu[a]) for a in pesos)

    # El piso debe ser vinculante aquí: CASH por sí solo (mínima varianza
    # pura) no alcanzaría el retorno de Equal Weight.
    assert retorno_logrado >= retorno_equal_weight - 1e-6
    # Y el artefacto documentado (concentrar casi todo en CASH) ya no debe
    # ocurrir: con el piso vinculante, CASH no puede ser ~100% del portafolio.
    assert pesos["CASH"] < 0.9


def test_opt_monte_carlo_respeta_piso_de_retorno_equal_weight():
    retornos = _retornos_con_artefacto_cash_like(seed=1)
    exp009.PESO_MAXIMO, peso_max_anterior = 0.6, exp009.PESO_MAXIMO
    exp009.MC_N_ESCENARIOS, mc_n_anterior = 15, exp009.MC_N_ESCENARIOS
    try:
        res = exp009._opt_monte_carlo(retornos)
    finally:
        exp009.PESO_MAXIMO = peso_max_anterior
        exp009.MC_N_ESCENARIOS = mc_n_anterior

    mu = markowitz.retornos_esperados(retornos)
    retorno_equal_weight = float(mu.mean())
    pesos = res["pesos"]
    retorno_logrado = sum(pesos[a] * float(mu[a]) for a in pesos)

    assert retorno_logrado >= retorno_equal_weight - 1e-6
    assert pesos["CASH"] < 0.9


def test_run_es_determinista(tmp_path, monkeypatch):
    monkeypatch.setattr(exp009, "UNIVERSO", UNIVERSO_PRUEBA)
    monkeypatch.setattr(exp009, "MC_N_ESCENARIOS", 20)
    data_dir, _ = _fabricar_universo_sintetico(tmp_path, meses=45, seed=2)

    r1 = exp009.run(data_dir=data_dir, run_dir=tmp_path / "run1")
    r2 = exp009.run(data_dir=data_dir, run_dir=tmp_path / "run2")

    assert json.dumps(r1, sort_keys=True, default=str) == json.dumps(r2, sort_keys=True, default=str)
