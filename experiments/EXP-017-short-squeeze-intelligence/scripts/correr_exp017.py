"""Corrida real de EXP-017 sobre datos reales ya congelados (universo,
FINRA, precios diarios, Massive) — usa exactamente los parámetros
fijados en PREREGISTRATION.md, sin tocar nada después de ver resultados.

    python3 scripts/correr_exp017.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from prl.short_squeeze import exp017  # noqa: E402

INPUTS_DIR = ROOT / "data" / "raw"
SHORT_VOLUME_PATH = ROOT / "data" / "raw_short_exp017" / "finra_short_volume" / "short_volume_consolidado.parquet"
SHORT_INTEREST_PATH = ROOT / "data" / "raw_short_exp017" / "finra_short_interest" / "short_interest_consolidado.parquet"
MASSIVE_DIR = ROOT / "data" / "raw_intradia_exp017"
UNIVERSO_PATH = ROOT / "data" / "universes" / "exp017_microcap.txt"
RUN_DIR = ROOT / "experiments" / "EXP-017-short-squeeze-intelligence" / "data" / "run_real"


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    resultado = exp017.run(
        INPUTS_DIR, SHORT_VOLUME_PATH, SHORT_INTEREST_PATH, MASSIVE_DIR, UNIVERSO_PATH, RUN_DIR,
        discovery_start="2025-02-01", discovery_end="2025-09-30",
        validation_end="2026-03-31", locked_end="2026-11-30",
        paso_dias=5, min_historia=60, horizontes=(5, 10, 20), horizonte_principal=10,
        min_senales_discovery=20, max_frac_ticker=0.20,
        n_particiones_pbo=10, n_boot=10000, n_placebos=1000, seed=0,
    )
    print(json.dumps({k: v for k, v in resultado.items() if k not in ("metricas_locked", "sensibilidad_vecinos", "leave_one_ticker_out")}, indent=2, ensure_ascii=False))
    print("--- metricas_locked ---")
    print(json.dumps(resultado.get("metricas_locked"), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
