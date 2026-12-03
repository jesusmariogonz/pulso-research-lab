"""Ejecución de EXP-006 según PREREGISTRATION.md (familias A, C, D y descriptivos B, R, K, V1, benchmarks).

    PYTHONPATH=src python3 -m prl.strategy_dna.exp006 <out_dir>

Todo número del informe sale de results.json. Semilla fija 20261202. No imputa: lo no evaluable se marca.
"""
from __future__ import annotations

import gzip
import hashlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from prl.strategy_dna import loader as L
from prl.strategy_dna import performance as pf
from prl.strategy_dna.bootstrap import block_indices, bootstrap_slope, cluster_bootstrap_mean
from prl.strategy_dna.cash_drawdown import active_cash_change, drawdown, episodes, forward_sum
from prl.strategy_dna.entry_features import FEATURES, entry_clusters, entry_percentiles, has_history
from prl.strategy_dna.multitest import benjamini_hochberg, holm
from prl.strategy_dna.regression import linear_combination, ols_hac

SEED = 20261202
D = L.DATA_DIR
EQUIV = 0.10
MIN_EPISODES, MIN_CLUSTERS = 3, 10
COST_PER_SWITCH = 0.0010  # 0.05% comisión + 0.05% slippage por lado
PRIORS = {  # solo contexto (PREREGISTRATION §6)
    "KeshavLohiya|long|dist52wHigh": "S<0", "thomaspj|long|distSMA200": "S>0", "Momentum-LS|long|r252m21": "S>0",
    "Momentum-LS|short|r252m21": "S<0", "mick_repo|long|vol60": "S<0", "mick_repo|long|dist52wHigh": "S<0",
}


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _f(x):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else float(x)


def load_prices() -> dict[int, pd.Series]:
    px = pd.read_csv(gzip.open(D / "prices" / "etoro_candles_1d.csv.gz"))
    px["date"] = pd.to_datetime(px["date"])
    cut = pd.Timestamp("2026-12-03")  # barra parcial del día de descarga
    out = {}
    for iid, g in px.groupby("instrumentId"):
        g = g.drop_duplicates("date").sort_values("date")
        g = g[(g["date"] < cut) & g["close"].notna() & (g["close"] > 0)]
        out[int(iid)] = g.set_index("date")["close"].astype(float)
    return out


def load_factors() -> pd.DataFrame:
    return pd.read_csv(gzip.open(D / "factors" / "factors_daily.csv.gz"), index_col="date", parse_dates=True)


def gains_cash(u: str):
    g = pd.Series({pd.Timestamp(p["date"]): p["gain"] for p in L.load_gain(u)["gains"]}).sort_index()
    c = pd.Series({pd.Timestamp(r["date"][:10]): r["cashOfTotalEquityPct"] for r in L.load_history(u)}).sort_index()
    return g, c


