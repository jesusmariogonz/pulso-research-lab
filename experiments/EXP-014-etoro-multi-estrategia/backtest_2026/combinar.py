"""Combina las 3 patas (cada una con 498.25) y calcula métricas. python combinar.py A.json B.json C.json SPY_RAW SALIDA.json"""
import json, sys
import numpy as np, pandas as pd
a, b, c = [json.load(open(f)) for f in sys.argv[1:4]]
def serie(j): return pd.Series(j["equity"], index=pd.to_datetime(j["fechas"]))
S = {"EXP-005": serie(a), "Cortos": serie(b), "Mezcla EXP-008": serie(c)}
spy = pd.read_parquet(sys.argv[4]).sort_index()["adj_close"]; spy.index = pd.to_datetime(spy.index)
idx = S["EXP-005"].index
spy = spy.reindex(idx); S["SPY (referencia)"] = spy / spy.iloc[0] * 498.25
S["Cartera combinada (3 patas)"] = S["EXP-005"] + S["Cortos"].reindex(idx).ffill() + S["Mezcla EXP-008"].reindex(idx).ffill()
res = {}
for k, s in S.items():
    base = 498.25 * (3 if "combinada" in k else 1)
    s = s.dropna(); r = s.pct_change().dropna()
    mes = s.resample("ME").last(); 
    res[k] = {"equity_final": round(float(s.iloc[-1]), 2), "retorno_pct": round((s.iloc[-1] / base - 1) * 100, 1), "max_drawdown_pct": round(float((s / s.cummax() - 1).min() * 100), 1),
              "sharpe": round(float(r.mean() / r.std() * np.sqrt(252)), 2), "volatilidad_anual_pct": round(float(r.std() * np.sqrt(252) * 100), 1),
              "mejor_dia_pct": round(float(r.max() * 100), 1), "peor_dia_pct": round(float(r.min() * 100), 1), "dias_positivos_pct": round(float((r > 0).mean() * 100), 1)}
    gan = r[r > 0].sum(); per = -r[r < 0].sum(); res[k]["profit_factor"] = round(float(gan / per), 2) if per else None
res["_meta"] = {"desde": str(idx[0].date()), "hasta": str(idx[-1].date()), "dias": len(idx), "ops_exp005": a["operaciones"], "stops_exp005": a["stops_activados"], "ops_mezcla": c["operaciones"], "stops_mezcla": c["stops"], "salidas_cortos": len(b["salidas"])}
mm = pd.DataFrame({k: v for k, v in S.items()}).resample("ME").last()
res["_mensual"] = {str(d.date())[:7]: {k: round(float(v), 2) for k, v in row.items()} for d, row in mm.iterrows()}
json.dump(res, open(sys.argv[5], "w"), indent=2, ensure_ascii=False)
for k, v in res.items():
    if not k.startswith("_"): print(k, v)
print(res["_meta"])
