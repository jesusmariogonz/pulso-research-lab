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


def r(x, d=2):
    return None if x is None or pd.isna(x) else round(float(x), d)


def descargar_diario(simbolos):
    df = yf.download(list(simbolos), period="20d", interval="1d", auto_adjust=False,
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


def corto_accion(d, parcial_ultimo):
    d = d.loc[FECHA_ENTRADA:FECHA_SALIDA]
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
    return {
        "entrada": r(entrada), "dias": dias,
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
    out = {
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