# ---------------------------------------------------------------- Familia A
def family_a(u: str) -> dict:
    g, c = gains_cash(u)
    dd = drawdown(g)
    a = active_cash_change(c, g)
    A = forward_sum(a, 7)
    df = pd.DataFrame({"dd": dd, "A": A}).dropna()
    eps = episodes(dd)
    out = {"n_pairs": int(len(df)), "episodes": len(eps), "episode_list": [[str(s.date()), None if e is None else str(e.date())] for s, e in eps],
           "min_dd": float(dd.min())}
    bs = bootstrap_slope(df["dd"].to_numpy(), df["A"].to_numpy(), block=28, B=5000, seed=SEED)
    out.update({"beta": bs["beta"], "ci": list(bs["ci"]), "p": bs["p"], "dropped": bs["dropped"]})
    mid = df.index[len(df) // 2]
    signs = []
    for part in (df[df.index <= mid], df[df.index > mid]):
        x, y = part["dd"].to_numpy(), part["A"].to_numpy()
        signs.append(float(np.sign(np.polyfit(x, y, 1)[0])) if np.ptp(x) > 0 else 0.0)
    out["half_slope_signs"] = signs
    out["stable_sign"] = bool(signs[0] == signs[1] == np.sign(bs["beta"]) and signs[0] != 0)
    out["evaluable"] = len(eps) >= MIN_EPISODES
    out["direction"] = "sube efectivo al profundizarse el drawdown" if bs["beta"] < 0 else "despliega efectivo"
    return out


# ---------------------------------------------------------------- Familia C
def entries_table() -> pd.DataFrame:
    rows = []
    for u in L.SUBJECTS:
        for p in L.load_live(u)["positions"]:
            rows.append({"subject": u, "instrument": p["instrumentId"], "side": "long" if p["isBuy"] else "short", "date": pd.Timestamp(p["openTimestamp"][:10])})
    return pd.DataFrame(rows)


def family_c(closes: dict[int, pd.Series]) -> tuple[dict, dict]:
    E = entries_table()
    E = E[E["date"] >= "2024-01-01"]
    el = [closes.get(e.instrument) is not None and has_history(closes[e.instrument], e.date, 504) for e in E.itertuples()]
    excluded = int((~np.array(el)).sum())
    cl = entry_clusters(E[np.array(el)][["subject", "instrument", "side", "date"]])
    pct = [entry_percentiles(closes[r.instrument], r.date) for r in cl.itertuples()]
    P = pd.DataFrame(pct)
    cl = pd.concat([cl.reset_index(drop=True), P], axis=1)
    res = {}
    for (u, side), g in cl.groupby(["subject", "side"]):
        for f in FEATURES:
            gg = g[["date", f]].dropna()
            key = f"{u}|{side}|{f}"
            r = {"clusters": int(len(gg)), "prior": PRIORS.get(key), "evaluable": bool(len(gg) >= MIN_CLUSTERS)}
            if len(gg) >= 2:
                v = gg[f].to_numpy() - 0.5
                bs = cluster_bootstrap_mean(v, B=5000, seed=SEED)
                r.update({"S": bs["mean"], "ci": list(bs["ci"]), "p": bs["p"]})
                mid = gg["date"].sort_values().iloc[len(gg) // 2]
                h1, h2 = gg[gg["date"] <= mid][f].to_numpy() - 0.5, gg[gg["date"] > mid][f].to_numpy() - 0.5
                s1, s2 = (np.sign(h.mean()) if len(h) else 0.0 for h in (h1, h2))
                r["half_signs"] = [float(s1), float(s2)]
                r["stable_sign"] = bool(s1 == s2 == np.sign(bs["mean"]) and s1 != 0)
                r["equivalent_within_margin"] = bool(bs["ci"][0] >= -EQUIV and bs["ci"][1] <= EQUIV and len(gg) >= MIN_CLUSTERS)
                r["consistent_with_prior"] = None if r["prior"] is None else bool((r["prior"] == "S<0") == (bs["mean"] < 0))
            res[key] = r
    return res, {"entries_since_2024": int(len(E)), "excluded_no_price_or_history": excluded, "clusters": int(len(cl))}


# ---------------------------------------------------------------- Familia D / R / K / benchmarks
def factor_frame(F: pd.DataFrame) -> pd.DataFrame:
    ret = F[["SPY", "IWM", "VLUE", "MTUM", "QUAL", "USMV", "EFA", "QQQ"]].pct_change()
    rf = (F["DTB3"].ffill() / 100.0 / 252.0).shift(1)
    d = pd.DataFrame({"MKT": ret["SPY"] - rf, "SIZE": ret["IWM"] - ret["SPY"], "VALUE": ret["VLUE"] - ret["SPY"], "MOM": ret["MTUM"] - ret["SPY"],
                      "QUAL": ret["QUAL"] - ret["SPY"], "LOWVOL": ret["USMV"] - ret["SPY"], "INTL": ret["EFA"] - ret["SPY"],
                      "SPY": ret["SPY"], "QQQ": ret["QQQ"], "rf": rf})
    d["MKT_lag"] = d["MKT"].shift(1)
    return d


MODELS = {"M1": ["MKT", "MKT_lag"], "M3": ["MKT", "MKT_lag", "SIZE", "VALUE", "MOM"], "M4": ["MKT", "MKT_lag", "SIZE", "VALUE", "MOM", "QUAL", "LOWVOL", "INTL"]}


def fit(y: pd.Series, X: pd.DataFrame) -> dict:
    res = ols_hac(y.to_numpy(), X.to_numpy(), lags=5)
    Z = np.column_stack([np.ones(len(y)), X.to_numpy()])
    resid = y.to_numpy() - Z @ res["coef"]
    r2 = 1.0 - resid.var() / y.var()
    w = np.zeros(len(res["coef"]))
    w[1] = w[2] = 1.0
    beta = linear_combination(res, w)
    return {"alpha_ann": 252 * res["coef"][0], "alpha_se_ann": 252 * res["se"][0], "alpha_t": res["t"][0], "alpha_p": float(res["p"][0]),
            "beta_mkt": beta["value"], "beta_mkt_se": beta["se"], "r2": float(r2), "nobs": res["nobs"],
            "coef": res["coef"].tolist(), "se": res["se"].tolist()}, resid


def regimes(F: pd.DataFrame) -> pd.DataFrame:
    s = F["SPY"].dropna()
    sma = s.rolling(200).mean()
    trend_up = (s > sma)
    vol = s.pct_change().rolling(60).std()
    vol_high = vol > vol.expanding().median()
    ok = sma.notna() & vol.notna()
    return pd.DataFrame({"trend_up": trend_up.where(ok).shift(1), "vol_high": vol_high.where(ok).shift(1)})


def family_d_r_k_bench(F: pd.DataFrame) -> dict:
    ff = factor_frame(F)
    rg = regimes(F)
    out = {"D": {}, "R": {}, "K": {}, "bench": {}, "meta": {}}
    resids, ys, dropped = {}, {}, {}
    for u in L.SUBJECTS:
        g, _ = gains_cash(u)
        d = pd.concat([g.rename("y"), ff], axis=1, join="inner").dropna()
        dropped[u] = int(len(g) - len(d))
        y = d["y"] - d["rf"]
        ys[u] = d["y"]
        out["D"][u] = {}
        for m, cols in MODELS.items():
            r, resid = fit(y, d[cols])
            out["D"][u][m] = r
            if m == "M3":
                resids[u] = pd.Series(resid, index=d.index)
        for name, col in (("trend", "trend_up"), ("vol", "vol_high")):
            for state in (True, False):
                lab = f"{name}_{'up' if (name == 'trend' and state) else 'down' if name == 'trend' else ('high' if state else 'low')}"
                sub = d[rg.reindex(d.index)[col] == state]
                key = f"{u}|{lab}"
                if len(sub) >= 30:
                    r, _ = fit(sub["y"] - sub["rf"], sub[MODELS["M1"]])
                    out["R"][key] = {"n_days": int(len(sub)), "flag_lt60": bool(len(sub) < 60), "alpha_ann": r["alpha_ann"], "beta_mkt": r["beta_mkt"], "beta_se": r["beta_mkt_se"]}
                else:
                    out["R"][key] = {"n_days": int(len(sub)), "flag_lt60": True, "alpha_ann": None, "beta_mkt": None, "beta_se": None}
        # benchmarks sobre las mismas fechas
        idx = d.index
        spy_r = d["SPY"]
        spy_close = F["SPY"].dropna()
        pos = (spy_close > spy_close.rolling(200).mean()).shift(1).reindex(idx)
        pos = pos.fillna(False).astype(float)
        rule = pos * spy_r + (1 - pos) * d["rf"] - COST_PER_SWITCH * pos.diff().abs().fillna(0)
        out["bench"][u] = {"subject": pf.summary(d["y"].to_numpy(), d["rf"].to_numpy()), "SPY": pf.summary(spy_r.to_numpy(), d["rf"].to_numpy()),
                           "QQQ": pf.summary(d["QQQ"].to_numpy(), d["rf"].to_numpy()), "SPY_SMA200_rule": pf.summary(rule.to_numpy(), d["rf"].to_numpy()),
                           "corr_spy": float(np.corrcoef(d["y"], spy_r)[0, 1]), "n_days": int(len(d)), "first": str(idx[0].date()), "last": str(idx[-1].date())}
    out["meta"]["dropped_dates_not_us_trading_day"] = dropped
    # correlaciones entre sujetos (alineadas) con IC por bootstrap de bloques de 21 días, B=2000
    for i, a in enumerate(L.SUBJECTS):
        for b in L.SUBJECTS[i + 1:]:
            for kind, src in (("raw", ys), ("resid_M3", resids)):
                x = pd.concat([src[a].rename("a"), src[b].rename("b")], axis=1, join="inner").dropna()
                n = len(x)
                rng = np.random.default_rng(SEED)
                bs = []
                for _ in range(2000):
                    ii = block_indices(n, 21, rng)
                    bs.append(np.corrcoef(x["a"].to_numpy()[ii], x["b"].to_numpy()[ii])[0, 1])
                out["K"][f"{a}|{b}|{kind}"] = {"corr": float(np.corrcoef(x["a"], x["b"])[0, 1]), "ci": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], "n": n}
    return out


# ---------------------------------------------------------------- Descriptivos B y V1
def descriptive_b_v1() -> dict:
    from scipy.stats import spearmanr
    out = {"B": {}, "V1": {}}
    for u in L.SUBJECTS:
        H = [r for r in L.load_history(u) if r["assets"]]
        hhi, neff, top5, ids = [], [], [], []
        for r in H:
            w = np.array([a["valuePct"] for a in r["assets"]], dtype=float)
            w = w / w.sum()
            hhi.append(float((w ** 2).sum()))
            neff.append(float(1 / (w ** 2).sum()))
            top5.append(float(np.sort(w)[::-1][:5].sum()))
            ids.append({a["instrumentId"] for a in r["assets"] if a["investedPct"] > 0})
        dates = [pd.Timestamp(r["date"][:10]) for r in H]
        adds = drops = pairs = 0
        l1 = []
        for k in range(1, len(H)):
            if (dates[k] - dates[k - 1]).days != 1:
                continue
            pairs += 1
            adds += len(ids[k] - ids[k - 1])
            drops += len(ids[k - 1] - ids[k])
            a0 = {a["instrumentId"]: a["investedPct"] for a in H[k - 1]["assets"]}
            a1 = {a["instrumentId"]: a["investedPct"] for a in H[k]["assets"]}
            s0, s1 = sum(a0.values()) or 1.0, sum(a1.values()) or 1.0
            keys = set(a0) | set(a1)
            l1.append(0.5 * sum(abs(a1.get(i, 0) / s1 - a0.get(i, 0) / s0) for i in keys))
        out["B"][u] = {"days": len(H), "consecutive_pairs": pairs, "n_eff_median": float(np.median(neff)), "n_eff_min": float(min(neff)), "n_eff_max": float(max(neff)),
                       "hhi_median": float(np.median(hhi)), "top5_median": float(np.median(top5)), "instrument_adds": adds, "instrument_drops": drops,
                       "mean_daily_L1_invested_change": float(np.mean(l1)) if l1 else None}
        # V1: reparto vivo vs investedPct del último día
        live = L.load_live(u)["positions"]
        tot = sum(p["investmentPct"] for p in live)
        lv: dict[int, float] = {}
        for p in live:
            lv[p["instrumentId"]] = lv.get(p["instrumentId"], 0.0) + p["investmentPct"] / tot
        last = H[-1]
        hv = {a["instrumentId"]: a["investedPct"] for a in last["assets"]}
        hs = sum(hv.values())
        hv = {k: v / hs for k, v in hv.items()}
        keys = sorted(set(lv) | set(hv))
        xs, ys_ = [lv.get(k, 0.0) for k in keys], [hv.get(k, 0.0) for k in keys]
        rho = float(spearmanr(xs, ys_)[0])
        dist = 0.5 * sum(abs(a - b) for a, b in zip(xs, ys_))
        out["V1"][u] = {"history_date": last["date"][:10], "n_instruments": len(keys), "spearman": rho, "L1_half": float(dist),
                        "investedPct_usable_as_cost_weight": bool(rho >= 0.90 and dist <= 0.10)}
    return out


# ---------------------------------------------------------------- Orquestación
def main(out_dir: str) -> dict:
    closes, F = load_prices(), load_factors()
    res = {"meta": {"seed": SEED, "preregistration": "experiments/EXP-006-strategy-dna/PREREGISTRATION.md",
                    "manifest_sha256": _sha(D / "manifest.json"), "prices_sha256": _sha(D / "prices" / "etoro_candles_1d.csv.gz"),
                    "factors_sha256": _sha(D / "factors" / "factors_daily.csv.gz"), "subjects": list(L.SUBJECTS), "additional": list(L.ADDITIONAL)}}
    res["A"] = {u: family_a(u) for u in L.SUBJECTS}
    res["C"], res["C_meta"] = family_c(closes)
    drb = family_d_r_k_bench(F)
    res.update({k: drb[k] for k in ("D", "R", "K", "bench")})
    res["D_meta"] = drb["meta"]
    res.update(descriptive_b_v1())

    # Holm A+C (41): lo no evaluable entra con p=1
    keys, ps = [], []
    for u in L.SUBJECTS:
        a = res["A"][u]
        keys.append(f"A:{u}")
        ps.append(a["p"] if a["evaluable"] else 1.0)
    for k, r in res["C"].items():
        keys.append(f"C:{k}")
        ps.append(r["p"] if r.get("evaluable") and "p" in r else 1.0)
    hp, bq = holm(ps), benjamini_hochberg(ps)
    res["holm_A_C"] = {"n": len(keys), "tests": {k: {"p": float(p), "holm_p": float(h), "bh_q": float(q)} for k, p, h, q in zip(keys, ps, hp, bq)}}
    for k, h in zip(keys, hp):
        r = res["A"][k[2:]] if k.startswith("A:") else res["C"][k[2:]]
        ok = bool(h < 0.05 and r.get("stable_sign") and (r.get("evaluable")))
        if not r.get("evaluable"):
            lab = "INCONCLUSIVE (mínimos no cumplidos)"
        elif ok:
            lab = "DETECTADO (pasa Holm, signo estable en ambas mitades)"
        elif k.startswith("C:") and r.get("equivalent_within_margin"):
            lab = "DESCARTADO por equivalencia (IC dentro de ±0.10)"
        else:
            lab = "SIN EVIDENCIA / INCONCLUSIVE"
        r["holm_p"], r["label"] = float(h), lab
    d_keys = [u for u in L.SUBJECTS]
    dp = holm([res["D"][u]["M3"]["alpha_p"] for u in d_keys])
    for u, h in zip(d_keys, dp):
        res["D"][u]["M3"]["holm_p"] = float(h)
        res["D"][u]["M3"]["label"] = "alfa detectado" if h < 0.05 else "sin evidencia de alfa"
    res["summary_labels"] = {"detected": [k for k, t in {**{f"A:{u}": res["A"][u] for u in L.SUBJECTS}, **{f"C:{k}": v for k, v in res["C"].items()}}.items() if t.get("label", "").startswith("DETECTADO")],
                             "alpha_detected": [u for u in L.SUBJECTS if res["D"][u]["M3"]["holm_p"] < 0.05]}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    def clean(o):
        if isinstance(o, dict):
            return {str(k): clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        if isinstance(o, (np.floating, float)):
            return _f(float(o))
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.bool_,)):
            return bool(o)
        return o

    (out / "results.json").write_text(json.dumps(clean(res), indent=1))
    return res


if __name__ == "__main__":
    main(sys.argv[1])
