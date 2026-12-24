from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from prl.quality_value_openap import evaluation, grid

ROOT = Path(__file__).resolve().parents[3]
RUTA_PREDICTORES_DEFECTO = (
    ROOT / "data" / "raw_openap_exp025" / "predictor_ls_returns.parquet"
)
RUTA_SPY_DEFECTO = ROOT / "data" / "raw" / "SPY.parquet"


def _rango_iso(idx: pd.DatetimeIndex) -> list[str | None]:
    if len(idx) == 0:
        return [None, None]
    return [idx[0].strftime("%Y-%m-%d"), idx[-1].strftime("%Y-%m-%d")]


def run(
    ruta_predictores: Path | str = RUTA_PREDICTORES_DEFECTO,
    ruta_spy: Path | str = RUTA_SPY_DEFECTO,
    ventana_inicio: str = "1993-01-31",
    ventana_fin: str = "2025-12-31",
    discovery_fin: str = "2012-09-30",
    validation_fin: str = "2019-04-30",
) -> dict[str, Any]:
    # 1. Carga de predictores y fecha como índice.
    df_pred = pd.read_parquet(ruta_predictores)
    df_pred = df_pred.copy()
    df_pred["date"] = pd.to_datetime(df_pred["date"])
    df_pred = df_pred.set_index("date").sort_index()

    # 2. Carga de SPY, resampleo mensual y retorno decimal.
    df_spy = pd.read_parquet(ruta_spy)
    df_spy = df_spy.copy()
    if not isinstance(df_spy.index, pd.DatetimeIndex):
        df_spy.index = pd.to_datetime(df_spy.index)
    df_spy = df_spy.sort_index()
    spy_ret = df_spy["adj_close"].resample("ME").last().pct_change()

    # 3. Recorte a la ventana de análisis.
    ts_ini = pd.Timestamp(ventana_inicio)
    ts_fin = pd.Timestamp(ventana_fin)
    df_pred = df_pred.loc[ts_ini:ts_fin]
    spy_ret = spy_ret.loc[ts_ini:ts_fin]

    # 4. Conversión a decimal neto y construcción de variantes.
    df_neto = grid.convertir_a_decimal_neto(df_pred, grid.PREDICTORES_GRID)
    df_variantes = grid.construir_variantes(df_neto)

    # 5. Definición de tramos por fecha.
    ts_disc_fin = pd.Timestamp(discovery_fin)
    ts_val_fin = pd.Timestamp(validation_fin)

    mask_disc = df_variantes.index <= ts_disc_fin
    mask_val = (df_variantes.index > ts_disc_fin) & (
        df_variantes.index <= ts_val_fin
    )
    mask_locked = df_variantes.index > ts_val_fin

    validation = df_variantes.loc[mask_val]
    locked = df_variantes.loc[mask_locked]

    # 6. Selección de la variante ganadora por Sharpe en validation.
    sharpe_validation: dict[str, float] = {}
    for variante in grid.GRID:
        sharpe_validation[variante] = float(
            evaluation.sharpe_anualizado(validation[variante])
        )
    ganadora = max(sharpe_validation, key=sharpe_validation.get)

    # 7. Métricas de la ganadora en locked_test.
    ret_ganador = locked[ganadora]
    cagr_ganador = float(evaluation.cagr(ret_ganador))
    sharpe_ganador = float(evaluation.sharpe_anualizado(ret_ganador))
    sortino_ganador = float(evaluation.sortino_anualizado(ret_ganador))
    calmar_ganador = float(evaluation.calmar(ret_ganador))
    dsr_ganador = float(
        evaluation.dsr_variante(ret_ganador, n_trials=grid.N_TRIALS)
    )

    # 8. Benchmarks en locked_test.
    idx_locked = locked.index
    spy_locked = spy_ret.reindex(idx_locked)
    spy_cagr = float(evaluation.cagr(spy_locked))
    spy_sharpe = float(evaluation.sharpe_anualizado(spy_locked))

    cash = pd.Series(0.0, index=idx_locked, dtype=float)
    cash_cagr = float(evaluation.cagr(cash))
    cash_sharpe = float(evaluation.sharpe_anualizado(cash))

    # 9. Bootstrap ganadora vs SPY.
    bootstrap = evaluation.bootstrap_comparacion(
        ret_ganador,
        spy_locked,
        tamano_bloque=6,
        n_replicas=1000,
        seed=0,
    )

    # 10. Placebo sobre predictores fuera de la grilla.
    set_predictores = set(grid.PREDICTORES_GRID)
    columnas_originales = [
        c for c in df_pred.columns if c not in set_predictores
    ]
    df_pred_locked = df_pred.loc[idx_locked]

    pool_medias = pd.Series(
        {
            col: float((df_pred_locked[col] / 100.0).mean())
            for col in columnas_originales
        },
        dtype=float,
    )

    cols_ganadora = grid.GRID[ganadora]
    ret_bruto_ganadora = (
        df_pred_locked[cols_ganadora].div(100.0).mean(axis=1)
    )
    media_real_bruta = float(ret_bruto_ganadora.mean())
    n_senales = len(cols_ganadora)

    placebo = evaluation.control_placebo(
        pool_medias,
        n_senales,
        media_real_bruta,
        n_placebos=1000,
        seed=0,
    )
    placebo_distingue = placebo.get("placebo_distingue")

    # 11. Etiqueta final.
    estado, razon = evaluation.etiqueta(
        cagr_ganador,
        spy_cagr,
        cash_cagr,
        dsr_ganador,
        placebo_distingue,
    )

    # 12. Resultado JSON-serializable.
    resultado: dict[str, Any] = {
        "variante_ganadora": ganadora,
        "sharpe_validation": sharpe_validation,
        "cagr": cagr_ganador,
        "sharpe": sharpe_ganador,
        "sortino": sortino_ganador,
        "calmar": calmar_ganador,
        "dsr": dsr_ganador,
        "benchmarks": {
            "spy": {"cagr": spy_cagr, "sharpe": spy_sharpe},
            "cash": {"cagr": cash_cagr, "sharpe": cash_sharpe},
        },
        "bootstrap": bootstrap,
        "placebo": placebo,
        "etiqueta": [estado, razon],
        "discovery_range": _rango_iso(df_variantes.index[mask_disc]),
        "validation_range": _rango_iso(df_variantes.index[mask_val]),
        "locked_test_range": _rango_iso(df_variantes.index[mask_locked]),
    }
    return resultado
