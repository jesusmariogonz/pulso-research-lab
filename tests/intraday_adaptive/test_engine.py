import numpy as np
import pandas as pd
import pytest

from prl.intraday_adaptive.engine import (
    combinar_retornos_equiponderado,
    ejecutar_backtest,
    exposicion,
    extraer_operaciones,
    generar_posicion_objetivo,
    metricas_desempeno,
    metricas_operaciones,
)


def _idx(n, inicio="2025-03-03 09:30:00"):
    return pd.date_range(inicio, periods=n, freq="15min", tz="America/New_York")


def _dias_2(n_dia1, n_dia2):
    idx1 = pd.date_range("2025-03-03 09:30:00", periods=n_dia1, freq="15min", tz="America/New_York")
    idx2 = pd.date_range("2025-03-04 09:30:00", periods=n_dia2, freq="15min", tz="America/New_York")
    idx = idx1.append(idx2)
    dia = pd.Series(idx.date, index=idx)
    return idx, dia


# --------------------------------------------------------------------------- #
# generar_posicion_objetivo
# --------------------------------------------------------------------------- #


def test_entrada_long_simple_con_tenencia_completa():
    idx, dia = _dias_2(6, 0)
    entra_long = pd.Series([False, True, False, False, False, False], index=idx)
    entra_short = pd.Series(False, index=idx)
    pos = generar_posicion_objetivo(entra_long, entra_short, dia, barras_de_tenencia=3)
    assert list(pos) == [0, 1, 1, 1, 0, 0]


def test_entrada_short_simple():
    idx, dia = _dias_2(5, 0)
    entra_long = pd.Series(False, index=idx)
    entra_short = pd.Series([False, True, False, False, False], index=idx)
    pos = generar_posicion_objetivo(entra_long, entra_short, dia, barras_de_tenencia=2)
    assert list(pos) == [0, -1, -1, 0, 0]


def test_senal_contradictoria_no_abre_nada():
    idx, dia = _dias_2(4, 0)
    entra_long = pd.Series([False, True, False, False], index=idx)
    entra_short = pd.Series([False, True, False, False], index=idx)
    pos = generar_posicion_objetivo(entra_long, entra_short, dia, barras_de_tenencia=2)
    assert list(pos) == [0, 0, 0, 0]


def test_no_se_abren_posiciones_superpuestas():
    idx, dia = _dias_2(6, 0)
    # entra en barra 1, y también "quiere" entrar en barra 2 (ya con posición activa) -> se ignora
    entra_long = pd.Series([False, True, True, False, False, False], index=idx)
    entra_short = pd.Series(False, index=idx)
    pos = generar_posicion_objetivo(entra_long, entra_short, dia, barras_de_tenencia=3)
    # abre en barra1, tenencia 3 -> activa en barras 1,2,3 ; vuelve a 0 en barra4
    assert list(pos) == [0, 1, 1, 1, 0, 0]


def test_corte_forzado_al_cambiar_de_dia_antes_de_agotar_tenencia():
    idx, dia = _dias_2(3, 3)
    # entra en la penúltima barra del día 1 (índice 1 de 3), tenencia larga (4 barras)
    entra_long = pd.Series([False, True, False, False, False, False], index=idx)
    entra_short = pd.Series(False, index=idx)
    pos = generar_posicion_objetivo(entra_long, entra_short, dia, barras_de_tenencia=4)
    # día1: barras 0,1,2 -> abre en 1, activa en 1,2 ; día2 barra0 (índice3) se corta a 0
    assert list(pos)[:3] == [0, 1, 1]
    assert pos.iloc[3] == 0


def test_reinicio_limpio_permite_entrada_en_primera_barra_del_dia_siguiente():
    idx, dia = _dias_2(2, 3)
    entra_long = pd.Series([False, False, True, False, False], index=idx)
    entra_short = pd.Series(False, index=idx)
    pos = generar_posicion_objetivo(entra_long, entra_short, dia, barras_de_tenencia=2)
    assert pos.iloc[2] == 1


