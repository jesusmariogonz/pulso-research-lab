"""Pruebas del motor de paper trading de EXP-005, con datos SINTÉTICOS.

`detectar_senales` se compara contra una llamada directa a
`grid.aplicar_bucket` sobre la misma tabla normalizada (no basta con
verificar que devuelva "algo"). El resto de las pruebas son del motor de
cartera (`step_diario` y sus helpers), que no toca archivos ni depende de
`forward_runner` — son unidades independientes y deterministas.
"""
import pandas as pd
import pytest

from prl.reverse_winners import features, grid, paper_portfolio as pp


BUCKET = {
    "umbrales": {
        "f1": {"direccion": "alto", "percentil": 0.80},
    }
}


def test_detectar_senales_coincide_con_aplicar_bucket_directo():
    tabla = {
        "AAA": pd.Series({"f1": 1.0, "f2": 0.1}),
        "BBB": pd.Series({"f1": 5.0, "f2": 0.2}),
        "CCC": pd.Series({"f1": 10.0, "f2": 0.3}),
        "DDD": pd.Series({"f1": 20.0, "f2": 0.4}),
        "EEE": pd.Series({"f1": 30.0, "f2": 0.5}),
    }
    esperado_cruda = pd.DataFrame(tabla).T.sort_index()
    esperado_norm = features.normalizar_percentil_cross_sectional(esperado_cruda)
    mask_esperada = grid.aplicar_bucket(BUCKET, esperado_norm)
    tickers_esperados = sorted(esperado_cruda.index[mask_esperada.to_numpy()])

    assert pp.detectar_senales(tabla, BUCKET) == tickers_esperados
    # rank(pct=True) sobre 5 valores: [0.2, 0.4, 0.6, 0.8, 1.0]; >= 0.80 incluye el umbral mismo.
    assert tickers_esperados == ["DDD", "EEE"]


def test_detectar_senales_tabla_vacia():
    assert pp.detectar_senales({}, BUCKET) == []


def test_inicializar_estado_cartera_vacia():
    estado = pp.inicializar_estado("2026-11-23", 1000.0)
    assert estado["efectivo"] == 1000.0
    assert estado["posiciones_abiertas"] == []
    assert estado["posiciones_cerradas"] == []
    assert estado["historial_diario"] == []


def test_step_sin_senales_no_abre_nada_y_registra_equity_plana():
    estado = pp.inicializar_estado("2026-11-23", 1000.0)
    estado = pp.step_diario(estado, "2026-11-24", step_actual=1, precios_cierre={}, tickers_nuevos=[])

    assert estado["efectivo"] == 1000.0
    assert estado["posiciones_abiertas"] == []
    assert len(estado["historial_diario"]) == 1
    assert estado["historial_diario"][0]["equity"] == 1000.0
    assert estado["historial_diario"][0]["cumulative_return_pct"] == 0.0
    assert estado["historial_diario"][0]["drawdown_pct"] == 0.0


def test_step_con_una_senal_invierte_todo_el_efectivo():
    estado = pp.inicializar_estado("2026-11-23", 1000.0)
    estado = pp.step_diario(
        estado, "2026-11-24", step_actual=1, precios_cierre={"AAA": 10.0}, tickers_nuevos=["AAA"]
    )

    assert estado["efectivo"] == 0.0
    assert len(estado["posiciones_abiertas"]) == 1
    pos = estado["posiciones_abiertas"][0]
    assert pos["ticker"] == "AAA"
    assert pos["dolares_invertidos"] == 1000.0
    assert pos["entry_price"] == 10.0
    assert pos["entry_step"] == 1
    # Equity no cambia el mismo día de entrada (se compra al cierre de ese día).
    assert estado["historial_diario"][-1]["equity"] == pytest.approx(1000.0)


def test_dos_senales_mismo_dia_reparten_efectivo_en_partes_iguales():
    estado = pp.inicializar_estado("2026-11-23", 1000.0)
    estado = pp.step_diario(
        estado, "2026-11-24", step_actual=1,
        precios_cierre={"AAA": 10.0, "BBB": 50.0}, tickers_nuevos=["AAA", "BBB"],
    )
    assert estado["efectivo"] == 0.0
    montos = sorted(p["dolares_invertidos"] for p in estado["posiciones_abiertas"])
    assert montos == pytest.approx([500.0, 500.0])


