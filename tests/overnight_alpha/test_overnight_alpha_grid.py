import pandas as pd
import pytest

from prl.overnight_alpha.grid import (
    DIRECCION,
    FILTRO_SPY,
    VENTANAS,
    aplicar_variante,
    build_grid,
    seleccionar_decil,
)


# --------------------------------------------------------------------------- #
# build_grid
# --------------------------------------------------------------------------- #


def test_build_grid_tamano_y_variant_ids_unicos():
    g = build_grid()
    assert len(g) == 16
    ids = [v["variant_id"] for v in g]
    assert len(set(ids)) == 16
    for v in g:
        assert v["ventana"] in VENTANAS
        assert v["filtro_spy"] in FILTRO_SPY
        assert v["direccion"] in DIRECCION


def test_build_grid_primer_y_ultimo_elemento():
    g = build_grid()
    primero = g[0]
    ultimo = g[-1]
    assert primero == {
        "variant_id": f"w{VENTANAS[0]}_spy{int(FILTRO_SPY[0])}_{DIRECCION[0]}",
        "ventana": VENTANAS[0],
        "filtro_spy": FILTRO_SPY[0],
        "direccion": DIRECCION[0],
    }
    assert ultimo == {
        "variant_id": f"w{VENTANAS[-1]}_spy{int(FILTRO_SPY[-1])}_{DIRECCION[-1]}",
        "ventana": VENTANAS[-1],
        "filtro_spy": FILTRO_SPY[-1],
        "direccion": DIRECCION[-1],
    }


# --------------------------------------------------------------------------- #
# seleccionar_decil
# --------------------------------------------------------------------------- #


def _senal_elegibles(n, elegibles_mask=None):
    simbolos = [f"S{i:02d}" for i in range(n)]
    senal = pd.Series(range(n), index=simbolos, dtype=float)
    if elegibles_mask is None:
        elegibles = pd.Series(True, index=simbolos)
    else:
        elegibles = pd.Series(elegibles_mask, index=simbolos)
    return senal, elegibles


def test_seleccionar_decil_20_simbolos_top_bottom_de_2():
    senal, elegibles = _senal_elegibles(20)
    top, bottom = seleccionar_decil(senal, elegibles)
    assert len(top) == 2
    assert len(bottom) == 2
    assert set(top) == {"S19", "S18"}
    assert set(bottom) == {"S00", "S01"}


def test_seleccionar_decil_excluye_no_elegibles():
    senal, elegibles = _senal_elegibles(20)
    elegibles.iloc[-1] = False  # S19 (la señal más alta) ya no es elegible
    top, bottom = seleccionar_decil(senal, elegibles)
    assert "S19" not in top
    assert set(top) == {"S18", "S17"}


def test_seleccionar_decil_excluye_senal_nan():
    import numpy as np

    senal, elegibles = _senal_elegibles(20)
    senal.iloc[-1] = np.nan  # S19 elegible pero sin señal
    top, bottom = seleccionar_decil(senal, elegibles)
    assert "S19" not in top
    assert set(top) == {"S18", "S17"}


def test_seleccionar_decil_n_minimo_uno():
    senal, elegibles = _senal_elegibles(3)
    top, bottom = seleccionar_decil(senal, elegibles)
    assert len(top) == 1
    assert len(bottom) == 1


def test_seleccionar_decil_sin_elegibles_da_vacio():
    senal, elegibles = _senal_elegibles(5, elegibles_mask=[False] * 5)
    top, bottom = seleccionar_decil(senal, elegibles)
    assert len(top) == 0
    assert len(bottom) == 0


# --------------------------------------------------------------------------- #
# aplicar_variante
# --------------------------------------------------------------------------- #


def test_aplicar_variante_filtro_spy_bloquea_cuando_tendencia_false():
    senal, elegibles = _senal_elegibles(20)
    variant = {"variant_id": "x", "ventana": 5, "filtro_spy": True, "direccion": "long_short"}
    out = aplicar_variante(variant, senal, elegibles, filtro_tendencia_hoy=False)
    assert len(out["long"]) == 0
    assert len(out["short"]) == 0


def test_aplicar_variante_filtro_spy_bloquea_cuando_tendencia_none():
    senal, elegibles = _senal_elegibles(20)
    variant = {"variant_id": "x", "ventana": 5, "filtro_spy": True, "direccion": "long_short"}
    out = aplicar_variante(variant, senal, elegibles, filtro_tendencia_hoy=None)
    assert len(out["long"]) == 0
    assert len(out["short"]) == 0


def test_aplicar_variante_filtro_spy_permite_cuando_tendencia_true():
    senal, elegibles = _senal_elegibles(20)
    variant = {"variant_id": "x", "ventana": 5, "filtro_spy": True, "direccion": "long_short"}
    out = aplicar_variante(variant, senal, elegibles, filtro_tendencia_hoy=True)
    assert len(out["long"]) == 2
    assert len(out["short"]) == 2


def test_aplicar_variante_sin_filtro_ignora_tendencia():
    senal, elegibles = _senal_elegibles(20)
    variant = {"variant_id": "x", "ventana": 5, "filtro_spy": False, "direccion": "long_short"}
    out = aplicar_variante(variant, senal, elegibles, filtro_tendencia_hoy=False)
    assert len(out["long"]) == 2
    assert len(out["short"]) == 2


def test_aplicar_variante_long_only_nunca_tiene_short():
    senal, elegibles = _senal_elegibles(20)
    variant = {"variant_id": "x", "ventana": 5, "filtro_spy": False, "direccion": "long_only"}
    out = aplicar_variante(variant, senal, elegibles, filtro_tendencia_hoy=True)
    assert len(out["short"]) == 0
    assert len(out["long"]) == 2


def test_aplicar_variante_long_short_short_es_bottom_decil():
    senal, elegibles = _senal_elegibles(20)
    variant = {"variant_id": "x", "ventana": 5, "filtro_spy": False, "direccion": "long_short"}
    out = aplicar_variante(variant, senal, elegibles, filtro_tendencia_hoy=True)
    assert set(out["short"]) == {"S00", "S01"}
    assert set(out["long"]) == {"S19", "S18"}
