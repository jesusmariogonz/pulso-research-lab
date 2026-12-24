"""Ejecución de EXP-022 (P-beta/P-gamma, eToro demo). NO coloca órdenes:
calcula el plan del día y mantiene el estado; la tarea programada ejecuta
con el conector eToro y registra con `sembrar` / `liquidar`. Mismo patrón
que scripts/exp014_ejecutar_mezcla.py (ver ese archivo para la lógica
original de la mezcla EXP-008 = P-alfa, que ya corre por separado en
EXP-014 y NO se toca aquí).

Prerrequisito: datos de HOY descargados y procesados en algo_trading_platform
(src.data.download x3 universos, indicators.compute, relative_strength).

  plan --candidato {beta,gamma} --atp RUTA --fecha YYYY-MM-DD
  sembrar CANDIDATO SYM LEG ESTRATEGIA FILL POSITION_ID MONTO STOP
  liquidar CANDIDATO SYM RECIBIDO

P-beta: B=30% C=20% D=50% (capital $753). P-gamma: B=40% C=10% D=50% (capital $753).
Ambos comparten estado_capital.json (EXP-022), con posiciones separadas por
candidato -- el mismo símbolo puede estar abierto a la vez en P-beta Y P-gamma
(son candidatos independientes, no se deduplican entre sí). Sí se deduplican
contra las otras patas de EXP-014 (EXP-005/Cortos/mezcla P-alfa) para no
mezclar contabilidad de una misma acción entre experimentos.
Salidas = mismo motor de producción que la mezcla: stop trailing que solo
sube (cierre - mult*ATR) y señal de salida de la estrategia (B/C: cierre <
stop previo; D: RSI(2)>70 o cierre < SMA5).
"""
from __future__ import annotations

import argparse, json, sys
from pathlib import Path

EXP = Path(__file__).resolve().parents[1] / "experiments" / "EXP-022-near-miss-replication"
ESTADO = EXP / "estado_capital.json"
COMISION = 1.0
MONTO_MIN = 10.0
CAPITAL = 753.0
RISK = {"B_mediano_plazo": 0.02, "C_riesgo_alto": 0.05, "D_mean_reversion_rsi2": 0.02}
PESOS_POR_CANDIDATO = {
    "beta": {"B_mediano_plazo": 0.30, "C_riesgo_alto": 0.20, "D_mean_reversion_rsi2": 0.50},
    "gamma": {"B_mediano_plazo": 0.40, "C_riesgo_alto": 0.10, "D_mean_reversion_rsi2": 0.50},
}


def cargar() -> dict:
    e = json.loads(ESTADO.read_text())
    e.setdefault("posiciones", {"beta": {}, "gamma": {}})
    e.setdefault("cash_por_candidato", {
        c: {leg: round(CAPITAL * w, 2) for leg, w in pesos.items()}
        for c, pesos in PESOS_POR_CANDIDATO.items()
    })
    return e


def guardar(e: dict) -> None:
    ESTADO.write_text(json.dumps(e, indent=2, ensure_ascii=False) + "\n")


