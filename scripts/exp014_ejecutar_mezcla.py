"""Ejecución de la pata "mezcla EXP-008" de EXP-014 (eToro demo). NO coloca
órdenes: calcula el plan del día y mantiene el estado; la tarea programada
ejecuta con el conector eToro y registra con `sembrar` / `liquidar`.

Prerrequisito: datos de HOY descargados y procesados en algo_trading_platform
(src.data.download x3 universos, indicators.compute, relative_strength).

  plan --atp RUTA --fecha YYYY-MM-DD   -> {"cerrar":[...], "patch_stops":[...], "comprar":[...], "advertencias":[...]}
  sembrar SYM LEG ESTRATEGIA FILL POSITION_ID MONTO STOP   -> registra la compra real
  liquidar SYM RECIBIDO                                    -> quita la posición, suma RECIBIDO - comisión al efectivo de su leg

Pesos 40/20/40 (B mediano_plazo / C riesgo_alto / D mean_reversion), capital 498.25.
Salidas = las del motor de producción: stop trailing que solo sube (cierre - mult*ATR) y
señal de salida de la estrategia (B/C: cierre < stop previo; D: RSI(2)>70 o cierre < SMA5).
Posiciones de EXP-005 y de Cortos se excluyen para no mezclar la contabilidad de una misma acción.
"""
from __future__ import annotations

import argparse, json, sys
from pathlib import Path

import pandas as pd

EXP = Path(__file__).resolve().parents[1] / "experiments" / "EXP-014-etoro-multi-estrategia"
ESTADO = EXP / "estado_mezcla.json"
COMISION = 1.0  # acciones largas: $1 REAL por compra (fills del 2026-12-21)
MONTO_MIN = 10.0
CAPITAL = 498.25
PESOS = {"B": 0.40, "C": 0.20, "D": 0.40}
RISK = {"B": 0.02, "C": 0.05, "D": 0.02}


def cargar() -> dict:
    if ESTADO.exists():
        return json.loads(ESTADO.read_text())
    return {"cash": {k: round(CAPITAL * w, 2) for k, w in PESOS.items()}, "capital_leg": {k: round(CAPITAL * w, 2) for k, w in PESOS.items()}, "posiciones": {}}


def guardar(e: dict) -> None:
    ESTADO.write_text(json.dumps(e, indent=2, ensure_ascii=False) + "\n")


def _otros_simbolos() -> set[str]:
    s: set[str] = set()
    for f in ("estado_stops_exp005.json",):
        p = EXP / f
        if p.exists():
            s |= set(json.loads(p.read_text()).keys())
    p = EXP / "estado_cortos.json"
    if p.exists():
        c = json.loads(p.read_text()).get("cohorte")
        if c:
            s |= set(c["posiciones"])
    return s


