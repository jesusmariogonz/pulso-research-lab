import numpy as np
import pandas as pd
import pytest

from prl.futures_alpha.features import (
    elegible,
    momentum_signal,
    retorno_precio,
    retorno_trailing,
)


def _idx(n, inicio="2020-01-01"):
    return pd.bdate_range(inicio, periods=n)


# --------------------------------------------------------------------------- #
# retorno_precio
# --------------------------------------------------------------------------- #


def test_retorno_precio_igual_a_pct_change():
    precio = pd.Series([100.0, 102.0, 101.0, 105.0], index=_idx(4))
    out = retorno_precio(precio)
    esperado = precio.pct_change()
    pd.testing.assert_series_equal(out, esperado, check_names=False)
    assert pd.isna(out.iloc[0])


# --------------------------------------------------------------------------- #
# retorno_trailing
# --------------------------------------------------------------------------- #


def test_retorno_trailing_valor_conocido_ventana_3():
    precio = pd.Series([100.0, 101.0, 102.0, 110.0, 108.0, 120.0], index=_idx(6))
    out = retorno_trailing(precio, 3)
    assert pd.isna(out.iloc[0])
    assert pd.isna(out.iloc[1])
    assert pd.isna(out.iloc[2])
    assert out.iloc[3] == pytest.approx(110.0 / 100.0 - 1.0)
    assert out.iloc[4] == pytest.approx(108.0 / 101.0 - 1.0)
    assert out.iloc[5] == pytest.approx(120.0 / 102.0 - 1.0)


def test_retorno_trailing_ventana_5_nan_antes_de_completar():
    precio = pd.Series(range(1, 8), dtype=float, index=_idx(7))
    out = retorno_trailing(precio, 5)
    assert out.iloc[:5].isna().all()
    assert out.iloc[5] == pytest.approx(precio.iloc[5] / precio.iloc[0] - 1.0)
    assert out.iloc[6] == pytest.approx(precio.iloc[6] / precio.iloc[1] - 1.0)


# --------------------------------------------------------------------------- #
# momentum_signal
# --------------------------------------------------------------------------- #


def test_momentum_signal_positivo_negativo_cero_y_nan():
    idx = _idx(5)
    precio = pd.Series([100.0, 100.0, 90.0, 110.0, 100.0], index=idx)
    out = momentum_signal(precio, 2)
    # fila 0,1: NaN por historia insuficiente -> 0.0
    assert out.iloc[0] == 0.0
    assert out.iloc[1] == 0.0
    # fila 2: 90/100-1 = -0.10 -> -1.0
    assert out.iloc[2] == -1.0
    # fila 3: 110/100-1 = 0.10 -> 1.0
    assert out.iloc[3] == 1.0
    # fila 4: 100/90-1 > 0 -> 1.0
    assert out.iloc[4] == 1.0


def test_momentum_signal_empate_exacto_es_cero():
    precio = pd.Series([100.0, 50.0, 100.0], index=_idx(3))
    out = momentum_signal(precio, 2)
    assert out.iloc[2] == 0.0


def test_momentum_signal_nunca_devuelve_nan():
    precio = pd.Series([100.0, np.nan, 105.0, 103.0], index=_idx(4))
    out = momentum_signal(precio, 3)
    assert not out.isna().any()


# --------------------------------------------------------------------------- #
# elegible
# --------------------------------------------------------------------------- #


def test_elegible_min_historia_exacta():
    precio = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0], index=_idx(5))
    out = elegible(precio, min_historia=3)
    assert list(out) == [False, False, True, True, True]


def test_elegible_hueco_de_cotizacion_no_cuenta():
    precio = pd.Series([1.0, np.nan, 3.0, 4.0, 5.0], index=_idx(5))
    out = elegible(precio, min_historia=3)
    # conteo acumulado de filas validas: 1,1,2,3,4 -> elegible desde fila 4 (conteo=3) Y con dato
    assert list(out) == [False, False, False, True, True]


def test_elegible_min_historia_uno_trivial():
    precio = pd.Series([np.nan, 1.0, 2.0], index=_idx(3))
    out = elegible(precio, min_historia=1)
    assert list(out) == [False, True, True]
