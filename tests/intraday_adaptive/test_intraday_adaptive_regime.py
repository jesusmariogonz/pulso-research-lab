import numpy as np
import pandas as pd
import pytest

from prl.intraday_adaptive.regime import (
    asignar_regimen_a_barras,
    clasificar_regimen_diario,
    regimen_vigente,
)


def _serie_dias(valores, inicio="2025-01-02"):
    idx = pd.bdate_range(inicio, periods=len(valores))
    return pd.Series(valores, index=idx, dtype=float)


def test_clasificar_regimen_diario_nan_antes_de_completar_ventanas():
    cierre = _serie_dias([100.0] * 10)
    r = clasificar_regimen_diario(cierre, ventana_tendencia=5, ventana_vol=5)
    assert r.iloc[0] is None or pd.isna(r.iloc[0])
    assert r.iloc[3] is None or pd.isna(r.iloc[3])


def test_clasificar_regimen_diario_alcista_baja_vol():
    n = 60
    cierre = _serie_dias([100.0 + i * 0.05 for i in range(n)])  # tendencia suave, sin ruido
    r = clasificar_regimen_diario(cierre, ventana_tendencia=20, ventana_vol=10, umbral_vol_anual=0.5)
    assert r.iloc[-1] == "alcista_baja_vol"


def test_clasificar_regimen_diario_bajista_alta_vol():
    n = 60
    valores = [100.0]
    for i in range(1, n):
        base = valores[-1] * (1 - 0.004)
        ruido = 0.03 if i % 2 == 0 else -0.032
        valores.append(base * (1 + ruido))
    cierre = _serie_dias(valores)
    r = clasificar_regimen_diario(cierre, ventana_tendencia=20, ventana_vol=10, umbral_vol_anual=0.10)
    assert r.iloc[-1] == "bajista_alta_vol"


def test_regimen_vigente_primer_valor_none():
    r = pd.Series(["alcista_baja_vol", "alcista_baja_vol", "bajista_alta_vol"], index=pd.bdate_range("2025-01-02", periods=3))
    vig = regimen_vigente(r)
    assert vig.iloc[0] is None or pd.isna(vig.iloc[0])
    assert vig.iloc[1] == "alcista_baja_vol"
    assert vig.iloc[2] == "alcista_baja_vol"


def test_asignar_regimen_a_barras():
    fechas_dias = pd.bdate_range("2025-01-02", periods=2).date
    regimen_diario = pd.Series(["alcista_baja_vol", "bajista_alta_vol"], index=fechas_dias)

    idx_barras = pd.date_range("2025-01-02 09:30:00", periods=4, freq="15min", tz="America/New_York")
    dia_de_cada_barra = pd.Series(idx_barras.date, index=idx_barras)

    asignado = asignar_regimen_a_barras(regimen_diario, dia_de_cada_barra)
    assert (asignado == "alcista_baja_vol").all()


def test_asignar_regimen_a_barras_fecha_ausente_es_none():
    regimen_diario = pd.Series(["alcista_baja_vol"], index=pd.bdate_range("2025-01-02", periods=1).date)
    idx_barras = pd.date_range("2025-01-03 09:30:00", periods=2, freq="15min", tz="America/New_York")
    dia_de_cada_barra = pd.Series(idx_barras.date, index=idx_barras)
    asignado = asignar_regimen_a_barras(regimen_diario, dia_de_cada_barra)
    assert asignado.isna().all()
