"""Descarga y congela los retornos mensuales long-short publicados por Open
Source Asset Pricing (Chen & Zimmermann) para los 4 predictores de
Quality/Value/Investment usados en EXP-025 — ver
`experiments/EXP-025-quality-value-openap/AUDITORIA.md` para la
investigación completa de por qué estos 4 y no otros, y por qué esto NO es
una estrategia de selección de acciones sobre el universo propio
(`data/raw/`) sino un backtest sobre las series de factor ya publicadas por
OpenAP (bloqueo real: el panel firma-por-firma de OpenAP está indexado por
CRSP PERMNO, sin crosswalk gratis a ticker — ver AUDITORIA.md sección 5).

Fuente real (verificada con fetch directo, no de memoria):
  https://huggingface.co/datasets/OpenSourceAP/CrossSection
  archivo: "Portfolios/Full Sets OP/PredictorLSretWide.parquet"
  (retornos long-short mensuales, en puntos porcentuales, por predictor,
  construidos con la metodología EXACTA del paper original de cada señal —
  columna "Portfolio Period"/"Stock Weight"/"LS Quantile" de SignalDoc.csv)

Principio de RAW inmutable (ver METHODOLOGY.md): se guarda la tabla
COMPLETA (fecha + los ~211 predictores que trae el archivo fuente), tal
como la entrega la fuente (ya vienen con signo aplicado por OpenAP —
columna "Sign" de SignalDoc.csv — así que un retorno positivo siempre es a
favor de la hipótesis original de cada paper). No se recorta, infla ni
interpola nada aquí. Se congela todo el archivo (no solo los 4 predictores
del grid) porque `prl.quality_value_openap.evaluation` necesita un pool de
predictores NO usados en el grid para el placebo (los demás ~205
`Predictor` de `SignalDoc.csv`, excluyendo los 4 del grid y los 114
`Placebo` oficiales de OpenAP). El filtro de ventana
(discovery/validation/locked-test) y la selección de columnas para cada
análisis se hacen en `prl.quality_value_openap`, no en este módulo.

    python -m prl.data.openap_quality_value   # descarga real, congela el resultado
"""

from __future__ import annotations

import hashlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[3]
DESTINO_DIR = ROOT / "data" / "raw_openap_exp025"
DESTINO_PARQUET = DESTINO_DIR / "predictor_ls_returns.parquet"
DESTINO_MANIFIESTO = DESTINO_DIR / "manifest.json"

URL_HF_RESOLVE = (
    "https://huggingface.co/datasets/OpenSourceAP/CrossSection/resolve/main/"
    "Portfolios/Full%20Sets%20OP/PredictorLSretWide.parquet"
)

# Los 4 predictores pre-registrados (PREREGISTRATION.md) que componen el
# grid de estrategia — no se agrega ninguno más sin re-abrir el pre-registro.
# El resto de columnas del archivo congelado (ver módulo: se guarda TODO)
# sirve únicamente para el pool placebo de prl.quality_value_openap, nunca
# para ampliar el grid.
PREDICTORES = ["BM", "GP", "PS", "AssetGrowth"]


def descargar_predictor_ls_wide() -> bytes:
    r = requests.get(URL_HF_RESOLVE, timeout=120, allow_redirects=True)
    r.raise_for_status()
    if not r.content.startswith(b"PAR1"):
        raise RuntimeError(
            "la respuesta no es un parquet válido (no empieza con la firma "
            "'PAR1') — posible rate-limit o página de error de Hugging Face "
            f"disfrazada de 200 OK; primeros bytes: {r.content[:200]!r}"
        )
    return r.content


def extraer_columnas_pre_registradas(crudo: bytes) -> pd.DataFrame:
    """Valida que los 4 predictores del grid estén en el archivo fuente y
    devuelve la tabla COMPLETA (todas las columnas de la fuente), ordenada
    por fecha — ver docstring del módulo sobre por qué se congela todo."""
    df = pd.read_parquet(io.BytesIO(crudo))
    faltantes = [c for c in PREDICTORES if c not in df.columns]
    if faltantes:
        raise RuntimeError(f"predictores pre-registrados ausentes en la fuente: {faltantes}")
    df["date"] = pd.to_datetime(df["date"])
    salida = df.sort_values("date").reset_index(drop=True)
    return salida


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def descargar_y_congelar() -> dict:
    DESTINO_DIR.mkdir(parents=True, exist_ok=True)

    crudo = descargar_predictor_ls_wide()
    hash_fuente = _sha256_bytes(crudo)

    df = extraer_columnas_pre_registradas(crudo)
    df.to_parquet(DESTINO_PARQUET, index=False)

    manifiesto = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "fuente_url": URL_HF_RESOLVE,
        "fuente_sha256": hash_fuente,
        "fuente_bytes": len(crudo),
        "predictores_grid": PREDICTORES,
        "n_columnas_totales": int(len(df.columns) - 1),
        "n_filas": int(len(df)),
        "fecha_min": df["date"].min().isoformat(),
        "fecha_max": df["date"].max().isoformat(),
        "archivo_congelado": str(DESTINO_PARQUET.relative_to(ROOT)),
        "archivo_sha256": _sha256_bytes(DESTINO_PARQUET.read_bytes()),
    }
    DESTINO_MANIFIESTO.write_text(json.dumps(manifiesto, indent=2, ensure_ascii=False))
    return manifiesto


if __name__ == "__main__":
    resultado = descargar_y_congelar()
    print(json.dumps(resultado, indent=2, ensure_ascii=False))
