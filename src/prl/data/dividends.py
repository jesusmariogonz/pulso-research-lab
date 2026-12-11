"""Historial de dividendos en efectivo por acción para EXP-010
(Dividend Compounding Engine) — ver
experiments/EXP-010-dividend-compounding-engine/PREREGISTRATION.md.

Gratis, vía `yfinance` (`Ticker(symbol).dividends`), misma familia de
fuente que ya usa `data/catalog.yaml` (`source: yahoo`) para
precios/`adj_close`. Deliberadamente SEPARADO de `adj_close`: ese
precio ya absorbe el ajuste por dividendo (sirve para retorno total
sin doble contabilización), pero no permite reconstruir cuánto
efectivo se recibió en qué fecha — necesario para el motor de
reinversión discreta de EXP-010 (H2/DIV-04), Yield on Cost e ingreso
por dividendos (H6).

LIMITACIONES DECLARADAS (no se ocultan aquí, van también al
pre-registro):
  * `yfinance` da la fecha EX-DIVIDENDO, no la fecha de PAGO real
    (normalmente 2-4 semanas después) — este módulo usa la fecha
    ex-dividendo como fecha de reinversión, una aproximación
    conservadora y declarada (compra un poco antes del efectivo real
    disponible; el efecto en el resultado es de segundo orden frente
    a comprar en la fecha de pago exacta, que esta fuente gratuita no
    da de forma confiable y point-in-time para 1,500 símbolos).
  * No distingue dividendos ordinarios de especiales — una limitación
    conocida de la fuente; se reporta el conteo de posibles outliers
    (saltos >3x la mediana trailing) en el manifiesto, no se filtran
    en silencio.
  * Solo cubre la vida del símbolo mientras cotiza HOY (mismo sesgo de
    supervivencia ya declarado para el universo S&P 1500 completo en
    EXP-004) — una empresa que dejó de pagar dividendo y fue adquirida
    o quebró no aparece aquí en absoluto.
  * Rate-limit ocasional de Yahoo (HTTP 429) en la obtención del
    "crumb" de autenticación — `yfinance` sigue funcionando sin él
    para datos históricos, se reintenta con backoff si la descarga
    de un símbolo falla.

    python -m prl.data.dividends   # descarga real, congela el resultado
"""

from __future__ import annotations

import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
UNIVERSO_DEFAULT = ROOT / "data" / "universes" / "sp1500_short_pressure.txt"
DESTINO_RAW = ROOT / "data" / "raw" / "dividends"
MANIFIESTO = ROOT / "data" / "raw" / "dividends_manifest.json"
N_WORKERS = 8
REINTENTOS = 3


def _cargar_universo(universo_path: Path = UNIVERSO_DEFAULT) -> list[str]:
    return sorted(set(universo_path.read_text().split()))


def normalizar_dividendos(serie: pd.Series) -> pd.DataFrame:
    """Convierte la Series de yfinance (índice=fecha ex-dividendo,
    valores=monto por acción) en un DataFrame con columnas
    ['ex_date', 'monto'], ordenado ascendente, sin timezone (solo
    fecha, para no desalinear con los índices de precio que usa el
    resto del laboratorio)."""
    if serie is None or len(serie) == 0:
        return pd.DataFrame(columns=["ex_date", "monto"])
    df = serie.rename("monto").reset_index()
    df = df.rename(columns={df.columns[0]: "ex_date"})
    df["ex_date"] = pd.to_datetime(df["ex_date"]).dt.tz_localize(None).dt.normalize()
    df["monto"] = df["monto"].astype(float)
    df = df[df["monto"] > 0].sort_values("ex_date").drop_duplicates(subset=["ex_date"]).reset_index(drop=True)
    return df[["ex_date", "monto"]]


def detectar_outliers(df: pd.DataFrame, factor: float = 3.0) -> int:
    """Cuenta pagos cuyo monto excede `factor` veces la mediana
    trailing de los últimos 8 pagos — posible dividendo especial, no
    se filtra, solo se cuenta para el reporte de calidad."""
    if len(df) < 9:
        return 0
    mediana_trailing = df["monto"].rolling(8, min_periods=8).median().shift(1)
    return int((df["monto"] > factor * mediana_trailing).sum())


