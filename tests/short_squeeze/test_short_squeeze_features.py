import numpy as np
import pandas as pd
import pytest

from prl.short_squeeze.features import (
    SHORT_PRESSURE_SCORE,
    calcular_features_simbolo,
    days_to_cover_serie,
    disparador_a,
    disparador_b,
    disparador_c,
    disparador_d,
    gap_premarket_pct,
    momentum,
    short_interest_change_pct_serie,
    short_volume_ratio_serie,
    volumen_relativo,
    zscore_nivel,
)

COLUMNAS_ESPERADAS = [
    "short_volume_ratio", "short_volume_ratio_zscore_20d", "days_to_cover", "short_interest_change_pct",
    "ret_5d", "rel_volume", "gap_premarket_pct",
    "disparador_a", "disparador_b", "disparador_c", "disparador_d",
]


def _serie(valores, inicio="2020-01-01"):
    idx = pd.bdate_range(inicio, periods=len(valores))
    return pd.Series(valores, index=idx, dtype=float)


def _creciente(n, inicio_valor=100.0, paso=0.5):
    return _serie([inicio_valor + i * paso for i in range(n)])


# ---------------------------------------------------------------------------
# Bloques base de precio (idénticos a prl.short_pressure.features)
# ---------------------------------------------------------------------------


def test_momentum_calculo_y_nan_insuficiente():
    precio = _serie([100.0, 110.0, 121.0])
    r = momentum(precio, 2)
    assert pd.isna(r.iloc[0]) and pd.isna(r.iloc[1])
    assert r.iloc[2] == pytest.approx(0.21)


def test_volumen_relativo_division_por_cero():
    volumen = _serie([0.0, 0.0, 0.0, 100.0])
    r = volumen_relativo(volumen, 3)
    assert pd.isna(r.iloc[2])


def test_zscore_nivel():
    nivel = _serie(list(np.linspace(1.0, 2.0, 40)))
    z = zscore_nivel(nivel, ventana=20)
    assert pd.isna(z.iloc[18])
    assert not pd.isna(z.iloc[25])


# ---------------------------------------------------------------------------
# Short pressure point-in-time (idéntico a EXP-004)
# ---------------------------------------------------------------------------


def test_short_volume_ratio_serie_con_huecos():
    calendario = pd.bdate_range("2020-01-01", periods=10)
    sv = pd.DataFrame({"date": [calendario[0], calendario[3], calendario[7]], "short_volume_ratio": [0.1, 0.2, 0.3]})
    r = short_volume_ratio_serie(sv, calendario)
    assert r.iloc[0] == pytest.approx(0.1)
    assert pd.isna(r.iloc[1])
    assert r.iloc[3] == pytest.approx(0.2)
    assert r.iloc[7] == pytest.approx(0.3)


def test_days_to_cover_point_in_time():
    settlement1 = pd.Timestamp("2020-01-15")
    settlement2 = pd.Timestamp("2020-01-31")
    pub1 = settlement1 + pd.tseries.offsets.BDay(7)
    si = pd.DataFrame({
        "settlement_date": [settlement1, settlement2],
        "days_to_cover": [1.5, 3.0],
        "short_interest_change_pct": [0.05, -0.10],
    })
    antes_de_publicar = pub1 - pd.tseries.offsets.BDay(1)
    justo_publicado = pub1

    calendario = pd.DatetimeIndex([antes_de_publicar, justo_publicado])
    dtc = days_to_cover_serie(si, calendario)
    assert pd.isna(dtc.loc[antes_de_publicar])
    assert dtc.loc[justo_publicado] == pytest.approx(1.5)

    sic = short_interest_change_pct_serie(si, calendario)
    assert sic.loc[justo_publicado] == pytest.approx(0.05)


def test_short_pressure_score_promedio_simple():
    tabla = pd.DataFrame({
        "short_volume_ratio": [0.2, 0.8],
        "short_volume_ratio_zscore_20d": [0.3, 0.9],
        "days_to_cover": [0.1, 0.7],
        "short_interest_change_pct": [0.4, 1.0],
    })
    r = SHORT_PRESSURE_SCORE(tabla)
    assert r.iloc[0] == pytest.approx((0.2 + 0.3 + 0.1 + 0.4) / 4)
    assert r.iloc[1] == pytest.approx((0.8 + 0.9 + 0.7 + 1.0) / 4)


