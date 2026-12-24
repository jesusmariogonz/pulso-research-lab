"""Descarga y congela los datos de futuros de EXP-012 (Futures Alpha Engine).

    python3 scripts/exp012_fetch_data.py daily
    python3 scripts/exp012_fetch_data.py intraday

Mismo principio que `prl.data.build`/`data/raw_mexico`: RAW es inmutable
(se guarda lo que entrega yfinance, SIN auto-ajuste — OHLC crudo), cada
serie se congela con su SHA-256 en un manifiesto propio, los huecos se
reportan, nunca se imputan. Infraestructura de datos nueva (primera vez
que este laboratorio toca futuros) — ver PREREGISTRATION.md.

No se usa `data/catalog.yaml` (es el catálogo de acciones/ETFs/macro de
EXP-001..011) — este universo es categóricamente distinto (continuos de
futuros, con margen/multiplicador, no acciones) y vive en su propio
manifiesto, mismo patrón que `data/raw_mexico/manifest_mexico.json`.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
RAW_DAILY = ROOT / "data" / "raw_futures_exp012"
RAW_INTRADAY = ROOT / "data" / "raw_intradia_futures_exp012"

# Universo de 17 instrumentos, re-verificado el 2026-12-24 (ver
# PREREGISTRATION.md) — ticker Yahoo -> nombre corto usado como columna.
UNIVERSO = {
    "MES=F": "MES", "MNQ=F": "MNQ", "MYM=F": "MYM", "M2K=F": "M2K",
    "GC=F": "GC", "SI=F": "SI", "CL=F": "CL", "NG=F": "NG", "HG=F": "HG", "ZC=F": "ZC",
    "6E=F": "6E", "6B=F": "6B", "6J=F": "6J", "6C=F": "6C", "6M=F": "6M",
    "ZB=F": "ZB", "ZN=F": "ZN",
}


def _sha256_parquet(df: pd.DataFrame) -> str:
    import io
    buf = io.BytesIO()
    df.to_parquet(buf)
    return hashlib.sha256(buf.getvalue()).hexdigest()


def _descargar(ticker: str, interval: str, period: str | None, reintentos: int = 3) -> pd.DataFrame | None:
    for intento in range(1, reintentos + 1):
        try:
            tk = yf.Ticker(ticker)
            kwargs = {"interval": interval, "auto_adjust": False}
            if period is not None:
                kwargs["period"] = period
            else:
                kwargs["period"] = "max"
            df = tk.history(**kwargs)
            if df is not None and not df.empty:
                return df
        except Exception as e:  # noqa: BLE001
            print(f"  intento {intento}/{reintentos} fallo para {ticker}: {e}")
        time.sleep(1.5)
    return None


def fetch_daily() -> None:
    RAW_DAILY.mkdir(parents=True, exist_ok=True)
    manifiesto: dict = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "fuente": "Yahoo Finance (yfinance), continuo pre-construido <SIMBOLO>=F, sin auto-ajuste",
        "experimento": "EXP-012",
        "interval": "1d",
        "series": {},
        "fallidas": [],
    }

    for ticker, nombre in UNIVERSO.items():
        print(f"descargando diario: {ticker} ({nombre})")
        df = _descargar(ticker, interval="1d", period=None)
        if df is None:
            print(f"  FALLO: {ticker}")
            manifiesto["fallidas"].append(ticker)
            continue
        df = df.rename(columns={
            "Open": "open", "High": "high", "Low": "low", "Close": "close",
            "Adj Close": "adj_close", "Volume": "volume",
        })
        columnas = [c for c in ("open", "high", "low", "close", "adj_close", "volume") if c in df.columns]
        df = df[columnas]
        df.index.name = "date"

        ruta = RAW_DAILY / f"{nombre}.parquet"
        df.to_parquet(ruta)

        manifiesto["series"][nombre] = {
            "ticker_yahoo": ticker,
            "filas": int(len(df)),
            "primera_fecha": str(df.index[0].date()),
            "ultima_fecha": str(df.index[-1].date()),
            "valores_nan_close": int(df["close"].isna().sum()) if "close" in df.columns else None,
            "sha256": _sha256_parquet(df),
        }
        time.sleep(0.5)

    (RAW_DAILY / "manifest_futures_exp012.json").write_text(
        json.dumps(manifiesto, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps({"ok": list(manifiesto["series"]), "fallidas": manifiesto["fallidas"]}, indent=2))


def fetch_intraday() -> None:
    RAW_INTRADAY.mkdir(parents=True, exist_ok=True)
    manifiesto: dict = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "fuente": "Yahoo Finance (yfinance), continuo pre-construido <SIMBOLO>=F, sin auto-ajuste",
        "experimento": "EXP-012",
        "interval": "15m",
        "limitacion": "Yahoo solo retiene ~60-70 dias de historia intradia gratis (piloto corto, H2, declarado de antemano como de baja potencia en PREREGISTRATION.md)",
        "series": {},
        "fallidas": [],
    }

    for ticker, nombre in UNIVERSO.items():
        print(f"descargando intradia 15m: {ticker} ({nombre})")
        df = _descargar(ticker, interval="15m", period="60d")
        if df is None:
            print(f"  FALLO: {ticker}")
            manifiesto["fallidas"].append(ticker)
            continue
        df = df.rename(columns={
            "Open": "open", "High": "high", "Low": "low", "Close": "close",
            "Adj Close": "adj_close", "Volume": "volume",
        })
        columnas = [c for c in ("open", "high", "low", "close", "adj_close", "volume") if c in df.columns]
        df = df[columnas]
        df.index.name = "datetime"

        ruta = RAW_INTRADAY / f"{nombre}.parquet"
        df.to_parquet(ruta)

        manifiesto["series"][nombre] = {
            "ticker_yahoo": ticker,
            "filas": int(len(df)),
            "primer_timestamp": str(df.index[0]),
            "ultimo_timestamp": str(df.index[-1]),
            "sha256": _sha256_parquet(df),
        }
        time.sleep(0.5)

    (RAW_INTRADAY / "manifest_intradia_futures_exp012.json").write_text(
        json.dumps(manifiesto, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps({"ok": list(manifiesto["series"]), "fallidas": manifiesto["fallidas"]}, indent=2))


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in {"daily", "intraday"}:
        print("uso: python3 scripts/exp012_fetch_data.py <daily|intraday>")
        return 2
    if argv[0] == "daily":
        fetch_daily()
    else:
        fetch_intraday()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