def plan(a) -> dict:
    atp = Path(a.atp).resolve()
    sys.path.insert(0, str(atp))
    from src.backtesting.run import load_universe
    from src.paper_trading.engine import SIGNAL_FNS
    from src.strategies.mean_reversion_rsi2 import generate_signals as mr_signals
    from src.screening.daily_signals import BUCKET_CONFIG, today_signals

    e = cargar()
    spy = load_universe(symbols=["SPY"])["SPY"]
    ultima = str(spy.iloc[-1]["date"])[:10]
    out = {"fecha": a.fecha, "datos_hasta": ultima, "cerrar": [], "patch_stops": [], "comprar": [], "advertencias": []}
    if ultima != a.fecha:
        out["error"] = f"Datos de algo_trading_platform hasta {ultima}, no {a.fecha}: no se opera con datos viejos."
        return out

    # 1) posiciones abiertas: trailing + salida
    simbolos_abiertos = list(e["posiciones"])
    uni = load_universe(symbols=simbolos_abiertos) if simbolos_abiertos else {}
    for s, p in e["posiciones"].items():
        df = uni.get(s)
        if df is None:
            out["advertencias"].append(f"{s}: sin datos procesados, no se evalúa")
            continue
        df = (mr_signals(df) if p["leg"] == "D" else SIGNAL_FNS[p["estrategia"]](df)).dropna(subset=["sma_200", "atr_14"]).reset_index(drop=True)
        last = df.iloc[-1]
        nuevo = max(p["stop"], float(last["stop_price"]))
        if float(last["close"]) <= nuevo or int(last["signal"]) == -1:
            out["cerrar"].append({"symbol": s, "positionId": p["positionId"], "razon": "stop" if float(last["close"]) <= nuevo else "señal_salida"})
        elif nuevo > p["stop"]:
            p["stop"] = round(nuevo, 4)
            out["patch_stops"].append({"symbol": s, "positionId": p["positionId"], "stopLossRate": p["stop"]})

    # 2) entradas nuevas por leg
    ocupados = set(e["posiciones"]) | _otros_simbolos()
    cash = dict(e["cash"])
    candidatas: dict[str, list[dict]] = {"B": [], "C": [], "D": []}
    for leg, bucket in (("B", "mediano_plazo"), ("C", "riesgo_alto")):
        for estr in BUCKET_CONFIG[bucket]["strategies"]:
            if leg == "B" and estr != "trend_following":
                continue  # B = Trend Following; C = Momentum Breakout (pre-registro sección 3)
            if leg == "C" and estr != "momentum_breakout":
                continue
            df = today_signals(estr, e["capital_leg"][leg], bucket)
            for _, r in df.iterrows():
                candidatas[leg].append({"symbol": r["symbol"], "estrategia": estr, "entry": float(r["entry_price"]), "stop": float(r["stop_price"]), "rps": float(r["risk_per_share"])})
    # D
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from exp014_senal_exp008_mezcla import _senal_d_mean_reversion
    import os
    os.chdir(atp)
    fil, adv = _senal_d_mean_reversion(atp, e["capital_leg"]["D"], RISK["D"])
    out["advertencias"] += adv
    for r in fil:
        candidatas["D"].append({"symbol": r["symbol"], "estrategia": "mean_reversion_rsi2", "entry": r["entry_price"], "stop": r["stop_price"], "rps": r["risk_per_share"]})

    for leg, lista in candidatas.items():
        for c in sorted(lista, key=lambda x: x["symbol"]):
            if c["symbol"] in ocupados:
                continue
            monto = min(e["capital_leg"][leg] * RISK[leg] / c["rps"] * c["entry"], cash[leg] - COMISION)
            if monto < MONTO_MIN:
                out["advertencias"].append(f"{leg} {c['symbol']}: efectivo del leg insuficiente (${cash[leg]:.2f}), se omite")
                continue
            monto = round(monto, 2)
            cash[leg] = round(cash[leg] - monto - COMISION, 2)
            ocupados.add(c["symbol"])
            out["comprar"].append({"symbol": c["symbol"], "leg": leg, "estrategia": c["estrategia"], "monto_usd": monto, "stop_inicial_ref": round(c["stop"], 4), "entry_ref": round(c["entry"], 4)})
    guardar(e)  # persiste los stops subidos (no toca cash)
    return out


def sembrar(a) -> dict:
    e = cargar()
    e["posiciones"][a.symbol] = {"leg": a.leg, "estrategia": a.estrategia, "fill": a.fill, "positionId": a.position_id, "monto_usd": a.monto, "stop": a.stop}
    e["cash"][a.leg] = round(e["cash"][a.leg] - a.monto - COMISION, 2)
    guardar(e)
    return {"ok": True, "cash_leg": e["cash"][a.leg]}


def liquidar(a) -> dict:
    e = cargar()
    p = e["posiciones"].pop(a.symbol)
    e["cash"][p["leg"]] = round(e["cash"][p["leg"]] + a.recibido, 2)  # cierre sin comisión (observado 2026-12-22/23)
    guardar(e)
    return {"ok": True, "cash_leg": e["cash"][p["leg"]]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("plan"); s.add_argument("--atp", required=True); s.add_argument("--fecha", required=True)
    s = sp.add_parser("sembrar"); s.add_argument("symbol"); s.add_argument("leg", choices=list(PESOS)); s.add_argument("estrategia"); s.add_argument("fill", type=float); s.add_argument("position_id", type=int); s.add_argument("monto", type=float); s.add_argument("stop", type=float)
    s = sp.add_parser("liquidar"); s.add_argument("symbol"); s.add_argument("recibido", type=float)
    a = ap.parse_args()
    print(json.dumps({"plan": plan, "sembrar": sembrar, "liquidar": liquidar}[a.cmd](a), indent=2, ensure_ascii=False, default=str))