def test_nan_en_entradas_se_trata_como_false():
    idx, dia = _dias_2(4, 0)
    entra_long = pd.Series([False, pd.NA, False, False], index=idx, dtype="boolean")
    entra_short = pd.Series(False, index=idx, dtype="boolean")
    pos = generar_posicion_objetivo(entra_long, entra_short, dia, barras_de_tenencia=2)
    assert list(pos) == [0, 0, 0, 0]


def test_barras_de_tenencia_invalida_lanza():
    idx, dia = _dias_2(3, 0)
    entra_long = pd.Series(False, index=idx)
    entra_short = pd.Series(False, index=idx)
    with pytest.raises(ValueError):
        generar_posicion_objetivo(entra_long, entra_short, dia, barras_de_tenencia=0)


# --------------------------------------------------------------------------- #
# ejecutar_backtest
# --------------------------------------------------------------------------- #


def test_ejecutar_backtest_turnover_costo_y_equity_a_mano():
    idx, dia = _dias_2(5, 0)
    posicion_decidida = pd.Series([0, 1, 1, 1, 0], index=idx)
    retorno = pd.Series([0.0, 0.01, 0.02, -0.01, 0.005], index=idx)
    bt = ejecutar_backtest(posicion_decidida, retorno, dia, costo_por_lado=0.001)
    # posicion_aplicada = shift(1).fillna(0), forzada a 0 en primera barra del día
    assert list(bt["posicion_aplicada"]) == [0, 0, 1, 1, 1]
    # turnover: |diff| -> [0,0,1,0,0] y cierre forzado de día no aplica aquí (1 solo día)
    assert list(bt["turnover"]) == [0.0, 0.0, 1.0, 0.0, 0.0]
    assert bt["costo_transaccion"].iloc[2] == pytest.approx(0.001)
    assert bt["ret_neto"].iloc[0] == 0.0
    assert bt["ret_neto"].iloc[2] == pytest.approx(0.02 - 0.001)
    assert bt["ret_neto"].iloc[3] == pytest.approx(-0.01)
    equity_esperado = (1 + bt["ret_neto"]).cumprod()
    assert bt["equity"].iloc[-1] == pytest.approx(equity_esperado.iloc[-1])


def test_ejecutar_backtest_cierre_forzado_por_fin_de_dia():
    idx, dia = _dias_2(3, 2)
    # posición decidida se mantiene "activa" hasta el final del día 1 (barra 2, índice2)
    posicion_decidida = pd.Series([0, 1, 1, 1, 0], index=idx)
    retorno = pd.Series([0.0, 0.0, 0.0, 0.0, 0.0], index=idx)
    bt = ejecutar_backtest(posicion_decidida, retorno, dia, costo_por_lado=0.001)
    # barra3 (índice3) es la primera del día2 -> posición aplicada forzada a 0
    # aunque posicion_decidida.shift(1) daría 1 (de la barra2=1)
    assert bt["posicion_aplicada"].iloc[3] == 0.0
    # hay turnover de cierre en la barra3 (de 1 "virtual" aplicado en barra2 a 0 forzado)
    assert bt["turnover"].iloc[3] == pytest.approx(1.0)


def test_ejecutar_backtest_posicion_con_retorno_nan_lanza():
    idx, dia = _dias_2(3, 0)
    posicion_decidida = pd.Series([1, 1, 1], index=idx)
    retorno = pd.Series([0.0, np.nan, 0.0], index=idx)
    with pytest.raises(ValueError):
        ejecutar_backtest(posicion_decidida, retorno, dia, costo_por_lado=0.001)


# --------------------------------------------------------------------------- #
# combinar_retornos_equiponderado
# --------------------------------------------------------------------------- #


def test_combinar_retornos_equiponderado_promedio_con_simbolo_faltante():
    idx = _idx(3)
    a = pd.Series([0.01, 0.02, 0.03], index=idx)
    b = pd.Series([0.03, 0.04], index=idx[:2])
    combinado = combinar_retornos_equiponderado({"A": a, "B": b})
    assert combinado.iloc[0] == pytest.approx((0.01 + 0.03) / 2)
    assert combinado.iloc[2] == pytest.approx(0.03)  # solo A tiene esa barra


