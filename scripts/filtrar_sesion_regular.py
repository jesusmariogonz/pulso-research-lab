"""Filtra las velas de 15 min de `data/raw_intradia/` a solo sesión
regular (9:30-16:00 ET), para EXP-011 (Intraday Adaptive Trading
Engine) — ver PREREGISTRATION.md, Registro de cambios 2026-12-23.

Las velas descargadas (`prl.data.intraday`) incluyen pre-market y
after-hours (primera barra ~04:00 ET) porque Massive no separa sesión
regular de extendida en el campo crudo. Este script hace el recorte
explícito que `prl.data.intraday` deliberadamente no hace (ver su
docstring: "el filtrado a sesión regular ... es responsabilidad de
quien consuma las velas").

Regla: se conserva una barra de 15 min (`label="left"`, cada barra
cubre `[hora, hora+15min)`) si su hora local America/New_York está en
`[09:30, 15:45]` inclusive — la barra `15:45` es la última de la
sesión regular (cubre `15:45-16:00`). Se descarta cualquier barra con
hora `< 09:30` o `> 15:45`.

No imputa ni resamplea nada nuevo: solo selecciona filas ya existentes
del parquet congelado. Reproducible: mismo input -> mismo output,
verificado con SHA-256 en el manifiesto de salida.

    python3 scripts/filtrar_sesion_regular.py
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, time, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ENTRADA = ROOT / "data" / "raw_intradia"
SALIDA = ROOT / "data" / "raw_intradia_sesion_regular"
MANIFIESTO_ENTRADA = ENTRADA / "manifest_intradia.json"
MANIFIESTO_SALIDA = SALIDA / "manifest_sesion_regular.json"

HORA_APERTURA = time(9, 30)
HORA_ULTIMA_BARRA = time(15, 45)


def filtrar_sesion_regular(df: pd.DataFrame) -> pd.DataFrame:
    """Conserva solo las barras con hora local America/New_York en
    `[09:30, 15:45]` inclusive. `df` debe tener índice `DatetimeIndex`
    tz-aware (America/New_York, como lo escribe `prl.data.intraday`)."""
    horas = df.index.time
    mascara = (horas >= HORA_APERTURA) & (horas <= HORA_ULTIMA_BARRA)
    return df.loc[mascara]


def _sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    h.update(ruta.read_bytes())
    return h.hexdigest()


def main() -> int:
    if not MANIFIESTO_ENTRADA.exists():
        raise SystemExit(f"no existe {MANIFIESTO_ENTRADA} — correr primero prl.data.intraday")

    manifiesto_entrada = json.loads(MANIFIESTO_ENTRADA.read_text(encoding="utf-8"))
    SALIDA.mkdir(parents=True, exist_ok=True)

    series_salida: dict[str, dict] = {}
    for simbolo in sorted(manifiesto_entrada["series"].keys()):
        ruta_entrada = ENTRADA / f"{simbolo}_15min.parquet"
        if not ruta_entrada.exists():
            series_salida[simbolo] = {"motivo_omision": "parquet de entrada no existe"}
            continue

        df = pd.read_parquet(ruta_entrada)
        filas_antes = len(df)
        df_regular = filtrar_sesion_regular(df)
        filas_despues = len(df_regular)

        ruta_salida = SALIDA / f"{simbolo}_15min.parquet"
        df_regular.to_parquet(ruta_salida)

        series_salida[simbolo] = {
            "filas_15min_con_extendido": filas_antes,
            "filas_15min_sesion_regular": filas_despues,
            "primera_fecha": str(df_regular.index[0]) if filas_despues else None,
            "ultima_fecha": str(df_regular.index[-1]) if filas_despues else None,
            "sha256": _sha256_archivo(ruta_salida),
        }

    manifiesto_salida = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "fuente": "data/raw_intradia/ (Massive, tier Stocks Basic) filtrado a sesión regular",
        "regla": "hora local America/New_York en [09:30, 15:45] inclusive (barra 15:45 cubre 15:45-16:00, última de la sesión regular)",
        "manifiesto_entrada_sha_referencia": _sha256_archivo(MANIFIESTO_ENTRADA),
        "universo_n": len(series_salida),
        "series": series_salida,
    }
    MANIFIESTO_SALIDA.write_text(json.dumps(manifiesto_salida, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"n_simbolos": len(series_salida)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