def test_mark_to_market_entre_entrada_y_salida():
    estado = pp.inicializar_estado("2026-11-23", 1000.0)
    estado = pp.step_diario(estado, "d1", 1, {"AAA": 10.0}, ["AAA"])
    # El precio sube 20% al día siguiente, todavía dentro del horizonte.
    estado = pp.step_diario(estado, "d2", 2, {"AAA": 12.0}, [])

    assert estado["posiciones_abiertas"][0]["ultimo_precio_conocido"] == 12.0
    assert estado["historial_diario"][-1]["equity"] == pytest.approx(1200.0)
    assert estado["historial_diario"][-1]["cumulative_return_pct"] == pytest.approx(20.0)


def test_posicion_se_liquida_exactamente_al_cumplir_el_horizonte():
    estado = pp.inicializar_estado("2026-11-23", 1000.0)
    estado = pp.step_diario(estado, "d0", 0, {"AAA": 10.0}, ["AAA"], horizonte_sesiones=3)
    estado = pp.step_diario(estado, "d1", 1, {"AAA": 11.0}, [], horizonte_sesiones=3)
    estado = pp.step_diario(estado, "d2", 2, {"AAA": 11.0}, [], horizonte_sesiones=3)
    assert len(estado["posiciones_abiertas"]) == 1  # 2 - 0 = 2 < 3, sigue abierta

    estado = pp.step_diario(estado, "d3", 3, {"AAA": 12.0}, [], horizonte_sesiones=3)
    assert estado["posiciones_abiertas"] == []
    assert len(estado["posiciones_cerradas"]) == 1
    cerrada = estado["posiciones_cerradas"][0]
    assert cerrada["exit_fecha"] == "d3"
    assert cerrada["exit_price"] == 12.0
    assert cerrada["pnl_pct"] == pytest.approx(0.2)
    assert estado["efectivo"] == pytest.approx(1200.0)
    assert estado["historial_diario"][-1]["equity"] == pytest.approx(1200.0)


def test_capital_liberado_al_vencer_financia_senales_del_mismo_dia():
    estado = pp.inicializar_estado("2026-11-23", 1000.0)
    estado = pp.step_diario(estado, "d0", 0, {"AAA": 10.0}, ["AAA"], horizonte_sesiones=1)
    # Al día siguiente AAA vence (step 1 - entry_step 0 >= 1) y BBB da señal nueva
    # el mismo día: el efectivo liberado por AAA debe financiar a BBB.
    estado = pp.step_diario(estado, "d1", 1, {"AAA": 10.0, "BBB": 20.0}, ["BBB"], horizonte_sesiones=1)

    assert estado["posiciones_cerradas"][0]["ticker"] == "AAA"
    assert len(estado["posiciones_abiertas"]) == 1
    assert estado["posiciones_abiertas"][0]["ticker"] == "BBB"
    assert estado["posiciones_abiertas"][0]["dolares_invertidos"] == pytest.approx(1000.0)
    assert estado["efectivo"] == 0.0


def test_sin_efectivo_disponible_no_abre_posiciones_nuevas():
    estado = pp.inicializar_estado("2026-11-23", 1000.0)
    estado = pp.step_diario(estado, "d0", 0, {"AAA": 10.0}, ["AAA"], horizonte_sesiones=30)
    # Ya no queda efectivo: una señal nueva al día siguiente no debe abrir nada.
    estado = pp.step_diario(estado, "d1", 1, {"AAA": 10.0, "BBB": 20.0}, ["BBB"], horizonte_sesiones=30)

    tickers_abiertos = [p["ticker"] for p in estado["posiciones_abiertas"]]
    assert tickers_abiertos == ["AAA"]
    assert estado["efectivo"] == 0.0


