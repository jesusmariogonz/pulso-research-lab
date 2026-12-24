import numpy as np
import pandas as pd
import pytest

from prl.overnight_alpha.features import (
    ajustar_ohlc,
    ema,
    elegible,
    filtro_tendencia_spy,
    momentum_overnight,
    momentum_tradicional,
    retorno_cierre_a_cierre,
    retorno_intradia,
    retorno_overnight,
)


def _idx(n, inicio="2020-01-01"):
    return pd.bdate_range(inicio, periods=n)


# --------------------------------------------------------------------------- #
# ajustar_ohlc
# --------------------------------------------------------------------------- #


def test_ajustar_ohlc_split_sintetico():
    idx = _idx(4)
    df = pd.DataFrame(
        {
            "open": [10.0, 10.5, 5.2, 5.4],
            "high": [10.2, 10.6, 5.3, 5.5],
            "low": [9.8, 10.1, 5.0, 5.2],
            "close": [10.0, 10.0, 5.0, 5.3],
            "adj_close": [5.0, 5.0, 5.0, 5.3],
            "volume": [100, 200, 300, 400],
        },
        index=idx,
    )
    out = ajustar_ohlc(df)
    # Filas 0-1: factor 0.5 (split 2x ocurrido entre fila 1 y 2)
    assert out["open"].iloc[0] == pytest.approx(5.0)
    assert out["high"].iloc[0] == pytest.approx(5.1)
    assert out["low"].iloc[0] == pytest.approx(4.9)
    assert out["close"].iloc[0] == pytest.approx(5.0)
    assert out["open"].iloc[1] == pytest.approx(5.25)
    # Filas 2-3: factor 1.0 (ya sin ajuste pendiente)
    assert out["open"].iloc[2] == pytest.approx(5.2)
    assert out["close"].iloc[3] == pytest.approx(5.3)
    assert list(out["volume"]) == [100, 200, 300, 400]


def test_ajustar_ohlc_close_cero_o_nan_da_nan():
    idx = _idx(2)
    df = pd.DataFrame(
        {
            "open": [10.0, 10.0],
            "high": [10.0, 10.0],
            "low": [10.0, 10.0],
            "close": [0.0, np.nan],
            "adj_close": [0.0, 5.0],
            "volume": [1, 1],
        },
        index=idx,
    )
    out = ajustar_ohlc(df)
    assert pd.isna(out["open"].iloc[0])
    assert pd.isna(out["close"].iloc[0])
    assert pd.isna(out["open"].iloc[1])
    assert pd.isna(out["close"].iloc[1])


# --------------------------------------------------------------------------- #
# retorno_overnight / retorno_intradia / retorno_cierre_a_cierre
# --------------------------------------------------------------------------- #


def test_retorno_overnight_valores_y_primera_fila_nan():
    idx = _idx(4)
    apertura = pd.Series([10.0, 11.0, 9.0, 9.9], index=idx)
    cierre = pd.Series([10.5, 10.0, 9.0, 10.0], index=idx)
    out = retorno_overnight(apertura, cierre)
    assert pd.isna(out.iloc[0])
    assert out.iloc[1] == pytest.approx(11.0 / 10.5 - 1)
    assert out.iloc[2] == pytest.approx(9.0 / 10.0 - 1)
    assert out.iloc[3] == pytest.approx(9.9 / 9.0 - 1)


def test_retorno_intradia_valores_y_apertura_cero_nan():
    idx = _idx(3)
    apertura = pd.Series([10.0, 0.0, np.nan], index=idx)
    cierre = pd.Series([10.5, 9.0, 10.0], index=idx)
    out = retorno_intradia(apertura, cierre)
    assert out.iloc[0] == pytest.approx(10.5 / 10.0 - 1)
    assert pd.isna(out.iloc[1])
    assert pd.isna(out.iloc[2])


def test_retorno_cierre_a_cierre_es_pct_change():
    idx = _idx(4)
    cierre = pd.Series([10.0, 11.0, 9.9, 12.0], index=idx)
    out = retorno_cierre_a_cierre(cierre)
    pd.testing.assert_series_equal(out, cierre.pct_change(), check_names=False)


# --------------------------------------------------------------------------- #
# momentum_overnight / momentum_tradicional
# --------------------------------------------------------------------------- #


