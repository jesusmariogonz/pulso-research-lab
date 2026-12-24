from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import prl.lead_lag.orchestrator as orchestrator
from prl.lead_lag.grid import build_grid


def _fechas(n: int, start: str = "2010-01-04") -> pd.DatetimeIndex:
    return pd.bdate_range(start, periods=n)


def _precio_desde_retornos(retornos: np.ndarray, fechas: pd.DatetimeIndex, nivel_inicial: float = 100.0) -> pd.Series:
    return pd.Series(nivel_inicial * np.cumprod(1.0 + retornos), index=fechas)


def _par_lead_lag(n: int, seed: int, b1: float = 3.0, start: str = "2010-01-04") -> tuple[pd.Series, pd.Series]:
    """Líder y seguidor construidos para que el retorno trailing(1) del
    líder prediga el retorno forward del seguidor (relación fuerte y
    conocida por construcción, con ruido pequeño)."""
    rng = np.random.default_rng(seed)
    fechas = _fechas(n, start)
    ret_lider = rng.normal(0, 0.01, n)
    ruido = rng.normal(0, 0.0005, n)
    ret_seguidor = np.empty(n)
    ret_seguidor[0] = 0.0
    # seguidor(t) = b1 * lider(t-1) + ruido(t) -- el trailing(1) del líder en t-1
    # es exactamente ret_lider[t-1], y predice el retorno QUE YA OCURRIÓ de t-1 a t
    # (fwd del líder en t-1 = seguidor en t) -- replica el mecanismo de regresion_lead_lag.
    for t in range(1, n):
        ret_seguidor[t] = b1 * ret_lider[t - 1] + ruido[t]
    lider = _precio_desde_retornos(ret_lider, fechas)
    seguidor = _precio_desde_retornos(ret_seguidor, fechas)
    return lider, seguidor


def _par_independiente(n: int, seed: int, start: str = "2010-01-04") -> tuple[pd.Series, pd.Series]:
    rng = np.random.default_rng(seed)
    fechas = _fechas(n, start)
    a = _precio_desde_retornos(rng.normal(0, 0.01, n), fechas)
    b = _precio_desde_retornos(rng.normal(0, 0.01, n), fechas)
    return a, b


def _dtb3_sintetico(n: int, start: str = "2010-01-04") -> pd.Series:
    fechas = _fechas(n, start)
    return pd.Series(1.5, index=fechas[::3])


def _splits(n: int, start: str = "2010-01-04") -> dict:
    fechas = _fechas(n, start)
    return {
        "discovery_start": fechas[0],
        "discovery_end": fechas[int(n * 0.5)],
        "validation_end": fechas[int(n * 0.75)],
        "locked_end": fechas[-1],
    }


def test_backtest_variante_relacion_conocida_detecta_direccion():
    n = 600
    lider, seguidor = _par_lead_lag(n, seed=1, b1=3.0)
    sp = _splits(n)
    resultado = orchestrator.backtest_variante(
        lider, seguidor, "SEG", sp["discovery_start"], sp["discovery_end"], ventana=1,
    )
    assert resultado["significativo_discovery"] is True
    assert resultado["direccion"] == 1
    assert not resultado["ret"].isna().all()


def test_backtest_variante_direccion_negativa_con_b1_negativo():
    n = 600
    lider, seguidor = _par_lead_lag(n, seed=2, b1=-3.0)
    sp = _splits(n)
    resultado = orchestrator.backtest_variante(
        lider, seguidor, "SEG", sp["discovery_start"], sp["discovery_end"], ventana=1,
    )
    assert resultado["significativo_discovery"] is True
    assert resultado["direccion"] == -1


def test_correr_par_determinista():
    n = 700
    lider, seguidor = _par_lead_lag(n, seed=11, b1=3.0)
    spy, _ = _par_independiente(n, seed=12)
    dtb3 = _dtb3_sintetico(n)
    sp = _splits(n)

    def correr():
        return orchestrator.correr_par(
            lider, seguidor, "LID", "SEG", dtb3, spy,
            sp["discovery_start"], sp["discovery_end"], sp["validation_end"], sp["locked_end"],
            n_trials=15,
        )

    r1, r2 = correr(), correr()
    assert r1["paso_filtro_discovery"] is True
    assert r1["ventana_ganadora"] in {v["ventana"] for v in build_grid()}
    assert "sharpe" in r1["metr_validation"]
    assert "cagr" in r1["metr_locked"]
    assert r1 == r2