def test_mismo_ticker_senal_dos_dias_seguidos_abre_dos_posiciones_independientes():
    estado = pp.inicializar_estado("2026-11-23", 1000.0)
    estado = pp.step_diario(estado, "d0", 0, {"AAA": 10.0}, ["AAA"], horizonte_sesiones=30)
    # AAA vuelve a dar señal al día siguiente mientras sigue abierta — pero ya
    # no hay efectivo (caso realista); se fuerza efectivo disponible para
    # aislar el comportamiento de "no deduplicar por ticker".
    estado = {**estado, "efectivo": 500.0}
    estado = pp.step_diario(estado, "d1", 1, {"AAA": 11.0}, ["AAA"], horizonte_sesiones=30)

    tickers = [p["ticker"] for p in estado["posiciones_abiertas"]]
    assert tickers == ["AAA", "AAA"]
    assert estado["posiciones_abiertas"][0]["entry_step"] == 0
    assert estado["posiciones_abiertas"][1]["entry_step"] == 1


def test_drawdown_pct_tras_un_pico_y_una_caida():
    estado = pp.inicializar_estado("2026-11-23", 1000.0)
    estado = pp.step_diario(estado, "d0", 0, {"AAA": 10.0}, ["AAA"], horizonte_sesiones=30)
    estado = pp.step_diario(estado, "d1", 1, {"AAA": 20.0}, [], horizonte_sesiones=30)  # pico: equity 2000
    estado = pp.step_diario(estado, "d2", 2, {"AAA": 15.0}, [], horizonte_sesiones=30)  # cae a 1500

    assert estado["pico_equity"] == pytest.approx(2000.0)
    assert estado["historial_diario"][-1]["equity"] == pytest.approx(1500.0)
    assert estado["historial_diario"][-1]["drawdown_pct"] == pytest.approx(-25.0)


def test_precio_faltante_usa_el_ultimo_precio_conocido_para_marcar_y_liquidar():
    estado = pp.inicializar_estado("2026-11-23", 1000.0)
    estado = pp.step_diario(estado, "d0", 0, {"AAA": 10.0}, ["AAA"], horizonte_sesiones=2)
    # Falta el precio de AAA este día (hueco de datos): se usa el último conocido.
    estado = pp.step_diario(estado, "d1", 1, {}, [], horizonte_sesiones=2)
    assert estado["posiciones_abiertas"][0]["ultimo_precio_conocido"] == 10.0
    assert estado["historial_diario"][-1]["equity"] == pytest.approx(1000.0)

    # Vence sin precio disponible tampoco: se liquida al último conocido y se marca.
    estado = pp.step_diario(estado, "d2", 2, {}, [], horizonte_sesiones=2)
    assert estado["posiciones_abiertas"] == []
    cerrada = estado["posiciones_cerradas"][0]
    assert cerrada["exit_fecha"] == "d2"
    assert cerrada["exit_price"] == 10.0
    assert cerrada["exit_price_estimado"] is True
    assert cerrada["pnl"] == pytest.approx(0.0)


def test_fecha_con_cobertura_rechaza_datos_incompletos():
    from prl.reverse_winners.paper_portfolio import fecha_con_cobertura

    # Caso real del 2026-12-01: 1107 de ~1491 símbolos con cierre (74%).
    assert not fecha_con_cobertura(1107, 1491)
    assert fecha_con_cobertura(1488, 1491)
    assert fecha_con_cobertura(95, 100)
    assert not fecha_con_cobertura(94, 100)
    assert not fecha_con_cobertura(0, 0)


def test_fecha_ya_cerrada_no_acepta_la_barra_parcial_de_hoy():
    import pandas as pd
    from prl.reverse_winners.paper_portfolio import fecha_ya_cerrada

    tz = "America/New_York"
    # Caso real del 2026-12-03: corrida a las 12:02pm ET con la barra parcial.
    assert not fecha_ya_cerrada("2026-12-03", pd.Timestamp("2026-12-03 12:02", tz=tz))
    assert not fecha_ya_cerrada("2026-12-03", pd.Timestamp("2026-12-03 16:29", tz=tz))
    assert fecha_ya_cerrada("2026-12-03", pd.Timestamp("2026-12-03 16:30", tz=tz))
    assert fecha_ya_cerrada("2026-12-03", pd.Timestamp("2026-12-03 17:16", tz=tz))
    # Fechas anteriores siempre cerradas; futuras nunca.
    assert fecha_ya_cerrada("2026-12-02", pd.Timestamp("2026-12-03 08:00", tz=tz))
    assert not fecha_ya_cerrada("2026-12-04", pd.Timestamp("2026-12-03 17:00", tz=tz))