def test_momentum_overnight_suma_rolling():
    idx = _idx(6)
    ro = pd.Series([np.nan, 0.01, -0.02, 0.03, 0.01, -0.01], index=idx)
    out = momentum_overnight(ro, ventana=3)
    assert pd.isna(out.iloc[0])
    assert pd.isna(out.iloc[1])
    assert pd.isna(out.iloc[2])
    assert out.iloc[3] == pytest.approx(0.01 - 0.02 + 0.03)
    assert out.iloc[4] == pytest.approx(-0.02 + 0.03 + 0.01)
    assert out.iloc[5] == pytest.approx(0.03 + 0.01 - 0.01)


def test_momentum_tradicional_suma_rolling():
    idx = _idx(5)
    rc = pd.Series([0.01, 0.02, -0.03, 0.04, 0.0], index=idx)
    out = momentum_tradicional(rc, ventana=2)
    assert pd.isna(out.iloc[0])
    assert out.iloc[1] == pytest.approx(0.01 + 0.02)
    assert out.iloc[2] == pytest.approx(0.02 - 0.03)
    assert out.iloc[3] == pytest.approx(-0.03 + 0.04)
    assert out.iloc[4] == pytest.approx(0.04 + 0.0)


# --------------------------------------------------------------------------- #
# ema
# --------------------------------------------------------------------------- #


def test_ema_coincide_con_ewm_adjust_false():
    idx = _idx(10)
    precio = pd.Series(np.linspace(10, 20, 10), index=idx)
    out = ema(precio, ventana=4)
    esperado = precio.ewm(span=4, adjust=False, min_periods=4).mean()
    pd.testing.assert_series_equal(out, esperado, check_names=False)
    assert pd.isna(out.iloc[0])
    assert pd.isna(out.iloc[2])
    assert not pd.isna(out.iloc[3])


# --------------------------------------------------------------------------- #
# filtro_tendencia_spy
# --------------------------------------------------------------------------- #


def test_filtro_tendencia_spy_encima_debajo_e_igual():
    idx = _idx(60)
    precio = pd.Series(100.0, index=idx)
    precio.iloc[50:] = 110.0  # sube con fuerza al final
    out = filtro_tendencia_spy(precio, ventana=50)
    assert out.iloc[:49].isna().all()
    assert bool(out.iloc[59]) is True  # 110 > EMA50 (que quedó rezagada cerca de 100-101)


def test_filtro_tendencia_spy_empate_exacto_es_false():
    idx = _idx(55)
    precio = pd.Series(100.0, index=idx)
    out = filtro_tendencia_spy(precio, ventana=50)
    # Precio constante => EMA converge a 100.0 exacto => empate => False
    assert not pd.isna(out.iloc[54])
    assert bool(out.iloc[54]) is False


def test_filtro_tendencia_spy_por_debajo_es_false():
    idx = _idx(60)
    precio = pd.Series(100.0, index=idx)
    precio.iloc[50:] = 90.0
    out = filtro_tendencia_spy(precio, ventana=50)
    assert bool(out.iloc[59]) is False


# --------------------------------------------------------------------------- #
# elegible
# --------------------------------------------------------------------------- #


def test_elegible_min_historia_exacta():
    idx = _idx(6)
    cierre = pd.Series([10.0, 10.1, 10.2, 10.3, 10.4, 10.5], index=idx)
    out = elegible(cierre, min_historia=4)
    assert list(out.iloc[:3]) == [False, False, False]
    assert list(out.iloc[3:]) == [True, True, True]


def test_elegible_hueco_de_cotizacion_no_cuenta():
    idx = _idx(6)
    cierre = pd.Series([10.0, 10.1, np.nan, 10.3, 10.4, 10.5], index=idx)
    out = elegible(cierre, min_historia=4)
    # fila 2 (hueco): no cotizo, no elegible
    assert out.iloc[2] == False
    # conteo acumulado de no-nulos tras fila 4 (10.4) es 4 (filas 0,1,3,4) -> elegible
    assert out.iloc[3] == False  # conteo=3 todavia
    assert out.iloc[4] == True  # conteo=4
    assert out.iloc[5] == True


def test_elegible_min_historia_uno():
    idx = _idx(3)
    cierre = pd.Series([10.0, np.nan, 10.2], index=idx)
    out = elegible(cierre, min_historia=1)
    assert list(out) == [True, False, True]
