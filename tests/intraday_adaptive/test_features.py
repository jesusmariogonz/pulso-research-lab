import numpy as np
import pandas as pd
import pytest

from prl.intraday_adaptive.features import (
    calcular_features_a,
    calcular_features_b,
    calcular_features_c,
    calcular_features_d,
    maximo_movil_previo,
    minimo_movil_previo,
    momentum_barras,
    ratio_volatilidad,
    rechazo_vela,
    retorno_barra,
    volumen_relativo,
    zscore_precio,
)


def _indice_15min(n, inicio="2025-03-03 09:30:00"):
    return pd.date_range(inicio, periods=n, freq="15min", tz="America/New_York")


def _serie(valores):
    return pd.Series(valores, index=_indice_15min(len(valores)), dtype=float)


def _df_ohlcv(opens, highs, lows, closes, vols):
    idx = _indice_15min(len(opens))
    return pd.DataFrame(
        {"open": opens, "high": highs, "low": lows, "close": closes, "volume": vols},
        index=idx,
        dtype=float,
    )


# --------------------------------------------------------------------------- #
# Bloques base
# --------------------------------------------------------------------------- #


def test_retorno_barra():
    close = _serie([100.0, 110.0, 99.0])
    r = retorno_barra(close)
    assert pd.isna(r.iloc[0])
    assert r.iloc[1] == pytest.approx(0.10)
    assert r.iloc[2] == pytest.approx(-0.1)


def test_momentum_barras_calculo_y_nan():
    close = _serie([100.0, 102.0, 105.0, 110.0])
    m = momentum_barras(close, 2)
    assert pd.isna(m.iloc[0]) and pd.isna(m.iloc[1])
    assert m.iloc[2] == pytest.approx(0.05)
    assert m.iloc[3] == pytest.approx(110.0 / 102.0 - 1.0)


def test_volumen_relativo_nan_antes_de_ventana_y_division_cero():
    vol = _serie([0.0, 0.0, 0.0, 100.0])
    r = volumen_relativo(vol, 3)
    assert pd.isna(r.iloc[1])
    assert pd.isna(r.iloc[2])  # promedio de las 3 primeras es 0 -> NaN


def test_volumen_relativo_valor_a_mano():
    vol = _serie([10.0, 10.0, 10.0, 20.0])
    r = volumen_relativo(vol, 3)
    assert r.iloc[3] == pytest.approx(20.0 / 10.0)


def test_zscore_precio_calculo_y_nan():
    close = _serie([10.0] * 10 + [10.0, 10.0, 10.0, 10.0, 20.0])
    z = zscore_precio(close, 4)
    assert pd.isna(z.iloc[2])
    assert z.iloc[-1] > 0


def test_zscore_precio_sd_cero_es_nan():
    close = _serie([5.0, 5.0, 5.0, 5.0, 5.0])
    z = zscore_precio(close, 4)
    assert pd.isna(z.iloc[4])


def test_ratio_volatilidad_calculo_y_nan():
    rng = np.random.default_rng(0)
    ret = pd.Series(rng.normal(0, 0.01, 40), index=_indice_15min(40))
    r = ratio_volatilidad(ret, ventana_corta=5, ventana_larga=20)
    assert pd.isna(r.iloc[18])
    assert not pd.isna(r.iloc[25])
    assert r.iloc[25] > 0


def test_ratio_volatilidad_std_larga_cero_es_nan():
    ret = _serie([0.0] * 25)
    r = ratio_volatilidad(ret, ventana_corta=5, ventana_larga=20)
    assert pd.isna(r.iloc[24])


def test_maximo_movil_previo_no_incluye_barra_actual():
    serie = _serie([1.0, 2.0, 3.0, 100.0, 4.0])
    r = maximo_movil_previo(serie, 3)
    # en la barra del valor 100.0 (índice 3), la ventana previa es [1,2,3] -> max 3.0, NO 100
    assert r.iloc[3] == pytest.approx(3.0)
    # en la barra siguiente, 100.0 ya debe aparecer en la ventana previa [2,3,100]
    assert r.iloc[4] == pytest.approx(100.0)