# --- Modelo vigente desde 2026-12-04: sin salida por antigüedad, solo recálculo del viernes ---

def _abrir(estado, ticker="AAA", precio=100.0, fecha="2026-11-27", step=0):
    from prl.reverse_winners import paper_portfolio as pp

    return pp.step_diario(
        estado, fecha=fecha, step_actual=step, precios_cierre={ticker: precio},
        tickers_nuevos=[ticker], horizonte_sesiones=None,
    )


def test_sin_horizonte_una_posicion_no_se_vende_por_antiguedad():
    from prl.reverse_winners import paper_portfolio as pp

    e = _abrir(pp.inicializar_estado("2026-11-27", 1000.0))
    for i in range(1, 120):  # muchas más de 30 sesiones
        e = pp.step_diario(e, fecha=f"d{i:03d}", step_actual=i, precios_cierre={"AAA": 100.0 + i},
                           tickers_nuevos=[], horizonte_sesiones=None)
    assert len(e["posiciones_abiertas"]) == 1 and not e["posiciones_cerradas"]


def test_rebalanceo_mantiene_lo_que_sigue_calificando_aunque_haya_ganado_mucho():
    from prl.reverse_winners import paper_portfolio as pp

    e = _abrir(pp.inicializar_estado("2026-11-27", 1000.0))
    e = pp.step_diario(e, fecha="2026-12-04", step_actual=5, precios_cierre={"AAA": 300.0},
                       tickers_nuevos=["AAA"], horizonte_sesiones=None, es_rebalanceo=True)
    pos = [p for p in e["posiciones_abiertas"] if p["entry_fecha"] == "2026-11-27"][0]
    assert not pos.get("salida_programada")
    assert e["rebalanceos"][-1]["mantenidas"] == ["AAA"]


def test_rebalanceo_programa_salida_y_se_ejecuta_a_la_apertura_de_la_siguiente_sesion():
    from prl.reverse_winners import paper_portfolio as pp

    e = _abrir(pp.inicializar_estado("2026-11-27", 1000.0))
    # Viernes: ya no califica -> se programa, NO se vende al cierre del viernes.
    e = pp.step_diario(e, fecha="2026-12-04", step_actual=5, precios_cierre={"AAA": 120.0},
                       tickers_nuevos=[], horizonte_sesiones=None, es_rebalanceo=True)
    assert e["efectivo"] == 0 and not e["posiciones_cerradas"]
    assert e["posiciones_abiertas"][0]["salida_programada"]["precio_referencia"] == 120.0
    # Lunes: se ejecuta a la APERTURA (115), no al cierre (130) ni al cierre del viernes (120).
    e = pp.step_diario(e, fecha="2026-12-07", step_actual=6, precios_cierre={"AAA": 130.0},
                       tickers_nuevos=[], horizonte_sesiones=None, precios_apertura={"AAA": 115.0})
    c = e["posiciones_cerradas"][0]
    assert c["exit_price"] == 115.0 and c["exit_tipo"] == "rebalanceo_viernes"
    assert round(c["diferencia_vs_referencia_pct"], 2) == round((115 / 120 - 1) * 100, 2)
    assert round(e["efectivo"], 2) == 1150.0 and not e["posiciones_abiertas"]


def test_salida_programada_sin_precio_de_apertura_queda_pendiente_sin_inventar_precio():
    from prl.reverse_winners import paper_portfolio as pp

    e = _abrir(pp.inicializar_estado("2026-11-27", 1000.0))
    e = pp.step_diario(e, fecha="2026-12-04", step_actual=5, precios_cierre={"AAA": 120.0},
                       tickers_nuevos=[], horizonte_sesiones=None, es_rebalanceo=True)
    e = pp.step_diario(e, fecha="2026-12-07", step_actual=6, precios_cierre={"AAA": 130.0},
                       tickers_nuevos=[], horizonte_sesiones=None, precios_apertura={})
    assert len(e["posiciones_abiertas"]) == 1 and not e["posiciones_cerradas"]