def test_correr_par_ningun_a_ventana_pasa_filtro():
    n = 400
    lider, seguidor = _par_independiente(n, seed=100)
    spy, _ = _par_independiente(n, seed=999)
    dtb3 = _dtb3_sintetico(n)
    sp = _splits(n)

    resultado = orchestrator.correr_par(
        lider, seguidor, "LID", "SEG", dtb3, spy,
        sp["discovery_start"], sp["discovery_end"], sp["validation_end"], sp["locked_end"],
        n_trials=15,
    )
    assert resultado["paso_filtro_discovery"] is False


def test_correr_par_reutiliza_ejecutar_backtest_y_dsr_par(monkeypatch):
    import prl.growth_max.backtest as gb

    llamadas_bt = []
    bt_original = gb.ejecutar_backtest

    def bt_contado(*args, **kwargs):
        llamadas_bt.append(1)
        return bt_original(*args, **kwargs)

    monkeypatch.setattr(gb, "ejecutar_backtest", bt_contado)
    monkeypatch.setattr(orchestrator, "ejecutar_backtest", bt_contado)

    llamadas_dsr = []
    dsr_original = orchestrator.evaluation.dsr_par

    def dsr_contado(ret, n_trials):
        llamadas_dsr.append((len(ret), n_trials))
        return dsr_original(ret, n_trials)

    monkeypatch.setattr(orchestrator.evaluation, "dsr_par", dsr_contado)

    n = 600
    lider, seguidor = _par_lead_lag(n, seed=20, b1=3.0)
    spy, _ = _par_independiente(n, seed=21)
    dtb3 = _dtb3_sintetico(n)
    sp = _splits(n)

    orchestrator.correr_par(
        lider, seguidor, "LID", "SEG", dtb3, spy,
        sp["discovery_start"], sp["discovery_end"], sp["validation_end"], sp["locked_end"],
        n_trials=15,
    )

    assert len(llamadas_bt) >= 2  # al menos la variante ganadora + 1 benchmark
    assert len(llamadas_dsr) == 1
    assert llamadas_dsr[0][1] == 15


def test_correr_pool_placebo_excluye_par_con_discovery_insuficiente():
    precios = {}
    n = 40  # deliberadamente chico: con ventana=10 y recorte, menos de 30 obs
    a, b = _par_independiente(n, seed=5)
    precios["A"], precios["B"] = a, b
    fechas = _fechas(n)
    par_pool = {
        "lider": "A", "seguidor": "B",
        "discovery_start": fechas[0], "discovery_end": fechas[20],
        "validation_end": fechas[30], "locked_end": fechas[-1],
    }
    resultado = orchestrator.correr_pool_placebo(precios, par_pool, ventana_ganadora=10)
    assert resultado == []


def test_correr_pool_placebo_par_valido_devuelve_n_replicas():
    precios = {}
    n = 500
    a, b = _par_independiente(n, seed=6)
    precios["A"], precios["B"] = a, b
    fechas = _fechas(n)
    par_pool = {
        "lider": "A", "seguidor": "B",
        "discovery_start": fechas[0], "discovery_end": fechas[250],
        "validation_end": fechas[350], "locked_end": fechas[-1],
    }
    resultado = orchestrator.correr_pool_placebo(precios, par_pool, ventana_ganadora=1, n_replicas=25)
    assert len(resultado) == 25


def test_correr_exp024_ningun_par_pasa_da_inconclusive():
    n = 400
    sp = _splits(n)
    precios = {}
    candidatos = []
    # Semillas verificadas de antemano (script ad-hoc, no en el repo): con
    # pares genuinamente independientes y 3 pares x 3 ventanas = 9 pruebas,
    # ~37% de probabilidad de al menos 1 falso positivo por azar (9 pruebas
    # a p<0.05) -- estas 3 semillas se eligieron explícitamente por dar
    # significativo_p05=False en las 9 combinaciones, para que el test no
    # sea intermitente.
    semillas = [300, 301, 303]
    for i, semilla in enumerate(semillas):
        a, b = _par_independiente(n, seed=semilla)
        nombre_a, nombre_b = f"X{i}A", f"X{i}B"
        precios[nombre_a], precios[nombre_b] = a, b
        candidatos.append({
            "lider": nombre_a, "seguidor": nombre_b,
            "discovery_start": sp["discovery_start"], "discovery_end": sp["discovery_end"],
            "validation_end": sp["validation_end"], "locked_end": sp["locked_end"],
        })
    spy, _ = _par_independiente(n, seed=999)
    dtb3 = _dtb3_sintetico(n)

    resultado = orchestrator.correr_exp024(
        precios, dtb3, spy, candidatos, pool_placebo=[], n_trials=15,
    )
    assert resultado["label_global"] == "INCONCLUSIVE"
    assert resultado["motivo_global"] == "ninguna_combinacion_paso_filtro_discovery"


