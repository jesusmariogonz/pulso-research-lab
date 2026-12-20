"""Backtest 2026 de la pata EXP-005 con las reglas VIGENTES: entradas diarias al cierre (todo el efectivo en
partes iguales), salida de lo que ya no califica miércoles y viernes (último día de la semana), stop ATR(14)x2
trailing que solo sube (se activa si el mínimo del día lo toca; fill al stop o a la apertura si abre abajo),
comisión 0.15% por lado. Capital 498.25. python pata_exp005.py RAW DESDE HASTA SALIDA.json"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/pulso-research-lab/src")
from prl.reverse_winners import features, grid
from prl.reverse_winners.exp005 import ajustar_ohlc
BUCKET = {"umbrales": {"vol_realizada_20d": {"direccion": "alto", "percentil": 0.90}, "drawdown_60d": {"direccion": "bajo", "percentil": 0.90},
                       "dist_max20": {"direccion": "bajo", "percentil": 0.90}, "beta_60d": {"direccion": "alto", "percentil": 0.75}}}
FEE, CAP = 0.0015, 498.25
raw, desde, hasta, salida = Path(sys.argv[1]), pd.Timestamp(sys.argv[2]), pd.Timestamp(sys.argv[3]), sys.argv[4]
uni = [l.strip() for l in Path("/home/user/pulso-research-lab/data/universes/sp1500_short_pressure.txt").read_text().split() if l.strip()]
bench = ajustar_ohlc(pd.read_parquet(raw / "SPY.parquet").sort_index()).sort_index()
cal = bench.index[(bench.index >= desde) & (bench.index <= hasta)]
feats, adj, hist = {}, {}, {}
for s in uni:
    p = raw / f"{s}.parquet"
    if not p.exists(): continue
    r = pd.read_parquet(p).sort_index(); a = ajustar_ohlc(r).sort_index()
    feats[s] = features.calcular_features_simbolo(a, bench.reindex(a.index))
    pc = a["close"].shift(1)
    tr = pd.concat([a["high"] - a["low"], (a["high"] - pc).abs(), (a["low"] - pc).abs()], axis=1).max(axis=1)
    a = a.assign(atr=tr.rolling(14).mean()); adj[s] = a
    hist[s] = pd.Series(np.arange(1, len(r) + 1), index=r.index)
Q = {}
for d in cal:
    filas = {s: f.loc[d] for s, f in feats.items() if d in f.index and hist[s].get(d, 0) >= 252 and not f.loc[d].isna().any()}
    if len(filas) < 50: Q[d] = set(); continue
    cruda = pd.DataFrame(filas).T.sort_index()
    sel = grid.aplicar_bucket(BUCKET, features.normalizar_percentil_cross_sectional(cruda))
    Q[d] = set(cruda.index[sel.to_numpy() if isinstance(sel, pd.Series) else sel])
def ultimo(d):
    sig = cal[cal > d]; return len(sig) == 0 or sig[0].isocalendar()[1] != d.isocalendar()[1]
cash, pos, curva, n_ops, n_stops = CAP, {}, [], 0, 0
for d in cal:
    # 1) stops (con el nivel de ayer)
    for t in list(pos):
        a = adj[t]
        if d not in a.index: continue
        p = pos[t]
        if a.at[d, "low"] <= p["stop"]:
            fill = min(p["stop"], a.at[d, "open"]); v = p["inv"] * fill / p["px"]
            cash += v * (1 - FEE); n_ops += 1; n_stops += 1; del pos[t]
    # 2) salida de lo que ya no califica: miércoles y último día de la semana
    if d.weekday() == 2 or ultimo(d):
        for t in [t for t in pos if t not in Q[d] and d in adj[t].index]:
            v = pos[t]["inv"] * adj[t].at[d, "close"] / pos[t]["px"]
            cash += v * (1 - FEE); n_ops += 1; del pos[t]
    # 3) actualizar stops de las que siguen
    for t, p in pos.items():
        a = adj[t]
        if d in a.index and pd.notna(a.at[d, "atr"]):
            p["maxp"] = max(p["maxp"], a.at[d, "close"]); p["stop"] = max(p["stop"], p["maxp"] - 2 * a.at[d, "atr"])
    # 4) compras
    nuevas = sorted(t for t in Q[d] if t not in pos and d in adj[t].index and pd.notna(adj[t].at[d, "atr"]))
    if nuevas and cash > 1:
        m = cash / len(nuevas) / (1 + FEE)
        for t in nuevas:
            c = adj[t].at[d, "close"]
            pos[t] = {"inv": m, "px": float(c), "maxp": float(c), "stop": float(c - 2 * adj[t].at[d, "atr"])}
            cash -= m * (1 + FEE); n_ops += 1
    eq = cash + sum(p["inv"] * (adj[t].at[d, "close"] / p["px"]) if d in adj[t].index else p["inv"] for t, p in pos.items())
    curva.append(float(eq))
json.dump({"fechas": [str(x.date()) for x in cal], "equity": curva, "operaciones": n_ops, "stops_activados": n_stops, "posiciones_final": len(pos)}, open(salida, "w"))
print("ok", curva[-1], n_ops, n_stops)
