import numpy as np
import pandas as pd

from prl.short_squeeze.baselines import (
    baseline_buy_hold,
    baseline_combo_ingenuo,
    baseline_solo_demand_trigger,
    baseline_solo_short_pressure,
)


def test_baseline_buy_hold():
    r = baseline_buy_hold(["AAA", "BBB", "CCC"])
    assert list(r.index) == ["AAA", "BBB", "CCC"]
    assert r.all()


def test_baseline_solo_short_pressure_limite_inclusivo():
    tabla = pd.DataFrame({"SHORT_PRESSURE_SCORE": [0.95, 0.90, 0.89, np.nan]}, index=["A", "B", "C", "D"])
    r = baseline_solo_short_pressure(tabla)
    assert list(r[r].index) == ["A", "B"]
    assert r.loc["D"] == False


def test_baseline_solo_demand_trigger_casos():
    tabla = pd.DataFrame({
        "disparador_a": [True, False, True, True, np.nan],
        "disparador_b": [True, True, False, True, True],
        "disparador_c": [True, True, True, False, True],
    }, index=["cumple", "falla_a", "falla_b", "falla_c", "nan_a"])
    r = baseline_solo_demand_trigger(tabla)
    assert r.loc["cumple"] == True
    assert r.loc["falla_a"] == False
    assert r.loc["falla_b"] == False
    assert r.loc["falla_c"] == False
    assert r.loc["nan_a"] == False


def test_baseline_combo_ingenuo_casos():
    tabla = pd.DataFrame({
        "SHORT_PRESSURE_SCORE": [0.95, 0.80, 0.95, np.nan],
        "disparador_a": [True, True, False, True],
        "disparador_b": [True, True, True, True],
    }, index=["cumple", "falla_sp", "falla_disparador", "nan"])
    r = baseline_combo_ingenuo(tabla)
    assert r.loc["cumple"] == True
    assert r.loc["falla_sp"] == False
    assert r.loc["falla_disparador"] == False
    assert r.loc["nan"] == False
