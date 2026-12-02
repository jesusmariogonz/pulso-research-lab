"""Lectura de los datos crudos congelados de EXP-006 (etapa 1). Solo lectura, sin imputar."""
from __future__ import annotations
import gzip, json
from pathlib import Path

SUBJECTS = ("KeshavLohiya", "thomaspj", "Momentum-LS", "TheDividendFund", "mick_repo")
# mick_repo es sujeto ADICIONAL (reincorporado el 2026-12-02): estaba en la propuesta original; ver SUJETO_SUSTITUTO.md
ADDITIONAL = ("mick_repo",)
DATA_DIR = Path(__file__).resolve().parents[3] / "experiments" / "EXP-006-strategy-dna" / "data"


def _read(raw_dir: Path, name: str):
    p = raw_dir / name
    if p.suffix == ".gz":
        return json.loads(gzip.open(p).read())
    return json.loads(p.read_text())


def load_history(user: str, raw_dir: Path | None = None) -> list[dict]:
    """Filas diarias {date, cashPct, cashOfTotalEquityPct, assets[{instrumentId,symbol,investedPct,valuePct}]} (fracciones)."""
    return _read(raw_dir or DATA_DIR / "raw", f"{user}__assets_history.json.gz")["results"]


def load_gain(user: str, raw_dir: Path | None = None) -> dict:
    """{'totalGain', 'gains':[{date,gain}]} con gain = retorno diario en fracción."""
    return _read(raw_dir or DATA_DIR / "raw", f"{user}__gain_daily.json.gz")


def load_live(user: str, raw_dir: Path | None = None) -> dict:
    """Cartera viva. investmentPct viene en puntos porcentuales (no fracción)."""
    d = raw_dir or DATA_DIR / "raw"
    name = f"{user}__portfolio_live.json"
    if (d / name).exists():  # transcrito en línea (ver manifest_transcribed.json)
        return _read(d, name)
    return _read(d, name + ".gz")
