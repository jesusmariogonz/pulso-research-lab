from __future__ import annotations

from prl.pairs_trading.grid import ENTRADA_Z, VENTANA, build_grid


def test_entrada_z_y_ventana_son_las_fijadas_en_preregistration():
    assert ENTRADA_Z == (1.5, 2.0)
    assert VENTANA == (60, 120)


def test_build_grid_tiene_4_elementos():
    grid = build_grid()
    assert len(grid) == 4


def test_build_grid_variant_ids_unicos():
    grid = build_grid()
    ids = [v["variant_id"] for v in grid]
    assert len(set(ids)) == 4


def test_build_grid_elementos_exactos_en_orden():
    grid = build_grid()
    esperado = [
        {"variant_id": "z1.5_w60", "entrada_z": 1.5, "ventana": 60},
        {"variant_id": "z1.5_w120", "entrada_z": 1.5, "ventana": 120},
        {"variant_id": "z2.0_w60", "entrada_z": 2.0, "ventana": 60},
        {"variant_id": "z2.0_w120", "entrada_z": 2.0, "ventana": 120},
    ]
    assert grid == esperado
