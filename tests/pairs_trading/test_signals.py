from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from prl.pairs_trading.signals import generar_posiciones, pesos_del_par, zscore_movil


def _fechas(n: int) -> pd.DatetimeIndex:
    return pd.bdate_range("2020-01-01", periods=n)


def test_zscore_movil_calcula_a_mano():
    fechas = _fechas(6)
    spread = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, 6.0], index=fechas)
    z = zscore_movil(spread, ventana=3)
    assert pd.isna(z.iloc[0])
    assert pd.isna(z.iloc[1])
    media_2 = spread.iloc[0:3].mean()
    std_2 = spread.iloc[0:3].std()
    assert z.iloc[2] == pytest.approx((spread.iloc[2] - media_2) / std_2)


def test_zscore_movil_nan_antes_de_completar_ventana():
    fechas = _fechas(5)
    spread = pd.Series(np.arange(5, dtype=float), index=fechas)
    z = zscore_movil(spread, ventana=4)
    assert z.iloc[:3].isna().all()
    assert not pd.isna(z.iloc[3])


def test_zscore_movil_desviacion_cero_da_nan_no_excepcion():
    fechas = _fechas(5)
    spread = pd.Series([1.0, 1.0, 1.0, 1.0, 1.0], index=fechas)
    z = zscore_movil(spread, ventana=3)
    assert pd.isna(z.iloc[2])
    assert pd.isna(z.iloc[3])
    assert pd.isna(z.iloc[4])


def test_zscore_movil_ventana_invalida():
    fechas = _fechas(5)
    spread = pd.Series(np.arange(5, dtype=float), index=fechas)
    with pytest.raises(ValueError):
        zscore_movil(spread, ventana=0)
    with pytest.raises(ValueError):
        zscore_movil(spread, ventana=-1)


def test_generar_posiciones_abre_largo_al_cruzar_hacia_abajo():
    fechas = _fechas(5)
    z = pd.Series([0.0, -1.0, -2.5, -2.0, 0.0], index=fechas)
    pos = generar_posiciones(z, entrada_z=2.0)
    assert pos.iloc[0] == 0
    assert pos.iloc[1] == 0
    assert pos.iloc[2] == 1
    assert pos.iloc[3] == 1
    assert pos.iloc[4] == 0


def test_generar_posiciones_abre_corto_al_cruzar_hacia_arriba():
    fechas = _fechas(4)
    z = pd.Series([0.0, 2.5, 1.0, -0.5], index=fechas)
    pos = generar_posiciones(z, entrada_z=2.0)
    assert pos.iloc[0] == 0
    assert pos.iloc[1] == -1
    assert pos.iloc[2] == -1
    assert pos.iloc[3] == 0


def test_generar_posiciones_cierra_exactamente_en_cero():
    fechas = _fechas(4)
    z = pd.Series([-2.0, -1.0, 0.0, 1.0], index=fechas)
    pos = generar_posiciones(z, entrada_z=2.0)
    assert pos.iloc[0] == 1
    assert pos.iloc[1] == 1
    assert pos.iloc[2] == 0  # z==0.0 cierra el largo (>=0.0)
    assert pos.iloc[3] == 0


def test_generar_posiciones_nan_en_posicion_abierta_no_la_cierra():
    fechas = _fechas(5)
    z = pd.Series([-2.5, -1.0, np.nan, -1.0, 0.0], index=fechas)
    pos = generar_posiciones(z, entrada_z=2.0)
    assert pos.iloc[0] == 1
    assert pos.iloc[1] == 1
    assert pos.iloc[2] == 1  # NaN no cambia el estado
    assert pos.iloc[3] == 1
    assert pos.iloc[4] == 0


def test_generar_posiciones_nan_estando_plano_no_abre_nada():
    fechas = _fechas(3)
    z = pd.Series([np.nan, np.nan, 0.5], index=fechas)
    pos = generar_posiciones(z, entrada_z=2.0)
    assert (pos == 0).all()


def test_generar_posiciones_entrada_invalida():
    fechas = _fechas(3)
    z = pd.Series([0.0, 0.0, 0.0], index=fechas)
    with pytest.raises(ValueError):
        generar_posiciones(z, entrada_z=0.0)
    with pytest.raises(ValueError):
        generar_posiciones(z, entrada_z=-1.0)


def test_pesos_del_par_beta_positivo():
    fechas = _fechas(3)
    posiciones = pd.Series([1, -1, 0], index=fechas)
    pesos = pesos_del_par(posiciones, beta=2.0, activo_a="A", activo_b="B")
    assert list(pesos.columns) == ["A", "B"]
    denom = 1 + abs(2.0)
    assert pesos.loc[fechas[0], "A"] == pytest.approx(1 / denom)
    assert pesos.loc[fechas[0], "B"] == pytest.approx(-1 * 2.0 / denom)
    assert pesos.loc[fechas[1], "A"] == pytest.approx(-1 / denom)
    assert pesos.loc[fechas[1], "B"] == pytest.approx(1 * 2.0 / denom)
    assert pesos.loc[fechas[2], "A"] == pytest.approx(0.0)
    assert pesos.loc[fechas[2], "B"] == pytest.approx(0.0)


def test_pesos_del_par_beta_negativo():
    fechas = _fechas(2)
    posiciones = pd.Series([1, -1], index=fechas)
    pesos = pesos_del_par(posiciones, beta=-0.5, activo_a="A", activo_b="B")
    denom = 1 + abs(-0.5)
    assert pesos.loc[fechas[0], "A"] == pytest.approx(1 / denom)
    assert pesos.loc[fechas[0], "B"] == pytest.approx(-1 * -0.5 / denom)
    assert pesos.loc[fechas[1], "A"] == pytest.approx(-1 / denom)
    assert pesos.loc[fechas[1], "B"] == pytest.approx(1 * -0.5 / denom)


def test_pesos_del_par_activos_iguales_lanza_error():
    fechas = _fechas(2)
    posiciones = pd.Series([1, 0], index=fechas)
    with pytest.raises(ValueError):
        pesos_del_par(posiciones, beta=1.0, activo_a="A", activo_b="A")