def test_maximo_movil_previo_nan_antes_de_ventana():
    serie = _serie([1.0, 2.0, 3.0, 4.0])
    r = maximo_movil_previo(serie, 3)
    assert pd.isna(r.iloc[0]) and pd.isna(r.iloc[1]) and pd.isna(r.iloc[2])


def test_minimo_movil_previo_no_incluye_barra_actual():
    serie = _serie([5.0, 4.0, 3.0, 0.1, 6.0])
    r = minimo_movil_previo(serie, 3)
    assert r.iloc[3] == pytest.approx(3.0)
    assert r.iloc[4] == pytest.approx(0.1)


def test_rechazo_vela_extremos_y_nan():
    cierre = _serie([10.0, 5.0, 7.5])
    alto = _serie([10.0, 10.0, 10.0])
    bajo = _serie([0.0, 0.0, 10.0])
    r = rechazo_vela(cierre, alto, bajo)
    assert r.iloc[0] == pytest.approx(1.0)
    assert r.iloc[1] == pytest.approx(0.5)
    assert pd.isna(r.iloc[2])  # alto == bajo


# --------------------------------------------------------------------------- #
# Ensambladores por candidato
# --------------------------------------------------------------------------- #


def test_calcular_features_a_columnas_y_valor_a_mano():
    n = 30
    closes = [100.0 + i * 0.3 for i in range(n)]
    vols = [1000.0] * n
    df = _df_ohlcv(closes, [c + 0.5 for c in closes], [c - 0.5 for c in closes], closes, vols)
    out = calcular_features_a(df, ventana_momentum=4, ventana_volumen=5)
    assert list(out.columns) == ["momentum", "volumen_relativo"]
    assert out["momentum"].iloc[10] == pytest.approx(closes[10] / closes[6] - 1.0)
    assert out["volumen_relativo"].iloc[10] == pytest.approx(1.0)


def test_calcular_features_b_columnas_y_valor_a_mano():
    n = 30
    closes = [100.0] * 25 + [100.0, 100.0, 100.0, 100.0, 120.0]
    vols = [500.0] * n
    df = _df_ohlcv(closes, closes, closes, closes, vols)
    out = calcular_features_b(df, ventana_zscore=5, ventana_volumen=5)
    assert list(out.columns) == ["zscore", "volumen_relativo"]
    assert out["zscore"].iloc[-1] > 0
    assert pd.isna(out["zscore"].iloc[2])


def test_calcular_features_c_columnas_y_ruptura():
    n = 30
    closes = [100.0 + (0.01 if i % 2 == 0 else -0.01) for i in range(n)]
    closes[-1] = 150.0
    highs = [c + 0.1 for c in closes]
    highs[-1] = 160.0
    lows = [c - 0.1 for c in closes]
    df = _df_ohlcv(closes, highs, lows, closes, [100.0] * n)
    out = calcular_features_c(df, ventana_corta=5, ventana_larga=15, ventana_ruptura=5)
    assert list(out.columns) == ["ratio_volatilidad", "maximo_ruptura", "minimo_ruptura"]
    assert out["maximo_ruptura"].iloc[-1] == pytest.approx(max(highs[-6:-1]))


def test_calcular_features_d_columnas_y_valor_a_mano():
    n = 20
    closes = [100.0] * n
    highs = [101.0] * n
    highs[10] = 110.0
    lows = [99.0] * n
    df = _df_ohlcv(closes, highs, lows, closes, [200.0] * n)
    out = calcular_features_d(df, ventana_agotamiento=5, ventana_volumen=5)
    assert list(out.columns) == ["maximo_agotamiento", "rechazo", "volumen_relativo"]
    assert out["maximo_agotamiento"].iloc[11] == pytest.approx(110.0)
    assert out["rechazo"].iloc[0] == pytest.approx((closes[0] - lows[0]) / (highs[0] - lows[0]))
