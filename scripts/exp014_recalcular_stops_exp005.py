"""Recalcula el stop ATR(14)x2 de las posiciones de EXP-005 en EXP-014
(trailing irreversible — ver PREREGISTRATION.md, regla del 18-dic-2026).

    python scripts/exp014_recalcular_stops_exp005.py precios_actuales.json

`precios_actuales.json`: {"SYMBOL": precio_actual, ...} — el llamador
(la sesion de Claude que corre el trigger) obtiene estos precios de
`get-my-positions-and-orders` contra eToro; este script no llama a
ningun broker ni API externa, solo lee datos locales.

Mecanica (propuesta del usuario, 18-dic-2026): para cada simbolo,
    maximo_precio = max(maximo_precio_previo, precio_actual)
    atr14 = ATR(14) de data/raw/<SYMBOL>.parquet (ultimo dato congelado
            disponible: no es necesariamente el cierre de HOY, es el
            ultimo que trajo la rutina de construccion de datos)
    stop_candidato = maximo_precio - 2 * atr14
    stop_nuevo = max(stop_anterior, stop_candidato)   # nunca retrocede

Persiste el estado en estado_stops_exp005.json (mismo directorio del
experimento) para que una corrida sepa el maximo historico y el stop
vigente sin tener que leerlo de eToro. Si el archivo no existe, hay que
sembrarlo a mano la primera vez (ver LOG.md, 18-dic-2026) con el precio
de entrada y el stop ya aplicado de cada posicion -- este script NUNCA
inventa un stop inicial.

Salida (JSON a stdout): para cada simbolo, stop_anterior, stop_nuevo,
sube (bool), maximo_precio, atr14. El llamador decide si vale la pena
mandar el PATCH a eToro (sube=true) -- este script nunca llama a
execute-write.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from prl.reverse_winners.features import atr  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
ESTADO_PATH = (
    ROOT
    / "experiments"
    / "EXP-014-etoro-multi-estrategia"
    / "estado_stops_exp005.json"
)

MULTIPLICADOR_ATR = 2


def _atr14_de_symbol(symbol: str) -> float:
    df = pd.read_parquet(RAW_DIR / f"{symbol}.parquet")
    serie = atr(df["high"], df["low"], df["close"], 14)
    valor = serie.dropna().iloc[-1]
    return float(valor)


def recalcular(precios_actuales: dict[str, float]) -> dict:
    if not ESTADO_PATH.exists():
        raise SystemExit(
            f"No existe {ESTADO_PATH} -- sembralo a mano con el precio de "
            "entrada y el stop ya aplicado de cada posicion antes de correr "
            "este script (ver LOG.md, 18-dic-2026). Nunca se inventa un "
            "stop inicial aqui."
        )
    estado = json.loads(ESTADO_PATH.read_text())

    resultado = {}
    for symbol, precio_actual in precios_actuales.items():
        if symbol not in estado:
            raise SystemExit(
                f"'{symbol}' no esta en {ESTADO_PATH} -- agregalo a mano "
                "primero (precio de entrada + stop ya aplicado)."
            )
        previo = estado[symbol]
        maximo_precio = max(previo["maximo_precio"], precio_actual)
        atr14 = _atr14_de_symbol(symbol)
        stop_candidato = maximo_precio - MULTIPLICADOR_ATR * atr14
        stop_nuevo = max(previo["stop_actual"], stop_candidato)
        # Umbral de 0.2 centavos: el estado se sembro con stops redondeados
        # a 4 decimales a mano, así que una diferencia menor es ruido de
        # redondeo, no un alza real que valga la pena mandar a eToro.
        sube = stop_nuevo > previo["stop_actual"] + 0.002

        resultado[symbol] = {
            "stop_anterior": round(previo["stop_actual"], 4),
            "stop_nuevo": round(stop_nuevo, 4),
            "sube": sube,
            "maximo_precio": round(maximo_precio, 4),
            "atr14": round(atr14, 4),
        }

        estado[symbol] = {
            "maximo_precio": maximo_precio,
            "stop_actual": stop_nuevo,
            "atr14_usado": atr14,
            "ultima_actualizacion": datetime.now(timezone.utc).isoformat(),
        }

    ESTADO_PATH.write_text(json.dumps(estado, indent=2, ensure_ascii=False) + "\n")
    return resultado


def sembrar(symbol: str, precio_entrada: float) -> dict:
    """Agrega una posición NUEVA al estado, con su stop inicial (2xATR
    desde el precio de entrada real, que ya es el 'máximo precio desde
    la entrada' en el día 0) -- usado por el trigger de compra diaria
    justo después de que `place-trade` confirma el precio real de
    llenado. Nunca pisa una entrada ya existente (eso es
    `recalcular`)."""
    estado = json.loads(ESTADO_PATH.read_text()) if ESTADO_PATH.exists() else {}
    atr14 = _atr14_de_symbol(symbol)
    stop_inicial = precio_entrada - MULTIPLICADOR_ATR * atr14
    estado[symbol] = {
        "maximo_precio": precio_entrada,
        "stop_actual": stop_inicial,
        "atr14_usado": atr14,
        "ultima_actualizacion": datetime.now(timezone.utc).isoformat(),
    }
    ESTADO_PATH.write_text(json.dumps(estado, indent=2, ensure_ascii=False) + "\n")
    return {"symbol": symbol, "stop_inicial": round(stop_inicial, 4), "atr14": round(atr14, 4)}


def eliminar(symbol: str) -> None:
    """Quita una posición YA CERRADA del estado (venta de rebalanceo de
    viernes). No falla si ya no estaba -- es seguro de llamar dos veces."""
    if not ESTADO_PATH.exists():
        return
    estado = json.loads(ESTADO_PATH.read_text())
    estado.pop(symbol, None)
    ESTADO_PATH.write_text(json.dumps(estado, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--sembrar":
        print(json.dumps(sembrar(sys.argv[2], float(sys.argv[3])), indent=2, ensure_ascii=False))
    elif len(sys.argv) == 3 and sys.argv[1] == "--eliminar":
        eliminar(sys.argv[2])
        print(json.dumps({"symbol": sys.argv[2], "eliminado": True}))
    elif len(sys.argv) == 2:
        precios = json.loads(Path(sys.argv[1]).read_text())
        print(json.dumps(recalcular(precios), indent=2, ensure_ascii=False))
    else:
        raise SystemExit(
            "Uso:\n"
            "  python scripts/exp014_recalcular_stops_exp005.py precios_actuales.json\n"
            "  python scripts/exp014_recalcular_stops_exp005.py --sembrar SYMBOL precio_entrada\n"
            "  python scripts/exp014_recalcular_stops_exp005.py --eliminar SYMBOL"
        )