def test_correr_exp024_con_un_ganador_y_pool_de_placebo():
    n = 700
    sp = _splits(n)
    precios = {}

    lider, seguidor = _par_lead_lag(n, seed=1, b1=3.0)
    precios["LID"], precios["SEG"] = lider, seguidor
    candidatos = [{
        "lider": "LID", "seguidor": "SEG",
        "discovery_start": sp["discovery_start"], "discovery_end": sp["discovery_end"],
        "validation_end": sp["validation_end"], "locked_end": sp["locked_end"],
    }]

    # Un segundo candidato sin relación, también participa del universo real.
    a2, b2 = _par_independiente(n, seed=2)
    precios["A2"], precios["B2"] = a2, b2
    candidatos.append({
        "lider": "A2", "seguidor": "B2",
        "discovery_start": sp["discovery_start"], "discovery_end": sp["discovery_end"],
        "validation_end": sp["validation_end"], "locked_end": sp["locked_end"],
    })

    # Pool de placebo: 2 pares independientes, con sus propias fechas.
    pool = []
    for i in range(2):
        pa, pb = _par_independiente(n, seed=50 + i)
        precios[f"P{i}A"], precios[f"P{i}B"] = pa, pb
        pool.append({
            "lider": f"P{i}A", "seguidor": f"P{i}B",
            "discovery_start": sp["discovery_start"], "discovery_end": sp["discovery_end"],
            "validation_end": sp["validation_end"], "locked_end": sp["locked_end"],
        })

    spy, _ = _par_independiente(n, seed=999)
    dtb3 = _dtb3_sintetico(n)

    resultado = orchestrator.correr_exp024(
        precios, dtb3, spy, candidatos, pool_placebo=pool, n_trials=15,
    )

    assert resultado["label_global"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}
    assert resultado["n_trials"] == 15
    assert resultado["mejor_par_id"] == "LID-SEG"
    assert "LID-SEG" in resultado["pasaron"]
    assert resultado["placebo"]["n_placebos"] > 0


def test_correr_pool_placebo_reutiliza_bootstrap_bloques(monkeypatch):
    import prl.stats as stats_mod

    llamadas = []
    boot_original = stats_mod.bootstrap_bloques

    def boot_contado(*args, **kwargs):
        llamadas.append((args, kwargs))
        return boot_original(*args, **kwargs)

    monkeypatch.setattr(stats_mod, "bootstrap_bloques", boot_contado)
    monkeypatch.setattr(orchestrator, "bootstrap_bloques", boot_contado)

    precios = {}
    n = 400
    a, b = _par_independiente(n, seed=6)
    precios["A"], precios["B"] = a, b
    fechas = _fechas(n)
    par_pool = {
        "lider": "A", "seguidor": "B",
        "discovery_start": fechas[0], "discovery_end": fechas[200],
        "validation_end": fechas[300], "locked_end": fechas[-1],
    }
    resultado = orchestrator.correr_pool_placebo(precios, par_pool, ventana_ganadora=1, n_replicas=10)
    assert len(resultado) == 10
    assert len(llamadas) == 1
    assert llamadas[0][1].get("n_replicas") == 10 or 10 in llamadas[0][0]


def test_backtest_cash_nunca_mira_valor_futuro():
    n = 30
    fechas = _fechas(n)
    dtb3 = pd.Series([1.0, 2.0, 3.0], index=[fechas[0], fechas[10], fechas[20]])
    ret = orchestrator.backtest_cash(dtb3, fechas)
    esperado_diario_0 = (1 + 1.0 / 100) ** (1 / 252) - 1
    assert ret.loc[fechas[5]] == pytest.approx(esperado_diario_0, abs=1e-8)
