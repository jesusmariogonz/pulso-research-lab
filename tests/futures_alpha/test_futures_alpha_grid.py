from prl.futures_alpha.grid import VENTANAS_DIARIO, VENTANAS_INTRADIA, build_grid


def test_ventanas_diario_valores():
    assert VENTANAS_DIARIO == (21, 63, 126, 189, 252)


def test_ventanas_intradia_valores():
    assert VENTANAS_INTRADIA == (8, 32, 96, 192)


def test_build_grid_diario_5_elementos_en_orden():
    grilla = build_grid(VENTANAS_DIARIO)
    assert len(grilla) == 5
    assert [v["variant_id"] for v in grilla] == ["w21", "w63", "w126", "w189", "w252"]
    assert [v["ventana"] for v in grilla] == [21, 63, 126, 189, 252]


def test_build_grid_intradia_4_elementos_en_orden():
    grilla = build_grid(VENTANAS_INTRADIA)
    assert len(grilla) == 4
    assert [v["variant_id"] for v in grilla] == ["w8", "w32", "w96", "w192"]


def test_build_grid_variant_id_unicos():
    grilla = build_grid(VENTANAS_DIARIO)
    ids = [v["variant_id"] for v in grilla]
    assert len(ids) == len(set(ids))


def test_build_grid_tupla_vacia():
    assert build_grid(()) == []
