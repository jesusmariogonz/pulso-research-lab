"""Backtest 2026 de P-gamma (EXP-022, candidato intermedio de EXP-008): pesos fijos B 40% Trend
Following / C 10% Momentum Breakout / D 50% Mean Reversion RSI(2), con las MISMAS reglas de
ejecución que scripts/exp022_ejecutar.py (espejo de exp014_ejecutar_mezcla.py): entrada con la
señal del cierre, tamaño por riesgo (B 2%, C 5%, D 2% del capital de la sub-pata), salida por stop
trailing (que solo sube; si el mínimo del día lo toca, fill al stop o a la apertura) o por señal de
salida de la estrategia (al cierre), comisión 0.15% por lado (misma convención que pata_mezcla.py —
ver nota de discrepancia de comisión en el reporte: los fills reales de compras largas en eToro
cobran $1 plano, no 0.15%), mínimo $10, sin repetir símbolo entre sub-patas. Capital 753 (el otro
candidato nuevo de EXP-022, ver estado_capital.json). ESTA es una repetición histórica retroactiva
sobre 2026 completo "como si hubiera corrido todo el año" — la posición real de P-gamma se abrió
recién el 2026-12-24, no antes.
Correr con el venv de algo_trading_platform: python pata_gamma.py ATP_ROOT DESDE HASTA SALIDA.json"""
import json, sys, os
from pathlib import Path
import numpy as np, pandas as pd
atp = Path(sys.argv[1]); sys.path.insert(0, str(atp)); os.chdir(atp)
from src.backtesting.run import load_universe
from src.paper_trading.engine import SIGNAL_FNS
from src.strategies.mean_reversion_rsi2 import generate_signals as mr
desde, hasta, salida = pd.Timestamp(sys.argv[2]), pd.Timestamp(sys.argv[3]), sys.argv[4]
FEE, CAP = 0.0015, 753.0
LEGS = {"B": ("universe.txt", "trend_following", 0.40, 0.02), "C": ("universe_riesgo_alto.txt", "momentum_breakout", 0.10, 0.05), "D": ("universe_mean_reversion.txt", "mr", 0.50, 0.02)}
def simbolos(f): return [l.strip() for l in (atp / "config" / f).read_text().splitlines() if l.strip() and not l.startswith("#")]
data = {}
for leg, (f, estr, w, risk) in LEGS.items():
    uni = load_universe(symbols=simbolos(f)); out = {}
    for s, df in uni.items():
        g = (mr(df) if estr == "mr" else SIGNAL_FNS[estr](df)).dropna(subset=["sma_200", "atr_14"]).copy()
        if len(g) < 100: continue
        g["date"] = pd.to_datetime(g["date"]); out[s] = g.set_index("date")
    data[leg] = out
spy = load_universe(symbols=["SPY"])["SPY"]; spy["date"] = pd.to_datetime(spy["date"]); spy = spy.set_index("date")
cal = spy.index[(spy.index >= desde) & (spy.index <= hasta)]
cash = {l: CAP * LEGS[l][2] for l in LEGS}; cap = dict(cash); pos = {}; n_ops = 0; curva = []; stops = 0; salidas = []
for d in cal:
    for s, p in list(pos.items()):
        g = data[p["leg"]].get(s)
        if g is None or d not in g.index: continue
        r = g.loc[d]; p["stop"] = max(p["stop"], float(r["stop_price"]))
        if float(r["low"]) <= p["stop"]:
            fill = min(p["stop"], float(r["open"])); stops += 1; why = "stop"
        elif int(r["signal"]) == -1:
            fill = float(r["close"]); why = "señal"
        else: continue
        v = p["inv"] * fill / p["px"]; cash[p["leg"]] += v * (1 - FEE); n_ops += 1; salidas.append((str(d.date()), s, p["leg"], why, round((fill / p["px"] - 1) * 100, 2))); del pos[s]
    for leg, (f, estr, w, risk) in LEGS.items():
        cands = []
        for s, g in data[leg].items():
            if d in g.index and int(g.at[d, "signal"]) == 1 and s not in pos:
                r = g.loc[d]; rps = float(r["close"]) - float(r["stop_price"])
                if rps > 0: cands.append((s, float(r["close"]), float(r["stop_price"]), rps))
        for s, px, st, rps in sorted(cands):
            if s in pos: continue
            m = min(cap[leg] * risk / rps * px, cash[leg] / (1 + FEE))
            if m < 10: continue
            pos[s] = {"leg": leg, "inv": m, "px": px, "stop": st}; cash[leg] -= m * (1 + FEE); n_ops += 1
    eq = sum(cash.values()) + sum(p["inv"] * float(data[p["leg"]][s].at[d, "close"]) / p["px"] if d in data[p["leg"]][s].index else p["inv"] for s, p in pos.items())
    curva.append(float(eq))
json.dump({"fechas": [str(x.date()) for x in cal], "equity": curva, "operaciones": n_ops, "stops": stops, "salidas": salidas, "posiciones_final": len(pos)}, open(salida, "w"))
print("ok", curva[-1], n_ops, stops)
