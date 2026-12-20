"""Backtest 2026 de la pata Cortos con las reglas VIGENTES: cada semana (lunes o primera sesión), selección con datos
hasta el cierre previo (4 filtros, top 3 por peor rendimiento 126d vs SPY, sin repetir las de la cohorte anterior), venta en
corto a la apertura del lunes, stop ATR(14)x2.5 sobre el cierre más bajo (solo baja; si el máximo del día lo toca, fill al
nivel o a la apertura si gap), salida al cierre del último día de la semana. Comisión 0.15% por lado, capital compuesto
desde 498.25. NO modelado: costo de préstamo, dividendos. (No se excluyen posiciones de EXP-005.)
python pata_cortos.py RAW DESDE HASTA SALIDA.json"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/pulso-research-lab/scripts")
import seleccion_cortos as sel
FEE, CAP, K = 0.0015, 498.25, 2.5
raw, desde, hasta, salida = Path(sys.argv[1]), pd.Timestamp(sys.argv[2]), pd.Timestamp(sys.argv[3]), sys.argv[4]
uni = [s.strip() for s in sel.UNIVERSO.read_text().split() if s.strip()]
def cargar(s):
    d = pd.read_parquet(raw / f"{s}.parquet").sort_index()
    d = d.rename(columns={"open": "Open", "high": "High", "low": "Low", "close": "Close", "volume": "Volume"})[["Open", "High", "Low", "Close", "Volume"]].dropna(subset=["Close"])
    d.index = pd.to_datetime(d.index).tz_localize(None); return d
datos = {s: cargar(s) for s in uni + ["SPY"] if (raw / f"{s}.parquet").exists()}
spy = datos["SPY"]; cal = spy.index[(spy.index >= desde) & (spy.index <= hasta)]
atrp = {}
for s, d in datos.items():
    pc = d["Close"].shift(1); tr = pd.concat([d["High"] - d["Low"], (d["High"] - pc).abs(), (d["Low"] - pc).abs()], axis=1).max(axis=1)
    atrp[s] = tr.rolling(14).mean() / d["Close"] * 100
semanas = {}
for d in cal: semanas.setdefault(d.isocalendar()[:2], []).append(d)
cash, curva, fechas, previas, cohortes = CAP, [], [], set(), []
for (_, dias) in sorted(semanas.items()):
    entrada, salida_d = dias[0], dias[-1]
    corte = spy.index[spy.index < entrada][-1]
    sp = spy.loc[:corte]; filas = []
    for s in uni:
        if s in previas or s not in datos: continue
        d = datos[s].loc[:corte]
        e = sel.evaluar(d, sp) if len(d) else None
        if e and e["criterios"] == 4: filas.append((e["rend_6m_vs_SPY_pp"], s))
    elegidas = [s for _, s in sorted(filas)[:3]]
    pos = {}
    if elegidas:
        m = cash / len(elegidas) / (1 + FEE)
        for s in elegidas:
            d = datos[s]
            if entrada not in d.index: continue
            px = float(d.at[entrada, "Open"]); a0 = float(atrp[s].loc[:corte].iloc[-1])
            pos[s] = {"inv": m, "px": px, "minc": px, "dist": K * a0, "stop": px * (1 + K * a0 / 100)}
            cash -= m * (1 + FEE)
    previas = set(elegidas)
    for d in dias:
        for s in list(pos):
            b = datos[s]
            if d not in b.index: continue
            p = pos[s]
            if b.at[d, "High"] >= p["stop"]:
                fill = max(p["stop"], b.at[d, "Open"]) if b.at[d, "Open"] > p["stop"] else p["stop"]
                cash += p["inv"] * (2 - fill / p["px"]) * (1 - FEE); cohortes.append((str(d.date()), s, "stop", round((1 - fill / p["px"]) * 100, 2))); del pos[s]; continue
            p["minc"] = min(p["minc"], float(b.at[d, "Close"]))
            a = atrp[s].at[d]
            if a == a: p["dist"] = K * a
            p["stop"] = min(p["stop"], p["minc"] * (1 + p["dist"] / 100))
        if d == salida_d:
            for s in list(pos):
                c = float(datos[s].at[d, "Close"]) if d in datos[s].index else pos[s]["px"]
                cash += pos[s]["inv"] * (2 - c / pos[s]["px"]) * (1 - FEE); cohortes.append((str(d.date()), s, "cierre_viernes", round((1 - c / pos[s]["px"]) * 100, 2))); del pos[s]
        eq = cash + sum(p["inv"] * (2 - float(datos[s].at[d, "Close"]) / p["px"]) if d in datos[s].index else p["inv"] for s, p in pos.items())
        curva.append(float(eq)); fechas.append(str(d.date()))
json.dump({"fechas": fechas, "equity": curva, "salidas": cohortes, "semanas": len(semanas)}, open(salida, "w"))
print("ok", curva[-1], len(cohortes))
