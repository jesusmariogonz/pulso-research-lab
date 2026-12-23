"""Corre EXP-011 (candidatos A-D) contra los datos reales congelados y
filtrados a sesión regular (data/raw_intradia_sesion_regular/).

    python3 scripts/exp011_run.py A
    python3 scripts/exp011_run.py B
    python3 scripts/exp011_run.py C
    python3 scripts/exp011_run.py D

Escribe runs/EXP-011-intraday-adaptive-trading-engine/<candidato>/<timestamp>/results.json.
Sin LLM: prl.intraday_adaptive.orchestrator.correr_candidato es código
determinístico, ya revisado y con sus tests pasando.

Fechas de split fijadas en PREREGISTRATION.md (Registro de cambios,
2026-12-23): discovery 2025-02-24->2025-10-31, validation 2025-11-01->
2026-05-31, locked-test 2026-06-01->2026-12-11.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from prl.intraday_adaptive.orchestrator import correr_candidato

ROOT = Path(__file__).resolve().parents[1]
DATOS_DIR = ROOT / "data" / "raw_intradia_sesion_regular"
UNIVERSO_PATH = ROOT / "experiments" / "EXP-011-intraday-adaptive-trading-engine" / "data" / "universo.json"


def cargar_universo() -> list[str]:
    d = json.loads(UNIVERSO_PATH.read_text(encoding="utf-8"))
    return d["universo_final_25"]


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in {"A", "B", "C", "D"}:
        print("uso: python3 scripts/exp011_run.py <A|B|C|D>")
        return 2
    candidato = argv[0]
    universo = cargar_universo()

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = ROOT / "runs" / "EXP-011-intraday-adaptive-trading-engine" / candidato / ts

    resultado = correr_candidato(
        candidato,
        DATOS_DIR,
        universo,
        "SPY",
        discovery_start="2025-02-24",
        discovery_end="2025-10-31",
        validation_end="2026-05-31",
        locked_end="2026-12-11",
        run_dir=run_dir,
        costo_por_lado=0.001,
        min_senales_discovery=30,
        n_placebos=2000,
        seed=0,
    )
    print(f"candidato={candidato} label={resultado['label']} variant_id_ganador={resultado.get('variant_id_ganador')}")
    print(f"run_dir={run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
