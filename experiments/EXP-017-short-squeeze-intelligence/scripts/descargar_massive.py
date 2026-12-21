"""Descarga velas de 15 min (Massive) para el universo de 200 símbolos
de EXP-017, reutilizando las funciones puras de `prl.data.intraday`
(EXP-011) tal cual — solo cambia el universo y el destino.

Reanudable: antes de descargar un símbolo, revisa si ya existe su
parquet + su entrada en el manifiesto — si sí, lo salta (no vuelve a
gastar las 13s/página del rate limit en algo ya descargado). Escribe
el manifiesto DESPUÉS DE CADA SÍMBOLO (no solo al final), para no
perder progreso si el proceso se corta a mitad de las ~200 descargas.

    python3 scripts/descargar_massive.py --inicio 2025-02-01 --fin 2026-11-30
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]  # .../pulso-research-lab
sys.path.insert(0, str(ROOT / "src"))

from prl.data.intraday import (  # noqa: E402
    SEGUNDOS_ENTRE_LLAMADAS,
    agregar_a_15min,
    descargar_velas_1min,
)

UNIVERSO_PATH = ROOT / "data" / "universes" / "exp017_microcap.txt"
RAW_INTRADIA = ROOT / "data" / "raw_intradia_exp017"
MANIFIESTO = RAW_INTRADIA / "manifest_intradia_exp017.json"


def _sha256_parquet(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _cargar_manifiesto() -> dict:
    if MANIFIESTO.exists():
        return json.loads(MANIFIESTO.read_text())
    return {"series": {}}


def _guardar_manifiesto(doc: dict) -> None:
    MANIFIESTO.write_text(json.dumps(doc, indent=2, ensure_ascii=False, default=str) + "\n")


def congelar_universo_exp017(fecha_inicio: str, fecha_fin: str) -> dict:
    simbolos = [s.strip() for s in UNIVERSO_PATH.read_text().splitlines() if s.strip()]
    RAW_INTRADIA.mkdir(parents=True, exist_ok=True)

    doc = _cargar_manifiesto()
    doc.setdefault("series", {})
    doc["generado_utc"] = datetime.now(timezone.utc).isoformat()
    doc["fuente"] = "Massive (Polygon.io), tier gratuito Stocks Basic — Minute Aggregates, end-of-day"
    doc["rango_solicitado"] = {"inicio": fecha_inicio, "fin": fecha_fin}
    doc["universo_n"] = len(simbolos)

    for i, symbol in enumerate(simbolos):
        destino = RAW_INTRADIA / f"{symbol}_15min.parquet"
        ya_hecho = symbol in doc["series"] and destino.exists()
        if ya_hecho:
            print(f"[{i+1}/{len(simbolos)}] {symbol}: ya descargado, se salta", flush=True)
            continue

        if i > 0:
            time.sleep(SEGUNDOS_ENTRE_LLAMADAS)

        df_1min, motivo_corte = descargar_velas_1min(symbol, fecha_inicio, fecha_fin)
        df_15min = agregar_a_15min(df_1min)
        df_15min.to_parquet(destino)

        doc["series"][symbol] = {
            "filas_1min": int(len(df_1min)),
            "filas_15min": int(len(df_15min)),
            "primera_fecha": str(df_15min.index.min()) if not df_15min.empty else None,
            "ultima_fecha": str(df_15min.index.max()) if not df_15min.empty else None,
            "motivo_corte": motivo_corte,
            "sha256": _sha256_parquet(destino),
        }
        _guardar_manifiesto(doc)  # progreso persistido tras cada símbolo
        print(
            f"[{i+1}/{len(simbolos)}] {symbol}: {len(df_15min)} velas de 15min"
            + (f" (cortado: {motivo_corte})" if motivo_corte else ""),
            flush=True,
        )

    return doc


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inicio", required=True)
    ap.add_argument("--fin", required=True)
    args = ap.parse_args()
    doc = congelar_universo_exp017(args.inicio, args.fin)
    resumen = {k: v for k, v in doc.items() if k != "series"}
    resumen["n_series_completadas"] = len(doc["series"])
    print(json.dumps(resumen, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
