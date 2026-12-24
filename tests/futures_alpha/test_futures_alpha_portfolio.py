import numpy as np
import pandas as pd
import pytest

from prl.futures_alpha.portfolio import (
    costo_si_cambio,
    pnl_dolares_bruto,
    retorno_margen_bruto,
    retorno_neto_instrumento,
    retorno_portafolio,
)


def _idx(n, inicio="2020-01-01"):
    return pd.bdate_range(inicio, periods=n)


# --------------------------------------------------------------------------- #
# pnl_dolares_bruto / retorno_margen_bruto
# --------------------------------------------------------------------------- #


def test_pnl_dolares_bruto_valor_conocido():
    precio = pd.Series([100.0, 102.0, 101.0, 105.0], index=_idx(4))
    out = pnl_dolares_bruto(precio, multiplicador=5.0)
    esperado = 5.0 * precio.diff()
    pd.testing.assert_series_equal(out, esperado, check_names=False)


def test_retorno_margen_bruto_valor_conocido():
    precio = pd.Series([100.0, 102.0, 101.0, 105.0], index=_idx(4))
    out = retorno_margen_bruto(precio, multiplicador=5.0, margen=2000.0)
    esperado = (5.0 * precio.diff()) / 2000.0
    pd.testing.assert_series_equal(out, esperado, check_names=False)


# --------------------------------------------------------------------------- #
# costo_si_cambio
# --------------------------------------------------------------------------- #


def test_costo_si_cambio_patron_conocido():
    posicion = pd.Series([0.0, 1.0, 1.0, -1.0, 0.0], index=_idx(5))
    out = costo_si_cambio(posicion, comision_redondo_usd=4.0, margen=2000.0)
    c = 4.0 / 2000.0
    assert list(out) == pytest.approx([0.0, c, 0.0, c, c])


def test_costo_si_cambio_primera_fila_cero_si_posicion_inicial_es_cero():
    posicion = pd.Series([0.0, 0.0, 1.0], index=_idx(3))
    out = costo_si_cambio(posicion, comision_redondo_usd=4.0, margen=1000.0)
    assert out.iloc[0] == 0.0
    assert out.iloc[1] == 0.0
    assert out.iloc[2] == pytest.approx(4.0 / 1000.0)


# --------------------------------------------------------------------------- #
# retorno_neto_instrumento
# --------------------------------------------------------------------------- #


def test_retorno_neto_instrumento_resta_a_mano():
    signo = pd.Series([1.0, -1.0, 0.0], index=_idx(3))
    bruto_fwd = pd.Series([0.01, 0.02, -0.03], index=_idx(3))
    costo = pd.Series([0.001, 0.0, 0.002], index=_idx(3))
    out = retorno_neto_instrumento(signo, bruto_fwd, costo)
    esperado = signo * bruto_fwd - costo
    pd.testing.assert_series_equal(out, esperado, check_names=False)


# --------------------------------------------------------------------------- #
# retorno_portafolio
# --------------------------------------------------------------------------- #


def test_retorno_portafolio_media_igual_ponderada():
    idx = _idx(4)
    retornos = pd.DataFrame(
        {
            "A": [0.01, 0.02, -0.01, 0.0],
            "B": [0.03, -0.02, 0.02, 0.0],
            "C": [-0.01, 0.01, 0.00, 0.0],
        },
        index=idx,
    )
    activo = pd.DataFrame(
        {
            "A": [True, True, False, False],
            "B": [True, False, True, False],
            "C": [False, True, True, False],
        },
        index=idx,
    )
    out = retorno_portafolio(retornos, activo)
    assert out.iloc[0] == pytest.approx((0.01 + 0.03) / 2.0)
    assert out.iloc[1] == pytest.approx((0.02 + 0.01) / 2.0)
    assert out.iloc[2] == pytest.approx((0.02 + 0.00) / 2.0)
    assert out.iloc[3] == 0.0


def test_retorno_portafolio_ninguno_activo_es_cero_exacto():
    idx = _idx(2)
    retornos = pd.DataFrame({"A": [0.05, -0.05]}, index=idx)
    activo = pd.DataFrame({"A": [False, False]}, index=idx)
    out = retorno_portafolio(retornos, activo)
    assert list(out) == [0.0, 0.0]
    assert not out.isna().any()
