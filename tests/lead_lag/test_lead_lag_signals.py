from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from prl.lead_lag import signals


def _fechas(n: int) -> pd.DatetimeIndex:
    return pd.bdate_range("2010-01-04", periods=n)


def test_generar_posicion_direccion_positiva():
    fechas = _fechas(4)
    trail = pd.Series([0.01, -0.01, 0.0, np.nan], index=fechas)
    out = signals.generar_posicion(trail, direccion=1)
    assert out.tolist() == [1.0, -1.0, 0.0, 0.0]


def test_generar_posicion_direccion_negativa_invierte_signo():
    fechas = _fechas(4)
    trail = pd.Series([0.01, -0.01, 0.0, np.nan], index=fechas)
    out = signals.generar_posicion(trail, direccion=-1)
    assert out.tolist() == [-1.0, 1.0, 0.0, 0.0]


def test_generar_posicion_direccion_invalida():
    trail = pd.Series([0.01], index=_fechas(1))
    with pytest.raises(ValueError):
        signals.generar_posicion(trail, direccion=0)
    with pytest.raises(ValueError):
        signals.generar_posicion(trail, direccion=2)


def test_pesos_seguidor_columna_y_valores():
    fechas = _fechas(3)
    posicion = pd.Series([1.0, 0.0, -1.0], index=fechas)
    out = signals.pesos_seguidor(posicion, "NVDA")
    assert list(out.columns) == ["NVDA"]
    assert out.index.equals(fechas)
    assert out["NVDA"].tolist() == [1.0, 0.0, -1.0]
