"""Ejecución de la pata "Cortos" de EXP-014 (eToro demo). NO coloca órdenes:
decide qué hacer y mantiene el estado; el llamador (tarea programada) ejecuta
con el conector eToro y luego registra con `sembrar` / `liquidar`.

Estado: experiments/EXP-014-etoro-multi-estrategia/estado_cortos.json
  {"cash_disponible_usd", "cohorte": null | {"entrada","salida","posiciones":{SYM:{...}}}, "historial":[...]}

Comandos:
  abrir [--hoy FECHA] [--forzar]  -> plan de aperturas (lunes de fijación): vender_corto=[{symbol,monto_usd}]
  sembrar SYM FILL POSITION_ID MONTO  -> registra la apertura real y devuelve el stop inicial (stopLossRate)
  stops [--hoy FECHA]             -> stops trailing 2.5xATR(14) recalculados (solo bajan): patch=[{symbol,positionId,stopLossRate}]
  cerrar [--hoy FECHA]            -> posiciones a cerrar hoy (viernes, o jueves si feriado)
  liquidar SYM RECIBIDO           -> quita la posición y suma RECIBIDO - comisión al efectivo
Reglas: PREREGISTRATION.md sección 2 (stop 2.5xATR sobre el cierre más bajo desde la entrada, solo baja).
"""
from __future__ import annotations

import argparse, datetime as dt, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cortos_semanal import fechas_semana  # noqa: E402
from exp014_senal_cortos import senal_de_hoy  # noqa: E402
import seleccion_cortos as sel  # noqa: E402
from seguimiento_cortos import K_ATR, atr_pct_serie  # noqa: E402

EXP = Path(__file__).resolve().parents[1] / "experiments" / "EXP-014-etoro-multi-estrategia"
ESTADO = EXP / "estado_cortos.json"
STOPS_EXP005 = EXP / "estado_stops_exp005.json"
COMISION_PCT = 0.0015  # eToro demo, ver exp014_ejecutar_exp005.py
N_POS = 3


def cargar() -> dict:
    if ESTADO.exists():
        return json.loads(ESTADO.read_text())
    return {"cash_disponible_usd": 498.25, "capital_inicial_usd": 498.25, "cohorte": None, "historial": []}


def guardar(e: dict) -> None:
    ESTADO.write_text(json.dumps(e, indent=2, ensure_ascii=False) + "\n")


def _hoy(a) -> dt.date:
    return dt.date.fromisoformat(a.hoy) if a.hoy else dt.datetime.now(dt.timezone.utc).date()


def abrir(a) -> dict:
    e, hoy = cargar(), _hoy(a)
    if e["cohorte"]:
        return {"accion": "ninguna", "motivo": f"Hay una cohorte abierta ({e['cohorte']['entrada']}); no se abre otra hasta cerrarla."}
    excluir = set(json.loads(STOPS_EXP005.read_text()).keys()) if STOPS_EXP005.exists() else set()
    excluir |= {s for h in e["historial"][-1:] for s in h.get("simbolos", [])}
    sig = senal_de_hoy(hoy=hoy, cohorte_previa_simbolos=sorted(excluir), forzar=a.forzar)
    out = {"fecha": str(hoy), "senal": sig, "vender_corto": []}
    elegidas = sig["acciones_elegidas"]
    if not elegidas:
        out["accion"] = "ninguna"
        return out
    n = len(elegidas)
    monto = round(e["cash_disponible_usd"] / (n * (1 + COMISION_PCT)), 2)
    out["vender_corto"] = [{"symbol": s, "monto_usd": monto} for s in elegidas]
    out["accion"] = "abrir"
    e["cohorte_pendiente"] = {"fecha": str(hoy), "simbolos": elegidas}
    guardar(e)
    return out


def _datos(simbolos, hoy):
    return sel.descargar(simbolos, hoy.isoformat())


