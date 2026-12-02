"""Genera el registro de pruebas pre-registradas (runs/EXP-006-strategy-dna/trials.json). Todo status='planned'."""
import json, os
S = ["KeshavLohiya", "thomaspj", "Momentum-LS", "TheDividendFund", "mick_repo"]
F = ["r21", "r63", "r252m21", "dist52wHigh", "distSMA200", "vol60"]
T = []
for s in S:
    T.append(dict(id=f"A:{s}", family="A_cash_in_drawdown", subject=s, stat="OLS beta of active-cash change (7d fwd) on drawdown", counted_in_holm=True))
for s in S:
    for f in F:
        T.append(dict(id=f"C:{s}:long:{f}", family="C_entry_timing", subject=s, side="long", feature=f, stat="mean(percentile-0.5) over entry clusters", counted_in_holm=True))
for f in F:
    T.append(dict(id=f"C:Momentum-LS:short:{f}", family="C_entry_timing", subject="Momentum-LS", side="short", feature=f, stat="mean(percentile-0.5) over entry clusters", counted_in_holm=True))
for s in S:
    for m in ("M3", "M1", "M4"):
        T.append(dict(id=f"D:{s}:{m}", family="D_factor_alpha", subject=s, model=m, primary=(m == "M3"), counted_in_holm=(m == "M3"), holm_family="D_primary" if m == "M3" else None))
for s in S:
    for r in ("trend_up", "trend_down", "vol_high", "vol_low"):
        T.append(dict(id=f"R:{s}:{r}", family="R_regime_descriptive", subject=s, regime=r, counted_in_holm=False))
for i, a in enumerate(S):
    for b in S[i + 1:]:
        for k in ("raw", "resid_M3"):
            T.append(dict(id=f"K:{a}|{b}:{k}", family="K_correlation_descriptive", pair=[a, b], kind=k, counted_in_holm=False))
for s in S:
    T.append(dict(id=f"V1:{s}", family="V_validation_investedPct", subject=s, counted_in_holm=False))
for t in T:
    t["status"] = "planned"
out = dict(experiment="EXP-006", preregistered="2026-12-02", n_trials=len(T),
           n_holm_A_C=sum(1 for t in T if t["counted_in_holm"] and t["family"] != "D_factor_alpha"),
           n_holm_D=sum(1 for t in T if t.get("holm_family") == "D_primary"), trials=T)
d = "runs/EXP-006-strategy-dna"; os.makedirs(d, exist_ok=True)
json.dump(out, open(d + "/trials.json", "w"), indent=1)
print(out["n_trials"], out["n_holm_A_C"], out["n_holm_D"])
