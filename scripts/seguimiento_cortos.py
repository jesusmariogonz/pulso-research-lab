"""Seguimiento (exploratorio, sin rigor científico) de los cortos SIMULADOS fijados el
2026-12-04: 3 acciones (DAN, BHF, WAFD) + grupo de control + SPY, y Bitcoin.

    python scripts/seguimiento_cortos.py /ruta/salida.json

Reglas = experiments/EXPLORATORIO-cortos-5-dias/PREREGISTRO.md y BITCOIN_PREREGISTRO.md.
Es idempotente: recalcula todo desde Yahoo en cada corrida. Solo papel: no opera nada.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
LISTA = ROOT / "experiments" / "EXPLORATORIO-cortos-5-dias" / "lista_fijada_2026-12-04.csv"
FECHA_ENTRADA = "2026-12-04"            # acciones: apertura oficial de este día
FECHA_SALIDA = "2026-12-10"             # acciones: cierre de este día (5 sesiones)
COSTO_POR_LADO = 0.001
NOMINAL = 1000.0
BTC_ENTRADA = 49003.0                   # cierre de la barra de las 18:00 UTC del 2026-12-04
BTC_ENTRADA_TS = pd.Timestamp("2026-12-04 18:00", tz="UTC")
BTC_SALIDA_TS = pd.Timestamp("2026-12-09 18:00", tz="UTC")
BTC_REFERENCIA_RETRO = 51812.0          # apertura 14:00 UTC del 12-04 (NO cuenta como prueba)


# Trailing stop de cortos (AGREGADO el 2026-12-04 por pedido del usuario, DESPUÉS de la
# entrada: no estaba en el pre-registro, que decía "sin stops"; se reporta aparte).
# RECALIBRADO A DIARIO (2026-12-05): la distancia = K_ATR x ATR(14) en % del precio, recalculado
# con cada cierre diario (sin mirar el futuro). Nivel = (cierre más bajo desde la entrada) x
# (1 + distancia del día); solo baja, nunca sube, aunque el ATR suba. Se activa si el máximo de una
# barra POSTERIOR lo toca (llenado al nivel, o a la apertura si abre con gap por encima).
K_ATR = 2.5
ATR_N = 14


def atr_pct_serie(d):
    """ATR(14) simple en % del cierre, por fecha (usa solo datos hasta esa fecha)."""
    pc = d["Close"].shift(1)
    tr = pd.concat([d["High"] - d["Low"], (d["High"] - pc).abs(), (d["Low"] - pc).abs()], axis=1).max(axis=1)
    return (tr.rolling(ATR_N).mean() / d["Close"] * 100)


def simular_stop(entrada, barras, atr_inicial, k=K_ATR):
    """barras: lista de (etiqueta, open, high, close, atr_pct_al_cierre). atr_inicial: ATR% previo a la entrada."""
    dist = k * atr_inicial
    stop = entrada * (1 + dist / 100)
    minc = entrada
    for etiqueta, o, h, c, atr in barras:
        if h >= stop:
            fill = o if o > stop else stop
            return {"k_atr": k, "distancia_pct": r(dist), "estado": "activado", "nivel_actual": r(stop, 2), "salida_en": etiqueta,
                    "salida_precio": r(fill, 2), "retorno_bruto_pct": r((entrada - fill) / entrada * 100),
                    "retorno_neto_pct": r((entrada - fill) / entrada * 100 - 2 * COSTO_POR_LADO * 100)}
        minc = min(minc, c)
        if atr == atr:  # no NaN
            dist = k * atr
        stop = min(stop, minc * (1 + dist / 100))
    return {"k_atr": k, "distancia_pct": r(dist), "estado": "abierta", "nivel_actual": r(stop, 2), "salida_en": None, "salida_precio": None,
            "distancia_al_stop_pct": r((stop / barras[-1][3] - 1) * 100) if barras else None}


def r(x, d=2):
    return None if x is None or pd.isna(x) else round(float(x), d)


def descargar_diario(simbolos):
    df = yf.download(list(simbolos), period="60d", interval="1d", auto_adjust=False,
                     progress=False, group_by="ticker", threads=True)
    out = {}
    for s in simbolos:
        try:
            d = df[s].dropna(subset=["Close"]) if len(simbolos) > 1 else df.dropna(subset=["Close"])
        except KeyError:
            continue
        d.index = pd.to_datetime(d.index).tz_localize(None)
        out[s] = d
    return out


def corto_accion(d_full, parcial_ultimo):
    atr = atr_pct_serie(d_full)
    d = d_full.loc[FECHA_ENTRADA:FECHA_SALIDA]
    previo = atr.loc[:FECHA_ENTRADA].iloc[:-1]   # ATR al cierre anterior a la entrada
    atr_ini = float(previo.dropna().iloc[-1]) if len(previo.dropna()) else 5.0
    if d.empty:
        return None
    entrada = float(d["Open"].iloc[0])
    dias = []
    for i, (fecha, fila) in enumerate(d.iterrows()):
        bruto = (entrada - float(fila["Close"])) / entrada * 100
        dias.append({
            "fecha": str(fecha.date()), "cierre": r(fila["Close"]), "retorno_corto_bruto_pct": r(bruto),
            "parcial": bool(parcial_ultimo and i == len(d) - 1),
        })
    ult = dias[-1]
    stop = simular_stop(entrada, [(str(f.date()), float(x["Open"]), float(x["High"]), float(x["Close"]), float(atr.loc[f])) for f, x in d.iterrows()], atr_ini)
    if stop["estado"] == "abierta":
        stop["retorno_bruto_pct"], stop["retorno_neto_pct"] = ult["retorno_corto_bruto_pct"], r(ult["retorno_corto_bruto_pct"] - 2 * COSTO_POR_LADO * 100)
    return {
        "entrada": r(entrada), "dias": dias, "stop": stop,
        "retorno_bruto_pct": ult["retorno_corto_bruto_pct"],
        "retorno_neto_pct": r(ult["retorno_corto_bruto_pct"] - 2 * COSTO_POR_LADO * 100),
        "mayor_alza_contra_pct": r((float(d["High"].max()) / entrada - 1) * 100),   # adverso para un corto
        "mayor_baja_pct": r((float(d["Low"].min()) / entrada - 1) * 100),
        "ultimo_precio": ult["cierre"],
    }


def main(salida: Path):
    lista = pd.read_csv(LISTA)
    sel = list(lista[lista.grupo == "seleccion"].simbolo)
    ctrl = list(lista[lista.grupo == "control"].simbolo)
    ahora_ny = pd.Timestamp.now(tz="America/New_York")
    datos = descargar_diario(sel + ctrl + ["SPY"])
    ultima_fecha = max(d.index[-1] for d in datos.values()).date()
    parcial = (ultima_fecha == ahora_ny.date()) and ((ahora_ny.hour, ahora_ny.minute) < (16, 30))

    acciones = []
    for s in sel:
        c = corto_accion(datos[s], parcial) if s in datos else None
        if c:
            acciones.append({"simbolo": s, **c})

    # control: promedio igual ponderado del retorno de corto por fecha
    ctrl_series = {}
    for s in ctrl:
        c = corto_accion(datos[s], parcial) if s in datos else None
        if c:
            for dia in c["dias"]:
                ctrl_series.setdefault(dia["fecha"], []).append(dia["retorno_corto_bruto_pct"])
    control = {
        "n": len({s for s in ctrl if s in datos}),
        "dias": [{"fecha": f, "retorno_corto_bruto_pct": r(sum(v) / len(v)), "n": len(v)} for f, v in sorted(ctrl_series.items())],
    }
    spy = corto_accion(datos["SPY"], parcial) if "SPY" in datos else None
    spy_long = None
    if spy:  # SPY comprado (largo) desde la misma apertura: mismo cálculo con signo contrario
        spy_long = {"entrada": spy["entrada"], "dias": [{"fecha": x["fecha"], "retorno_largo_pct": r(-x["retorno_corto_bruto_pct"]), "parcial": x["parcial"]} for x in spy["dias"]]}

    # Bitcoin (barras de 1 hora, UTC)
    h = yf.download("BTC-USD", period="10d", interval="1h", auto_adjust=False, progress=False, multi_level_index=False)
    h.index = pd.to_datetime(h.index).tz_convert("UTC")
    v = h.loc[BTC_ENTRADA_TS:]
    horas = [{"ts": ts.strftime("%Y-%m-%dT%H:%MZ"), "cierre": r(row["Close"], 0), "retorno_corto_bruto_pct": r((BTC_ENTRADA - row["Close"]) / BTC_ENTRADA * 100)} for ts, row in v.iterrows()]
    marcas = [x for x in horas if x["ts"].endswith("T18:00Z")]
    ult = horas[-1] if horas else None
    cerro = bool(len(v) and v.index[-1] >= BTC_SALIDA_TS)
    btc = {
        "entrada_precio": BTC_ENTRADA, "entrada_ts": "2026-12-04T18:00Z", "salida_ts": "2026-12-09T18:00Z",
        "horas": horas, "marcas_diarias": marcas, "ultimo": ult,
        "retorno_bruto_pct": ult["retorno_corto_bruto_pct"] if ult else None,
        "retorno_neto_pct": r(ult["retorno_corto_bruto_pct"] - 2 * COSTO_POR_LADO * 100) if ult else None,
        # extremos: solo barras POSTERIORES a la barra de entrada (la de las 18:00 UTC ya estaba
        # casi completa cuando se fijó la entrada; sus máximos/mínimos son anteriores a ella)
        "mayor_alza_contra_pct": r((float(v.iloc[1:]["High"].max()) / BTC_ENTRADA - 1) * 100) if len(v) > 1 else None,
        "mayor_baja_pct": r((float(v.iloc[1:]["Low"].min()) / BTC_ENTRADA - 1) * 100) if len(v) > 1 else None,
        "ventana_cerrada": cerro,
        "referencia_retrospectiva": {
            "entrada_precio": BTC_REFERENCIA_RETRO,
            "retorno_corto_bruto_pct": r((BTC_REFERENCIA_RETRO - ult["cierre"]) / BTC_REFERENCIA_RETRO * 100) if ult else None,
            "nota": "Entrada hipotética 'en la mañana' fijada DESPUÉS de que Bitcoin ya había caído: informativa, no cuenta como prueba.",
        },
    }
    bd = yf.download("BTC-USD", period="60d", interval="1d", auto_adjust=False, progress=False, multi_level_index=False)
    bd.index = pd.to_datetime(bd.index).tz_localize(None)
    batr = atr_pct_serie(bd)  # ATR al cierre de cada día UTC completo; la barra de hoy aún no está completa
    hoy_utc = pd.Timestamp.now(tz="UTC").tz_localize(None).normalize()
    batr_ok = batr[batr.index < hoy_utc].dropna()

    def atr_btc(ts):  # último ATR de un día UTC ya cerrado antes de esa barra
        t = ts.tz_convert("UTC").tz_localize(None).normalize()
        x = batr_ok[batr_ok.index < t]
        return float(x.iloc[-1]) if len(x) else float("nan")

    btc_barras = [(ts.strftime("%Y-%m-%dT%H:%MZ"), float(x["Open"]), float(x["High"]), float(x["Close"]), atr_btc(ts)) for ts, x in v.iloc[1:].iterrows()]
    btc_ini = atr_btc(BTC_ENTRADA_TS) if len(batr_ok) else 5.0
    btc["stop"] = simular_stop(BTC_ENTRADA, btc_barras, btc_ini) if btc_barras else None
    if btc["stop"] and btc["stop"]["estado"] == "abierta":
        btc["stop"]["retorno_bruto_pct"], btc["stop"]["retorno_neto_pct"] = btc["retorno_bruto_pct"], btc["retorno_neto_pct"]

    # Cartera combinada: $1,000 nominales por posición (3 acciones + Bitcoin), P&L en dólares.
    pos = []
    for a in acciones:
        pos.append({"simbolo": a["simbolo"], "tipo": "accion", "entrada": a["entrada"], "ultimo": a["ultimo_precio"],
                    "sin_stop_neto_pct": a["retorno_neto_pct"], "stop": a["stop"]})
    if ult:
        pos.append({"simbolo": "BTC", "tipo": "bitcoin", "entrada": BTC_ENTRADA, "ultimo": ult["cierre"],
                    "sin_stop_neto_pct": btc["retorno_neto_pct"], "stop": btc["stop"]})
    for p in pos:
        p["pnl_sin_stop_usd"] = r(NOMINAL * p["sin_stop_neto_pct"] / 100)
        p["pnl_con_stop_usd"] = r(NOMINAL * p["stop"]["retorno_neto_pct"] / 100)
    cartera = {
        "nominal_por_posicion_usd": NOMINAL, "nominal_total_usd": NOMINAL * len(pos), "posiciones": pos,
        "pnl_sin_stop_usd": r(sum(p["pnl_sin_stop_usd"] for p in pos)),
        "pnl_con_stop_usd": r(sum(p["pnl_con_stop_usd"] for p in pos)),
        "stops_activados": sum(1 for p in pos if p["stop"]["estado"] == "activado"),
        "k_atr": K_ATR, "atr_n": ATR_N, "recalibracion": "diaria",
        "nota_stop": "Trailing stop agregado después de la entrada (no está en el pre-registro, que decía 'sin stops'). Neto de costos 0.1% por lado; el P&L de posiciones abiertas es no realizado.",
    }
    cartera["pnl_sin_stop_pct"] = r(cartera["pnl_sin_stop_usd"] / cartera["nominal_total_usd"] * 100)
    cartera["pnl_con_stop_pct"] = r(cartera["pnl_con_stop_usd"] / cartera["nominal_total_usd"] * 100)

    out = {
        "cartera": cartera,
        "generado": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%MZ"),
        "etiqueta": "EXPLORATORIO — simulación en papel, sin dinero ni broker, sin rigor científico",
        "costo_por_lado_pct": COSTO_POR_LADO * 100, "nominal_usd": NOMINAL,
        "acciones": {"entrada_fecha": FECHA_ENTRADA, "salida_fecha": FECHA_SALIDA, "ultima_fecha_con_datos": str(ultima_fecha), "ultima_barra_parcial": parcial,
                     "seleccion": acciones, "control": control, "spy_largo": spy_long},
        "bitcoin": btc,
    }
    salida.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"ok -> {salida} | acciones={len(acciones)} control_n={control['n']} btc_horas={len(horas)} parcial={parcial}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