def test_short_pressure_score_nan_si_falta_una_columna():
    tabla = pd.DataFrame({
        "short_volume_ratio": [0.2],
        "short_volume_ratio_zscore_20d": [0.3],
        "days_to_cover": [np.nan],
        "short_interest_change_pct": [0.4],
    })
    r = SHORT_PRESSURE_SCORE(tabla)
    assert pd.isna(r.iloc[0])


# ---------------------------------------------------------------------------
# gap_premarket_pct
# ---------------------------------------------------------------------------


def test_gap_premarket_pct_calculo_y_faltante():
    apertura = _serie([102.0, np.nan, 99.0])
    cierre_previo = _serie([100.0, 100.0, 100.0])
    r = gap_premarket_pct(apertura, cierre_previo)
    assert r.iloc[0] == pytest.approx(0.02)
    assert pd.isna(r.iloc[1])  # sin cobertura de Massive esa fecha
    assert r.iloc[2] == pytest.approx(-0.01)


# ---------------------------------------------------------------------------
# DEMAND_TRIGGER
# ---------------------------------------------------------------------------


def test_disparador_a_limite_inclusivo_y_nan():
    gap = _serie([0.02, 0.019, np.nan])
    r = disparador_a(gap)
    assert bool(r.iloc[0]) is True
    assert bool(r.iloc[1]) is False
    assert pd.isna(r.iloc[2])


def test_disparador_b_limite_inclusivo_y_nan():
    rel_volume = _serie([1.5, 1.49, np.nan])
    r = disparador_b(rel_volume)
    assert bool(r.iloc[0]) is True
    assert bool(r.iloc[1]) is False
    assert pd.isna(r.iloc[2])


def test_disparador_c_rango_cero_y_cierre_fuerte():
    cierre = _serie([10.0, 10.0, 11.0, 11.5])
    alto = _serie([10.0, 10.0, 11.0, 11.0])
    bajo = _serie([9.0, 8.0, 9.0, 11.0])
    r = disparador_c(cierre, alto, bajo)
    assert pd.isna(r.iloc[0])  # primera fila, sin shift(1)
    assert bool(r.iloc[1]) is False  # cierre fuerte en rango pero no sube vs. ayer
    assert bool(r.iloc[2]) is True  # cierre fuerte y sube vs. ayer
    assert bool(r.iloc[3]) is False  # rango == 0 -> False, no NaN


def test_disparador_d_estricto_y_nan():
    ret_5d = _serie([0.05, -0.02, 0.0, np.nan])
    r = disparador_d(ret_5d)
    assert bool(r.iloc[0]) is True
    assert bool(r.iloc[1]) is False
    assert bool(r.iloc[2]) is False  # 0.0 no es estrictamente > 0
    assert pd.isna(r.iloc[3])


# ---------------------------------------------------------------------------
# Ensamblador
# ---------------------------------------------------------------------------


def test_calcular_features_simbolo_columnas_y_valor_conocido():
    n = 60
    idx = pd.bdate_range("2020-01-01", periods=n)
    cierre = pd.Series(100.0 + np.arange(n) * 0.1, index=idx)
    df = pd.DataFrame({
        "open": cierre, "high": cierre + 0.5, "low": cierre - 0.5,
        "close": cierre, "volume": pd.Series(1_000_000.0, index=idx),
    })
    sv = pd.DataFrame({"date": idx[::5], "short_volume_ratio": [0.3] * len(idx[::5])})
    si = pd.DataFrame({
        "settlement_date": [idx[0]],
        "days_to_cover": [2.0],
        "short_interest_change_pct": [0.1],
    })
    # Massive solo cubre la mitad de las fechas (la otra mitad simula estar
    # fuera de la cobertura real de ~2 años) — no debe lanzar excepción.
    apertura_massive = pd.Series(np.where(np.arange(n) % 2 == 0, cierre + 0.2, np.nan), index=idx)

    out = calcular_features_simbolo(df, sv, si, apertura_massive)
    assert len(out) == n
    for col in COLUMNAS_ESPERADAS:
        assert col in out.columns, col

    r = momentum(cierre, 5)
    pd.testing.assert_series_equal(out["ret_5d"], r, check_names=False)
    assert pd.isna(out["gap_premarket_pct"].iloc[1])  # fecha sin cobertura Massive
