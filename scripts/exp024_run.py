"""Corre EXP-024 (Cross-Asset Lead-Lag) contra los datos reales congelados
(data/raw/).

    python3 scripts/exp024_run.py

Escribe runs/EXP-024-cross-asset-lead-lag/<timestamp>/results.json y
runs/EXP-024-cross-asset-lead-lag/<timestamp>/bootstrap_benchmarks.json
(punto 13 del contrato, calculado aparte -- ver IMPLEMENTATION_SPEC.md,
registro de cambios 2026-12-24). Sin LLM: prl.lead_lag.orchestrator es
código determinístico, ya revisado y con sus tests pasando.

5 pares candidatos (ver PREREGISTRATION.md) + 10 pares de pool de
placebo, cada uno con su PROPIA ventana de calendario y split 60/20/20
(fechas calculadas aquí mecánicamente sobre cobertura real, no a mano --
evita errores de transcripción respecto a la tabla de PREREGISTRATION.md,
que se recalculó con el mismo método antes de fijarse).
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from prl.lead_lag.evaluation import comparacion_bootstrap_benchmarks
from prl.lead_lag.orchestrator import backtest_benchmark, backtest_cash, correr_exp024

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

PARES_CANDIDATOS_RAW = [
    ("AMAT", "NVDA"),
    ("TLT", "XLU"),
    ("TLT", "XLF"),
    ("BTC_USD", "COIN"),
    ("XLE", "OXY"),
]

POOL_PLACEBO_RAW = [
    ("XLP", "NVDA"),
    ("XLV", "AMAT"),
    ("GLD", "XLF"),
    ("XLU", "COIN"),
    ("SHY", "OXY"),
    ("XLB", "NVDA"),
    ("IEF", "COIN"),
    ("XLI", "AMAT"),
    ("XLY", "OXY"),
    ("GLD", "NVDA"),
]

TODOS_LOS_PARES = PARES_CANDIDATOS_RAW + POOL_PLACEBO_RAW
UNIVERSO = sorted({t for par in TODOS_LOS_PARES for t in par})

N_TRIALS = 15  # 5 pares x 3 ventanas, fijado en PREREGISTRATION.md


def _cargar_precio(simbolo: str) -> pd.Series:
    df = pd.read_parquet(RAW / f"{simbolo}.parquet")
    return df["adj_close"].astype(float)


def _cargar_dtb3() -> pd.Series:
    df = pd.read_parquet(RAW / "DTB3.parquet")
    return df["value"].astype(float)


def _split_60_20_20(precio_lider: pd.Series, precio_seguidor: pd.Series) -> dict:
    """Split walk-forward 60/20/20 por días calendario sobre la ventana
    común (intersección) del par -- mismo método que EXP-013/023 y que
    PREREGISTRATION.md, Riesgo conocido punto 1: cada par usa SU PROPIA
    ventana máxima disponible, no una ventana global forzada."""
    idx = precio_lider.index.intersection(precio_seguidor.index).sort_values()
    start, end = idx.min(), idx.max()
    total_dias = (end - start).days
    disc_end_calc = start + pd.Timedelta(days=int(total_dias * 0.6))
    val_end_calc = start + pd.Timedelta(days=int(total_dias * 0.8))
    disc_end = idx[idx <= disc_end_calc].max()
    val_end = idx[idx <= val_end_calc].max()
    return {
        "discovery_start": start,
        "discovery_end": disc_end,
        "validation_end": val_end,
        "locked_end": end,
    }


def _armar_candidatos(pares: list[tuple[str, str]], precios: dict[str, pd.Series]) -> list[dict]:
    candidatos = []
    for lider, seguidor in pares:
        sp = _split_60_20_20(precios[lider], precios[seguidor])
        candidatos.append({"lider": lider, "seguidor": seguidor, **sp})
    return candidatos


def main(argv: list[str]) -> int:
    precios = {t: _cargar_precio(t) for t in UNIVERSO}
    precio_spy = _cargar_precio("SPY")
    precios.setdefault("SPY", precio_spy)
    dtb3 = _cargar_dtb3()

    pares_candidatos = _armar_candidatos(PARES_CANDIDATOS_RAW, precios)
    pool_placebo = _armar_candidatos(POOL_PLACEBO_RAW, precios)

    print("Splits por par (calculados sobre cobertura real):")
    for cand in pares_candidatos:
        print(
            f"  {cand['lider']}-{cand['seguidor']}: "
            f"disc {cand['discovery_start'].date()}->{cand['discovery_end'].date()} "
            f"val->{cand['validation_end'].date()} locked->{cand['locked_end'].date()}"
        )

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = ROOT / "runs" / "EXP-024-cross-asset-lead-lag" / ts

    resultado = correr_exp024(
        precios=precios,
        dtb3=dtb3,
        precio_spy=precio_spy,
        pares_candidatos=pares_candidatos,
        pool_placebo=pool_placebo,
        n_trials=N_TRIALS,
        costo_por_lado=0.001,
        run_dir=run_dir,
    )

    print(f"label_global={resultado.get('label_global')}")
    print(f"motivo_global={resultado.get('motivo_global')}")
    print(f"pasaron={resultado.get('pasaron')}")
    print(f"mejor_par_id={resultado.get('mejor_par_id')}")
    print(f"ventana_ganadora={resultado.get('ventana_ganadora')}")
    print(f"n_trials={resultado.get('n_trials')}")
    print(f"placebo={resultado.get('placebo')}")
    print(f"notes={resultado.get('notes')}")

    # Punto 13 del contrato (bootstrap de bloques pareado contra
    # benchmarks) -- evidencia suplementaria, no forma parte de
    # label_global. Solo tiene sentido si algún par pasó el filtro.
    mejor_id = resultado.get("mejor_par_id")
    if mejor_id is not None:
        mejor_res = resultado["resultados_por_par"][mejor_id]
        lider_ganador, seguidor_ganador = mejor_id.rsplit("-", 1)
        ret_ganadora = mejor_res["ret_locked"]
        idx_locked = ret_ganadora.index

        ret_bench_seguidor = backtest_benchmark(precios[seguidor_ganador], seguidor_ganador, idx_locked)
        ret_bench_spy = backtest_benchmark(precio_spy, "SPY", idx_locked.intersection(precio_spy.index))
        ret_bench_cash = backtest_cash(dtb3, idx_locked)

        comparacion = comparacion_bootstrap_benchmarks(
            ret_ganadora,
            {"seguidor_buy_hold": ret_bench_seguidor, "SPY": ret_bench_spy, "cash": ret_bench_cash},
            tamano_bloque=10,
            n_replicas=10000,
            seed=0,
        )
        print(f"bootstrap_vs_benchmarks (fraccion de replicas donde gana la ganadora)={comparacion}")

        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "bootstrap_benchmarks.json").write_text(
            json.dumps(comparacion, indent=2, ensure_ascii=False), encoding="utf-8"
        )

    print(f"run_dir={run_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
