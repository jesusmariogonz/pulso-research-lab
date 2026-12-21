"""Rotación mensual de ETFs por momentum (exploratorio). Universo fijo de 19 ETFs líquidos; cada fin de mes se ordena por retorno pasado
(a 6 meses, o 12 meses saltando el último), se mantiene el top-N en partes iguales si su retorno pasado es > 0 (si no, esa parte va a SHY),
costo 0.15% por lado sobre lo que cambia. Compara con comprar SPY. Solo 3 variantes probadas (sin optimizar). python rotacion.py RAW"""
import sys, json
from pathlib import Path
import numpy as np, pandas as pd
raw = Path(sys.argv[1])
U = ["SPY","QQQ","IWM","EFA","EEM","VNQ","TLT","IEF","GLD","DBC","XLE","XLF","XLK","XLV","XLY","XLP","XLI","XLU","XLB"]
def ld(s):
    d = pd.read_parquet(raw / f"{s}.parquet").sort_index(); d.index = pd.to_datetime(d.index); return d["adj_close"]
px = pd.DataFrame({s: ld(s) for s in U + ["SHY"]}).loc["2005-01-01":].ffill()
ret = px.pct_change()
me = px.resample("ME").last().index
me = [px.index[px.index <= d][-1] for d in me]
def correr(lookback, skip, topn):
    pesos = pd.DataFrame(0.0, index=px.index, columns=px.columns); prev = pd.Series(0.0, index=px.columns); costos = pd.Series(0.0, index=px.index)
    for i, d in enumerate(me[:-1]):
        j = px.index.get_loc(d)
        if j < 260: continue
        pas = px.iloc[j - skip] / px.iloc[j - lookback] - 1 if skip else px.iloc[j] / px.iloc[j - lookback] - 1
        pas = pas[U].dropna().sort_values(ascending=False)
        w = pd.Series(0.0, index=px.columns)
        for s in pas.index[:topn]:
            w[s if pas[s] > 0 else "SHY"] += 1 / topn
        nxt = me[i + 1]; k = px.index.get_loc(nxt)
        pesos.iloc[j + 1:k + 1] = w.values
        costos.iloc[j + 1] = (w - prev).abs().sum() * 0.0015
        prev = w
    r = (pesos.shift(0) * ret).sum(axis=1) - costos
    return r[pesos.sum(axis=1) > 0]
def met(r, nombre, desde, hasta="2030-01-01"):
    x = r.loc[desde:hasta]
    if len(x) < 20: return None
    eq = (1 + x).cumprod(); yrs = len(x) / 252
    return {"nombre": nombre, "desde": desde, "retorno_total_pct": round((eq.iloc[-1] - 1) * 100, 1), "cagr_pct": round((eq.iloc[-1] ** (1 / yrs) - 1) * 100, 1),
            "max_drawdown_pct": round(float((eq / eq.cummax() - 1).min() * 100), 1), "sharpe": round(float(x.mean() / x.std() * np.sqrt(252)), 2)}
cand = {"6m top3": correr(126, 0, 3), "12-1m top3": correr(252, 21, 3), "6m top1": correr(126, 0, 1)}
cand["SPY comprar y mantener"] = ret["SPY"].loc[cand["6m top3"].index[0]:]
out = []
for desde, hasta in [("2007-01-01", "2030-01-01"), ("2007-01-01", "2014-12-31"), ("2015-01-01", "2030-01-01"), ("2026-01-01", "2030-01-01")]:
    for n, r in cand.items():
        m = met(r, n, desde, hasta)
        if m: m["hasta"] = hasta; out.append(m)
df = pd.DataFrame(out); print(df.to_string(index=False)); df.to_json(Path(sys.argv[0]).with_name("resultados.json"), orient="records", indent=1)
