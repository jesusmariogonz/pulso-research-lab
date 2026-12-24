"""Corre EXP-013 (Modelo B, Rate Adaptive) contra los datos reales
congelados (data/raw/).

    python3 scripts/exp013_run.py principal
    python3 scripts/exp013_run.py secundario QQQ
    python3 scripts/exp013_run.py secundario GLD
    python3 scripts/exp013_run.py secundario BND

Escribe runs/EXP-013-interest-rate-macro-regime-engine/<modo>/<timestamp>/results.json.
Sin LLM: prl.rate_regime.orchestrator.correr_modelo_b es código
determinístico, ya revisado y con sus tests pasando.

Fechas de split fijadas en PREREGISTRATION.md (Registro de cambios,
2026-12-24): discovery 2010-09-09->2019-12-31, validation 2020-01-01->
2022-12-31, locked-test 2023-01-01->2026-12-10 (ventana común de
VOO/QQQ/BND/GLD/DGS10).

Para "secundario", el split se recalcula proporcionalmente sobre la
ventana REAL de ese activo en solitario (su propia historia completa de
tasas, declarado en PREREGISTRATION.md como análisis secundario) — no
la misma ventana que la corrida principal, que está acotada por VOO.
"""
from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from prl.rate_regime.orchestrator import correr_modelo_b

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

UNIVERSO_PRINCIPAL = ["VOO", "QQQ", "BND", "GLD"]

# Split principal, fijado en PREREGISTRATION.md (2026-12-24).
DISCOVERY_START = "2010-09-09"
DISCOVERY_END = "2019-12-31"
VALIDATION_END = "2022-12-31"
LOCKED_END = "2026-12-10"


def _cargar_precio(simbolo: str) -> pd.Series:
    df = pd.read_parquet(RAW / f"{simbolo}.parquet")
    return df["adj_close"].astype(float)


def _cargar_dgs10() -> pd.Series:
    df = pd.read_parquet(RAW / "DGS10.parquet")
    return df["value"].astype(float)


def _cargar_dtb3() -> pd.Series:
    df = pd.read_parquet(RAW / "DTB3.parquet")
    return df["value"].astype(float)


def _split_proporcional(inicio: pd.Timestamp, fin: pd.Timestamp) -> tuple[str, str, str, str]:
    """Mismas PROPORCIONES relativas que el split principal (discovery
    ~57%, validation ~18.5%, locked-test ~24.5% de la ventana total),
    aplicadas a la ventana real de un activo en solitario. Fijado antes
    de ver ningún resultado del análisis secundario (mismo principio que
    el split principal: mecánico, por cobertura real, no por juicio)."""
    total_dias = (fin - inicio).days
    discovery_end = inicio + pd.Timedelta(days=int(total_dias * 0.57))
    validation_end = inicio + pd.Timedelta(days=int(total_dias * 0.755))
    return (
        inicio.strftime("%Y-%m-%d"),
        discovery_end.strftime("%Y-%m-%d"),
        validation_end.strftime("%Y-%m-%d"),
        fin.strftime("%Y-%m-%d"),
    )


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in {"principal", "secundario"}:
        print("uso: python3 scripts/exp013_run.py <principal|secundario ACTIVO>")
        return 2

    dgs10 = _cargar_dgs10()
    dtb3 = _cargar_dtb3()
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    if argv[0] == "principal":
        precios = {a: _cargar_precio(a) for a in UNIVERSO_PRINCIPAL}
        run_dir = ROOT / "runs" / "EXP-013-interest-rate-macro-regime-engine" / "principal" / ts
        resultado = correr_modelo_b(
            precios=precios, dgs10=dgs10, dtb3=dtb3,
            discovery_start=DISCOVERY_START, discovery_end=DISCOVERY_END,
            validation_end=VALIDATION_END, locked_end=LOCKED_END,
            activos=UNIVERSO_PRINCIPAL, run_dir=run_dir,
            costo_por_lado=0.001, n_placebos=1000, seed=0,
        )
        print(f"principal label_global={resultado['label_global']} variant_id_ganador={resultado['variant_id_ganador']}")
        print(f"run_dir={run_dir}")
        return 0

    if len(argv) < 2:
        print("uso: python3 scripts/exp013_run.py secundario <ACTIVO>")
        return 2
    activo = argv[1]
    precio = _cargar_precio(activo)
    inicio = max(precio.index.min(), dgs10.index.min(), dtb3.index.min())
    fin = min(precio.index.max(), dgs10.index.max(), dtb3.index.max())
    discovery_start, discovery_end, validation_end, locked_end = _split_proporcional(inicio, fin)

    run_dir = ROOT / "runs" / "EXP-013-interest-rate-macro-regime-engine" / f"secundario_{activo}" / ts
    resultado = correr_modelo_b(
        precios={activo: precio}, dgs10=dgs10, dtb3=dtb3,
        discovery_start=discovery_start, discovery_end=discovery_end,
        validation_end=validation_end, locked_end=locked_end,
        activos=[activo], run_dir=run_dir,
        costo_por_lado=0.001, n_placebos=1000, seed=0,
    )
    print(f"secundario_{activo} label_global={resultado['label_global']} variant_id_ganador={resultado['variant_id_ganador']}")
    print(f"split: discovery={discovery_start}->{discovery_end} validation->{validation_end} locked->{locked_end}")
    print(f"run_dir={run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
