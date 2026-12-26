from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from prl.intl_factors import evaluation, grid

ROOT = Path(__file__).resolve().parents[3]
DIR_JKP = ROOT / "data" / "raw_jkp_exp026"
DIR_PLACEBO = DIR_JKP / "placebo_pool"
DIR_BENCHMARK = ROOT / "data" / "raw"


def _rango_iso(idx: pd.DatetimeIndex) -> list[str | None]:
    if len(idx) == 0:
        return [None, None]
    return [idx[0].strftime("%Y-%m-%d"), idx[-1].strftime("%Y-%m-%d")]


def _cargar_serie_jkp(archivo: str, region: str, directorio: Path | None = None) -> pd.Series:
    if directorio is None:
        directorio = DIR_JKP
    df = pd.read_parquet(directorio / f"{archivo}.parquet")
    sub = df[df["location"] == region].copy()
    sub["date"] = pd.to_datetime(sub["date"])
    sub = sub.set_index("date").sort_index()
    return sub["ret"].astype(float)


def _retorno_mensual_benchmark(symbol: str) -> pd.Series:
    df = pd.read_parquet(DIR_BENCHMARK / f"{symbol}.parquet")
    df = df.copy()
    if not isinstance(df.index, pd.DatetimeIndex):
        df.index = pd.to_datetime(df.index)
    df = df.sort_index()
    mensual = df["adj_close"].resample("ME").last()
    ret = mensual.pct_change().dropna()
    ret.index = ret.index.to_period("M").to_timestamp("M")
    return ret


def run_familia(
    region: str,
    discovery_fin: str,
    validation_fin: str,
    n_trials: int = grid.N_TRIALS,
) -> dict[str, Any]:
    if region not in grid.REGIONES:
        raise KeyError(region)
    benchmark_symbol = grid.REGIONES[region]

    # 1. Cargar las 3 series JKP para esta región.
    series_por_factor = {
        archivo: _cargar_serie_jkp(archivo, region) for archivo in grid.GRID.values()
    }

    # 2. Cargar benchmark pasivo y alinear índice a fin de mes.
    bench_ret = _retorno_mensual_benchmark(benchmark_symbol)

    # 3. Intersección real de fechas entre las 3 series JKP y el benchmark.
    comunes = None
    for s in series_por_factor.values():
        comunes = s.index if comunes is None else comunes.intersection(s.index)
    comunes = comunes.intersection(bench_ret.index)
    comunes = comunes.sort_values()

    series_por_factor = {k: v.loc[comunes] for k, v in series_por_factor.items()}
    bench_ret = bench_ret.loc[comunes]

    # 4. Construir variantes netas de costo.
    df_variantes = grid.construir_variantes(series_por_factor)

    # 5. Tramos.
    ts_disc_fin = pd.Timestamp(discovery_fin)
    ts_val_fin = pd.Timestamp(validation_fin)

    mask_disc = df_variantes.index <= ts_disc_fin
    mask_val = (df_variantes.index > ts_disc_fin) & (df_variantes.index <= ts_val_fin)
    mask_locked = df_variantes.index > ts_val_fin

    validation = df_variantes.loc[mask_val]
    locked = df_variantes.loc[mask_locked]

    # 6. Selección de ganadora por Sharpe en validation (solo dentro de esta familia).
    sharpe_validation: dict[str, float] = {
        variante: float(evaluation.sharpe_anualizado(validation[variante]))
        for variante in grid.GRID
    }
    ganadora = max(sharpe_validation, key=sharpe_validation.get)

    # 7. Métricas de la ganadora en locked-test.
    ret_ganador = locked[ganadora]
    cagr_ganador = float(evaluation.cagr(ret_ganador))
    sharpe_ganador = float(evaluation.sharpe_anualizado(ret_ganador))
    sortino_ganador = float(evaluation.sortino_anualizado(ret_ganador))
    calmar_ganador = float(evaluation.calmar(ret_ganador))
    dsr_ganador = float(evaluation.dsr_variante(ret_ganador, n_trials=n_trials))

    # 8. Benchmarks en locked-test.
    idx_locked = locked.index
    bench_locked = bench_ret.reindex(idx_locked)
    bench_cagr = float(evaluation.cagr(bench_locked))
    bench_sharpe = float(evaluation.sharpe_anualizado(bench_locked))

    cash = pd.Series(0.0, index=idx_locked, dtype=float)
    cash_cagr = float(evaluation.cagr(cash))
    cash_sharpe = float(evaluation.sharpe_anualizado(cash))

    # 9. Bootstrap ganadora vs benchmark pasivo.
    bootstrap = evaluation.bootstrap_comparacion(
        ret_ganador,
        bench_locked,
        tamano_bloque=6,
        n_replicas=1000,
        seed=0,
    )

    # 10. Placebo: factores fuera de la grilla, misma región, locked-test.
    pool_medias: dict[str, float] = {}
    for archivo in grid.POOL_PLACEBO:
        serie = _cargar_serie_jkp(archivo, region, directorio=DIR_PLACEBO)
        serie_locked = serie.reindex(idx_locked)
        pool_medias[archivo] = float(serie_locked.mean())
    pool_medias_s = pd.Series(pool_medias, dtype=float)

    ret_bruto_ganadora = series_por_factor[grid.GRID[ganadora]].loc[idx_locked]
    media_real_bruta = float(ret_bruto_ganadora.mean())
    n_senales = 1  # cada variante del grid es un solo factor, no una combinación

    placebo = evaluation.control_placebo(
        pool_medias_s,
        n_senales,
        media_real_bruta,
        n_placebos=1000,
        seed=0,
    )
    placebo_distingue = placebo.get("placebo_distingue")

    # 11. Etiqueta.
    estado, razon = evaluation.etiqueta(
        cagr_ganador, bench_cagr, cash_cagr, dsr_ganador, placebo_distingue
    )

    return {
        "region": region,
        "benchmark_symbol": benchmark_symbol,
        "variante_ganadora": ganadora,
        "sharpe_validation_por_variante": sharpe_validation,
        "n_trials_dsr": int(n_trials),
        "cagr": cagr_ganador,
        "sharpe": sharpe_ganador,
        "sortino": sortino_ganador,
        "calmar": calmar_ganador,
        "dsr": dsr_ganador,
        "benchmarks": {
            "pasivo": {"symbol": benchmark_symbol, "cagr": bench_cagr, "sharpe": bench_sharpe},
            "cash": {"cagr": cash_cagr, "sharpe": cash_sharpe},
        },
        "bootstrap": bootstrap,
        "placebo": placebo,
        "etiqueta": [estado, razon],
        "discovery_range": _rango_iso(df_variantes.index[mask_disc]),
        "validation_range": _rango_iso(df_variantes.index[mask_val]),
        "locked_test_range": _rango_iso(df_variantes.index[mask_locked]),
        "n_meses_comunes_totales": int(len(comunes)),
    }