def descargar_dividendos_simbolo(symbol: str) -> pd.DataFrame | None:
    import yfinance as yf

    ultimo_error = None
    for intento in range(REINTENTOS):
        try:
            serie = yf.Ticker(symbol).dividends
            return normalizar_dividendos(serie)
        except Exception as e:  # noqa: BLE001 - red de terceros, cualquier excepción se reintenta
            ultimo_error = e
            time.sleep(1.5 * (intento + 1))
    raise RuntimeError(f"{symbol}: fallo tras {REINTENTOS} intentos ({ultimo_error})")


def _sha256_df(df: pd.DataFrame) -> str:
    return hashlib.sha256(df.to_csv(index=False).encode("utf-8")).hexdigest()


def descargar_y_congelar(universo_path: Path = UNIVERSO_DEFAULT) -> dict:
    simbolos = _cargar_universo(universo_path)
    DESTINO_RAW.mkdir(parents=True, exist_ok=True)

    resultados: dict[str, dict] = {}
    fallidas: list[str] = []

    def _trabajo(symbol: str) -> tuple[str, pd.DataFrame | None, Exception | None]:
        try:
            return symbol, descargar_dividendos_simbolo(symbol), None
        except Exception as e:  # noqa: BLE001
            return symbol, None, e

    with ThreadPoolExecutor(max_workers=N_WORKERS) as ex:
        futuros = {ex.submit(_trabajo, s): s for s in simbolos}
        for fut in as_completed(futuros):
            symbol, df, err = fut.result()
            if err is not None or df is None:
                fallidas.append(symbol)
                continue
            destino = DESTINO_RAW / f"{symbol}.parquet"
            df.to_parquet(destino, index=False)
            resultados[symbol] = {
                "n_pagos": int(len(df)),
                "primera_ex_date": df["ex_date"].min().isoformat() if len(df) else None,
                "ultima_ex_date": df["ex_date"].max().isoformat() if len(df) else None,
                "outliers_posibles": detectar_outliers(df),
                "sha256": _sha256_df(df),
            }

    manifiesto = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "universo_fuente": str(universo_path),
        "n_simbolos_universo": len(simbolos),
        "n_simbolos_con_dividendos": sum(1 for v in resultados.values() if v["n_pagos"] > 0),
        "n_simbolos_sin_pago": sum(1 for v in resultados.values() if v["n_pagos"] == 0),
        "n_fallidas": len(fallidas),
        "fallidas": sorted(fallidas),
        "limitacion": (
            "Fecha ex-dividendo, NO fecha de pago real (yfinance no da fecha "
            "de pago point-in-time confiable para 1,500 símbolos gratis). "
            "Sesgo de supervivencia heredado del universo S&P 1500 (EXP-004): "
            "solo símbolos vivos hoy."
        ),
        "series": resultados,
    }
    MANIFIESTO.write_text(json.dumps(manifiesto, indent=2, ensure_ascii=False))
    return manifiesto


def cargar_dividendos(symbol: str) -> pd.DataFrame:
    """Lee el parquet ya congelado de un símbolo. DataFrame vacío
    (no excepción) si el símbolo no pagó dividendos o no se descargó."""
    destino = DESTINO_RAW / f"{symbol}.parquet"
    if not destino.exists():
        return pd.DataFrame(columns=["ex_date", "monto"])
    return pd.read_parquet(destino)


def main() -> int:
    m = descargar_y_congelar()
    print(
        f"Dividendos: {m['n_simbolos_con_dividendos']} símbolos con pagos, "
        f"{m['n_simbolos_sin_pago']} sin pagos, {m['n_fallidas']} fallidas "
        f"(de {m['n_simbolos_universo']} en el universo)"
    )
    print(f"Guardado en {DESTINO_RAW}, manifiesto en {MANIFIESTO}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
