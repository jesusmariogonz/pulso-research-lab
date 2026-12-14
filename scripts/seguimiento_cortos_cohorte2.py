"""Seguimiento de la cohorte 2 de cortos exploratorios (RH, FIS, FLG), 5,000 MXN de papel.

    python scripts/seguimiento_cortos_cohorte2.py /ruta/salida.json

Reglas = experiments/EXPLORATORIO-cortos-cohorte-2/PREREGISTRO.md. Idempotente: recalcula desde Yahoo.
Solo papel. Reutiliza el stop (2.5 x ATR(14) diario, solo baja) de seguimiento_cortos.py.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import yfinance as yf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seguimiento_cortos import K_ATR, atr_pct_serie, r, simular_stop  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LISTA = ROOT / "experiments" / "EXPLORATORIO-cortos-cohorte-2" / "lista_fijada_2026-12-14.csv"
ENTRADA, SALIDA = "2026-12-14", "2026-12-18"
COSTO = 0.001
MXN_TOTAL, FX = 5000.0, 20.0
NOMINAL_USD = MXN_TOTAL / FX / 3


def descargar(simbolos):
    df = yf.download(list(simbolos), period="90d", interval="1d", auto_adjust=False, progress=False, group_by="ticker", threads=True)
    out = {}
    for s in simbolos:
        try:
            d = df[s].dropna(subset=["Close"])
        except KeyError:
            continue
        d.index = pd.to_datetime(d.index).tz_localize(None)
        out[s] = d
    return out


def corto(d_full, parcial):
    atr = atr_pct_serie(d_full)
    d = d_full.loc[ENTRADA:SALIDA]
    if d.empty:
        return None
    previo = atr.loc[:ENTRADA].iloc[:-1].dropna()
    atr_ini = float(previo.iloc[-1]) if len(previo) else 5.0
    e = float(d["Open"].iloc[0])
    dias = [{"fecha": str(f.date()), "cierre": r(x["Close"]), "retorno_corto_bruto_pct": r((e - float(x["Close"])) / e * 100),
             "parcial": bool(parcial and i == len(d) - 1)} for i, (f, x) in enumerate(d.iterrows())]
    ult = dias[-1]
    st = simular_stop(e, [(str(f.date()), float(x["Open"]), float(x["High"]), float(x["Close"]), float(atr.loc[f])) for f, x in d.iterrows()], atr_ini)
    if st["estado"] == "abierta":
        st["retorno_bruto_pct"] = ult["retorno_corto_bruto_pct"]
        st["retorno_neto_pct"] = r(ult["retorno_corto_bruto_pct"] - 2 * COSTO * 100)
    return {"entrada": r(e), "dias": dias, "stop": st, "ultimo_precio": ult["cierre"],
            "retorno_bruto_pct": ult["retorno_corto_bruto_pct"], "retorno_neto_pct": r(ult["retorno_corto_bruto_pct"] - 2 * COSTO * 100),
            "mayor_alza_contra_pct": r((float(d["High"].max()) / e - 1) * 100), "mayor_baja_pct": r((float(d["Low"].min()) / e - 1) * 100)}


def main(salida):
    lista = pd.read_csv(LISTA)
    sel = list(lista[lista.grupo == "seleccion"].simbolo)
    ctrl = list(lista[lista.grupo == "control"].simbolo)
    ahora = pd.Timestamp.now(tz="America/New_York")
    datos = descargar(sel + ctrl + ["SPY"])
    ultima = max(d.index[-1] for d in datos.values()).date()
    parcial = (ultima == ahora.date()) and ((ahora.hour, ahora.minute) < (16, 30))
    if str(ultima) < ENTRADA:
        out = {"estado": "sin_datos_aun", "generado": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%MZ"),
               "entrada_fecha": ENTRADA, "salida_fecha": SALIDA, "capital_mxn": MXN_TOTAL, "fx_mxn_usd": FX,
               "nominal_por_posicion_usd": r(NOMINAL_USD), "control_n": len(ctrl), "k_atr": K_ATR, "costo_por_lado_pct": COSTO * 100,
               "plan": [{"simbolo": s, "cierre_previo": r(datos[s]["Close"].iloc[-1]) if s in datos else None} for s in sel]}
        salida.write_text(json.dumps(out, indent=2)); print("aun sin datos de la ventana"); return
    pos = []
    for s in sel:
        c = corto(datos[s], parcial) if s in datos else None
        if c:
            pos.append({"simbolo": s, **c, "pnl_sin_stop_usd": r(NOMINAL_USD * c["retorno_neto_pct"] / 100),
                        "pnl_con_stop_usd": r(NOMINAL_USD * c["stop"]["retorno_neto_pct"] / 100)})
    ctrl_series = {}
    for s in ctrl:
        c = corto(datos[s], parcial) if s in datos else None
        if c:
            for x in c["dias"]:
                ctrl_series.setdefault(x["fecha"], []).append(x["retorno_corto_bruto_pct"])
    spy = corto(datos["SPY"], parcial) if "SPY" in datos else None
    tot = lambda k: r(sum(p[k] for p in pos))
    nominal = NOMINAL_USD * len(pos)
    cartera = {"capital_mxn": MXN_TOTAL, "fx_mxn_usd": FX, "nominal_total_usd": r(nominal), "nominal_por_posicion_usd": r(NOMINAL_USD),
               "pnl_sin_stop_usd": tot("pnl_sin_stop_usd"), "pnl_con_stop_usd": tot("pnl_con_stop_usd"),
               "stops_activados": sum(1 for p in pos if p["stop"]["estado"] == "activado")}
    for k in ("sin_stop", "con_stop"):
        cartera[f"pnl_{k}_pct"] = r(cartera[f"pnl_{k}_usd"] / nominal * 100)
        cartera[f"pnl_{k}_mxn"] = r(cartera[f"pnl_{k}_usd"] * FX)
    out = {"etiqueta": "EXPLORATORIO — simulación en papel, sin dinero ni broker, sin rigor científico",
           "generado": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%MZ"), "entrada_fecha": ENTRADA, "salida_fecha": SALIDA,
           "ultima_fecha_con_datos": str(ultima), "ultima_barra_parcial": parcial, "costo_por_lado_pct": COSTO * 100, "k_atr": K_ATR,
           "cartera": cartera, "seleccion": pos,
           "control": {"n": len([s for s in ctrl if s in datos]), "dias": [{"fecha": f, "retorno_corto_bruto_pct": r(sum(v) / len(v)), "n": len(v)} for f, v in sorted(ctrl_series.items())]},
           "spy_largo": ({"entrada": spy["entrada"], "dias": [{"fecha": x["fecha"], "retorno_largo_pct": r(-x["retorno_corto_bruto_pct"])} for x in spy["dias"]]} if spy else None)}
    salida.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"ok -> {salida} posiciones={len(pos)} parcial={parcial} pnl_sin_stop={cartera['pnl_sin_stop_usd']} pnl_con_stop={cartera['pnl_con_stop_usd']}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
