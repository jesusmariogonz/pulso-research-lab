"""Corre EXP-012 (Futures Alpha Engine, H1 diario / H2 intradía) contra
los datos reales congelados.

    python3 scripts/exp012_run.py diario
    python3 scripts/exp012_run.py intradia

Escribe runs/EXP-012-futures-alpha-engine/<horizonte>/<timestamp>/results.json.
Sin LLM: prl.futures_alpha.orchestrator.run es código determinístico, ya
revisado y con sus tests pasando (ver IMPLEMENTATION_SPEC.md).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from prl.futures_alpha.contratos import ESPECIFICACIONES
from prl.futures_alpha.grid import VENTANAS_DIARIO, VENTANAS_INTRADIA
from prl.futures_alpha.orchestrator import run

ROOT = Path(__file__).resolve().parents[1]
RAW_DAILY = ROOT / "data" / "raw_futures_exp012"
RAW_INTRADAY = ROOT / "data" / "raw_intradia_futures_exp012"

UNIVERSO = ["MES", "MNQ", "MYM", "M2K", "GC", "SI", "CL", "NG", "HG", "ZC", "6E", "6B", "6J", "6C", "6M", "ZB", "ZN"]

ESPECIFICACIONES_DICT = {
    n: {
        "multiplicador": e.multiplicador,
        "margen_placeholder_usd": e.margen_placeholder_usd,
        "comision_redondo_usd": e.comision_redondo_usd,
    }
    for n, e in ESPECIFICACIONES.items()
}

# Split H1, fijado en IMPLEMENTATION_SPEC.md decisión 13 (cobertura real
# del calendario maestro de las 17 series congeladas, 2000-07-17 a hoy).
DISCOVERY_START_DIARIO = "2000-07-17"
DISCOVERY_END_DIARIO = "2015-12-31"
VALIDATION_END_DIARIO = "2021-12-31"
LOCKED_END_DIARIO = "2026-12-24"


def _cargar_precios(raw_dir: Path) -> dict[str, pd.Series]:
    precios = {}
    for nombre in UNIVERSO:
        ruta = raw_dir / f"{nombre}.parquet"
        if not ruta.exists():
            print(f"  AVISO: sin archivo para {nombre} en {raw_dir}, se omite")
            continue
        df = pd.read_parquet(ruta)
        idx = df.index
        if raw_dir == RAW_DAILY:
            idx = idx.tz_localize(None)
        df = df.copy()
        df.index = idx
        precios[nombre] = df["close"].astype(float)
    return precios


def _split_proporcional_intradia(calendario: pd.DatetimeIndex) -> tuple[pd.Timestamp, pd.Timestamp, pd.Timestamp, pd.Timestamp]:
    """Split proporcional 40/30/30, mismo principio que
    scripts/exp013_run.py::_split_proporcional, fijado antes de ver
    resultados (IMPLEMENTATION_SPEC.md decisión 15)."""
    n = len(calendario)
    i_disc = int(n * 0.40)
    i_val = int(n * 0.70)
    return (
        calendario[0],
        calendario[max(i_disc - 1, 0)],
        calendario[max(i_val - 1, 0)],
        calendario[-1],
    )


def correr_diario() -> dict:
    precios = _cargar_precios(RAW_DAILY)
    omitidos = [n for n in UNIVERSO if n not in precios]
    especificaciones = {n: ESPECIFICACIONES_DICT[n] for n in precios}

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = ROOT / "runs" / "EXP-012-futures-alpha-engine" / "diario" / ts

    resultado = run(
        precios=precios,
        especificaciones=especificaciones,
        ventanas=VENTANAS_DIARIO,
        discovery_start=DISCOVERY_START_DIARIO,
        discovery_end=DISCOVERY_END_DIARIO,
        validation_end=VALIDATION_END_DIARIO,
        locked_end=LOCKED_END_DIARIO,
        periodos_por_anio=252.0,
        min_historia=252,
        n_trials_dsr=len(VENTANAS_DIARIO),
        tamano_bloque_bootstrap=10,
        n_replicas_bootstrap=10000,
        n_placebos=1000,
        seed=0,
        run_dir=run_dir,
    )
    resultado["notes_script"] = [
        f"omitidos_sin_archivo={omitidos}",
        "continuo pre-construido de Yahoo (<SIMBOLO>=F), metodologia de ajuste de rollover no auditable (PREREGISTRATION.md)",
        "sin Open Interest, sin validacion contra contratos individuales en v1",
        "margen/comision placeholder NO verificados contra IBKR (ver prl.futures_alpha.contratos)",
        "H3 (Carry) no se corre: INCONCLUSIVE por diseno, ver IMPLEMENTATION_SPEC.md y RESULTADOS.md",
    ]
    if run_dir is not None:
        (run_dir / "results.json").write_text(
            json.dumps(_json_safe(resultado), indent=2, ensure_ascii=False), encoding="utf-8"
        )
    print(f"diario label={resultado['label']} motivo={resultado['motivo']} variant_id_ganador={resultado['variant_id_ganador']}")
    print(f"run_dir={run_dir}")
    return resultado


def correr_intradia() -> dict:
    precios = _cargar_precios(RAW_INTRADAY)
    omitidos = [n for n in UNIVERSO if n not in precios]
    especificaciones = {n: ESPECIFICACIONES_DICT[n] for n in precios}

    calendario_union = sorted(set().union(*[set(s.index) for s in precios.values()]))
    calendario_union = pd.DatetimeIndex(calendario_union)
    discovery_start, discovery_end, validation_end, locked_end = _split_proporcional_intradia(calendario_union)

    # ~96 barras de 15 min/dia (24h) * 252 dias de trading/anio, igual
    # convencion que el resto del laboratorio para periodos_por_anio.
    periodos_por_anio = 96.0 * 252.0

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = ROOT / "runs" / "EXP-012-futures-alpha-engine" / "intradia" / ts

    resultado = run(
        precios=precios,
        especificaciones=especificaciones,
        ventanas=VENTANAS_INTRADIA,
        discovery_start=discovery_start,
        discovery_end=discovery_end,
        validation_end=validation_end,
        locked_end=locked_end,
        periodos_por_anio=periodos_por_anio,
        min_historia=192,
        n_trials_dsr=len(VENTANAS_INTRADIA),
        tamano_bloque_bootstrap=20,
        n_replicas_bootstrap=10000,
        n_placebos=1000,
        seed=0,
        run_dir=run_dir,
    )
    resultado["notes_script"] = [
        f"omitidos_sin_archivo={omitidos}",
        "piloto corto declarado de antemano (~60 dias reales, Yahoo no retiene mas historia 15min gratis)",
        "baja potencia estadistica esperada, INCONCLUSIVE es un resultado legitimo, no un fallo de diseno",
        f"split proporcional 40/30/30: discovery->{discovery_end} validation->{validation_end} locked->{locked_end}",
    ]
    if run_dir is not None:
        (run_dir / "results.json").write_text(
            json.dumps(_json_safe(resultado), indent=2, ensure_ascii=False), encoding="utf-8"
        )
    print(f"intradia label={resultado['label']} motivo={resultado['motivo']} variant_id_ganador={resultado['variant_id_ganador']}")
    print(f"run_dir={run_dir}")
    return resultado


def _json_safe(obj):
    import math
    import numpy as np
    if obj is None:
        return None
    if isinstance(obj, (str, bool, int)):
        return obj
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        v = float(obj)
        return None if (math.isnan(v) or math.isinf(v)) else v
    if isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    if isinstance(obj, np.ndarray):
        return [_json_safe(x) for x in obj.tolist()]
    if isinstance(obj, pd.Series):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [_json_safe(x) for x in obj]
    return str(obj)


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in {"diario", "intradia"}:
        print("uso: python3 scripts/exp012_run.py <diario|intradia>")
        return 2
    if argv[0] == "diario":
        correr_diario()
    else:
        correr_intradia()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