def sembrar(a) -> dict:
    e, hoy = cargar(), _hoy(a)
    d = _datos([a.symbol], hoy)[a.symbol]
    atr = float(atr_pct_serie(d).iloc[-1])
    stop = round(a.fill * (1 + K_ATR * atr / 100), 4)
    if not e["cohorte"]:
        entrada = str(hoy)
        e["cohorte"] = {"entrada": entrada, "salida": str(fechas_semana(hoy - dt.timedelta(days=1))[1]), "posiciones": {}}
    e["cohorte"]["posiciones"][a.symbol] = {"positionId": a.position_id, "fill": a.fill, "monto_usd": a.monto,
                                           "stop": stop, "cierre_minimo": a.fill}
    e["cash_disponible_usd"] = round(e["cash_disponible_usd"] - a.monto * (1 + COMISION_PCT), 2)
    guardar(e)
    return {"symbol": a.symbol, "atr_pct": round(atr, 2), "stopLossRate": stop}


def stops(a) -> dict:
    e, hoy = cargar(), _hoy(a)
    if not e["cohorte"]:
        return {"patch": [], "nota": "sin cohorte abierta"}
    pos = e["cohorte"]["posiciones"]
    datos = _datos(list(pos), hoy)
    patch = []
    for s, p in pos.items():
        d = datos.get(s)
        if d is None or d.index[-1].date() != hoy:
            return {"patch": [], "error": f"{s}: sin cierre de {hoy} (datos hasta {None if d is None else d.index[-1].date()}); no se tocan stops."}
        cierre = float(d["Close"].iloc[-1])
        p["cierre_minimo"] = min(p["cierre_minimo"], cierre)
        nuevo = round(p["cierre_minimo"] * (1 + K_ATR * float(atr_pct_serie(d).iloc[-1]) / 100), 4)
        if nuevo < p["stop"]:  # solo baja
            p["stop"] = nuevo
            patch.append({"symbol": s, "positionId": p["positionId"], "stopLossRate": nuevo})
    guardar(e)
    return {"patch": patch}


def cerrar(a) -> dict:
    e, hoy = cargar(), _hoy(a)
    if not e["cohorte"]:
        return {"cerrar": []}
    if str(hoy) < e["cohorte"]["salida"]:
        return {"cerrar": [], "nota": f"salida prevista {e['cohorte']['salida']}"}
    return {"cerrar": [{"symbol": s, "positionId": p["positionId"]} for s, p in e["cohorte"]["posiciones"].items()]}


def liquidar(a) -> dict:
    e = cargar()
    p = e["cohorte"]["posiciones"].pop(a.symbol)
    e["cash_disponible_usd"] = round(e["cash_disponible_usd"] + a.recibido, 2)  # cierre sin comisión (observado 2026-12-22/23)
    if not e["cohorte"]["posiciones"]:
        e["historial"].append({"entrada": e["cohorte"]["entrada"], "salida": e["cohorte"]["salida"], "simbolos": sorted(set(e.get("_cerradas", []) + [a.symbol])), "cash_final_usd": e["cash_disponible_usd"]})
        e.pop("_cerradas", None)
        e["cohorte"] = None
    else:
        e.setdefault("_cerradas", []).append(a.symbol)
    guardar(e)
    return {"symbol": a.symbol, "cash_disponible_usd": e["cash_disponible_usd"], "cohorte_cerrada": e["cohorte"] is None}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for n in ("abrir", "stops", "cerrar"):
        s = sp.add_parser(n); s.add_argument("--hoy"); s.add_argument("--forzar", action="store_true")
    s = sp.add_parser("sembrar"); s.add_argument("symbol"); s.add_argument("fill", type=float); s.add_argument("position_id", type=int); s.add_argument("monto", type=float); s.add_argument("--hoy")
    s = sp.add_parser("liquidar"); s.add_argument("symbol"); s.add_argument("recibido", type=float)
    a = ap.parse_args()
    print(json.dumps({"abrir": abrir, "sembrar": sembrar, "stops": stops, "cerrar": cerrar, "liquidar": liquidar}[a.cmd](a), indent=2, ensure_ascii=False, default=str))
