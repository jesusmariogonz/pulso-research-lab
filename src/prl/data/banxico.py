"""Series de México (Banxico SIE API) para EXP-013 (Interest Rate &
Macro Regime Engine) — ver
experiments/EXP-013-interest-rate-macro-regime-engine/PREREGISTRATION.md.

Fuente: Banco de México, API SIE (`https://www.banxico.org.mx/SieAPIRest/
service/v1/`) — gratis, registro propio del usuario (nombre + captcha,
sin tarjeta). La llave (`Bmx-Token`, NO `Authorization: Bearer`) la
inyecta el proxy de red de este entorno — este módulo no la maneja.

Series usadas (verificadas en vivo el 2026-12-14, no de memoria):
  * `SF61745` — Tasa objetivo (diaria), 2008-01-21 → hoy.
  * `SF60633` — Cetes a 28 días, tasa de rendimiento (semanal, fecha de
    subasta), 2006-09-19 → hoy.
  * `SP1` — INPC, Índice Nacional de Precios al Consumidor, Índice
    General (mensual), 1990-01-01 → hoy. **Banxico redistribuye el INPC
    directamente — no hace falta INEGI** (su página de API quedó
    retirada/movida, confirmado en el diagnóstico de `AUDITORIA.md`).

LIMITACIONES DECLARADAS:
  * El INPC de Banxico (como el CPI de EE.UU. en `prl.data.macro_vintage`)
    es una estadística publicada con rezago y sujeta a revisión — **no
    se trata aquí como point-in-time** (a diferencia de `CPI`/`UNEMP`/
    etc. en EE.UU., que sí usan vintages de ALFRED). Banxico no publica
    un servicio de vintages equivalente a ALFRED que se haya confirmado
    en esta investigación — limitación heredada, declarada, no resuelta.
    Cualquier uso de `SP1` en una señal corre el riesgo de look-ahead si
    no se trata con cuidado (ej. rezagar un mes adicional como
    aproximación conservadora) — decisión de diseño de quien consuma
    esta serie, no de este módulo.
  * `dato` puede venir como `"N/E"` (no disponible) en días/periodos sin
    publicación — se convierte a NaN, nunca se imputa.

    python -m prl.data.banxico --inicio 1990-01-01 --fin 2026-12-14   # descarga real, congela
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[3]
RAW_MEXICO = ROOT / "data" / "raw_mexico"
MANIFIESTO = ROOT / "data" / "raw_mexico" / "manifest_mexico.json"

BASE_URL = "https://www.banxico.org.mx/SieAPIRest/service/v1"
TIMEOUT_SEGUNDOS = 30

SERIES = {
    "MX_TASA_OBJETIVO": "SF61745",
    "MX_CETES_28D": "SF60633",
    "MX_INPC": "SP1",
}


# ---------------------------------------------------------------------------
# Parsing puro (sin red) — probado con JSON de muestra.
# ---------------------------------------------------------------------------


def parsear_respuesta_banxico(payload: dict) -> pd.DataFrame:
    """Convierte la respuesta cruda de `/series/{id}/datos/...` en un
    DataFrame con índice de fechas (parseadas de `dd/mm/yyyy`) y una
    columna `valor` (float, NaN si Banxico reportó `"N/E"`). Devuelve un
    DataFrame vacío (misma columna) si no hay datos — nunca lanza
    KeyError."""
    series = payload.get("bmx", {}).get("series") or []
    if not series or not series[0].get("datos"):
        return pd.DataFrame(columns=["valor"]).set_axis(
            pd.DatetimeIndex([], name="fecha"), axis=0
        )

    datos = series[0]["datos"]
    fechas = [pd.to_datetime(d["fecha"], format="%d/%m/%Y") for d in datos]
    valores = [
        float(d["dato"]) if d.get("dato") not in (None, "N/E") else float("nan")
        for d in datos
    ]
    return pd.DataFrame({"valor": valores}, index=pd.DatetimeIndex(fechas, name="fecha")).sort_index()


# ---------------------------------------------------------------------------
# Descarga real (red) — verificada corriendo el módulo, no con unit tests
# (misma convención que prl.data.finra/prl.data.intraday).
# ---------------------------------------------------------------------------


def descargar_serie(serie_id: str, fecha_inicio: str, fecha_fin: str) -> pd.DataFrame:
    """Descarga el historial completo de `serie_id` entre `fecha_inicio`
    y `fecha_fin` (YYYY-MM-DD). Lanza `ValueError` con el mensaje de
    Banxico si el token es inválido o la serie no existe — un error de
    credenciales no debe pasar silenciosamente como "serie vacía"."""
    url = f"{BASE_URL}/series/{serie_id}/datos/{fecha_inicio}/{fecha_fin}"
    resp = requests.get(url, headers={"Accept": "application/json"}, timeout=TIMEOUT_SEGUNDOS)
    payload = resp.json()
    if "error" in payload:
        raise ValueError(f"Banxico rechazó la petición de {serie_id}: {payload['error']}")
    return parsear_respuesta_banxico(payload)


def _sha256_parquet(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def congelar_series_mexico(fecha_inicio: str, fecha_fin: str) -> dict:
    """Descarga y congela las 3 series de México de EXP-013. Un parquet
    por serie en `data/raw_mexico/<nombre>.parquet` + manifiesto con
    hashes y cobertura real."""
    RAW_MEXICO.mkdir(parents=True, exist_ok=True)
    series_info: dict[str, dict] = {}

    for nombre, serie_id in SERIES.items():
        df = descargar_serie(serie_id, fecha_inicio, fecha_fin)
        destino = RAW_MEXICO / f"{nombre}.parquet"
        df.to_parquet(destino)
        series_info[nombre] = {
            "serie_id_banxico": serie_id,
            "filas": int(len(df)),
            "primera_fecha": str(df.index.min().date()) if not df.empty else None,
            "ultima_fecha": str(df.index.max().date()) if not df.empty else None,
            "valores_nan": int(df["valor"].isna().sum()) if not df.empty else 0,
            "sha256": _sha256_parquet(destino),
        }
        print(f"{nombre} ({serie_id}): {len(df)} filas, {series_info[nombre]['primera_fecha']} -> {series_info[nombre]['ultima_fecha']}")

    manifiesto = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "fuente": "Banco de México, API SIE (gratis, registro propio del usuario)",
        "rango_solicitado": {"inicio": fecha_inicio, "fin": fecha_fin},
        "series": series_info,
    }
    MANIFIESTO.write_text(json.dumps(manifiesto, indent=2, ensure_ascii=False) + "\n")
    return manifiesto


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inicio", required=True)
    ap.add_argument("--fin", required=True)
    args = ap.parse_args()
    m = congelar_series_mexico(args.inicio, args.fin)
    print(json.dumps({k: v for k, v in m.items() if k != "series"}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
