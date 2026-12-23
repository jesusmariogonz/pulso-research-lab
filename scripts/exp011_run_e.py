"""Corre EXP-011 candidato E (Adaptive Regime Switching) contra los datos
reales congelados, usando las variantes ganadoras REALES de A-D (ya
corridas, ver runs/EXP-011-intraday-adaptive-trading-engine/{A,B,C,D}/).

    python3 scripts/exp011_run_e.py

Escribe runs/EXP-011-intraday-adaptive-trading-engine/E/<timestamp>/results.json.
Sin LLM: prl.intraday_adaptive.exp011_e.run es código determinístico, ya
revisado y con sus tests pasando.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from prl.intraday_adaptive.exp011_e import run

ROOT = Path(__file__).resolve().parents[1]
DATOS_DIR = ROOT / "data" / "raw_intradia_sesion_regular"
UNIVERSO_PATH = ROOT / "experiments" / "EXP-011-intraday-adaptive-trading-engine" / "data" / "universo.json"
RUNS_DIR = ROOT / "runs" / "EXP-011-intraday-adaptive-trading-engine"


def cargar_universo() -> list[str]:
    d = json.loads(UNIVERSO_PATH.read_text(encoding="utf-8"))
    return d["universo_final_25"]


def cargar_parametros_ganadores() -> dict[str, dict]:
    """Lee el results.json MÁS RECIENTE de cada candidato A-D ya corrido."""
    parametros: dict[str, dict] = {}
    for candidato in ("A", "B", "C", "D"):
        candidato_dir = RUNS_DIR / candidato
        corridas = sorted(candidato_dir.glob("*/results.json"))
        if not corridas:
            raise SystemExit(f"no hay results.json para el candidato {candidato} en {candidato_dir}")
        r = json.loads(corridas[-1].read_text(encoding="utf-8"))
        if r.get("variant_id_ganador") is None or not r.get("parametros_ganador"):
            raise SystemExit(f"candidato {candidato} no tiene variante ganadora (label={r.get('label')}, motivo={r.get('motivo')})")
        p = dict(r["parametros_ganador"])
        p["variant_id"] = r["variant_id_ganador"]
        parametros[candidato] = p
        print(f"{candidato}: variant_id={r['variant_id_ganador']} label_original={r['label']}")
    return parametros


def main(argv: list[str]) -> int:
    universo = cargar_universo()
    parametros_ganadores = cargar_parametros_ganadores()

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = RUNS_DIR / "E" / ts

    resultado = run(
        DATOS_DIR,
        universo,
        "SPY",
        parametros_ganadores,
        discovery_start="2025-02-24",
        discovery_end="2025-10-31",
        validation_end="2026-05-31",
        locked_end="2026-12-11",
        run_dir=run_dir,
        costo_por_lado=0.001,
        n_trials_conservador=625,
        n_placebos=2000,
        seed=0,
        min_operaciones_independientes_regimen=10,
    )
    print(f"label={resultado['label']} mapa_regimen={resultado['mapa_regimen']}")
    print(f"run_dir={run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
