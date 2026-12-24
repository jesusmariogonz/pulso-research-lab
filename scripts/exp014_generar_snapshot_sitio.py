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
CAPITAL_POR_PATA_MXN = 10000  # tipo de cambio de referencia del experimento: 10,000 MXN por pata = $498.25 (18-dic-2026)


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


def generar(entrada: dict, previo: dict | None = None) -> dict:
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

    def _pata_viva(id_, nombre, descripcion, filas, cash, nota_si_vacia, estado_vacio, direccion=None):
        if not filas:
            base = _pata_sin_ejecutar(id_, nombre, estado_vacio, nota_si_vacia)
            # Sin posiciones, el valor de la pata es su efectivo real (no el capital inicial):
            # si una cohorte ya cerró con ganancia/pérdida, el efectivo lo refleja.
            eq = round(cash, 2)
            base.update({"equityActualUSD": eq, "cash": eq,
                         "retornoPct": round((eq / CAPITAL_POR_PATA_USD - 1) * 100, 2)})
            return base
        inv = round(sum(f["invertido"] for f in filas), 2)
        pn = round(sum(f["pnl"] for f in filas), 2)
        eq = round(cash + inv + pn, 2)
        return {
            "id": id_, "nombre": nombre, "descripcion": descripcion, "estado": "activa",
            "capitalInicialUSD": CAPITAL_POR_PATA_USD, "equityActualUSD": eq,
            "retornoPct": round((eq / CAPITAL_POR_PATA_USD - 1) * 100, 2), "cash": round(cash, 2),
            "invertidoUSD": inv, "pnlNoRealizadoUSD": pn, "comisionesPagadasUSD": None,
            "posicionesAbiertas": len(filas),
            "posiciones": [
                {"symbol": f["symbol"], "nombre": f["nombre"], "units": f["units"], "openRate": f["openRate"],
                 "currentRate": f["currentRate"], "invertido": f["invertido"], "pnl": f["pnl"], "pnlPct": f["pnlPct"],
                 "stopLossRate": f["stopLossRate"], **({"direccion": direccion} if direccion else {})}
                for f in filas
            ],
        }

    pata_cortos = _pata_viva(
        "cortos", "Cortos",
        "Cohorte semanal de 3 ventas en corto (4 filtros mecánicos, peor rendimiento a 126 sesiones vs. SPY). Entra el lunes, sale el viernes al cierre (jueves si es feriado). Stop del lado alcista que solo baja.",
        entrada.get("posiciones_cortos", []), entrada.get("cash_cortos_usd", CAPITAL_POR_PATA_USD),
        "Próxima cohorte se fija el lunes, antes de la apertura.", "esperando_cohorte", direccion="corto",
    )
    pata_exp008 = _pata_viva(
        "exp008", "Mezcla EXP-008",
        "Tres sub-estrategias: B Trend Following 40%, C Momentum Breakout 20%, D Mean Reversion RSI(2) 40%. Entradas y salidas diarias por señal; stops trailing que solo suben.",
        entrada.get("posiciones_mezcla", []), entrada.get("cash_mezcla_usd", CAPITAL_POR_PATA_USD),
        "Sin posiciones abiertas todavía.", "sin_senal",
    )
    n_abiertas = len(posiciones) + pata_cortos["posicionesAbiertas"] + pata_exp008["posicionesAbiertas"]

    equity_total = round(equity_exp005 + pata_cortos["equityActualUSD"] + pata_exp008["equityActualUSD"], 2)
    capital_total = CAPITAL_POR_PATA_USD * 3

    # --- Cifras en pesos y P&L del día (el tipo de cambio es el de referencia del experimento, no el de mercado) ---
    from zoneinfo import ZoneInfo
    fx = CAPITAL_POR_PATA_MXN / CAPITAL_POR_PATA_USD
    hoy_ny = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    hist = [h for h in (previo or {}).get("resumen", {}).get("historial", []) if h["fecha"] != hoy_ny]
    base_dia = hist[-1]["equityUSD"] if hist else capital_total
    hist.append({"fecha": hoy_ny, "equityUSD": equity_total})
    invertido_total = round(sum(pt["invertidoUSD"] for pt in (pata_exp005, pata_cortos, pata_exp008)), 2)
    pnl_total = round(equity_total - capital_total, 2)
    pnl_dia = round(equity_total - base_dia, 2)
    extra = {
        "fxMXNPorUSD": round(fx, 3),
        "equityActualTotalMXN": round(equity_total * fx),
        "capitalInicialTotalMXN": round(capital_total * fx),
        "pnlTotalUSD": pnl_total, "pnlTotalMXN": round(pnl_total * fx),
        "pnlDiaUSD": pnl_dia, "pnlDiaMXN": round(pnl_dia * fx), "cierreAnteriorUSD": round(base_dia, 2),
        "invertidoUSD": invertido_total, "invertidoMXN": round(invertido_total * fx),
        "pnlRealizadoUSD": round(sum(c["pnl_usd"] for c in entrada.get("cerradas", [])), 2),
        "pnlRealizadoMXN": round(sum(c["pnl_usd"] for c in entrada.get("cerradas", [])) * fx),
        "pnlNoRealizadoUSD": round(sum(pt["pnlNoRealizadoUSD"] for pt in (pata_exp005, pata_cortos, pata_exp008)), 2),
        "efectivoUSD": round(equity_total - invertido_total - sum(pt["pnlNoRealizadoUSD"] for pt in (pata_exp005, pata_cortos, pata_exp008)), 2),
        "historial": hist[-60:],
    }

    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "cuenta": "eToro demo",
        "resumen": {
            "capitalInicialTotalUSD": round(capital_total, 2),
            "equityActualTotalUSD": equity_total,
            "retornoTotalPct": round((equity_total / capital_total - 1) * 100, 2),
            "totalAbiertas": n_abiertas,
            "totalCerradas": len(entrada.get("cerradas", [])),
            **extra,
        },
        "patas": [pata_exp005, pata_cortos, pata_exp008],
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Uso: python scripts/exp014_generar_snapshot_sitio.py entrada.json salida.json")
    entrada = json.loads(Path(sys.argv[1]).read_text())
    destino = Path(sys.argv[2])
    previo = json.loads(destino.read_text()) if destino.exists() else None
    salida = generar(entrada, previo)
    Path(sys.argv[2]).write_text(json.dumps(salida, indent=2, ensure_ascii=False) + "\n")
    resumen = salida["resumen"]
    print(f"Escrito: {sys.argv[2]} (equity total ${resumen['equityActualTotalUSD']}, {resumen['retornoTotalPct']}%)")
