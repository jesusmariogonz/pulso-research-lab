"""Walk-forward de Mean Reversion RSI(2): A_orig vs B vs C. Reglas = PREREGISTRO.md del experimento.

    python scripts/mr_walkforward.py            # descarga, congela datos, corre y escribe RESULTADOS.json
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "experiments" / "EXPLORATORIO-mean-reversion-walkforward"
COSTO = 0.001  # 0.05% comisión + 0.05% slippage por lado
SLOTS, MAXH = 10, 15


def rsi(s, w=2):
    d = s.diff(); g = d.clip(lower=0); l = -d.clip(upper=0)
    ag = g.ewm(alpha=1 / w, min_periods=w, adjust=False).mean(); al = l.ewm(alpha=1 / w, min_periods=w, adjust=False).mean()
    r = 100 - 100 / (1 + ag / al.where(al != 0))
    r[(al == 0) & (ag == 0)] = 50.0; r[(al == 0) & (ag > 0)] = 100.0
    return r


def descargar():
    syms = [l.split("#")[0].strip() for l in (D / "universo.txt").read_text().splitlines() if l.split("#")[0].strip()]
    syms = sorted(set(syms) | {"SPY"})
    cache = D / "datos_congelados.parquet"
    if cache.exists():
        return pd.read_parquet(cache)
    df = yf.download(syms, start="2014-01-01", interval="1d", auto_adjust=False, progress=False, group_by="ticker", threads=True)
    frames = []
    for s in syms:
        try:
            x = df[s].dropna(subset=["Close"]).copy()
        except KeyError:
            continue
        x["symbol"] = s; x.index.name = "date"; frames.append(x.reset_index())
    out = pd.concat(frames, ignore_index=True)
    out.to_parquet(cache, index=False)
    return out


def preparar(raw):
    datos = {}
    for s, g in raw.groupby("symbol"):
        g = g.sort_values("date").set_index("date")
        c, ac = g["Close"], g["Adj Close"]
        pc = c.shift(1)
        tr = pd.concat([g["High"] - g["Low"], (g["High"] - pc).abs(), (g["Low"] - pc).abs()], axis=1).max(axis=1)
        g = g.assign(rsi2=rsi(ac), sma5=ac.rolling(5).mean(), sma200=c.rolling(200).mean(), atr=tr.rolling(14).mean())
        datos[s] = g
    return datos


def operaciones(g, variante, ejec="cierre"):
    """Lista de operaciones (entrada_fecha, salida_fecha, ret_neto) para un símbolo. Una posición a la vez."""
    ops, i, n = [], 0, len(g)
    idx = g.index
    o, h, l, c = g["Open"].values, g["High"].values, g["Low"].values, g["Close"].values
    rs, s5, s200, atr = g["rsi2"].values, g["sma5"].values, g["sma200"].values, g["atr"].values
    pos = None; ult_salida = -1
    for t in range(1, n):
        if np.isnan(s200[t]) or np.isnan(rs[t]) or np.isnan(s5[t]):
            continue
        if pos is None:
            entrada = rs[t] < 10 and c[t] > s200[t] and t != ult_salida
            if variante == "A_orig":
                salida_cond = rs[t] > 70 or c[t] < s5[t - 1]
                entrada = entrada and not salida_cond
            if entrada:
                if ejec == "cierre":
                    px, ti = c[t], t
                else:
                    if t + 1 >= n: continue
                    px, ti = o[t + 1], t + 1
                stop = px - 2 * atr[t] if variante == "B" and not np.isnan(atr[t]) else None
                pos = {"t": ti, "px": px, "stop": stop}
                if ejec != "cierre":
                    pass
        else:
            if t <= pos["t"] and ejec == "cierre":
                continue
            if t < pos["t"]:
                continue
            salida_px = None
            if variante == "B":
                if pos["stop"] is not None:
                    if o[t] <= pos["stop"]: salida_px = o[t]
                    elif l[t] <= pos["stop"]: salida_px = pos["stop"]
                    else:
                        if not np.isnan(atr[t]): pos["stop"] = max(pos["stop"], c[t] - 2 * atr[t])
                if salida_px is None and (rs[t] > 70 or t - pos["t"] >= MAXH): salida_px = c[t]
            elif variante == "C":
                if c[t] > s5[t] * 1.0 and t > pos["t"] or (t - pos["t"] >= MAXH): salida_px = c[t]
            else:  # A_orig
                if rs[t] > 70 or c[t] < s5[t - 1]:
                    if t > pos["t"]: salida_px = c[t]
            if salida_px is not None:
                ret = salida_px / pos["px"] - 1 - 2 * COSTO
                ops.append({"entrada": idx[pos["t"]], "salida": idx[t], "ret": ret, "px_in": pos["px"], "px_out": salida_px, "rsi": rs[pos["t"]]})
                pos = None; ult_salida = t
    return ops


def portafolio(datos, variante, ejec, fechas):
    """Equity diario con SLOTS posiciones de 10% del equity de entrada."""
    todas = []
    for s, g in datos.items():
        if s == "SPY": continue
        for op in operaciones(g, variante, ejec):
            todas.append({**op, "symbol": s})
    ops = pd.DataFrame(todas)
    if ops.empty: return pd.Series(1.0, index=fechas), ops
    ops = ops.sort_values(["entrada", "rsi"]).reset_index(drop=True)
    # selección con huecos: recorrer por fecha de entrada
    aceptadas, abiertas = [], []
    for _, op in ops.iterrows():
        abiertas = [a for a in abiertas if a["salida"] > op["entrada"]]
        if len(abiertas) < SLOTS:
            aceptadas.append(op); abiertas.append(op)
    acc = pd.DataFrame(aceptadas)
    # Retorno diario del portafolio = suma(r_i)/SLOTS (cada posición pesa 1/SLOTS del equity, rebalanceo diario implícito:
    # aproximación declarada en RESULTADO.md). Entrada: 0 (cierre) o cierre/apertura-1 (apertura); salida al precio real de salida.
    px = {s: datos[s]["Close"] for s in acc["symbol"].unique()}
    ret_diario = pd.Series(0.0, index=fechas)
    for _, op in acc.iterrows():
        p = px[op["symbol"]].loc[op["entrada"]:op["salida"]]
        if len(p) < 2:
            continue
        r = p.pct_change()
        r.iloc[0] = 0.0 if ejec == "cierre" else p.iloc[0] / op["px_in"] - 1
        r.iloc[-1] = op["px_out"] / p.iloc[-2] - 1
        r.iloc[0] -= COSTO
        r.iloc[-1] -= COSTO
        ret_diario.loc[r.index] += r / SLOTS
    return (1 + ret_diario).cumprod(), acc


def metricas(eq, ini, fin):
    e = eq.loc[ini:fin]
    if len(e) < 5: return None
    r = e.pct_change().dropna()
    sh = float(r.mean() / r.std() * np.sqrt(252)) if r.std() > 0 else 0.0
    return {"ret_pct": float((e.iloc[-1] / e.iloc[0] - 1) * 100), "sharpe": sh}


def boot_mes(acc, n=2000, seed=7):
    if acc.empty: return None
    acc = acc.assign(mes=pd.to_datetime(acc["entrada"]).dt.to_period("M"))
    grupos = [g["ret"].values for _, g in acc.groupby("mes")]
    rng = np.random.default_rng(seed); medias = []
    for _ in range(n):
        pick = rng.integers(0, len(grupos), len(grupos))
        v = np.concatenate([grupos[i] for i in pick]); medias.append(v.mean())
    return [float(np.percentile(medias, 2.5) * 100), float(np.percentile(medias, 97.5) * 100)]


def main():
    raw = descargar()
    h = hashlib.sha256(pd.util.hash_pandas_object(raw, index=False).values.tobytes()).hexdigest()
    datos = preparar(raw)
    fechas = datos["SPY"].index
    spy = datos["SPY"]["Close"]
    fin_datos = fechas[-1]
    ventanas_adr = [("2024-11-01", "2025-05-31"), ("2025-03-01", "2025-09-30"), ("2025-07-01", "2026-01-31"),
                    ("2025-11-01", "2026-05-31"), ("2026-03-01", "2026-09-30"), ("2026-09-30", str(fin_datos.date()))]
    rod, ini = [], pd.Timestamp("2016-01-01")
    while ini + pd.DateOffset(months=6) <= fin_datos:
        rod.append((str(ini.date()), str((ini + pd.DateOffset(months=6)).date()))); ini += pd.DateOffset(months=4)
    out = {"datos_hasta": str(fin_datos.date()), "sha256_datos": h, "simbolos": int(raw["symbol"].nunique()), "variantes": {}}
    for ejec in ("cierre", "apertura"):
        for v in ("A_orig", "B", "C"):
            eq, acc = portafolio(datos, v, ejec, fechas)
            def ventanas(lista):
                res = []
                for a, b in lista:
                    m = metricas(eq, a, b); s = metricas(spy.pct_change().add(1).cumprod(), a, b)
                    n = int(((pd.to_datetime(acc["entrada"]) >= a) & (pd.to_datetime(acc["entrada"]) <= b)).sum()) if len(acc) else 0
                    if m: res.append({"ini": a, "fin": b, "ret_pct": round(m["ret_pct"], 2), "sharpe": round(m["sharpe"], 2), "spy_pct": round(s["ret_pct"], 2), "ops": n})
                return res
            vr, va = ventanas(rod), ventanas(ventanas_adr)
            sh = [w["sharpe"] for w in vr]
            r = acc["ret"] if len(acc) else pd.Series(dtype=float)
            gan, per = r[r > 0].sum(), -r[r < 0].sum()
            tot = metricas(eq, str(fechas[0].date()), str(fin_datos.date()))
            out["variantes"][f"{v}|{ejec}"] = {
                "operaciones": int(len(acc)), "ret_medio_neto_pct": round(float(r.mean() * 100), 3) if len(r) else None,
                "mediana_pct": round(float(r.median() * 100), 3) if len(r) else None, "ganadoras_pct": round(float((r > 0).mean() * 100), 1) if len(r) else None,
                "factor_ganancia": round(float(gan / per), 2) if per > 0 else None, "peor_operacion_pct": round(float(r.min() * 100), 2) if len(r) else None,
                "ic95_ret_medio_pct_boot_mes": boot_mes(acc), "periodo_completo": {k: round(x, 2) for k, x in (tot or {}).items()},
                "rodante": {"n_ventanas": len(vr), "sharpe_medio": round(float(np.mean(sh)), 2) if sh else None, "sharpe_sd": round(float(np.std(sh)), 2) if sh else None,
                            "ventanas_positivas_pct": round(float(np.mean([w["ret_pct"] > 0 for w in vr]) * 100), 1) if vr else None,
                            "peor_ventana_pct": min((w["ret_pct"] for w in vr), default=None), "ventanas": vr},
                "ventanas_adr0026": va,
            }
    (D / "RESULTADOS.json").write_text(json.dumps(out, indent=2, default=str))
    print("ok", out["datos_hasta"], out["simbolos"])
    for k, v in out["variantes"].items():
        print(k, v["operaciones"], v["ret_medio_neto_pct"], v["ic95_ret_medio_pct_boot_mes"], v["rodante"]["sharpe_medio"], v["rodante"]["ventanas_positivas_pct"])


if __name__ == "__main__":
    main()
