"""EXPLORATORIO (no pre-registrado): ¿cuántas FECHAS independientes hay detrás de los grupos de la familia C?
Re-estima S agrupando por fecha (media de percentiles por fecha, bootstrap sobre fechas). No altera las etiquetas pre-registradas.
PYTHONPATH=src python3 experiments/EXP-006-strategy-dna/scripts/exploratory_c_dates.py"""
import json
import numpy as np, pandas as pd
from prl.strategy_dna import exp006 as X
from prl.strategy_dna.entry_features import FEATURES, entry_clusters, entry_percentiles, has_history
from prl.strategy_dna.bootstrap import cluster_bootstrap_mean

closes = X.load_prices()
E = X.entries_table(); E = E[E["date"] >= "2024-01-01"]
el = [closes.get(e.instrument) is not None and has_history(closes[e.instrument], e.date, 504) for e in E.itertuples()]
cl = entry_clusters(E[np.array(el)][["subject", "instrument", "side", "date"]]).reset_index(drop=True)
cl = pd.concat([cl, pd.DataFrame([entry_percentiles(closes[r.instrument], r.date) for r in cl.itertuples()])], axis=1)
rows, out = [], {}
for (u, s), g in cl.groupby(["subject", "side"]):
    nd = g["date"].nunique(); top = g["date"].value_counts()
    info = {"clusters": len(g), "distinct_dates": int(nd), "max_clusters_one_date": int(top.iloc[0]), "dates_with_ge5": int((top >= 5).sum())}
    for f in FEATURES:
        byd = g.groupby("date")[f].mean().dropna() - 0.5
        r = cluster_bootstrap_mean(byd.to_numpy(), B=5000, seed=X.SEED) if len(byd) >= 2 else None
        info[f] = None if r is None else {"S_by_date": r["mean"], "ci": list(r["ci"]), "p": r["p"], "n_dates": len(byd)}
    out[f"{u}|{s}"] = info
json.dump(out, open("runs/EXP-006-strategy-dna/20261203/exploratory_c_by_date.json", "w"), indent=1, default=float)
for k, v in out.items():
    print(k, {a: v[a] for a in ("clusters", "distinct_dates", "max_clusters_one_date", "dates_with_ge5")})
    print("   S por fecha:", {f: (round(v[f]["S_by_date"], 3), round(v[f]["p"], 3), v[f]["n_dates"]) for f in FEATURES if v[f]})