def test_dia_de_rebalanceo_es_viernes_o_jueves_si_el_viernes_es_festivo():
    from prl.reverse_winners.paper_portfolio import es_dia_de_rebalanceo, proximo_rebalanceo

    assert es_dia_de_rebalanceo("2026-12-04")            # viernes
    assert not es_dia_de_rebalanceo("2026-12-03")        # jueves normal
    assert not es_dia_de_rebalanceo("2026-12-07")        # lunes
    assert es_dia_de_rebalanceo("2027-03-25")            # jueves antes del Buen Viernes
    assert not es_dia_de_rebalanceo("2027-03-26")        # Buen Viernes (NYSE cerrada)
    assert proximo_rebalanceo("2026-12-04") == "2026-12-11"
    assert proximo_rebalanceo("2026-12-03") == "2026-12-04"


# --- Salida del rebalanceo al CIERRE del mismo viernes (desde 2026-12-05) ------------------

def test_rebalanceo_al_cierre_vende_lo_que_ya_no_califica_el_mismo_viernes():
    from prl.reverse_winners import paper_portfolio as pp

    e = _abrir(pp.inicializar_estado("2026-11-27", 1000.0))
    e = pp.step_diario(e, fecha="2026-12-04", step_actual=5, precios_cierre={"AAA": 120.0},
                       tickers_nuevos=[], horizonte_sesiones=None, es_rebalanceo=True,
                       ejecucion_salidas="cierre_mismo_dia")
    assert not e["posiciones_abiertas"]
    c = e["posiciones_cerradas"][0]
    assert c["exit_fecha"] == "2026-12-04" and c["exit_price"] == 120.0
    assert c["exit_tipo"] == "rebalanceo_viernes_cierre" and c["exit_motivo"] == "ya_no_califica"
    assert round(c["pnl"], 2) == 200.0 and round(e["efectivo"], 2) == 1200.0
    r = e["rebalanceos"][-1]
    assert r["salidas_ejecutadas"] == ["AAA"] and r["salidas_programadas"] == []
    # Vender no cambia el equity bruto de ese día (el valor pasa de posición a efectivo).
    assert round(e["historial_diario"][-1]["equity"], 2) == 1200.0


def test_rebalanceo_al_cierre_mantiene_lo_que_sigue_calificando():
    from prl.reverse_winners import paper_portfolio as pp

    e = _abrir(pp.inicializar_estado("2026-11-27", 1000.0))
    e = pp.step_diario(e, fecha="2026-12-04", step_actual=5, precios_cierre={"AAA": 300.0},
                       tickers_nuevos=["AAA"], horizonte_sesiones=None, es_rebalanceo=True,
                       ejecucion_salidas="cierre_mismo_dia")
    assert len(e["posiciones_abiertas"]) == 1 and not e["posiciones_cerradas"]
    assert e["rebalanceos"][-1]["mantenidas"] == ["AAA"]


def test_rebalanceo_al_cierre_sin_precio_usa_el_ultimo_conocido_y_lo_marca_estimado():
    from prl.reverse_winners import paper_portfolio as pp

    e = _abrir(pp.inicializar_estado("2026-11-27", 1000.0))
    e = pp.step_diario(e, fecha="2026-12-04", step_actual=5, precios_cierre={},
                       tickers_nuevos=[], horizonte_sesiones=None, es_rebalanceo=True,
                       ejecucion_salidas="cierre_mismo_dia")
    c = e["posiciones_cerradas"][0]
    assert c["exit_price"] == 100.0 and c["exit_price_estimado"] is True


def test_sin_rebalanceo_no_se_vende_nada_aunque_ya_no_califique():
    from prl.reverse_winners import paper_portfolio as pp

    e = _abrir(pp.inicializar_estado("2026-11-27", 1000.0))
    e = pp.step_diario(e, fecha="2026-12-03", step_actual=4, precios_cierre={"AAA": 120.0},
                       tickers_nuevos=[], horizonte_sesiones=None, es_rebalanceo=False,
                       ejecucion_salidas="cierre_mismo_dia")
    assert len(e["posiciones_abiertas"]) == 1 and not e["posiciones_cerradas"]


