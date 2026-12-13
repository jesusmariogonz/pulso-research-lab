"""Construye y congela el universo de 25 instrumentos de EXP-011, según
la regla fijada en PREREGISTRATION.md ANTES de ver este resultado:

5 ETFs fijos (SPY, QQQ, IWM, TQQQ, GLD) + Top 20 por volumen en dólares
promedio (cierre × volumen) de los últimos 60 días hábiles disponibles,
dentro del universo de 1,502 símbolos ya construido para EXP-004
(`data/universes/sp1500_short_pressure.txt`).

Usa los precios diarios YA congelados en `data/raw/<symbol>.parquet`
(no requiere datos intradía). Escribe el resultado, con la fecha de
corte real y los símbolos sin datos suficientes, en
`experiments/EXP-011-intraday-adaptive-trading-engine/data/universo.json`.

    python3 -m experiments...  # no es un módulo del paquete prl,
    se corre directo como script:
    python3 scripts/construir_universo.py   (desde la raíz del repo)
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]  # .../pulso-research-lab
UNIVERSO_SP1500 = ROOT / "data" / "universes" / "sp1500_short_pressure.txt"
RAW = ROOT / "data" / "raw"
ETFS_FIJOS = ["SPY", "QQQ", "IWM", "TQQQ", "GLD"]
VENTANA_SESIONES = 60
TOP_N = 20
DESTINO = Path(__file__).resolve().parents[1] / "data" / "universo.json"


def construir() -> dict:
    simbolos = [s.strip() for s in UNIVERSO_SP1500.read_text().splitlines() if s.strip()]
    resultados: list[tuple[str, float, str]] = []
    faltantes: list[str] = []

    for sym in simbolos:
        f = RAW / f"{sym}.parquet"
        if not f.exists():
            faltantes.append(sym)
            continue
        try:
            df = pd.read_parquet(f)
        except Exception:
            faltantes.append(sym)
            continue
        if "close" not in df.columns or "volume" not in df.columns or len(df) < VENTANA_SESIONES:
            faltantes.append(sym)
            continue
        tail = df.tail(VENTANA_SESIONES)
        dollar_vol = float((tail["close"] * tail["volume"]).mean())
        if pd.notna(dollar_vol):
            resultados.append((sym, dollar_vol, str(df.index[-1].date())))

    resultados.sort(key=lambda x: -x[1])
    top20 = resultados[:TOP_N]
    fecha_corte = max(r[2] for r in top20) if top20 else None

    return {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "regla": (
            f"5 ETFs fijos + Top {TOP_N} por volumen en dólares promedio "
            f"(cierre × volumen) de las últimas {VENTANA_SESIONES} sesiones "
            "disponibles en data/raw, dentro del universo de EXP-004 "
            "(sp1500_short_pressure.txt). Fijada en PREREGISTRATION.md "
            "antes de calcular este resultado."
        ),
        "fecha_corte": fecha_corte,
        "etfs_fijos": ETFS_FIJOS,
        "top_20_acciones": [
            {"symbol": sym, "volumen_dolares_promedio_60s": dv, "ultimo_dato": last}
            for sym, dv, last in top20
        ],
        "universo_final_25": ETFS_FIJOS + [r[0] for r in top20],
        "candidatos_evaluados": len(resultados),
        "candidatos_sin_datos_suficientes": len(faltantes),
        "simbolos_sin_datos_suficientes_muestra": faltantes[:20],
    }


if __name__ == "__main__":
    resultado = construir()
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Universo congelado en {DESTINO}")
    print(f"Fecha de corte: {resultado['fecha_corte']}")
    print(f"Universo final (25): {resultado['universo_final_25']}")
