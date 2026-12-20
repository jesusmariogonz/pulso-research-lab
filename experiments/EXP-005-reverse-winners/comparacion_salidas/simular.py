"""Comparación histórica de la regla de SALIDA de EXP-005 (Reverse Winners):
vender lo que ya no califica a) cada día, b) miércoles y viernes, c) solo viernes (regla vigente).
Mismas entradas (diarias al cierre, todo el efectivo repartido en partes iguales), mismos filtros
congelados; solo cambia cuándo se revisa la salida. Ventas al cierre del día de revisión.
Costos: A) 0.1% por lado; B) $1 por operación (modelo de eToro/EXP-014, capital $498.25).
    python simular.py RUTA_DATA_RAW DESDE HASTA SALIDA.json
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/pulso-research-lab/src")
from prl.reverse_winners import features, grid
from prl.reverse_winners.exp005 import ajustar_ohlc

BUCKET = {"umbrales": {"vol_realizada_20d": {"direccion": "alto", "percentil": 0.90}, "drawdown_60d": {"direccion": "bajo", "percentil": 0.90},
                       "dist_max20": {"direccion": "bajo", "percentil": 0.90}, "beta_60d": {"direccion": "alto", "percentil": 0.75}}}
raw, desde, hasta, salida = Path(sys.argv[1]), pd.Timestamp(sys.argv[2]), pd.Timestamp(sys.argv[3]), sys.argv[4]
universo = [l.strip() for l in Path("/home/user/pulso-research-lab/data/universes/sp1500_short_pressure.txt").read_text().split() if l.strip()]
bench = ajustar_ohlc(pd.read_parquet(raw / "SPY.parquet").sort_index()).sort_index()
cal = bench.index[(bench.index >= desde) & (bench.index <= hasta)]
feats, closes, hist = {}, {}, {}
for s in universo:
    p = raw / f"{s}.parquet"
    if not p.exists():
        continue
    r = pd.read_parquet(p).sort_index()
    a = ajustar_ohlc(r).sort_index()
    feats[s] = features.calcular_features_simbolo(a, bench.reindex(a.index))
    closes[s] = a["close"]
    hist[s] = pd.Series(np.arange(1, len(r) + 1), index=r.index)
print("símbolos:", len(feats), flush=True)
closes = pd.DataFrame(closes)
Q = {}
for i, d in enumerate(cal):
    filas = {}
    for s, f in feats.items():
        if d in f.index and hist[s].get(d, 0) >= 252:
            row = f.loc[d]
            if not row.isna().any():
                filas[s] = row
    if len(filas) < 50:
        Q[d] = set(); continue
    cruda = pd.DataFrame(filas).T.sort_index()
    norm = features.normalizar_percentil_cross_sectional(cruda)
    sel = grid.aplicar_bucket(BUCKET, norm)
    v = sel.to_numpy() if isinstance(sel, pd.Series) else sel
    Q[d] = set(cruda.index[v])
    if i % 100 == 0:
        print(i, d.date(), len(Q[d]), flush=True)

def es_ultimo_dia_semana(d):
    sig = cal[cal > d]
    return len(sig) == 0 or sig[0].isocalendar()[1] != d.isocalendar()[1]

def es_mie(d):
    return d.weekday() == 2

def revisa(pol, d):
    return {"diaria": True, "viernes": es_ultimo_dia_semana(d), "mie_vie": es_ultimo_dia_semana(d) or es_mie(d)}[pol]

def sim(pol, modelo, capital=498.25):
    cash, pos, n_ops, curva = capital, {}, 0, []
    def costo(m):
        return m * 0.001 if modelo == "A" else 1.0
    for d in cal:
        px = closes.loc[d]
        if revisa(pol, d):
            for t in [t for t in pos if t not in Q[d]]:
                if pd.isna(px.get(t)):
                    continue
                v = pos[t]["inv"] * px[t] / pos[t]["px"]
                cash += v - costo(v); n_ops += 1; del pos[t]
        nuevas = sorted(t for t in Q[d] if t not in pos and pd.notna(px.get(t)))
        if nuevas and cash > 0:
            n = len(nuevas)
            m = (cash / n - (0.0 if modelo == "B" else 0.0))
            m = (cash - n * 1.0) / n if modelo == "B" else cash / n / 1.001
            if m > 1:
                for t in nuevas:
                    pos[t] = {"inv": m, "px": float(px[t])}
                    cash -= m + costo(m); n_ops += 1
        eq = cash + sum(p["inv"] * (px[t] / p["px"]) if pd.notna(px.get(t)) else p["inv"] for t, p in pos.items())
        curva.append(eq)
    c = pd.Series(curva, index=cal)
    ret = c.pct_change().dropna()
    dd = (c / c.cummax() - 1).min()
    return {"equity_final": round(float(c.iloc[-1]), 2), "retorno_pct": round((c.iloc[-1] / capital - 1) * 100, 1), "max_drawdown_pct": round(dd * 100, 1),
            "sharpe_anual": round(float(ret.mean() / ret.std() * np.sqrt(252)), 2) if ret.std() > 0 else None, "operaciones": n_ops, "posiciones_final": len(pos)}

res = {"ventana": [str(cal[0].date()), str(cal[-1].date())], "dias": len(cal), "senales_por_dia_promedio": round(float(np.mean([len(q) for q in Q.values()])), 1)}
for pol in ("diaria", "mie_vie", "viernes"):
    for mod in ("A", "B"):
        res[f"{pol}_{mod}"] = sim(pol, mod)
spy = bench["close"].reindex(cal)
res["SPY_retorno_pct"] = round((spy.iloc[-1] / spy.iloc[0] - 1) * 100, 1)
json.dump(res, open(salida, "w"), indent=2)
print(json.dumps(res, indent=2))
