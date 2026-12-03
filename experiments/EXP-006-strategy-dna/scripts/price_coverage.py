"""Cobertura de precios y elegibilidad de entradas (familia C). NO calcula ningún estadístico de C: solo cuenta.
Uso (raíz del repo): PYTHONPATH=src python3 experiments/EXP-006-strategy-dna/scripts/price_coverage.py"""
import gzip, io, json
import pandas as pd, numpy as np
from prl.strategy_dna import loader as L
from prl.strategy_dna.entry_features import has_history, entry_percentiles, entry_clusters, FEATURES

D = L.DATA_DIR


def md(df, index=True):
    d = df.reset_index() if index else df
    cols = [str(c) for c in d.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in d.iterrows():
        lines.append("| " + " | ".join(str(v) for v in r.values) + " |")
    return "\n".join(lines)

px = pd.read_csv(gzip.open(D / "prices" / "etoro_candles_1d.csv.gz"))
px["date"] = pd.to_datetime(px["date"])
imap = {int(k): v["symbol"] for k, v in json.load(open(D / "instrument_map.json")).items()}
CUT = pd.Timestamp("2026-12-03")  # barra del día de la descarga: parcial, se excluye
closes, rep = {}, []
for iid, g in px.groupby("instrumentId"):
    g = g.sort_values("date")
    dup = int(g["date"].duplicated().sum()); g = g.drop_duplicates("date")
    bad = int(((g["close"].isna()) | (g["close"] <= 0)).sum())
    partial = int((g["date"] >= CUT).sum())
    g = g[(g["date"] < CUT) & g["close"].notna() & (g["close"] > 0)]
    s = g.set_index("date")["close"].astype(float)
    r = s.pct_change().dropna()
    gaps = int((s.index.to_series().diff().dt.days > 5).sum())
    jumps = int((r.abs() > 1.0).sum())
    closes[iid] = s
    rep.append(dict(instrumentId=int(iid), symbol=imap.get(int(iid), "?"), n=len(s), first=str(s.index[0].date()), last=str(s.index[-1].date()),
                    dup=dup, bad_close=bad, partial_bars_dropped=partial, gaps_gt5d=gaps, jumps_gt100pct=jumps, max_abs_ret=float(r.abs().max())))
R = pd.DataFrame(rep)

rows = []
for u in L.SUBJECTS:
    for p in L.load_live(u)["positions"]:
        rows.append(dict(subject=u, instrument=p["instrumentId"], side="long" if p["isBuy"] else "short", date=pd.Timestamp(p["openTimestamp"][:10])))
E = pd.DataFrame(rows)
tot = E.groupby(["subject", "side"]).size().rename("positions")
E1 = E[E["date"] >= "2024-01-01"]
ok = []
for _, e in E1.iterrows():
    s = closes.get(e["instrument"])
    ok.append(s is not None and has_history(s, e["date"], 504))
E1 = E1.assign(eligible=ok)
cl = entry_clusters(E1[E1["eligible"]][["subject", "instrument", "side", "date"]])
summ = pd.concat([tot, E1.groupby(["subject", "side"]).size().rename("since_2024"),
                  E1[E1["eligible"]].groupby(["subject", "side"]).size().rename("eligible_positions"),
                  cl.groupby(["subject", "side"]).size().rename("clusters")], axis=1).fillna(0).astype(int)
# percentiles disponibles (conteo de NaN por variable); no se calculan estadísticos de C
nan_counts = {}
for (u, sd), g in cl.groupby(["subject", "side"]):
    cnt = {f: 0 for f in FEATURES}
    for _, e in g.iterrows():
        pr = entry_percentiles(closes[e["instrument"]], e["date"])
        for f in FEATURES:
            cnt[f] += int(not np.isnan(pr[f]))
    nan_counts[f"{u}|{sd}"] = cnt
out = ["# EXP-006 — Cobertura de precios y elegibilidad de entradas (familia C)", "",
       "Generado por `scripts/price_coverage.py`. **No se calculó ningún estadístico de la familia C**; solo conteos de cobertura.", "",
       f"- Fuente: velas diarias eToro (`/candles/desc/OneDay/1000`), {R.shape[0]} instrumentos (los de las carteras vivas de los 5 sujetos). Barras con fecha ≥ {CUT.date()} (día de la descarga, parcial) excluidas.",
       f"- Historia por instrumento: mín {R.n.min()} / mediana {int(R.n.median())} / máx {R.n.max()} cierres; primera fecha más temprana {R['first'].min()}, más tardía {R['first'].max()}; última fecha {R['last'].min()}–{R['last'].max()}.",
       f"- Anomalías: duplicados {int(R.dup.sum())}; cierres NaN/≤0 {int(R.bad_close.sum())}; barras parciales descartadas {int(R.partial_bars_dropped.sum())}; instrumentos con saltos diarios >100%: {int((R.jumps_gt100pct>0).sum())} (total {int(R.jumps_gt100pct.sum())}); con huecos >5 días: {int((R.gaps_gt5d>0).sum())}.",
       "- Ajuste: las velas parecen ajustadas por splits (NVDA 2022 ≈ 14) pero **no está verificado** si incluyen dividendos; sin verificar tampoco la hora de corte por bolsa.", "",
       "## Instrumentos con anomalías", "", R[(R.jumps_gt100pct > 0) | (R.gaps_gt5d > 0) | (R.n < 600) | (R.dup > 0) | (R.bad_close > 0)].sort_values("n").pipe(md, index=False), "",
       "## Elegibilidad de entradas (≥2024-01-01 y ≥504 cierres previos)", "", md(summ), "",
       "Grupos = entradas del mismo sujeto/instrumento/lado a ≤5 días de la primera fecha del grupo. Mínimo preregistrado: 10 grupos por prueba.", "",
       "## Grupos con percentil calculable por variable (conteo de no-NaN)", "",
       md(pd.DataFrame(nan_counts).T), ""]
(D / "price_coverage.md").write_text("\n".join(out))
print(summ.to_string()); print(pd.DataFrame(nan_counts).T.to_string())
print("anomalias:", len(R[(R.jumps_gt100pct > 0) | (R.gaps_gt5d > 0) | (R.dup > 0) | (R.bad_close > 0)]), "n<600:", int((R.n < 600).sum()))
