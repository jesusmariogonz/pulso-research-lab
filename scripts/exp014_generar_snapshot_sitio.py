"""Regenera el snapshot público de EXP-014 que consume jesus-site
(lib/trading/exp014-snapshot.json, componente Exp014Panel.js). Se
corre en apertura y en cierre de mercado -- ver PREREGISTRATION.md.

    python scripts/exp014_generar_snapshot_sitio.py entrada.json salida.json

`entrada.json` (lo arma el llamador con datos frescos de
`get-my-positions-and-orders` + los ledgers locales):
    {
      "posiciones_exp005": [
        {"symbol", "nombre", "units", "openRate", "currentRate",
         "invertido", "pnl", "pnlPct", "stopLossRate"}, ...
      ],
      "cash_exp005_usd": 24.77
    }

Cortos y la mezcla EXP-008 siguen sin ejecución real (ver LOG.md,
18-dic-2026) -- este script les pone el mismo bloque "esperando/sin
señal" que ya estaba publicado a mano, con su capital intacto, hasta
que se construya su propia ejecución. Cuando eso exista, este script
hay que actualizarlo para que también reciba sus posiciones reales.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

CAPITAL_POR_PATA_USD = 498.25


def _pata_sin_ejecutar(nombre: str, descripcion: str, estado: str, nota_estado: str) -> dict:
    return {
        "id": nombre,
        "nombre": descripcion,
        "descripcion": descripcion,
        "estado": estado,
        "notaEstado": nota_estado,
        "capitalInicialUSD": CAPITAL_POR_PATA_USD,
        "equityActualUSD": CAPITAL_POR_PATA_USD,
        "retornoPct": 0,
        "cash": CAPITAL_POR_PATA_USD,
        "invertidoUSD": 0,
        "pnlNoRealizadoUSD": 0,
        "comisionesPagadasUSD": 0,
        "posicionesAbiertas": 0,
        "posiciones": [],
    }


def generar(entrada: dict) -> dict:
    posiciones = entrada["posiciones_exp005"]
    cash = entrada["cash_exp005_usd"]
    invertido = round(sum(p["invertido"] for p in posiciones), 2)
    pnl = round(sum(p["pnl"] for p in posiciones), 2)
    equity_exp005 = round(cash + invertido + pnl, 2)

    pata_exp005 = {
        "id": "exp005",
        "nombre": "EXP-005 — Reverse Winners",
        "descripcion": (
            "Cartera diaria: compra al cierre con todo el efectivo disponible repartido entre las "
            "señales del día; recálculo y venta de lo que ya no califica cada viernes al cierre. "
            "Stop ATR(14)×2 que nunca retrocede, recalculado 3 veces al día."
        ),
        "estado": "activa",
        "capitalInicialUSD": CAPITAL_POR_PATA_USD,
        "equityActualUSD": equity_exp005,
        "retornoPct": round((equity_exp005 / CAPITAL_POR_PATA_USD - 1) * 100, 2),
        "cash": round(cash, 2),
        "invertidoUSD": invertido,
        "pnlNoRealizadoUSD": pnl,
        "comisionesPagadasUSD": None,
        "posicionesAbiertas": len(posiciones),
        "posiciones": [
            {
                "symbol": p["symbol"],
                "nombre": p["nombre"],
                "units": p["units"],
                "openRate": p["openRate"],
                "currentRate": p["currentRate"],
                "invertido": p["invertido"],
                "pnl": p["pnl"],
                "pnlPct": p["pnlPct"],
                "stopLossRate": p["stopLossRate"],
            }
            for p in posiciones
        ],
    }

    pata_cortos = _pata_sin_ejecutar(
        "cortos", "Cortos", "esperando_cohorte",
        "Próxima cohorte se fija el lunes, antes de la apertura. Ejecución real todavía no construida.",
    )
    pata_exp008 = _pata_sin_ejecutar(
        "exp008", "Mezcla EXP-008", "sin_senal",
        "Ejecución real todavía no construida (falta el seguimiento de salidas de B/C/D).",
    )

    equity_total = round(equity_exp005 + pata_cortos["equityActualUSD"] + pata_exp008["equityActualUSD"], 2)
    capital_total = CAPITAL_POR_PATA_USD * 3

    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "cuenta": "eToro demo",
        "resumen": {
            "capitalInicialTotalUSD": round(capital_total, 2),
            "equityActualTotalUSD": equity_total,
            "retornoTotalPct": round((equity_total / capital_total - 1) * 100, 2),
            "totalAbiertas": len(posiciones),
            "totalCerradas": 0,
        },
        "patas": [pata_exp005, pata_cortos, pata_exp008],
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Uso: python scripts/exp014_generar_snapshot_sitio.py entrada.json salida.json")
    entrada = json.loads(Path(sys.argv[1]).read_text())
    salida = generar(entrada)
    Path(sys.argv[2]).write_text(json.dumps(salida, indent=2, ensure_ascii=False) + "\n")
    resumen = salida["resumen"]
    print(f"Escrito: {sys.argv[2]} (equity total ${resumen['equityActualTotalUSD']}, {resumen['retornoTotalPct']}%)")
