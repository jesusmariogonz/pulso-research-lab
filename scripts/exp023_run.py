"""Corre EXP-023 (Statistical Arbitrage / Pairs Trading) contra los datos
reales congelados (data/raw/).

    python3 scripts/exp023_run.py

Escribe runs/EXP-023-statistical-arbitrage-pairs/<timestamp>/results.json.
Sin LLM: prl.pairs_trading.orchestrator.correr_exp023 es código
determinístico, ya revisado y con sus tests pasando.

Universo: 23 pares candidatos (21 sectoriales de los 7 SPDR + SPY-VOO +
QQQ-XLK). Par de control ("par aleatorio", sin relación económica
declarada): XLP-XLK. Split fijado en PREREGISTRATION.md (Registro de
cambios, 2026-12-24): discovery 2010-09-09->2020-06-10, validation
2020-06-11->2023-09-10, locked-test 2023-09-11->2026-12-11 (ventana común
real de los 11 símbolos del universo).
"""
from __future__ import annotations

import itertools
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from prl.pairs_trading.orchestrator import correr_exp023

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

SECTORES = ["XLE", "XLF", "XLI", "XLK", "XLP", "XLV", "XLY"]
PARES_SECTORIALES = list(itertools.combinations(SECTORES, 2))
PARES_INDICE = [("SPY", "VOO"), ("QQQ", "XLK")]
PARES_CANDIDATOS = PARES_SECTORIALES + PARES_INDICE
assert len(PARES_CANDIDATOS) == 23, len(PARES_CANDIDATOS)

# NB: el orden debe coincidir EXACTAMENTE con el que genera
# itertools.combinations(SECTORES, 2) más abajo (XLK antes que XLP en
# SECTORES) para que la exclusión del par de control del pool de
# placebo (comparación de tuplas) funcione — ver PAR_CONTROL en
# PARES_CANDIDATOS.
PAR_CONTROL = ("XLK", "XLP")

# Split principal, fijado en PREREGISTRATION.md (2026-12-24).
DISCOVERY_START = "2010-09-09"
DISCOVERY_END = "2020-06-10"
VALIDATION_END = "2023-09-10"
LOCKED_END = "2026-12-11"

UNIVERSO = sorted({a for par in PARES_CANDIDATOS for a in par})


def _cargar_precio(simbolo: str) -> pd.Series:
    df = pd.read_parquet(RAW / f"{simbolo}.parquet")
    return df["adj_close"].astype(float)


def _cargar_dtb3() -> pd.Series:
    df = pd.read_parquet(RAW / "DTB3.parquet")
    return df["value"].astype(float)


def main(argv: list[str]) -> int:
    precios = {t: _cargar_precio(t) for t in UNIVERSO}
    precio_spy = precios["SPY"]
    dtb3 = _cargar_dtb3()

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = ROOT / "runs" / "EXP-023-statistical-arbitrage-pairs" / ts

    resultado = correr_exp023(
        precios=precios,
        dtb3=dtb3,
        precio_spy=precio_spy,
        pares_candidatos=PARES_CANDIDATOS,
        par_control=PAR_CONTROL,
        discovery_start=DISCOVERY_START,
        discovery_end=DISCOVERY_END,
        validation_end=VALIDATION_END,
        locked_end=LOCKED_END,
        costo_por_lado=0.001,
        run_dir=run_dir,
    )

    print(f"label_global={resultado['label_global']}")
    print(f"sobrevivientes={resultado.get('sobrevivientes')}")
    print(f"n_trials={resultado.get('n_trials')}")
    print(f"mejor_par_id={resultado.get('mejor_par_id')}")
    print(f"run_dir={run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