def _otros_simbolos_exp014() -> set[str]:
    """Símbolos ya ocupados por OTRAS patas de EXP-014 (EXP-005, Cortos,
    mezcla P-alfa) -- para no mezclar contabilidad de una misma acción
    entre experimentos. NO incluye al otro candidato de EXP-022 (beta y
    gamma pueden compartir símbolo, son candidatos independientes)."""
    exp014 = Path(__file__).resolve().parents[1] / "experiments" / "EXP-014-etoro-multi-estrategia"
    s: set[str] = set()
    for f in ("estado_stops_exp005.json", "estado_mezcla.json"):
        p = exp014 / f
        if p.exists():
            d = json.loads(p.read_text())
            s |= set(d.get("posiciones", d).keys()) if "posiciones" in d else set(d.keys())
    p = exp014 / "estado_cortos.json"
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

    candidato = a.candidato
    pesos = PESOS_POR_CANDIDATO[candidato]
    e = cargar()
    spy = load_universe(symbols=["SPY"])["SPY"]
    ultima = str(spy.iloc[-1]["date"])[:10]
    out = {"candidato": candidato, "fecha": a.fecha, "datos_hasta": ultima, "cerrar": [], "patch_stops": [], "comprar": [], "advertencias": []}
    if ultima != a.fecha:
        out["error"] = f"Datos de algo_trading_platform hasta {ultima}, no {a.fecha}: no se opera con datos viejos."
        return out

    posiciones = e["posiciones"].setdefault(candidato, {})
    capital_leg = {leg: round(CAPITAL * w, 2) for leg, w in pesos.items()}

    # 1) posiciones abiertas de este candidato: trailing + salida
    simbolos_abiertos = list(posiciones)
    uni = load_universe(symbols=simbolos_abiertos) if simbolos_abiertos else {}
    for s, p in posiciones.items():
        df = uni.get(s)
        if df is None:
            out["advertencias"].append(f"{s}: sin datos procesados, no se evalúa")
            continue
        df = (mr_signals(df) if p["leg"] == "D_mean_reversion_rsi2" else SIGNAL_FNS[p["estrategia"]](df)).dropna(subset=["sma_200", "atr_14"]).reset_index(drop=True)
        last = df.iloc[-1]
        nuevo = max(p["stop"], float(last["stop_price"]))
        if float(last["close"]) <= nuevo or int(last["signal"]) == -1:
            out["cerrar"].append({"symbol": s, "positionId": p["positionId"], "razon": "stop" if float(last["close"]) <= nuevo else "señal_salida"})
        elif nuevo > p["stop"]:
            p["stop"] = round(nuevo, 4)
            out["patch_stops"].append({"symbol": s, "positionId": p["positionId"], "stopLossRate": p["stop"]})

    # 2) entradas nuevas por leg
    ocupados = set(posiciones) | _otros_simbolos_exp014()
    cash = dict(e["cash_por_candidato"].setdefault(candidato, dict(capital_leg)))
    candidatas: dict[str, list[dict]] = {"B_mediano_plazo": [], "C_riesgo_alto": [], "D_mean_reversion_rsi2": []}
    for leg, bucket in (("B_mediano_plazo", "mediano_plazo"), ("C_riesgo_alto", "riesgo_alto")):
        for estr in BUCKET_CONFIG[bucket]["strategies"]:
            if leg == "B_mediano_plazo" and estr != "trend_following":
                continue
            if leg == "C_riesgo_alto" and estr != "momentum_breakout":
                continue
            df = today_signals(estr, capital_leg[leg], bucket)
            for _, r in df.iterrows():
                candidatas[leg].append({"symbol": r["symbol"], "estrategia": estr, "entry": float(r["entry_price"]), "stop": float(r["stop_price"]), "rps": float(r["risk_per_share"])})
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from exp014_senal_exp008_mezcla import _senal_d_mean_reversion
    import os
    os.chdir(atp)
    fil, adv = _senal_d_mean_reversion(atp, capital_leg["D_mean_reversion_rsi2"], RISK["D_mean_reversion_rsi2"])
    out["advertencias"] += adv
    for r in fil:
        candidatas["D_mean_reversion_rsi2"].append({"symbol": r["symbol"], "estrategia": "mean_reversion_rsi2", "entry": r["entry_price"], "stop": r["stop_price"], "rps": r["risk_per_share"]})

    for leg, lista in candidatas.items():
        for c in sorted(lista, key=lambda x: x["symbol"]):
            if c["symbol"] in ocupados:
                continue
            monto = min(capital_leg[leg] * RISK[leg] / c["rps"] * c["entry"], cash[leg] - COMISION)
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
    posiciones = e["posiciones"].setdefault(a.candidato, {})
    posiciones[a.symbol] = {"leg": a.leg, "estrategia": a.estrategia, "fill": a.fill, "positionId": a.position_id, "monto_usd": a.monto, "stop": a.stop}
    cash = e["cash_por_candidato"].setdefault(a.candidato, {leg: round(CAPITAL * w, 2) for leg, w in PESOS_POR_CANDIDATO[a.candidato].items()})
    cash[a.leg] = round(cash[a.leg] - a.monto - COMISION, 2)
    guardar(e)
    return {"ok": True, "cash_leg": cash[a.leg]}


def liquidar(a) -> dict:
    e = cargar()
    posiciones = e["posiciones"][a.candidato]
    p = posiciones.pop(a.symbol)
    cash = e["cash_por_candidato"][a.candidato]
    cash[p["leg"]] = round(cash[p["leg"]] + a.recibido, 2)
    guardar(e)
    return {"ok": True, "cash_leg": cash[p["leg"]]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("plan"); s.add_argument("--candidato", required=True, choices=["beta", "gamma"]); s.add_argument("--atp", required=True); s.add_argument("--fecha", required=True)
    s = sp.add_parser("sembrar"); s.add_argument("candidato", choices=["beta", "gamma"]); s.add_argument("symbol"); s.add_argument("leg", choices=list(RISK)); s.add_argument("estrategia"); s.add_argument("fill", type=float); s.add_argument("position_id", type=int); s.add_argument("monto", type=float); s.add_argument("stop", type=float)
    s = sp.add_parser("liquidar"); s.add_argument("candidato", choices=["beta", "gamma"]); s.add_argument("symbol"); s.add_argument("recibido", type=float)
    a = ap.parse_args()
    print(json.dumps({"plan": plan, "sembrar": sembrar, "liquidar": liquidar}[a.cmd](a), indent=2, ensure_ascii=False, default=str))
