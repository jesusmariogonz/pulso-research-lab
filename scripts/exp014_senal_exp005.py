"""Señal diaria de la pata EXP-005 de EXP-014 (reverse-winners), SIN cartera propia.

    python scripts/exp014_senal_exp005.py [ruta_tickers_en_cartera.json]

Distinto de `exp005_paper_portfolio.py` (que mantiene su propia cartera
virtual de $1,000 — mecanismo retirado, ver
experiments/EXP-014-etoro-multi-estrategia/CIERRE-SISTEMAS-ANTERIORES.md):
este script NO lleva libro contable propio. Es solo la capa de señal —
qué comprar y qué vender hoy — que EXP-014 usa para colocar órdenes
reales en la cuenta demo de eToro. El estado real (qué se tiene
comprado) lo decide el llamador (el motor de EXP-014), nunca este
script.

Reutiliza, sin reimplementar, el mismo BUCKET_CONGELADO y las mismas
funciones (`detectar_senales`, `es_dia_de_rebalanceo`, los guardarraíles
de cobertura/cierre de sesión) que ya usa y tiene pruebas
`exp005_paper_portfolio.py` — ver ese script para el razonamiento
completo de cada regla. Reglas vigentes desde el 4-dic-2026 (ver
PREREGISTRATION.md de EXP-014, sección 1): entradas diarias al cierre,
reparto de efectivo en partes iguales entre señales del día, sin stop,
salida SOLO el día de rebalanceo (viernes, o jueves si el viernes es
feriado NYSE) de lo que ya no califica.

Salida (JSON a stdout): {"fecha", "es_dia_de_rebalanceo", "comprar_hoy",
"vender_hoy", "cobertura_ok", "motivo_si_no_cobertura"}. El sizing (con
cuánto efectivo comprar cada símbolo) es responsabilidad del llamador —
este script no sabe cuánto capital tiene asignado EXP-014.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

from prl.reverse_winners import features, paper_portfolio as pp
from prl.reverse_winners.exp005 import ajustar_ohlc

ROOT = Path(__file__).resolve().parents[1]
INPUTS_DIR = ROOT / "data" / "raw"
UNIVERSO_PATH = ROOT / "data" / "universes" / "sp1500_short_pressure.txt"

BENCHMARK = "SPY"
MIN_HISTORIA = 252

# Idéntico a BUCKET_CONGELADO de exp005_paper_portfolio.py/exp005_forward_check.py —
# duplicado a propósito (procesos independientes, sin import cruzado) para
# que un cambio accidental en uno no se filtre a los otros sin revisión.
BUCKET_CONGELADO = {
    "umbrales": {
        "vol_realizada_20d": {"direccion": "alto", "percentil": 0.90},
        "drawdown_60d": {"direccion": "bajo", "percentil": 0.90},
        "dist_max20": {"direccion": "bajo", "percentil": 0.90},
        "beta_60d": {"direccion": "alto", "percentil": 0.75},
    }
}


def _leer_universo() -> list[str]:
    return [l.strip() for l in UNIVERSO_PATH.read_text().splitlines() if l.strip()]


def _cargar_datos(universo: list[str], df_bench_adj: pd.DataFrame) -> dict[str, dict]:
    datos: dict[str, dict] = {}
    for symbol in universo:
        ruta = INPUTS_DIR / f"{symbol}.parquet"
        if not ruta.exists():
            continue
        df_raw = pd.read_parquet(ruta).sort_index()
        df_adj = ajustar_ohlc(df_raw).sort_index()
        feat = features.calcular_features_simbolo(df_adj, df_bench_adj.reindex(df_adj.index))
        datos[symbol] = {"df_raw": df_raw, "df_adj": df_adj, "feat": feat}
    return datos


def _tabla_features_elegibles(
    datos: dict[str, dict], fecha: pd.Timestamp, min_historia: int
) -> dict[str, pd.Series]:
    filas: dict[str, pd.Series] = {}
    for symbol, dato in datos.items():
        n_historia = int((dato["df_raw"].index <= fecha).sum())
        if n_historia < min_historia:
            continue
        feat = dato["feat"]
        if fecha not in feat.index:
            continue
        fila = feat.loc[fecha]
        if fila.isna().any():
            continue
        filas[symbol] = fila
    return filas


def senal_de_hoy(tickers_en_cartera: list[str]) -> dict:
    universo = _leer_universo()
    if not list(INPUTS_DIR.glob("*.parquet")):
        return {
            "fecha": None,
            "es_dia_de_rebalanceo": None,
            "comprar_hoy": [],
            "vender_hoy": [],
            "cobertura_ok": False,
            "motivo_si_no_cobertura": (
                f"No hay datos en {INPUTS_DIR} (data/raw vacío) — falta descargar/extraer el "
                "Release de datos congelados (ver data-build.yml) antes de poder correr esto."
            ),
        }

    bench_path = INPUTS_DIR / f"{BENCHMARK}.parquet"
    if not bench_path.exists():
        return {
            "fecha": None,
            "es_dia_de_rebalanceo": None,
            "comprar_hoy": [],
            "vender_hoy": [],
            "cobertura_ok": False,
            "motivo_si_no_cobertura": f"Falta {bench_path} (benchmark {BENCHMARK}) en data/raw.",
        }

    df_bench_raw = pd.read_parquet(bench_path).sort_index()
    df_bench_adj = ajustar_ohlc(df_bench_raw).sort_index()
    calendario = df_bench_adj.index
    fecha = calendario[-1]

    ahora_ny = pd.Timestamp.now(tz="America/New_York")
    if not pp.fecha_ya_cerrada(fecha, ahora_ny):
        return {
            "fecha": str(fecha.date()),
            "es_dia_de_rebalanceo": bool(pp.es_dia_de_rebalanceo(fecha)),
            "comprar_hoy": [],
            "vender_hoy": [],
            "cobertura_ok": False,
            "motivo_si_no_cobertura": (
                f"La sesión de {fecha.date()} aún no cierra (hora NY {ahora_ny:%H:%M}, "
                f"mínimo {pp.HORA_CIERRE_NY[0]:02d}:{pp.HORA_CIERRE_NY[1]:02d})."
            ),
        }

    datos = _cargar_datos(universo, df_bench_adj)
    n_con_precio = sum(
        1
        for t in datos
        if fecha in datos[t]["df_adj"].index and pd.notna(datos[t]["df_adj"]["close"].loc[fecha])
    )
    if not pp.fecha_con_cobertura(n_con_precio, len(datos)):
        return {
            "fecha": str(fecha.date()),
            "es_dia_de_rebalanceo": bool(pp.es_dia_de_rebalanceo(fecha)),
            "comprar_hoy": [],
            "vender_hoy": [],
            "cobertura_ok": False,
            "motivo_si_no_cobertura": (
                f"Solo {n_con_precio}/{len(datos)} símbolos con cierre de {fecha.date()} "
                f"(mínimo {pp.COBERTURA_MINIMA_PRECIOS:.0%})."
            ),
        }

    tabla = _tabla_features_elegibles(datos, fecha, MIN_HISTORIA)
    tickers_califican = set(pp.detectar_senales(tabla, BUCKET_CONGELADO))

    en_cartera = set(tickers_en_cartera)
    comprar_hoy = sorted(tickers_califican - en_cartera)

    # Regla vigente desde 2026-12-22: salida SOLO el día de rebalanceo (viernes, o jueves si el viernes es
    # feriado NYSE). Entre el 19 y el 22-dic se revisó también el miércoles; se revirtió porque con $1 de
    # comisión por operación vender a media semana no es viable. Ver PREREGISTRATION.md.
    rebalanceo = bool(pp.es_dia_de_rebalanceo(fecha))
    vender_hoy = sorted(en_cartera - tickers_califican) if rebalanceo else []

    return {
        "fecha": str(fecha.date()),
        "es_dia_de_rebalanceo": rebalanceo,
        "comprar_hoy": comprar_hoy,
        "vender_hoy": vender_hoy,
        "cobertura_ok": True,
        "motivo_si_no_cobertura": None,
    }


def main() -> None:
    tickers_en_cartera: list[str] = []
    if len(sys.argv) > 1:
        ruta = Path(sys.argv[1])
        if ruta.exists():
            tickers_en_cartera = json.loads(ruta.read_text())
    resultado = senal_de_hoy(tickers_en_cartera)
    print(json.dumps(resultado, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
