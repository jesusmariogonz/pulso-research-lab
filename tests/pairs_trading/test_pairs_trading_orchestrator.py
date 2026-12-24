from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import prl.pairs_trading.orchestrator as orchestrator
from prl.pairs_trading.grid import build_grid


def _fechas(n: int, start: str = "2010-01-04") -> pd.DatetimeIndex:
    return pd.bdate_range(start, periods=n)


def _par_cointegrado(n: int, seed: int, beta: float = 1.7, start: str = "2010-01-04") -> tuple[pd.Series, pd.Series]:
    rng = np.random.default_rng(seed)
    fechas = _fechas(n, start)
    b = pd.Series(100 + np.cumsum(rng.normal(0, 0.3, n)), index=fechas)
    ruido_estacionario = rng.normal(0, 0.4, n)
    # Componente mean-reverting simple (AR(1) con phi<1) para que el spread
    # realmente revierta y haya señales de entrada/salida, no solo ruido blanco.
    ar = np.zeros(n)
    for i in range(1, n):
        ar[i] = 0.9 * ar[i - 1] + ruido_estacionario[i]
    a = pd.Series(10 + beta * b.to_numpy() + ar, index=fechas)
    return a, b


def _par_independiente(n: int, seed: int, start: str = "2010-01-04") -> tuple[pd.Series, pd.Series]:
    rng = np.random.default_rng(seed)
    fechas = _fechas(n, start)
    a = pd.Series(100 + np.cumsum(rng.normal(0, 1, n)), index=fechas)
    b = pd.Series(100 + np.cumsum(rng.normal(0, 1, n)), index=fechas)
    return a, b


def _dtb3_sintetico(n: int, start: str = "2010-01-04") -> pd.Series:
    fechas = _fechas(n, start)
    # Huecos de calendario deliberados (fines de semana/festivos de FRED).
    fechas_dtb3 = fechas[::3]
    return pd.Series(1.5, index=fechas_dtb3)


def _splits(n: int, start: str = "2010-01-04") -> dict:
    fechas = _fechas(n, start)
    disc_end = fechas[int(n * 0.5)]
    val_end = fechas[int(n * 0.75)]
    locked_end = fechas[-1]
    return {
        "discovery_start": fechas[0],
        "discovery_end": disc_end,
        "validation_end": val_end,
        "locked_end": locked_end,
    }


def test_backtest_variante_corre_sin_error_en_par_cointegrado():
    a, b = _par_cointegrado(600, seed=10)
    sp = _splits(600)
    resultado = orchestrator.backtest_variante(
        a, b, "A", "B", sp["discovery_start"], sp["discovery_end"],
        entrada_z=1.5, ventana=60,
    )
    assert "ret" in resultado
    assert "alpha" in resultado and "beta" in resultado
    assert not resultado["ret"].isna().all()


def test_correr_par_variante_ganadora_definida_y_determinista():
    a, b = _par_cointegrado(700, seed=11)
    spy, _ = _par_cointegrado(700, seed=12)
    dtb3 = _dtb3_sintetico(700)
    sp = _splits(700)

    def correr():
        return orchestrator.correr_par(
            a, b, "A", "B", dtb3, spy,
            sp["discovery_start"], sp["discovery_end"], sp["validation_end"], sp["locked_end"],
            n_trials=4,
        )

    r1 = correr()
    r2 = correr()
    assert r1["variant_id_ganador"] in {v["variant_id"] for v in build_grid()}
    assert "sharpe" in r1["metr_validation"]
    assert "cagr" in r1["metr_locked"]
    assert r1 == r2  # determinismo, sin seeds aleatorios en el camino principal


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

    a, b = _par_cointegrado(600, seed=20)
    spy, _ = _par_cointegrado(600, seed=21)
    dtb3 = _dtb3_sintetico(600)
    sp = _splits(600)

    orchestrator.correr_par(
        a, b, "A", "B", dtb3, spy,
        sp["discovery_start"], sp["discovery_end"], sp["validation_end"], sp["locked_end"],
        n_trials=4,
    )

    # 4 variantes del par + 4 benchmarks (a, b, spy, cash) >= 8 llamadas al motor.
    assert len(llamadas_bt) >= 8
    assert len(llamadas_dsr) == 1
    assert llamadas_dsr[0][1] == 4


def test_correr_exp023_ningun_par_cointegra_da_inconclusive():
    pares = {}
    n = 400
    sp = _splits(n)
    precios = {}
    candidatos = []
    for i in range(3):
        a, b = _par_independiente(n, seed=100 + i)
        nombre_a, nombre_b = f"X{i}A", f"X{i}B"
        precios[nombre_a] = a
        precios[nombre_b] = b
        candidatos.append((nombre_a, nombre_b))
    spy, _ = _par_independiente(n, seed=999)
    dtb3 = _dtb3_sintetico(n)

    resultado = orchestrator.correr_exp023(
        precios, dtb3, spy, candidatos, par_control=candidatos[0],
        discovery_start=sp["discovery_start"], discovery_end=sp["discovery_end"],
        validation_end=sp["validation_end"], locked_end=sp["locked_end"],
    )
    assert resultado["label_global"] == "INCONCLUSIVE"
    assert resultado["motivo_global"] == "ningun_par_paso_filtro_discovery"


def test_correr_exp023_con_un_sobreviviente_y_pool_de_placebo():
    n = 700
    sp = _splits(n)
    precios = {}

    a, b = _par_cointegrado(n, seed=1, beta=1.7)
    precios["A"], precios["B"] = a, b
    candidatos = [("A", "B")]

    # Par de control: independiente, bypassa el filtro igual.
    ca, cb = _par_independiente(n, seed=2)
    precios["CA"], precios["CB"] = ca, cb
    candidatos.append(("CA", "CB"))

    # Pool de placebo: 2 pares independientes más, ninguno sobrevive ni es control.
    for i in range(2):
        pa, pb = _par_independiente(n, seed=50 + i)
        precios[f"P{i}A"], precios[f"P{i}B"] = pa, pb
        candidatos.append((f"P{i}A", f"P{i}B"))

    spy, _ = _par_independiente(n, seed=999)
    dtb3 = _dtb3_sintetico(n)

    resultado = orchestrator.correr_exp023(
        precios, dtb3, spy, candidatos, par_control=("CA", "CB"),
        discovery_start=sp["discovery_start"], discovery_end=sp["discovery_end"],
        validation_end=sp["validation_end"], locked_end=sp["locked_end"],
    )

    assert resultado["label_global"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}
    assert resultado["n_trials"] == 4
    assert ("A", "B") in resultado["sobrevivientes"]
    assert resultado["placebo"]["n_placebos"] == 2  # pool excluye sobreviviente y control


def test_backtest_cash_nunca_mira_valor_futuro():
    n = 30
    fechas = _fechas(n)
    dtb3 = pd.Series([1.0, 2.0, 3.0], index=[fechas[0], fechas[10], fechas[20]])
    ret = orchestrator.backtest_cash(dtb3, fechas)
    # fechas[5] está entre fechas[0] y fechas[10]: debe usar el valor de
    # fechas[0] (1.0), nunca adelantar el de fechas[10] (2.0).
    esperado_diario_0 = (1 + 1.0 / 100) ** (1 / 252) - 1
    assert ret.loc[fechas[5]] == pytest.approx(esperado_diario_0, abs=1e-8)
