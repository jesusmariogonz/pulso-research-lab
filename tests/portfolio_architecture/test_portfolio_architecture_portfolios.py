from __future__ import annotations

import math

import numpy as np
import pytest

from prl.portfolio_architecture.portfolios import (
    grilla_pesos,
    pesos_equal_weight,
    pesos_volatility_weight,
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
