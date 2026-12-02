"""Métricas de calidad/cobertura de los datos congelados (etapa 1). No imputa nada."""
from __future__ import annotations
import datetime as dt
from collections import defaultdict


def _dates(rows, key="date"):
    return [dt.date.fromisoformat(r[key][:10]) for r in rows]


def calendar_gaps(dates: list[dt.date]) -> list[tuple[str, str]]:
    """Pares (fecha_previa, fecha_siguiente) con más de 1 día de calendario entre ellas; detecta duplicados/desorden."""
    out = []
    for a, b in zip(dates, dates[1:]):
        if (b - a).days != 1:
            out.append((a.isoformat(), b.isoformat()))
    return out


def instrument_map(histories: dict[str, list[dict]]):
    """id->símbolo desde assets/history. Devuelve (mapa, conflictos_id, símbolos_con_varios_ids, ids_sin_símbolo)."""
    id2sym: dict[int, set[str]] = defaultdict(set)
    blank: set[int] = set()
    for rows in histories.values():
        for r in rows:
            for a in r["assets"]:
                if a.get("symbol"):
                    id2sym[a["instrumentId"]].add(a["symbol"])
                else:
                    blank.add(a["instrumentId"])
    conflicts = {i: sorted(s) for i, s in id2sym.items() if len(s) > 1}
    sym2id: dict[str, set[int]] = defaultdict(set)
    for i, ss in id2sym.items():
        for s in ss:
            sym2id[s].add(i)
    multi = {s: sorted(i) for s, i in sym2id.items() if len(i) > 1}
    mapping = {i: sorted(s)[0] for i, s in id2sym.items()}
    return mapping, conflicts, multi, sorted(blank - set(mapping))


def history_report(rows: list[dict]) -> dict:
    d = _dates(rows)
    with_assets = [r for r in rows if r["assets"]]
    sums, blank_share, bad_sum = [], [], 0
    for r in with_assets:
        tot = sum(a["valuePct"] for a in r["assets"]) + r["cashOfTotalEquityPct"]
        sums.append(tot)
        v = sum(a["valuePct"] for a in r["assets"])
        blank_share.append(sum(a["valuePct"] for a in r["assets"] if not a.get("symbol")) / v if v > 0 else 0.0)
        if abs(tot - 1) > 0.05:
            bad_sum += 1
    n_assets = [len(r["assets"]) for r in with_assets]
    return {
        "rows": len(rows), "first": d[0].isoformat(), "last": d[-1].isoformat(),
        "calendar_gaps": calendar_gaps(d),
        "cash_nonnull_days": sum(1 for r in rows if r.get("cashPct") is not None),
        "days_with_assets": len(with_assets),
        "first_asset_day": with_assets[0]["date"][:10] if with_assets else None,
        "asset_day_gaps": calendar_gaps(_dates(with_assets)) if with_assets else [],
        "blank_symbol_weight_mean": sum(blank_share) / len(blank_share) if blank_share else None,
        "blank_symbol_weight_max": max(blank_share) if blank_share else None,
        "weight_plus_cash_min": min(sums) if sums else None, "weight_plus_cash_max": max(sums) if sums else None,
        "days_weight_plus_cash_off_by_gt5pct": bad_sum,
        "n_assets_min": min(n_assets) if n_assets else None, "n_assets_max": max(n_assets) if n_assets else None,
        "distinct_instruments": len({a["instrumentId"] for r in with_assets for a in r["assets"]}),
    }


def gain_report(g: dict) -> dict:
    pts = g["gains"]
    d = _dates(pts)
    vals = [p["gain"] for p in pts]
    comp = 1.0
    for v in vals:
        comp *= 1 + v
    return {
        "points": len(pts), "first": d[0].isoformat(), "last": d[-1].isoformat(),
        "calendar_gaps": calendar_gaps(d), "reported_totalGain": g["totalGain"], "recomputed_compound": comp - 1,
        "min_daily": min(vals), "max_daily": max(vals), "zero_days": sum(1 for v in vals if v == 0),
        "nonfinite": sum(1 for v in vals if v != v),
    }


def live_report(live: dict, mapping: dict[int, str]) -> dict:
    pos = live["positions"]
    ids = [p["positionId"] for p in pos]
    unres = [p for p in pos if p["instrumentId"] not in mapping]
    w = sum(p["investmentPct"] for p in pos)
    return {
        "positions": len(pos), "unique_position_ids": len(set(ids)), "instruments": len({p["instrumentId"] for p in pos}),
        "long": sum(1 for p in pos if p["isBuy"]), "short": sum(1 for p in pos if not p["isBuy"]),
        "leverage_values": sorted({p["leverage"] for p in pos}),
        "open_first": min(p["openTimestamp"] for p in pos)[:10], "open_last": max(p["openTimestamp"] for p in pos)[:10],
        "sum_investmentPct": w,
        "unresolved_positions": len(unres), "unresolved_weight_pct": sum(p["investmentPct"] for p in unres) / w if w else 0,
        "unresolved_ids": sorted({p["instrumentId"] for p in unres}),
    }
