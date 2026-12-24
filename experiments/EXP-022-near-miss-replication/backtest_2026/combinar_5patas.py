"""Combina las 5 patas de la cuenta demo (EXP-005 $498.25 + Cortos $498.25 + Mezcla EXP-008/P-alfa
$498.25 + P-beta $753 + P-gamma $753 = $3,000.75 de capital real asignado) y calcula métricas,
ponderando por el capital REAL de cada pata (no equal-weight) -- cada curva de equity ya está en USD
con su propio capital inicial, así que "sumar las 5 curvas" YA es la ponderación correcta por capital.
python combinar_5patas.py EXP005.json CORTOS.json MEZCLA.json BETA.json GAMMA.json SPY_RAW SALIDA.json"""
import json, sys
import numpy as np, pandas as pd
exp005, cortos, mezcla, beta, gamma = [json.load(open(f)) for f in sys.argv[1:6]]
def serie(j): return pd.Series(j["equity"], index=pd.to_datetime(j["fechas"]))
CAPS = {"EXP-005": 498.25, "Cortos": 498.25, "Mezcla EXP-008 (P-alfa)": 498.25, "P-beta": 753.0, "P-gamma": 753.0}
S = {"EXP-005": serie(exp005), "Cortos": serie(cortos), "Mezcla EXP-008 (P-alfa)": serie(mezcla), "P-beta": serie(beta), "P-gamma": serie(gamma)}
spy = pd.read_parquet(sys.argv[6]).sort_index()["adj_close"]; spy.index = pd.to_datetime(spy.index)
idx = S["EXP-005"].index
CAP_TOTAL = sum(CAPS.values())
spy = spy.reindex(idx); S["SPY (referencia)"] = spy / spy.iloc[0] * CAP_TOTAL
S["Cartera combinada (5 patas)"] = sum(S[k].reindex(idx).ffill() for k in CAPS)
res = {}
for k, s in S.items():
    base = CAP_TOTAL if "combinada" in k or "SPY" in k else CAPS[k]
    s = s.dropna(); r = s.pct_change().dropna()
    res[k] = {"equity_final": round(float(s.iloc[-1]), 2), "retorno_pct": round((s.iloc[-1] / base - 1) * 100, 1), "max_drawdown_pct": round(float((s / s.cummax() - 1).min() * 100), 1),
              "sharpe": round(float(r.mean() / r.std() * np.sqrt(252)), 2), "volatilidad_anual_pct": round(float(r.std() * np.sqrt(252) * 100), 1),
              "mejor_dia_pct": round(float(r.max() * 100), 1), "peor_dia_pct": round(float(r.min() * 100), 1), "dias_positivos_pct": round(float((r > 0).mean() * 100), 1)}
    gan = r[r > 0].sum(); per = -r[r < 0].sum(); res[k]["profit_factor"] = round(float(gan / per), 2) if per else None
res["_meta"] = {"desde": str(idx[0].date()), "hasta": str(idx[-1].date()), "dias": len(idx), "capital_total_usd": CAP_TOTAL,
                "capital_por_pata_usd": CAPS,
                "ops_exp005": exp005["operaciones"], "stops_exp005": exp005["stops_activados"],
                "salidas_cortos": len(cortos["salidas"]),
                "ops_mezcla": mezcla["operaciones"], "stops_mezcla": mezcla["stops"],
                "ops_beta": beta["operaciones"], "stops_beta": beta["stops"],
                "ops_gamma": gamma["operaciones"], "stops_gamma": gamma["stops"]}
mm = pd.DataFrame({k: v for k, v in S.items()}).resample("ME").last()
res["_mensual"] = {str(d.date())[:7]: {k: round(float(v), 2) for k, v in row.items()} for d, row in mm.iterrows()}
json.dump(res, open(sys.argv[7], "w"), indent=2, ensure_ascii=False)
for k, v in res.items():
    if not k.startswith("_"): print(k, v)
print(res["_meta"])
