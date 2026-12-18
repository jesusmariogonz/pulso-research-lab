"""Resumen semanal de EXP-014 (cuenta demo de eToro) para jesus-site.

Solo cifras: la narrativa (qué movió al mercado, notas por activo) la agrega
la rutina del viernes con fuentes en `mercado` y `notas_activos`; este script
nunca inventa causas.

    python3 scripts/exp014_resumen_semanal.py --fin 2026-12-18 \
        --snapshot /home/user/jesus-site/lib/trading/exp014-snapshot.json \
        --salida-dir /home/user/jesus-site/lib/resumen-semanal

Referencia de inicio de semana: el resumen etoro de la semana anterior (si
existe en --salida-dir); si no hay, se usa el costo de entrada de cada
posición (primera semana: P&L desde la apertura). Después de escribir el
archivo nuevo borra los resumenes anteriores (solo se conserva el último).
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path


def _dias_semana(fin: str) -> tuple[str, list[str]]:
    f = datetime.strptime(fin, "%Y-%m-%d")
    lunes = f - timedelta(days=f.weekday())
    return lunes.strftime("%Y-%m-%d"), [(lunes + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(f.weekday() + 1)]


def _mercado(fin: str) -> list[dict]:
    """Cambio diario de SPY/QQQ/IWM/GLD de la semana (yfinance). Si falla, []."""
    try:
        import yfinance as yf
        inicio, dias = _dias_semana(fin)
        ini = (datetime.strptime(inicio, "%Y-%m-%d") - timedelta(days=5)).strftime("%Y-%m-%d")
        fin_excl = (datetime.strptime(fin, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
        cierres = {}
        for t in ("SPY", "QQQ", "IWM", "GLD"):
            df = yf.download(t, start=ini, end=fin_excl, progress=False, auto_adjust=False)
            c = df["Close"]
            c = c.iloc[:, 0] if hasattr(c, "columns") else c
            cierres[t] = c.dropna()
        out = []
        for d in dias:
            fila = {"fecha": d, "texto": ""}
            ok = False
            for t in cierres:
                s = cierres[t]
                idx = [i for i, x in enumerate(s.index) if x.strftime("%Y-%m-%d") == d]
                if idx and idx[0] > 0:
                    i = idx[0]
                    fila[f"{t.lower()}_pct"] = round((float(s.iloc[i]) / float(s.iloc[i - 1]) - 1) * 100, 2)
                    ok = True
            if ok:
                out.append(fila)
        return out
    except Exception as e:  # noqa: BLE001
        print(f"AVISO: sin datos de mercado ({e})")
        return []


def generar(snapshot: dict, fin: str, previo: dict | None) -> dict:
    inicio, _ = _dias_semana(fin)
    ref_pata = {p["id"]: p for p in (previo or {}).get("patas", [])}
    ref_total = (previo or {}).get("resumen", {}).get("equity_fin_usd")
    patas = []
    for p in snapshot["patas"]:
        ref = ref_pata.get(p["id"])
        eq_ini = ref["equity_usd"] if ref else p["capitalInicialUSD"]
        ref_pos = {x["symbol"]: x for x in (ref or {}).get("posiciones", [])}
        pos = []
        for x in p["posiciones"]:
            prev = ref_pos.get(x["symbol"])
            pnl_ini = prev["pnl_usd"] if prev else 0.0
            dist = None
            if x.get("stopLossRate") and x.get("currentRate"):
                dist = round((x["currentRate"] / x["stopLossRate"] - 1) * 100, 2)
            pos.append({
                "symbol": x["symbol"],
                "nombre": x["nombre"],
                "invertido_usd": x["invertido"],
                "precio_entrada": x["openRate"],
                "precio_actual": x["currentRate"],
                "pnl_usd": x["pnl"],
                "pnl_pct": x["pnlPct"],
                "pnl_semana_usd": round(x["pnl"] - pnl_ini, 2),
                "stop": x.get("stopLossRate"),
                "distancia_stop_pct": dist,
                "nueva_esta_semana": prev is None and ref is not None,
            })
        vendidas = sorted(set(ref_pos) - {x["symbol"] for x in p["posiciones"]})
        patas.append({
            "id": p["id"],
            "nombre": p["nombre"],
            "estado": p["estado"],
            "nota_estado": p.get("notaEstado"),
            "equity_inicio_semana_usd": round(eq_ini, 2),
            "equity_usd": p["equityActualUSD"],
            "pnl_semana_usd": round(p["equityActualUSD"] - eq_ini, 2),
            "pnl_semana_pct": round((p["equityActualUSD"] / eq_ini - 1) * 100, 2) if eq_ini else None,
            "retorno_desde_inicio_pct": p["retornoPct"],
            "cash_usd": p["cash"],
            "invertido_usd": p["invertidoUSD"],
            "posiciones": sorted(pos, key=lambda z: z["pnl_semana_usd"]),
            "cerradas_o_ausentes_vs_semana_previa": vendidas,
        })
    r = snapshot["resumen"]
    eq_ini_total = ref_total if ref_total is not None else r["capitalInicialTotalUSD"]
    return {
        "formato": "etoro",
        "generado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "semana": {"inicio": inicio, "fin": fin},
        "cuenta": snapshot.get("cuenta", "eToro demo"),
        "base_semana": "semana previa" if previo else "costo de entrada (primera semana de EXP-014)",
        "snapshot_generado": snapshot["generatedAt"],
        "resumen": {
            "capital_inicial_usd": r["capitalInicialTotalUSD"],
            "equity_inicio_semana_usd": round(eq_ini_total, 2),
            "equity_fin_usd": r["equityActualTotalUSD"],
            "pnl_semana_usd": round(r["equityActualTotalUSD"] - eq_ini_total, 2),
            "pnl_semana_pct": round((r["equityActualTotalUSD"] / eq_ini_total - 1) * 100, 2),
            "retorno_desde_inicio_pct": r["retornoTotalPct"],
            "posiciones_abiertas": r["totalAbiertas"],
            "posiciones_cerradas": r["totalCerradas"],
        },
        "patas": patas,
        "mercado": {"dias": _mercado(fin), "narrativa": [], "fuentes": []},
        "notas_activos": {},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fin", required=True)
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--salida-dir", required=True)
    a = ap.parse_args()
    d = Path(a.salida_dir)
    d.mkdir(parents=True, exist_ok=True)
    previo = None
    for f in sorted(d.glob("*.json"), reverse=True):
        if f.stem >= a.fin:
            continue
        try:
            j = json.loads(f.read_text())
        except Exception:  # noqa: BLE001
            continue
        if j.get("formato") == "etoro":
            previo = j
            break
    out = generar(json.loads(Path(a.snapshot).read_text()), a.fin, previo)
    destino = d / f"{a.fin}.json"
    destino.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    for f in d.glob("*.json"):
        if f != destino:
            f.unlink()
    print(f"escrito {destino}")


if __name__ == "__main__":
    main()
