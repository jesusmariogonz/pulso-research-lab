"""Corre EXP-021 (Overnight Alpha Engine) contra los datos reales
congelados (data/raw/).

    python3 scripts/exp021_run.py

Escribe runs/EXP-021-overnight-alpha-engine/<timestamp>/results.json.
Sin LLM: prl.overnight_alpha.orchestrator.run es código determinístico,
ya revisado y con sus tests pasando (mismo precedente que
scripts/exp013_run.py: infraestructura de datos/E-S escrita
directamente, no por el ciclo DeepSeek-TDD).

Fechas de split fijadas en PREREGISTRATION.md (Registro de cambios,
2026-12-24): discovery 2019-01-02->2023-10-31, validation
2023-11-01->2025-05-30, locked-test 2025-06-02->2026-12-23 (ventana del
universo S&P1500 reutilizado de EXP-004, 1,486/1,502 símbolos con
datos, calendario maestro = índice de SPY).
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from prl.overnight_alpha.orchestrator import run

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
UNIVERSO_PATH = ROOT / "data" / "universes" / "sp1500_short_pressure.txt"

DISCOVERY_START = "2019-01-02"
DISCOVERY_END = "2023-10-31"
VALIDATION_END = "2025-05-30"
LOCKED_END = "2026-12-23"


def _cargar_universo() -> list[str]:
    return [l.strip() for l in UNIVERSO_PATH.read_text(encoding="utf-8").splitlines() if l.strip()]


def _cargar_precio_crudo(simbolo: str) -> pd.DataFrame | None:
    ruta = RAW / f"{simbolo}.parquet"
    if not ruta.exists():
        return None
    df = pd.read_parquet(ruta)
    columnas_necesarias = {"open", "high", "low", "close", "adj_close", "volume"}
    if not columnas_necesarias.issubset(df.columns):
        return None
    return df


def main(argv: list[str]) -> int:
    universo = _cargar_universo()

    spy = _cargar_precio_crudo("SPY")
    if spy is None:
        print("ERROR: SPY sin datos en data/raw/SPY.parquet, no se puede correr EXP-021")
        return 2

    precios: dict[str, pd.DataFrame] = {}
    omitidos: list[str] = []
    for simbolo in universo:
        df = _cargar_precio_crudo(simbolo)
        if df is None:
            omitidos.append(simbolo)
            continue
        precios[simbolo] = df

    print(f"universo={len(universo)} con_datos={len(precios)} omitidos={len(omitidos)}")

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = ROOT / "runs" / "EXP-021-overnight-alpha-engine" / ts

    resultado = run(
        precios=precios,
        spy=spy,
        run_dir=run_dir,
        discovery_start=DISCOVERY_START,
        discovery_end=DISCOVERY_END,
        validation_end=VALIDATION_END,
        locked_end=LOCKED_END,
        min_historia=252,
        costo_por_lado=0.001,
        n_trials_dsr=16,
        tamano_bloque_bootstrap=10,
        n_replicas_bootstrap=10000,
        n_placebos=1000,
        seed=0,
    )

    # Nota de símbolos sin archivo, agregada al results.json ya escrito
    # por orchestrator.run() (ver IMPLEMENTATION_SPEC.md: orchestrator no
    # conoce archivos, el llamador agrega esta nota por fuera).
    resultado.setdefault("notes", [])
    if omitidos:
        resultado["notes"].append(
            f"{len(omitidos)} símbolos del universo sin archivo de datos, omitidos: "
            + ", ".join(sorted(omitidos))
        )
    resultado["n_simbolos_universo"] = len(universo)
    resultado["n_simbolos_con_datos"] = len(precios)

    import json

    (run_dir / "results.json").write_text(
        json.dumps(resultado, indent=2, ensure_ascii=False, default=str), encoding="utf-8"
    )

    print(f"label={resultado['label']} motivo={resultado['motivo']} variant_id_ganador={resultado['variant_id_ganador']}")
    print(f"dsr={resultado['dsr']} placebo_distingue={resultado['placebo'].get('placebo_distingue')}")
    print(f"run_dir={run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
