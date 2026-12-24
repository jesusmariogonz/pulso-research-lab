import numpy as np
import pandas as pd
import pytest

from prl.overnight_alpha.portfolio import retorno_variante_noche, retorno_variante_serie


SIMBOLOS = [f"S{i:02d}" for i in range(6)]


def test_retorno_variante_noche_long_only():
    retorno_fwd = pd.Series([0.01, 0.02, -0.01, 0.0, 0.03, -0.02], index=SIMBOLOS)
    long = pd.Index(["S00", "S01"])
    short = pd.Index([])
    out = retorno_variante_noche(long, short, retorno_fwd, "long_only", costo_por_lado=0.001)
    media_long = (0.01 + 0.02) / 2
    esperado = media_long - 2 * 0.001 * 1.0
    assert out == pytest.approx(esperado)


def test_retorno_variante_noche_long_short_signo_del_short():
    retorno_fwd = pd.Series([0.01, 0.02, -0.01, -0.02, 0.03, -0.02], index=SIMBOLOS)
    long = pd.Index(["S00", "S01"])
    short = pd.Index(["S02", "S03"])
    out = retorno_variante_noche(long, short, retorno_fwd, "long_short", costo_por_lado=0.001)
    media_long = (0.01 + 0.02) / 2
    media_short = (-0.01 + -0.02) / 2
    esperado = 0.5 * media_long - 0.5 * media_short - 2 * 0.001 * 1.0
    assert out == pytest.approx(esperado)


def test_retorno_variante_noche_efectivo_sin_posiciones():
    retorno_fwd = pd.Series([0.01] * 6, index=SIMBOLOS)
    out = retorno_variante_noche(pd.Index([]), pd.Index([]), retorno_fwd, "long_short", costo_por_lado=0.001)
    assert out == 0.0


def test_retorno_variante_noche_excluye_nan_del_promedio():
    retorno_fwd = pd.Series([0.02, np.nan, -0.01, 0.0, 0.03, -0.02], index=SIMBOLOS)
    long = pd.Index(["S00", "S01"])  # S01 es NaN
    short = pd.Index([])
    out = retorno_variante_noche(long, short, retorno_fwd, "long_only", costo_por_lado=0.001)
    esperado = 0.02 - 2 * 0.001 * 1.0
    assert out == pytest.approx(esperado)


def test_retorno_variante_noche_long_vacio_pero_short_no_cuenta_solo_short():
    retorno_fwd = pd.Series([0.01, 0.02, -0.03, 0.0, 0.03, -0.02], index=SIMBOLOS)
    long = pd.Index([])
    short = pd.Index(["S02"])
    out = retorno_variante_noche(long, short, retorno_fwd, "long_short", costo_por_lado=0.001)
    # exposicion_efectiva = 0 (long vacio) + 0.5 (short no vacio) = 0.5
    esperado = 0.5 * 0.0 - 0.5 * (-0.03) - 2 * 0.001 * 0.5
    assert out == pytest.approx(esperado)


def test_retorno_variante_noche_direccion_invalida():
    retorno_fwd = pd.Series([0.01] * 6, index=SIMBOLOS)
    with pytest.raises(ValueError):
        retorno_variante_noche(pd.Index(["S00"]), pd.Index([]), retorno_fwd, "algo_raro")


def test_retorno_variante_serie_coincide_con_llamadas_manuales():
    fechas = pd.bdate_range("2020-01-01", periods=4)
    panel = pd.DataFrame(
        {
            "S00": [0.01, 0.02, -0.01, 0.0],
            "S01": [0.02, -0.01, 0.0, 0.03],
            "S02": [-0.03, 0.0, 0.01, -0.02],
        },
        index=fechas,
    )
    seleccion = {
        fechas[0]: {"long": pd.Index(["S00"]), "short": pd.Index([])},
        fechas[1]: {"long": pd.Index(["S00", "S01"]), "short": pd.Index([])},
        fechas[2]: {"long": pd.Index([]), "short": pd.Index([])},
        fechas[3]: {"long": pd.Index(["S01"]), "short": pd.Index(["S02"])},
    }
    out = retorno_variante_serie(seleccion, panel, "long_short", costo_por_lado=0.001)
    assert list(out.index) == list(fechas)
    for fecha in fechas:
        esperado = retorno_variante_noche(
            seleccion[fecha]["long"], seleccion[fecha]["short"], panel.loc[fecha], "long_short", costo_por_lado=0.001
        )
        assert out.loc[fecha] == pytest.approx(esperado)
