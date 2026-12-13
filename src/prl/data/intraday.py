"""Velas intradía (1 minuto, agregadas a 15 minutos) para EXP-011
(Intraday Adaptive Trading Engine) — ver
experiments/EXP-011-intraday-adaptive-trading-engine/PREREGISTRATION.md.

Fuente: Massive (antes Polygon.io), tier gratuito "Stocks Basic"
(verificado oficialmente en massive.com/stocks: $0/mes, sin tarjeta,
Minute Aggregates, dato end-of-day). La llave de API la inyecta el
proxy de red de este entorno para el host `api.massive.com` — el
código de este módulo NO maneja ni necesita la llave (ver
`request_credential`/network secrets, no hace falta pasarla aquí).

Endpoint real (`GET /v2/aggs/ticker/{symbol}/range/1/minute/{from}/{to}`,
confirmado contra la documentación oficial y con peticiones reales
antes de escribir este módulo):
  * Rate limit del tier gratuito: 5 llamadas/minuto — se respeta con un
    espaciado fijo de `SEGUNDOS_ENTRE_LLAMADAS` entre cada petición,
    nunca en ráfaga.
  * Paginación: si hay más de `limit` barras en el rango pedido, la
    respuesta trae `next_url` — hay que seguirlo hasta que no haya más.
  * Frontera real de historia gratuita: determinada empíricamente
    (bisección manual, no solo de la documentación de marketing, que
    solo dice "2 años") entre 2024-09-01 (`NOT_AUTHORIZED`) y
    2025-06-01 (`OK`) — ver el registro de cambios del pre-registro
    para la fecha exacta una vez acotada. Si una petición da
    `NOT_AUTHORIZED`, es la señal real de la frontera, no un error de
    red — se reporta en el manifiesto, no se reintenta.

LIMITACIONES DECLARADAS (ver pre-registro, no se ocultan aquí):
  * Datos "end-of-day": no sirven para alimentar un loop de decisión EN
    VIVO durante la sesión (Fase 3) — solo para backtest/validación
    (Fases 1-2). Ver PREREGISTRATION.md, sección de datos.
  * `adjusted=true` ajusta por splits/dividendos (igual convención que
    el resto del catálogo: se declara explícitamente, no es un ajuste
    oculto).
  * Las barras de Massive no distinguen pre-market/after-hours de
    sesión regular en el campo crudo — este módulo NO filtra por
    horario de sesión (9:30-16:00 ET); el filtrado a sesión regular,
    si se necesita, es responsabilidad de quien consuma las velas de
    15 minutos (features/grid), no de este módulo de descarga.

    python -m prl.data.intraday --inicio 2025-06-01 --fin 2026-12-11   # descarga real, congela
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[3]
RAW_INTRADIA = ROOT / "data" / "raw_intradia"
MANIFIESTO = ROOT / "data" / "raw_intradia" / "manifest_intradia.json"
UNIVERSO_EXP011 = (
    ROOT / "experiments" / "EXP-011-intraday-adaptive-trading-engine" / "data" / "universo.json"
)

BASE_URL = "https://api.massive.com"
LIMIT_POR_PAGINA = 50_000
SEGUNDOS_ENTRE_LLAMADAS = 13.0  # 60/13 ≈ 4.6 llamadas/min, bajo el límite de 5/min
TIMEOUT_SEGUNDOS = 30


# ---------------------------------------------------------------------------
# Parsing puro (sin red) — probado con JSON de muestra, nunca con la red real
# dentro de la suite de tests.
# ---------------------------------------------------------------------------


def parsear_respuesta_aggs(payload: dict) -> pd.DataFrame:
    """Convierte la respuesta cruda de `/v2/aggs/ticker/.../range/...`
    en un DataFrame con columnas `open/high/low/close/volume/vwap/
    n_operaciones`, índice de fechas (America/New_York, naive tras
    convertir — se declara la zona horaria de origen, no se oculta) a
    partir del epoch-ms UTC (`t`) que trae Massive. Devuelve un
    DataFrame vacío (mismas columnas) si `results` falta o está vacío
    — nunca lanza KeyError por una respuesta sin resultados."""
    columnas = ["open", "high", "low", "close", "volume", "vwap", "n_operaciones"]
    resultados = payload.get("results") or []
    if not resultados:
        return pd.DataFrame(columns=columnas).set_axis(
            pd.DatetimeIndex([], name="datetime", tz="America/New_York"), axis=0
        )

    filas = []
    indices = []
    for r in resultados:
        indices.append(pd.Timestamp(r["t"], unit="ms", tz="UTC").tz_convert("America/New_York"))
        filas.append(
            {
                "open": r.get("o"),
                "high": r.get("h"),
                "low": r.get("l"),
                "close": r.get("c"),
                "volume": r.get("v"),
                "vwap": r.get("vw"),
                "n_operaciones": r.get("n"),
            }
        )
    df = pd.DataFrame(filas, index=pd.DatetimeIndex(indices, name="datetime"))
    return df[columnas].sort_index()


def agregar_a_15min(df_1min: pd.DataFrame) -> pd.DataFrame:
    """Agrega velas de 1 minuto a velas de 15 minutos: open=primero,
    high=máximo, low=mínimo, close=último, volume=suma, vwap=promedio
    ponderado por volumen real (no el promedio simple de los vwap de
    1 minuto, que subestimaría/sobreestimaría según la distribución de
    volumen dentro de cada ventana de 15 min), n_operaciones=suma.
    Ventanas ancladas a los :00/:15/:30/:45 de cada hora (`label="left"`,
    `closed="left"`) — sin alinear a la apertura de sesión (9:30 no es
    múltiplo de 15 min exacto desde medianoche en algunos calendarios,
    pero sí lo es como :30 — se deja el resample estándar de pandas,
    que ya alinea en :00/:15/:30/:45, coincidiendo con 9:30/9:45/...).
    Vela vacía (sin ninguna barra de 1 min dentro de la ventana) se
    descarta, no se rellena con NaN silencioso."""
    if df_1min.empty:
        return df_1min.copy()

    dinero_por_minuto = df_1min["vwap"] * df_1min["volume"]
    out = df_1min.resample("15min", label="left", closed="left").agg(
        {
            "open": "first",
            "high": "max",
            "low": "min",
            "close": "last",
            "volume": "sum",
            "n_operaciones": "sum",
        }
    )
    dinero_15min = dinero_por_minuto.resample("15min", label="left", closed="left").sum()
    out["vwap"] = (dinero_15min / out["volume"]).where(out["volume"] > 0)
    return out.dropna(subset=["open"])


# ---------------------------------------------------------------------------
# Descarga real (red) — no se prueba con unit tests (igual convención que
# prl.data.finra: la red real se verifica corriendo el módulo, no mockeada).
# ---------------------------------------------------------------------------


def descargar_velas_1min(
    symbol: str, fecha_inicio: str, fecha_fin: str
) -> tuple[pd.DataFrame, str | None]:
    """Descarga TODAS las velas de 1 minuto de `symbol` entre
    `fecha_inicio` y `fecha_fin` (YYYY-MM-DD), siguiendo paginación y
    respetando el rate limit (espera fija entre cada llamada, incluida
    la primera salvo que sea la primera del proceso). Devuelve
    `(df, motivo_corte)`: `motivo_corte` es `None` si se descargó todo
    el rango pedido, o el mensaje de error de Massive (ej.
    `NOT_AUTHORIZED`, frontera real de historia gratuita) si la API
    cortó el rango antes de tiempo — nunca se lanza una excepción por
    esto, es una señal real a reportar en el manifiesto, no un fallo
    del código."""
    url = (
        f"{BASE_URL}/v2/aggs/ticker/{symbol}/range/1/minute/"
        f"{fecha_inicio}/{fecha_fin}?adjusted=true&sort=asc&limit={LIMIT_POR_PAGINA}"
    )
    piezas: list[pd.DataFrame] = []
    motivo_corte: str | None = None
    primera = True

    while url:
        if not primera:
            time.sleep(SEGUNDOS_ENTRE_LLAMADAS)
        primera = False

        resp = requests.get(url, timeout=TIMEOUT_SEGUNDOS)
        payload = resp.json()
        estado = payload.get("status")

        if estado == "NOT_AUTHORIZED":
            motivo_corte = payload.get("message") or "NOT_AUTHORIZED"
            break
        if estado == "ERROR":
            # Rate limit u otro error transitorio de la API (no de plan):
            # un reintento con espera extra, una sola vez.
            time.sleep(SEGUNDOS_ENTRE_LLAMADAS * 2)
            resp = requests.get(url, timeout=TIMEOUT_SEGUNDOS)
            payload = resp.json()
            if payload.get("status") == "ERROR":
                motivo_corte = payload.get("error") or "ERROR (tras reintento)"
                break

        piezas.append(parsear_respuesta_aggs(payload))
        url = payload.get("next_url")

    if not piezas:
        return pd.DataFrame(), motivo_corte
    return pd.concat(piezas).sort_index(), motivo_corte


def _sha256_parquet(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def congelar_universo(fecha_inicio: str, fecha_fin: str) -> dict:
    """Descarga y congela las velas de 15 min de los 25 instrumentos
    de EXP-011 (`universo.json`, ya fijado en el pre-registro). Escribe
    un parquet por símbolo en `data/raw_intradia/<symbol>_15min.parquet`
    y un manifiesto con hashes, cobertura real por símbolo y el motivo
    de corte si la API no dio todo el rango pedido."""
    universo_doc = json.loads(UNIVERSO_EXP011.read_text())
    simbolos = universo_doc["universo_final_25"]
    RAW_INTRADIA.mkdir(parents=True, exist_ok=True)

    series: dict[str, dict] = {}
    for i, symbol in enumerate(simbolos):
        if i > 0:
            time.sleep(SEGUNDOS_ENTRE_LLAMADAS)
        df_1min, motivo_corte = descargar_velas_1min(symbol, fecha_inicio, fecha_fin)
        df_15min = agregar_a_15min(df_1min)

        destino = RAW_INTRADIA / f"{symbol}_15min.parquet"
        df_15min.to_parquet(destino)

        series[symbol] = {
            "filas_1min": int(len(df_1min)),
            "filas_15min": int(len(df_15min)),
            "primera_fecha": str(df_15min.index.min()) if not df_15min.empty else None,
            "ultima_fecha": str(df_15min.index.max()) if not df_15min.empty else None,
            "motivo_corte": motivo_corte,
            "sha256": _sha256_parquet(destino),
        }
        print(
            f"[{i+1}/{len(simbolos)}] {symbol}: {len(df_15min)} velas de 15min"
            + (f" (cortado: {motivo_corte})" if motivo_corte else "")
        )

    manifiesto = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "fuente": "Massive (Polygon.io), tier gratuito Stocks Basic — Minute Aggregates, end-of-day",
        "rango_solicitado": {"inicio": fecha_inicio, "fin": fecha_fin},
        "rate_limit_respetado": f"{SEGUNDOS_ENTRE_LLAMADAS}s entre llamadas (~{60/SEGUNDOS_ENTRE_LLAMADAS:.1f}/min, límite real 5/min)",
        "universo_n": len(simbolos),
        "series": series,
    }
    MANIFIESTO.write_text(json.dumps(manifiesto, indent=2, ensure_ascii=False) + "\n")
    return manifiesto


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inicio", required=True)
    ap.add_argument("--fin", required=True)
    args = ap.parse_args()
    m = congelar_universo(args.inicio, args.fin)
    print(json.dumps({k: v for k, v in m.items() if k != "series"}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
