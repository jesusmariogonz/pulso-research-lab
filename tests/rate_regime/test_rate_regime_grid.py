from prl.rate_regime.grid import (
    CASH_FRACTION,
    CASH_TRIGGER_UMBRAL,
    MIN_OBS_CELL,
    TILT_AMOUNT,
    build_grid,
)


def test_build_grid_tamano_exacto_24():
    grid = build_grid()
    assert len(grid) == len(TILT_AMOUNT) * len(CASH_FRACTION) * len(CASH_TRIGGER_UMBRAL) * len(MIN_OBS_CELL)
    assert len(grid) == 24


def test_build_grid_variant_id_unicos():
    grid = build_grid()
    ids = [v["variant_id"] for v in grid]
    assert len(ids) == len(set(ids))


def test_build_grid_primer_y_ultimo_elemento():
    grid = build_grid()
    primero = grid[0]
    assert primero["tilt_amount"] == TILT_AMOUNT[0]
    assert primero["cash_fraction"] == CASH_FRACTION[0]
    assert primero["cash_trigger_umbral"] == CASH_TRIGGER_UMBRAL[0]
    assert primero["min_obs_cell"] == MIN_OBS_CELL[0]

    ultimo = grid[-1]
    assert ultimo["tilt_amount"] == TILT_AMOUNT[-1]
    assert ultimo["cash_fraction"] == CASH_FRACTION[-1]
    assert ultimo["cash_trigger_umbral"] == CASH_TRIGGER_UMBRAL[-1]
    assert ultimo["min_obs_cell"] == MIN_OBS_CELL[-1]


def test_build_grid_claves_esperadas():
    grid = build_grid()
    for v in grid:
        assert set(v.keys()) == {"variant_id", "tilt_amount", "cash_fraction", "cash_trigger_umbral", "min_obs_cell"}
