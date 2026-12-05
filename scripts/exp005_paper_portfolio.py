"""Cartera virtual EN VIVO del bucket CONGELADO de EXP-005 (Reverse Winners).

    python scripts/exp005_paper_portfolio.py

Distinto de `exp005_forward_check.py` (que solo PUNTÚA retrospectivamente,
cuando ya existe el retorno forward de 30 sesiones completo): este script
mantiene una cartera con capital virtual que opera en tiempo real — revisa
señales nuevas TODOS los días de mercado (no solo en las fechas de corte
del grid de 10 sesiones que usa la validación forward), igual que los
buckets de trading algorítmico en vivo de jesus-site. Es el "Paper Lab" de
EXP-005: para ver si el bucket, llevado a una cartera, sostiene lo que
mostró en el locked test — no reemplaza esa validación estadística, la
complementa.

Cadencia de entrada distinta a propósito (cambiado el 2026-11-26, a
pedido explícito): la validación forward (`exp005.fechas_t0`) solo puntúa
en fechas de corte espaciadas cada 10 sesiones porque eso importa para
la independencia estadística de sus pruebas (bootstrap, DSR, PBO) — un
grid diario ahí sobrepondría masivamente las ventanas de 30 sesiones y
sesgaría esos tests. Esta cartera NO es una prueba estadística (ver
PAPER_PORTFOLIO.md: "no tiene veredicto"), así que no tiene ese problema
y puede revisar señales a diario sin comprometer nada ya validado — el
`BUCKET_CONGELADO` (umbrales, features, universo) sigue siendo exactamente
el mismo, intacto.

El bucket es el mismo BUCKET_CONGELADO que `exp005_forward_check.py`
(variant_id_ganador exacto de run_real/results.json) — nunca se
reoptimiza aquí tampoco. Las reglas de construcción de cartera (capital
inicial, reparto de efectivo, horizonte de 30 sesiones) están descritas
en `prl.reverse_winners.paper_portfolio` y son NUEVAS respecto a esa
validación (que midió retorno agregado, no una cartera) — ver el
docstring de ese módulo.

Primera corrida: no hay backtest retroactivo. La cartera arranca en la
última fecha disponible del calendario al momento de esta corrida (igual
que el Motor IBKR de jesus-site arrancó con historial corto el día que
se prendió) — así el historial que se vea después es 100% forward, nunca
una simulación maquillada de "paper trading".

Corre diario, de lunes a viernes, después de data-build.yml, y bajo
demanda. Cómputo puro: sin LLM, sin llaves.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from prl.reverse_winners import features, paper_portfolio as pp
from prl.reverse_winners.exp005 import ajustar_ohlc

ROOT = Path(__file__).resolve().parents[1]
INPUTS_DIR = ROOT / "data" / "raw"
UNIVERSO_PATH = ROOT / "data" / "universes" / "sp1500_short_pressure.txt"
EXP_DIR = ROOT / "experiments" / "EXP-005-reverse-winners"
RUN_DIR = EXP_DIR / "run_paper_portfolio"
ESTADO_PATH = RUN_DIR / "estado.json"
SNAPSHOT_PATH = RUN_DIR / "paper_portfolio.json"

BENCHMARK = "SPY"
CAPITAL_INICIAL = 1000.0
# Sin salida obligatoria por antigüedad desde 2026-12-04 (decisión del usuario):
# una posición se mantiene mientras siga calificando en el recálculo del
# viernes. Sin trailing stop ni stop alguno. Las 60 posiciones abiertas y el
# equity previos se conservan (el estado NO se reinicia). Las operaciones
# cerradas antes de este cambio, si las hubiera, conservan su registro.
HORIZONTE_SESIONES = None
REGLA_SALIDA = "rebalanceo_viernes"
FECHA_CAMBIO_DE_REGLA = "2026-12-04"
# Desde 2026-12-05 (decisión del usuario) lo que ya no califica en el recálculo del
# viernes se VENDE ese mismo viernes al precio de cierre, en vez de programarse para
# la apertura del lunes. Ver el supuesto y su sesgo en paper_portfolio.
EJECUCION_SALIDAS = "cierre_mismo_dia"
FECHA_CAMBIO_EJECUCION_SALIDAS = "2026-12-05"
# Costos de transacción contabilizados aparte desde 2026-12-05 (ver paper_portfolio.COSTO_*).
FECHA_COSTOS = "2026-12-05"
MIN_HISTORIA = 252

# Idéntico a BUCKET_CONGELADO de exp005_forward_check.py — una sola fuente
# de verdad duplicada a propósito en ambos scripts (son procesos
# independientes, sin import cruzado entre scripts) para que un cambio
# accidental en uno nunca se filtre al otro sin revisión explícita.
BUCKET_CONGELADO = {
    "umbrales": {
        "vol_realizada_20d": {"direccion": "alto", "percentil": 0.90},
        "drawdown_60d": {"direccion": "bajo", "percentil": 0.90},
        "dist_max20": {"direccion": "bajo", "percentil": 0.90},
        "beta_60d": {"direccion": "alto", "percentil": 0.75},
    }
}


def _leer_universo() -> list[str]:
    return [l.strip() for l in UNIVERSO_PATH.read_text().splitlines() if l.strip()]


def _cargar_datos(universo: list[str], df_bench_adj: pd.DataFrame) -> dict[str, dict]:
    """Una sola pasada por símbolo: precio ajustado + features sobre toda su historia."""
    datos: dict[str, dict] = {}
    for symbol in universo:
        ruta = INPUTS_DIR / f"{symbol}.parquet"
        if not ruta.exists():
            continue
        df_raw = pd.read_parquet(ruta).sort_index()
        df_adj = ajustar_ohlc(df_raw).sort_index()
        feat = features.calcular_features_simbolo(df_adj, df_bench_adj.reindex(df_adj.index))
        datos[symbol] = {"df_raw": df_raw, "df_adj": df_adj, "feat": feat}
    return datos


def _tabla_features_elegibles(
    datos: dict[str, dict], fecha: pd.Timestamp, min_historia: int
) -> dict[str, pd.Series]:
    """Mismo criterio de elegibilidad que forward_runner: historia mínima, sin NaN."""
    filas: dict[str, pd.Series] = {}
    for symbol, dato in datos.items():
        n_historia = int((dato["df_raw"].index <= fecha).sum())
        if n_historia < min_historia:
            continue
        feat = dato["feat"]
        if fecha not in feat.index:
            continue
        fila = feat.loc[fecha]
        if fila.isna().any():
            continue
        filas[symbol] = fila
    return filas


def _precio_en(datos: dict[str, dict], ticker: str, fecha: pd.Timestamp) -> float | None:
    dato = datos.get(ticker)
    if dato is None:
        return None
    close = dato["df_adj"]["close"]
    if fecha not in close.index:
        return None
    valor = close.loc[fecha]
    return None if pd.isna(valor) else float(valor)


def _precio_apertura_en(datos: dict[str, dict], ticker: str, fecha: pd.Timestamp) -> float | None:
    """Apertura AJUSTADA de `ticker` en `fecha` (mismo factor que el cierre ajustado)."""
    dato = datos.get(ticker)
    if dato is None:
        return None
    abre = dato["df_adj"]["open"]
    if fecha not in abre.index:
        return None
    valor = abre.loc[fecha]
    return None if pd.isna(valor) else float(valor)


def _construir_snapshot(estado: dict) -> dict:
    ultimo = estado["historial_diario"][-1] if estado["historial_diario"] else None
    resumen_costos = pp.resumen_de_costos(estado)
    serie_neta = {h["fecha"]: h for h in pp.serie_equity_neto(estado)}
    return {
        "experimento": "EXP-005",
        "nombre": "Reverse Winners — Paper Portfolio",
        "bucket_congelado": BUCKET_CONGELADO,
        "horizonte_sesiones": HORIZONTE_SESIONES,
        "regla_salida": REGLA_SALIDA,
        "fecha_cambio_de_regla": FECHA_CAMBIO_DE_REGLA,
        "ejecucion_salidas": EJECUCION_SALIDAS,
        "fecha_cambio_ejecucion_salidas": FECHA_CAMBIO_EJECUCION_SALIDAS,
        "costos": {
            "comision_pct_por_lado": pp.COSTO_COMISION_PCT,
            "slippage_pct_por_lado": pp.COSTO_SLIPPAGE_PCT,
            "total_pct_por_lado": pp.COSTO_POR_LADO_PCT,
            "desde": FECHA_COSTOS,
            "modelo": (
                "Mismo modelo que el motor de paper trading del sitio (0.05% de comisión + 0.05% de "
                "slippage por lado). Se contabiliza aparte: equity y P&L del motor siguen siendo brutos."
            ),
            "compra_total_usd": round(resumen_costos["compra_total_usd"], 2),
            "venta_total_usd": round(resumen_costos["venta_total_usd"], 2),
            "realizados_usd": round(resumen_costos["realizados_usd"], 2),
            "venta_estimada_abiertas_usd": round(resumen_costos["venta_estimada_abiertas_usd"], 2),
            "equity_neto_actual": round(resumen_costos["equity_neto_actual"], 2),
            "retorno_neto_pct": round(resumen_costos["retorno_neto_pct"], 2),
        },
        "pnl_realizado_neto_total": round(
            sum(pp.costos_y_neto_cerrada(p)["pnl_neto"] for p in estado["posiciones_cerradas"]), 2
        ),
        "ultimo_rebalanceo": (estado.get("rebalanceos") or [{}])[-1].get("fecha"),
        "proximo_rebalanceo": pp.proximo_rebalanceo(estado["historial_diario"][-1]["fecha"])
        if estado["historial_diario"]
        else None,
        "rebalanceos": estado.get("rebalanceos", []),
        "cadencia_entradas": "diaria",
        "fecha_inicio": estado["fecha_inicio"],
        "capital_inicial": estado["capital_inicial"],
        "efectivo": round(estado["efectivo"], 2),
        "equity_actual": round(ultimo["equity"], 2) if ultimo else estado["capital_inicial"],
        "retorno_acumulado_pct": round(ultimo["cumulative_return_pct"], 2) if ultimo else 0.0,
        "drawdown_pct": round(ultimo["drawdown_pct"], 2) if ultimo else 0.0,
        "n_posiciones_abiertas": len(estado["posiciones_abiertas"]),
        "n_posiciones_cerradas": len(estado["posiciones_cerradas"]),
        "pnl_realizado_total": round(sum(p["pnl"] for p in estado["posiciones_cerradas"]), 2),
        "pnl_no_realizado_total": round(
            sum(
                p["dolares_invertidos"] * (p["ultimo_precio_conocido"] / p["entry_price"] - 1.0)
                for p in estado["posiciones_abiertas"]
            ),
            2,
        ),
        "win_rate_pct": (
            round(100.0 * sum(1 for p in estado["posiciones_cerradas"] if p["pnl"] > 0) / len(estado["posiciones_cerradas"]), 1)
            if estado["posiciones_cerradas"]
            else None
        ),
        "posiciones_abiertas": [
            {
                "ticker": p["ticker"],
                "entry_fecha": p["entry_fecha"],
                "entry_price": round(p["entry_price"], 2),
                "ultimo_precio_conocido": round(p["ultimo_precio_conocido"], 2),
                "dolares_invertidos": round(p["dolares_invertidos"], 2),
                "retorno_no_realizado_pct": round(
                    (p["ultimo_precio_conocido"] / p["entry_price"] - 1.0) * 100.0, 2
                ),
                "salida_programada": bool(p.get("salida_programada")),
                "salida_decidida_fecha": (p.get("salida_programada") or {}).get("decidida_fecha"),
                "costo_compra_usd": round(pp.costos_y_neto_abierta(p)["costo_compra_usd"], 2),
                "costo_venta_estimado_usd": round(pp.costos_y_neto_abierta(p)["costo_venta_estimado_usd"], 2),
                "pnl_neto_si_vendiera_hoy_usd": round(pp.costos_y_neto_abierta(p)["pnl_neto_si_vendiera_hoy_usd"], 2),
            }
            for p in estado["posiciones_abiertas"]
        ],
        "posiciones_cerradas": [
            {
                "ticker": p["ticker"],
                "entry_fecha": p["entry_fecha"],
                "entry_price": round(p["entry_price"], 2),
                "exit_fecha": p["exit_fecha"],
                "exit_price": round(p["exit_price"], 2),
                "exit_price_estimado": p["exit_price_estimado"],
                "dolares_invertidos": round(p["dolares_invertidos"], 2),
                "pnl": round(p["pnl"], 2),
                "pnl_pct": round(p["pnl_pct"] * 100.0, 2),
                "exit_tipo": p.get("exit_tipo", "horizonte_30_sesiones"),
                "exit_motivo": p.get("exit_motivo"),
                "decidida_fecha": p.get("decidida_fecha"),
                "precio_referencia": round(p["precio_referencia"], 2) if p.get("precio_referencia") else None,
                "diferencia_vs_referencia_pct": round(p["diferencia_vs_referencia_pct"], 2)
                if p.get("diferencia_vs_referencia_pct") is not None
                else None,
                "costo_compra_usd": round(pp.costos_y_neto_cerrada(p)["costo_compra_usd"], 2),
                "costo_venta_usd": round(pp.costos_y_neto_cerrada(p)["costo_venta_usd"], 2),
                "pnl_neto": round(pp.costos_y_neto_cerrada(p)["pnl_neto"], 2),
                "migrada_de_apertura_siguiente": bool(p.get("migrada_de_apertura_siguiente")),
            }
            for p in estado["posiciones_cerradas"]
        ],
        "historial_diario": [
            {
                "fecha": h["fecha"],
                "equity": round(h["equity"], 2),
                "cumulative_return_pct": round(h["cumulative_return_pct"], 2),
                "drawdown_pct": round(h["drawdown_pct"], 2),
                "equity_neto": round(serie_neta[h["fecha"]]["equity_neto"], 2),
                "cumulative_return_neto_pct": round(serie_neta[h["fecha"]]["cumulative_return_neto_pct"], 2),
            }
            for h in estado["historial_diario"]
        ],
        "ultima_actualizacion": pd.Timestamp.now(tz="UTC").isoformat(),
    }


def main() -> dict:
    universo = _leer_universo()

    df_bench_raw = pd.read_parquet(INPUTS_DIR / f"{BENCHMARK}.parquet").sort_index()
    df_bench_adj = ajustar_ohlc(df_bench_raw).sort_index()
    calendario = df_bench_adj.index

    if ESTADO_PATH.exists():
        estado = json.loads(ESTADO_PATH.read_text())
        ultima_fecha_procesada = pd.Timestamp(estado["historial_diario"][-1]["fecha"])
        fechas_a_procesar = calendario[calendario > ultima_fecha_procesada]
    else:
        # Primera corrida: arranca HOY (última fecha disponible), sin backtest retroactivo.
        fecha_arranque = calendario[-1]
        estado = pp.inicializar_estado(str(fecha_arranque.date()), CAPITAL_INICIAL)
        fechas_a_procesar = calendario[calendario == fecha_arranque]

    # Salidas decididas bajo la regla anterior (venta a la apertura siguiente) y aún
    # pendientes: se convierten una sola vez en ventas al cierre de su fecha.
    estado = pp.migrar_salidas_pendientes_a_cierre(estado)

    fechas_omitidas: list[str] = []
    if len(fechas_a_procesar) == 0:
        print("Sin fechas nuevas todavía — se reescribe el snapshot público por si cambió su formato.")
    else:
        datos = _cargar_datos(universo, df_bench_adj)

        n_universo_datos = len(datos)
        ahora_ny = pd.Timestamp.now(tz="America/New_York")
        for fecha in fechas_a_procesar:
            # No procesar la barra parcial del día en curso (ver HORA_CIERRE_NY).
            if not pp.fecha_ya_cerrada(fecha, ahora_ny):
                print(
                    f"{fecha.date()}: la sesión de hoy aún no cierra (hora NY {ahora_ny:%H:%M}, "
                    f"mínimo {pp.HORA_CIERRE_NY[0]:02d}:{pp.HORA_CIERRE_NY[1]:02d}) — NO se procesa."
                )
                fechas_omitidas.append(str(fecha.date()))
                break
            # Protección contra datos incompletos del día (ver
            # COBERTURA_MINIMA_PRECIOS en paper_portfolio.py). Se corta en la
            # primera fecha incompleta: las fechas se procesan en orden y la
            # siguiente corrida con datos completos retoma desde aquí.
            n_con_precio = sum(1 for t in datos if _precio_en(datos, t, fecha) is not None)
            if not pp.fecha_con_cobertura(n_con_precio, n_universo_datos):
                print(
                    f"{fecha.date()}: solo {n_con_precio}/{n_universo_datos} símbolos con cierre "
                    f"(mínimo {pp.COBERTURA_MINIMA_PRECIOS:.0%}) — NO se procesa; se reintenta "
                    f"cuando haya datos completos."
                )
                fechas_omitidas.append(str(fecha.date()))
                break
            step_actual = int(calendario.get_loc(fecha))

            tabla = _tabla_features_elegibles(datos, fecha, MIN_HISTORIA)
            tickers_nuevos = pp.detectar_senales(tabla, BUCKET_CONGELADO)

            tickers_relevantes = {p["ticker"] for p in estado["posiciones_abiertas"]} | set(tickers_nuevos)
            precios_cierre = {
                t: precio
                for t in tickers_relevantes
                if (precio := _precio_en(datos, t, fecha)) is not None
            }

            # Aperturas de hoy solo de las posiciones con salida programada
            # (decidida en un rebalanceo previo): se ejecutan a la apertura.
            precios_apertura = {
                p["ticker"]: precio
                for p in estado["posiciones_abiertas"]
                if p.get("salida_programada")
                and (precio := _precio_apertura_en(datos, p["ticker"], fecha)) is not None
            }
            es_rebalanceo = pp.es_dia_de_rebalanceo(fecha)

            estado = pp.step_diario(
                estado,
                fecha=str(fecha.date()),
                step_actual=step_actual,
                precios_cierre=precios_cierre,
                tickers_nuevos=tickers_nuevos,
                horizonte_sesiones=HORIZONTE_SESIONES,
                precios_apertura=precios_apertura,
                es_rebalanceo=es_rebalanceo,
                ejecucion_salidas=EJECUCION_SALIDAS,
            )

    # Siempre se reescriben ambos archivos, incluso sin fechas nuevas: así un
    # cambio de formato en _construir_snapshot (ej. un campo nuevo) se
    # publica de inmediato en vez de esperar a la próxima sesión de mercado.
    # El workflow solo commitea si "git diff" encuentra un cambio real.
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    ESTADO_PATH.write_text(json.dumps(estado, indent=2, ensure_ascii=False, sort_keys=True))
    SNAPSHOT_PATH.write_text(
        json.dumps(_construir_snapshot(estado), indent=2, ensure_ascii=False, sort_keys=True)
    )
    print(f"Fechas candidatas: {len(fechas_a_procesar)}; omitidas por datos incompletos: {fechas_omitidas or 'ninguna'}.")
    return {"fechas_nuevas": len(fechas_a_procesar), "fechas_omitidas": fechas_omitidas}


if __name__ == "__main__":
    main()
