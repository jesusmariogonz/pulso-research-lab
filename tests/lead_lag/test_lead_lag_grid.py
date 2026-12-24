from __future__ import annotations

from prl.lead_lag.grid import build_grid


def test_build_grid_tamano_y_valores_exactos():
    grilla = build_grid()
    assert len(grilla) == 3
    assert grilla[0] == {"variant_id": "n1", "ventana": 1}
    assert grilla[1] == {"variant_id": "n5", "ventana": 5}
    assert grilla[2] == {"variant_id": "n10", "ventana": 10}


def test_build_grid_variant_ids_unicos():
    grilla = build_grid()
    ids = [v["variant_id"] for v in grilla]
    assert len(ids) == len(set(ids))
