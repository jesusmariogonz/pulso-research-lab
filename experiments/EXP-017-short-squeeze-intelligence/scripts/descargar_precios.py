"""Descarga precios diarios (OHLCV) de los 200 símbolos del universo
de EXP-017, reutilizando `prl.data.build.descargar_yahoo` tal cual —
escribe en el mismo `data/raw/<symbol>.parquet` compartido que usa
todo el laboratorio (EXP-004/EXP-011 ya guardan ahí). Secuencial, con
pausa de 1s entre símbolos — mismo criterio que
`construir_universo.py` tras el bloqueo de rate-limit de Yahoo: nunca
en paralelo agresivo contra yfinance.

    python3 scripts/descargar_precios.py
"""

from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from prl.data.build import descargar_yahoo  # noqa: E402

RAW = ROOT / "data" / "raw"
UNIVERSO_EXP017 = ROOT / "data" / "universes" / "exp017_microcap.txt"
MANIFIESTO = ROOT / "experiments" / "EXP-017-short-squeeze-intelligence" / "data" / "precios_manifest.json"
PAUSA_SEGUNDOS = 1.0


def main() -> int:
    simbolos = [s.strip() for s in UNIVERSO_EXP017.read_text().splitlines() if s.strip()]
    RAW.mkdir(parents=True, exist_ok=True)

    resultados: dict[str, dict] = {}
    for i, sym in enumerate(simbolos):
        destino = RAW / f"{sym}.parquet"
        if destino.exists():
            import pandas as pd

            df_existente = pd.read_parquet(destino)
            resultados[sym] = {
                "ya_existia": True,
                "filas": int(len(df_existente)),
                "primera_fecha": str(df_existente.index.min()),
                "ultima_fecha": str(df_existente.index.max()),
            }
            print(f"[{i+1}/{len(simbolos)}] {sym}: ya existía ({len(df_existente)} filas)", flush=True)
            continue

        if i > 0:
            time.sleep(PAUSA_SEGUNDOS)
        try:
            df = descargar_yahoo(sym, inicio="2019-01-01")
        except Exception as e:
            resultados[sym] = {"ya_existia": False, "error": str(e)}
            print(f"[{i+1}/{len(simbolos)}] {sym}: ERROR {e}", flush=True)
            continue

        if df is None or df.empty:
            resultados[sym] = {"ya_existia": False, "filas": 0, "error": "vacío"}
            print(f"[{i+1}/{len(simbolos)}] {sym}: vacío", flush=True)
            continue

        df.to_parquet(destino)
        resultados[sym] = {
            "ya_existia": False,
            "filas": int(len(df)),
            "primera_fecha": str(df.index.min()),
            "ultima_fecha": str(df.index.max()),
        }
        print(f"[{i+1}/{len(simbolos)}] {sym}: {len(df)} filas", flush=True)

    manifiesto = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "universo_n": len(simbolos),
        "n_exitosos": sum(1 for r in resultados.values() if "filas" in r and r["filas"] > 0),
        "resultados": resultados,
    }
    MANIFIESTO.parent.mkdir(parents=True, exist_ok=True)
    MANIFIESTO.write_text(json.dumps(manifiesto, indent=2, ensure_ascii=False, default=str) + "\n")
    print(json.dumps({k: v for k, v in manifiesto.items() if k != "resultados"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
