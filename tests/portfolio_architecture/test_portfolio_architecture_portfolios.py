from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from prl.portfolio_architecture.portfolios import (
    grilla_pesos,
    pesos_equal_weight,
    pesos_risk_parity,
    pesos_volatility_weight,
    vecinos_grilla,
)

CANDIDATAS = ["A", "B", "C", "D"]


# ---------- grilla_pesos ----------

def test_grilla_pesos_cuenta_146():
    g = grilla_pesos(CANDIDATAS, paso=0.1, peso_maximo=0.5)
    assert len(g) == 146


def test_grilla_pesos_cada_combinacion_suma_uno_y_respeta_tope():
    g = grilla_pesos(CANDIDATAS, paso=0.1, peso_maximo=0.5)
    for pesos in g:
        assert set(pesos) == set(CANDIDATAS)
        assert sum(pesos.values()) == pytest.approx(1.0, abs=1e-9)
        for v in pesos.values():
            assert v <= 0.5 + 1e-9
            assert v >= -1e-9


def test_grilla_pesos_orden_determinista():
    g = grilla_pesos(CANDIDATAS, paso=0.1, peso_maximo=0.5)
    assert g[0] == {"A": 0.0, "B": 0.0, "C": 0.5, "D": 0.5}
    assert g[1] == {"A": 0.0, "B": 0.1, "C": 0.4, "D": 0.5}
    assert g[2] == {"A": 0.0, "B": 0.1, "C": 0.5, "D": 0.4}


def test_grilla_pesos_menos_de_dos_candidatas_lanza():
    with pytest.raises(ValueError):
        grilla_pesos(["A"])


def test_grilla_pesos_paso_no_entero_lanza():
    with pytest.raises(ValueError):
        grilla_pesos(CANDIDATAS, paso=0.3, peso_maximo=0.5)


def test_grilla_pesos_tope_no_entero_lanza():
    with pytest.raises(ValueError):
        grilla_pesos(CANDIDATAS, paso=0.1, peso_maximo=0.55)


# ---------- pesos_equal_weight ----------

def test_pesos_equal_weight_basico():
    assert pesos_equal_weight(CANDIDATAS) == {"A": 0.25, "B": 0.25, "C": 0.25, "D": 0.25}


def test_pesos_equal_weight_vacio_lanza():
    with pytest.raises(ValueError):
        pesos_equal_weight([])


# ---------- pesos_volatility_weight ----------

def test_pesos_volatility_weight_basico():
    out = pesos_volatility_weight({"A": 0.1, "B": 0.2})
    assert out["A"] == pytest.approx(10 / 15)
    assert out["B"] == pytest.approx(5 / 15)
    assert sum(out.values()) == pytest.approx(1.0)


def test_pesos_volatility_weight_vacio_lanza():
    with pytest.raises(ValueError):
        pesos_volatility_weight({})


@pytest.mark.parametrize("valor", [0.0, -0.1, float("nan"), float("inf")])
def test_pesos_volatility_weight_invalido_lanza(valor):
    with pytest.raises(ValueError):
        pesos_volatility_weight({"A": 0.1, "B": valor})


# ---------- pesos_risk_parity ----------

def test_pesos_risk_parity_diagonal_coincide_con_volatility_weight():
    # Covarianza diagonal (sin correlacion): el ERC exacto coincide con
    # el peso por inversa de volatilidad (resultado analitico conocido).
    cov = pd.DataFrame(
        [[0.01, 0.0], [0.0, 0.04]], index=["A", "B"], columns=["A", "B"]
    )
    out = pesos_risk_parity(cov, peso_maximo=1.0)
    esperado = pesos_volatility_weight({"A": 0.1, "B": 0.2})
    assert out["A"] == pytest.approx(esperado["A"], rel=1e-3)
    assert out["B"] == pytest.approx(esperado["B"], rel=1e-3)
    assert sum(out.values()) == pytest.approx(1.0, abs=1e-6)


def test_pesos_risk_parity_simetrica_da_pesos_iguales():
    cov = pd.DataFrame(
        [[0.02, 0.005, 0.005], [0.005, 0.02, 0.005], [0.005, 0.005, 0.02]],
        index=["A", "B", "C"], columns=["A", "B", "C"],
    )
    out = pesos_risk_parity(cov, peso_maximo=1.0)
    for v in out.values():
        assert v == pytest.approx(1 / 3, abs=1e-3)


def test_pesos_risk_parity_respeta_tope_y_redistribuye():
    # A tiene varianza muchisimo menor: sin tope, ERC le daria >> 50%.
    cov = pd.DataFrame(
        [[0.0001, 0.0, 0.0], [0.0, 0.04, 0.0], [0.0, 0.0, 0.04]],
        index=["A", "B", "C"], columns=["A", "B", "C"],
    )
    out = pesos_risk_parity(cov, peso_maximo=0.5)
    assert out["A"] == pytest.approx(0.5, abs=1e-6)
    assert out["B"] == pytest.approx(0.25, abs=1e-3)
    assert out["C"] == pytest.approx(0.25, abs=1e-3)
    assert sum(out.values()) == pytest.approx(1.0, abs=1e-6)


def test_pesos_risk_parity_no_cuadrada_lanza():
    cov = pd.DataFrame([[0.01, 0.0, 0.0], [0.0, 0.02, 0.0]], index=["A", "B"], columns=["A", "B", "C"])
    with pytest.raises(ValueError):
        pesos_risk_parity(cov)


def test_pesos_risk_parity_indice_distinto_de_columnas_lanza():
    cov = pd.DataFrame([[0.01, 0.0], [0.0, 0.02]], index=["A", "B"], columns=["B", "A"])
    with pytest.raises(ValueError):
        pesos_risk_parity(cov)


def test_pesos_risk_parity_menos_de_dos_candidatas_lanza():
    cov = pd.DataFrame([[0.01]], index=["A"], columns=["A"])
    with pytest.raises(ValueError):
        pesos_risk_parity(cov)


# ---------- vecinos_grilla ----------

def test_vecinos_grilla_vertice_de_la_grilla():
    pesos = {"A": 0.0, "B": 0.0, "C": 0.5, "D": 0.5}
    vecinos = vecinos_grilla(pesos, CANDIDATAS, paso=0.1, peso_maximo=0.5)
    assert vecinos == [
        {"A": 0.1, "B": 0.0, "C": 0.4, "D": 0.5},
        {"A": 0.1, "B": 0.0, "C": 0.5, "D": 0.4},
        {"A": 0.0, "B": 0.1, "C": 0.4, "D": 0.5},
        {"A": 0.0, "B": 0.1, "C": 0.5, "D": 0.4},
    ]


def test_vecinos_grilla_interior_tiene_mas_vecinos():
    pesos = {"A": 0.2, "B": 0.2, "C": 0.3, "D": 0.3}
    vecinos = vecinos_grilla(pesos, CANDIDATAS, paso=0.1, peso_maximo=0.5)
    assert len(vecinos) > 4
    for v in vecinos:
        assert sum(v.values()) == pytest.approx(1.0, abs=1e-9)
        for val in v.values():
            assert -1e-9 <= val <= 0.5 + 1e-9


def test_vecinos_grilla_pesos_fuera_de_grilla_lanza():
    with pytest.raises(ValueError):
        vecinos_grilla({"A": 0.05, "B": 0.05, "C": 0.45, "D": 0.45}, CANDIDATAS, paso=0.1, peso_maximo=0.5)