def test_combinar_retornos_equiponderado_dict_vacio():
    combinado = combinar_retornos_equiponderado({})
    assert combinado.empty


# --------------------------------------------------------------------------- #
# extraer_operaciones
# --------------------------------------------------------------------------- #


def test_extraer_operaciones_dos_operaciones_signos_opuestos():
    idx = _idx(6)
    posicion_aplicada = pd.Series([0, 1, 1, 0, -1, 0], index=idx)
    ret_neto = pd.Series([0.0, 0.01, 0.02, 0.0, 0.03, 0.0], index=idx)
    ops = extraer_operaciones(posicion_aplicada, ret_neto)
    assert len(ops) == 2
    assert ops.iloc[0]["direccion"] == 1
    assert ops.iloc[0]["retorno_operacion"] == pytest.approx(1.01 * 1.02 - 1)
    assert ops.iloc[1]["direccion"] == -1
    assert ops.iloc[1]["retorno_operacion"] == pytest.approx(0.03)


def test_extraer_operaciones_sin_operaciones():
    idx = _idx(4)
    posicion_aplicada = pd.Series([0, 0, 0, 0], index=idx)
    ret_neto = pd.Series([0.0, 0.0, 0.0, 0.0], index=idx)
    ops = extraer_operaciones(posicion_aplicada, ret_neto)
    assert len(ops) == 0
    assert list(ops.columns) == ["inicio", "fin", "direccion", "barras", "retorno_operacion"]


# --------------------------------------------------------------------------- #
# metricas_desempeno / metricas_operaciones / exposicion
# --------------------------------------------------------------------------- #


def test_metricas_desempeno_serie_vacia():
    m = metricas_desempeno(pd.Series(dtype=float), barras_por_anio=6552.0)
    assert pd.isna(m["cagr"])
    assert pd.isna(m["sharpe"])
    assert m["n_barras"] == 0


def test_metricas_desempeno_desviacion_cero_es_nan():
    idx = _idx(5)
    ret = pd.Series([0.0, 0.0, 0.0, 0.0, 0.0], index=idx)
    m = metricas_desempeno(ret, barras_por_anio=6552.0)
    assert pd.isna(m["sharpe"])
    assert m["retorno_neto_total"] == pytest.approx(0.0)


def test_metricas_operaciones_sin_perdidas_es_nan_profit_factor():
    ops = pd.DataFrame(
        {
            "retorno_operacion": [0.01, 0.02, 0.03],
        }
    )
    m = metricas_operaciones(ops)
    assert m["n_operaciones"] == 3
    assert m["win_rate"] == pytest.approx(1.0)
    assert pd.isna(m["profit_factor"])
    assert m["expectativa"] == pytest.approx(0.02)


def test_metricas_operaciones_cero_operaciones():
    ops = pd.DataFrame({"retorno_operacion": []})
    m = metricas_operaciones(ops)
    assert m["n_operaciones"] == 0
    assert pd.isna(m["win_rate"])
    assert pd.isna(m["profit_factor"])
    assert pd.isna(m["expectativa"])


def test_metricas_operaciones_con_ganancias_y_perdidas():
    ops = pd.DataFrame({"retorno_operacion": [0.02, -0.01, 0.03, -0.02]})
    m = metricas_operaciones(ops)
    assert m["win_rate"] == pytest.approx(0.5)
    assert m["profit_factor"] == pytest.approx(0.05 / 0.03)


def test_exposicion():
    idx = _idx(4)
    posicion_aplicada = pd.Series([0, 1, 1, 0], index=idx)
    assert exposicion(posicion_aplicada) == pytest.approx(0.5)


def test_exposicion_serie_vacia():
    assert pd.isna(exposicion(pd.Series(dtype=float)))
