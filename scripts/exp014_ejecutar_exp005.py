"""Decide QUÉ comprar/vender hoy para la pata EXP-005 de EXP-014 -- NO
ejecuta nada en eToro, solo calcula las acciones exactas a partir de la
señal de `exp014_senal_exp005.py` y el efectivo disponible de la pata.

    python scripts/exp014_ejecutar_exp005.py estado_cartera.json

`estado_cartera.json` (lo arma el llamador con datos frescos de
`get-my-positions-and-orders`):
    {
      "cartera_actual": {"SYMBOL": positionId, ...},
      "cash_disponible_usd": 24.77
    }

Salida (JSON a stdout):
    {"fecha", "es_dia_de_rebalanceo", "cobertura_ok", "motivo_si_no_cobertura",
     "vender": [{"symbol", "positionId"}, ...],
     "comprar": [{"symbol", "monto_usd"}, ...]}

`vender` son cierres completos (prepare-close/place-close); `comprar`
son aperturas nuevas (prepare-trade/place-trade, direction="buy",
amount=monto_usd). El llamador es quien ejecuta de verdad y quien
actualiza `estado_capital_exp005.json` y `estado_stops_exp005.json`
después -- este script nunca llama a ningún broker ni toca esos dos
archivos de estado.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exp014_senal_exp005 import senal_de_hoy  # noqa: E402

MONTO_MIN_USD = 10.0  # mínimo de exposición por posición en eToro (minPositionExposure)
COMISION_USD = 1.0  # eToro demo: comisión REAL de acciones largas = $1 por compra (verificado en fills reales el 2026-12-21; la vista previa de prepare-trade muestra ~0.15% pero el cobro es $1)


def ejecutar(cartera_actual: dict[str, int], cash_disponible_usd: float) -> dict:
    senal = senal_de_hoy(list(cartera_actual.keys()))
    resultado = {
        "fecha": senal["fecha"],
        "es_dia_de_rebalanceo": senal["es_dia_de_rebalanceo"],
        "cobertura_ok": senal["cobertura_ok"],
        "motivo_si_no_cobertura": senal["motivo_si_no_cobertura"],
        "vender": [],
        "comprar": [],
    }
    if not senal["cobertura_ok"]:
        return resultado

    resultado["vender"] = [
        {"symbol": s, "positionId": cartera_actual[s]}
        for s in senal["vender_hoy"]
        if s in cartera_actual
    ]

    comprar_hoy = senal["comprar_hoy"]
    if comprar_hoy:
        # Regla vigente desde 2026-12-29 (decisión del usuario): si el efectivo no alcanza
        # para TODAS las señales con >= MONTO_MIN_USD netos cada una (tras la comisión), se
        # compran solo las que sí caben. La estrategia no define un ranking entre señales,
        # así que la selección es pseudoaleatoria y reproducible (hash de fecha+símbolo),
        # no alfabética, para no sesgar hacia las primeras letras.
        n_max = int(cash_disponible_usd // (MONTO_MIN_USD + COMISION_USD))
        if n_max >= 1:
            if len(comprar_hoy) > n_max:
                elegidas = sorted(
                    comprar_hoy,
                    key=lambda s: hashlib.sha256(f"{senal['fecha']}:{s}".encode()).hexdigest(),
                )[:n_max]
                resultado["omitidas_por_efectivo"] = sorted(set(comprar_hoy) - set(elegidas))
                comprar_hoy = sorted(elegidas)
            n = len(comprar_hoy)
            monto_neto = round((cash_disponible_usd - n * COMISION_USD) / n, 2)
            resultado["comprar"] = [{"symbol": s, "monto_usd": monto_neto} for s in comprar_hoy]
        else:
            resultado["motivo_si_no_cobertura"] = (
                f"Hay {len(comprar_hoy)} señales de compra pero el efectivo disponible (${cash_disponible_usd}) "
                f"no alcanza ni para una posición de ${MONTO_MIN_USD} + ${COMISION_USD} de comisión -- no se compra nada hoy."
            )
    return resultado


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python scripts/exp014_ejecutar_exp005.py estado_cartera.json")
    entrada = json.loads(Path(sys.argv[1]).read_text())
    print(json.dumps(
        ejecutar(entrada["cartera_actual"], entrada["cash_disponible_usd"]),
        indent=2, ensure_ascii=False,
    ))