def test_migracion_convierte_la_salida_programada_en_venta_al_cierre_de_su_fecha():
    from prl.reverse_winners import paper_portfolio as pp

    e = _abrir(pp.inicializar_estado("2026-11-27", 1000.0))
    # Regla anterior: el viernes solo programa la salida.
    e = pp.step_diario(e, fecha="2026-12-04", step_actual=5, precios_cierre={"AAA": 120.0},
                       tickers_nuevos=[], horizonte_sesiones=None, es_rebalanceo=True)
    assert e["posiciones_abiertas"][0]["salida_programada"]
    m = pp.migrar_salidas_pendientes_a_cierre(e)
    assert not m["posiciones_abiertas"] and round(m["efectivo"], 2) == 1200.0
    c = m["posiciones_cerradas"][0]
    assert c["exit_fecha"] == "2026-12-04" and c["exit_price"] == 120.0 and c["migrada_de_apertura_siguiente"]
    r = m["rebalanceos"][-1]
    assert r["salidas_ejecutadas"] == ["AAA"] and r["salidas_programadas"] == []
    # Idempotente.
    assert pp.migrar_salidas_pendientes_a_cierre(m) == m


# --- Costos de transacción: 0.05% comisión + 0.05% slippage por lado ------------------------

def test_costo_por_lado_es_0_10_por_ciento_del_monto():
    from prl.reverse_winners import paper_portfolio as pp

    assert pp.COSTO_POR_LADO_PCT == pytest.approx(0.10)
    assert pp.costo_por_lado(1000.0) == pytest.approx(1.0)


def test_neto_de_posicion_cerrada_descuenta_compra_y_venta():
    from prl.reverse_winners import paper_portfolio as pp

    e = _abrir(pp.inicializar_estado("2026-11-27", 1000.0))
    e = pp.step_diario(e, fecha="2026-12-04", step_actual=5, precios_cierre={"AAA": 120.0},
                       tickers_nuevos=[], horizonte_sesiones=None, es_rebalanceo=True,
                       ejecucion_salidas="cierre_mismo_dia")
    n = pp.costos_y_neto_cerrada(e["posiciones_cerradas"][0])
    assert n["costo_compra_usd"] == pytest.approx(1.0) and n["costo_venta_usd"] == pytest.approx(1.2)
    assert n["pnl_neto"] == pytest.approx(200.0 - 1.0 - 1.2)


def test_neto_de_posicion_abierta_incluye_la_venta_estimada_si_se_vendiera_hoy():
    from prl.reverse_winners import paper_portfolio as pp

    e = _abrir(pp.inicializar_estado("2026-11-27", 1000.0))
    e = pp.step_diario(e, fecha="2026-12-03", step_actual=4, precios_cierre={"AAA": 110.0},
                       tickers_nuevos=[], horizonte_sesiones=None)
    n = pp.costos_y_neto_abierta(e["posiciones_abiertas"][0])
    assert n["costo_compra_usd"] == pytest.approx(1.0)
    assert n["costo_venta_estimado_usd"] == pytest.approx(1.1)
    assert n["pnl_neto_si_vendiera_hoy_usd"] == pytest.approx(100.0 - 1.0 - 1.1)


def test_resumen_de_costos_y_serie_neta_no_reescriben_el_equity_bruto():
    from prl.reverse_winners import paper_portfolio as pp

    e = _abrir(pp.inicializar_estado("2026-11-27", 1000.0))
    e = pp.step_diario(e, fecha="2026-12-04", step_actual=5, precios_cierre={"AAA": 120.0},
                       tickers_nuevos=[], horizonte_sesiones=None, es_rebalanceo=True,
                       ejecucion_salidas="cierre_mismo_dia")
    r = pp.resumen_de_costos(e)
    assert r["compra_total_usd"] == pytest.approx(1.0) and r["venta_total_usd"] == pytest.approx(1.2)
    assert r["realizados_usd"] == pytest.approx(2.2)
    assert r["equity_neto_actual"] == pytest.approx(1200.0 - 2.2)
    serie = pp.serie_equity_neto(e)
    assert serie[-1]["equity_neto"] == pytest.approx(1200.0 - 2.2)
    assert e["historial_diario"][-1]["equity"] == pytest.approx(1200.0)  # bruto intacto
