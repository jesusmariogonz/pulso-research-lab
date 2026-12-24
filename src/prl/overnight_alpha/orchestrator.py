from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from prl.overnight_alpha import baselines, evaluation, features, grid, portfolio


def construir_paneles(
    precios_por_simbolo: dict[str, pd.DataFrame],
    calendario: pd.DatetimeIndex,
    min_historia: int = 252,
) -> dict[str, pd.DataFrame]:
    """Construye los paneles anchos a partir de precios crudos por simbolo.

    Cada DataFrame crudo se ajusta una sola vez con
    ``features.ajustar_ohlc`` y se reindexa al calendario maestro. Los
    retornos y la elegibilidad se calculan columna por columna llamando a
    las funciones de ``features`` (nunca reimplementadas aqui).
    """
    cols = list(precios_por_simbolo.keys())

    open_d: dict[str, pd.Series] = {}
    close_d: dict[str, pd.Series] = {}
    ro_d: dict[str, pd.Series] = {}
    ri_d: dict[str, pd.Series] = {}
    rcc_d: dict[str, pd.Series] = {}
    el_d: dict[str, pd.Series] = {}

    for s in cols:
        df_raw = precios_por_simbolo[s]
        df_adj = features.ajustar_ohlc(df_raw)
        df_adj = df_adj.reindex(calendario)

        open_s = df_adj["open"]
        close_s = df_adj["close"]

        open_d[s] = open_s
        close_d[s] = close_s
        ro_d[s] = features.retorno_overnight(open_s, close_s)
        ri_d[s] = features.retorno_intradia(open_s, close_s)
        rcc_d[s] = features.retorno_cierre_a_cierre(close_s)
        el_d[s] = features.elegible(close_s, min_historia=min_historia)

    def _to_df(d: dict[str, pd.Series]) -> pd.DataFrame:
        if not d:
            return pd.DataFrame(index=calendario)
        df = pd.DataFrame(d, index=calendario)
        return df.reindex(columns=cols)

    return {
        "open": _to_df(open_d),
        "close": _to_df(close_d),
        "retorno_overnight": _to_df(ro_d),
        "retorno_intradia": _to_df(ri_d),
        "retorno_cierre_a_cierre": _to_df(rcc_d),
        "elegible": _to_df(el_d),
    }


def run(
    precios: dict[str, pd.DataFrame],
    spy: pd.DataFrame,
    run_dir: Any,
    discovery_start: Any = "2019-01-02",
    discovery_end: Any = "2023-10-31",
    validation_end: Any = "2025-05-30",
    locked_end: Any = "2026-12-23",
    min_historia: int = 252,
    costo_por_lado: float = 0.001,
    n_trials_dsr: int = 16,
    tamano_bloque_bootstrap: int = 10,
    n_replicas_bootstrap: int = 10000,
    n_placebos: int = 1000,
    seed: int = 0,
) -> dict:
    """Orquesta la corrida completa de EXP-021 con datos ya en memoria."""
    # --- 1. Calendario maestro y SPY ajustado -------------------------
    spy_adj = features.ajustar_ohlc(spy)
    spy_index = spy_adj.index
    start_ts = pd.Timestamp(discovery_start)
    end_ts = pd.Timestamp(locked_end)
    calendario = spy_index[(spy_index >= start_ts) & (spy_index <= end_ts)]
    spy_cierre = spy_adj["close"].reindex(calendario)

    # --- 2. Paneles ----------------------------------------------------
    paneles = construir_paneles(precios, calendario, min_historia=min_historia)
    cols = list(paneles["retorno_overnight"].columns)
    elegible_panel = paneles["elegible"]

    # --- 3. Senales ----------------------------------------------------
    ventanas = (5, 20, 60, 126)
    mom_over: dict[int, pd.DataFrame] = {}
    mom_trad: dict[int, pd.DataFrame] = {}
    for w in ventanas:
        d_over = {
            s: features.momentum_overnight(paneles["retorno_overnight"][s], w)
            for s in cols
        }
        d_trad = {
            s: features.momentum_tradicional(paneles["retorno_cierre_a_cierre"][s], w)
            for s in cols
        }
        if cols:
            mom_over[w] = pd.DataFrame(d_over, index=calendario).reindex(columns=cols)
            mom_trad[w] = pd.DataFrame(d_trad, index=calendario).reindex(columns=cols)
        else:
            mom_over[w] = pd.DataFrame(index=calendario)
            mom_trad[w] = pd.DataFrame(index=calendario)

    filtro_spy_serie = features.filtro_tendencia_spy(spy_cierre, 50)

    # --- 4. Retornos forward -------------------------------------------
    ret_overnight_fwd = paneles["retorno_overnight"].shift(-1)
    ret_intradia_fwd = paneles["retorno_intradia"].shift(-1)

    # --- 5. Tramos -----------------------------------------------------
    discovery_end_ts = pd.Timestamp(discovery_end)
    validation_end_ts = pd.Timestamp(validation_end)
    locked_end_ts = pd.Timestamp(locked_end)

    discovery_dates = calendario[calendario <= discovery_end_ts]
    validation_dates = calendario[
        (calendario > discovery_end_ts) & (calendario <= validation_end_ts)
    ]
    locked_dates = calendario[
        (calendario > validation_end_ts) & (calendario <= locked_end_ts)
    ]

    ultima_fecha = calendario[-1] if len(calendario) > 0 else None
    if ultima_fecha is not None:
        locked_eval_dates = locked_dates[locked_dates != ultima_fecha]
    else:
        locked_eval_dates = locked_dates

    dv_dates = calendario[calendario <= validation_end_ts]

    def _compute_selection(
        variant: dict,
        signal_panel: pd.DataFrame,
        filtro_serie: pd.Series,
        dates: pd.DatetimeIndex,
    ) -> dict[pd.Timestamp, dict]:
        seleccion: dict[pd.Timestamp, dict] = {}
        for t in dates:
            if ultima_fecha is not None and t == ultima_fecha:
                continue
            elegibles_hoy = elegible_panel.loc[t]
            senal_hoy = signal_panel.loc[t]
            f_val = filtro_serie.loc[t]
            if pd.isna(f_val):
                filtro_hoy: Any = None
            else:
                filtro_hoy = bool(f_val)
            sel = grid.aplicar_variante(
                variant, senal_hoy, elegibles_hoy, filtro_hoy
            )
            seleccion[t] = sel
        return seleccion

    # --- 6. Grilla sobre discovery+validation --------------------------
    variantes = grid.build_grid()
    sharpe_validation: dict[str, float] = {}

    for variant in variantes:
        vid = variant["variant_id"]
        w = variant["ventana"]
        direccion = variant["direccion"]

        sel = _compute_selection(
            variant, mom_over[w], filtro_spy_serie, dv_dates
        )
        ret_serie = portfolio.retorno_variante_serie(
            sel,
            ret_overnight_fwd,
            direccion,
            costo_por_lado=costo_por_lado,
        )
        if len(ret_serie) > 0:
            ret_val = ret_serie[ret_serie.index.isin(validation_dates)]
        else:
            ret_val = ret_serie
        sh = evaluation.sharpe_anualizado(ret_val)
        sharpe_validation[vid] = float(sh)

    # --- 7. Eleccion del ganador ---------------------------------------
    best_vid: str | None = None
    best_sharpe: float | None = None
    for vid in sorted(sharpe_validation.keys()):
        sh = sharpe_validation[vid]
        if sh is None or math.isnan(sh):
            sh_cmp = float("-inf")
        else:
            sh_cmp = sh
        if best_sharpe is None or sh_cmp > best_sharpe:
            best_sharpe = sh_cmp
            best_vid = vid

    winner: dict | None = None
    for v in variantes:
        if v["variant_id"] == best_vid:
            winner = v
            break
    if winner is None:
        winner = variantes[0]
        best_vid = winner["variant_id"]

    w_win = winner["ventana"]
    dir_win = winner["direccion"]

    # --- 8. Corrida en locked: ganador + baselines ---------------------
    sel_winner_locked = _compute_selection(
        winner, mom_over[w_win], filtro_spy_serie, locked_eval_dates
    )
    neto_winner_locked = portfolio.retorno_variante_serie(
        sel_winner_locked,
        ret_overnight_fwd,
        dir_win,
        costo_por_lado=costo_por_lado,
    )

    sel_trad_locked = _compute_selection(
        winner, mom_trad[w_win], filtro_spy_serie, locked_eval_dates
    )
    neto_trad_locked = portfolio.retorno_variante_serie(
        sel_trad_locked,
        ret_overnight_fwd,
        dir_win,
        costo_por_lado=costo_por_lado,
    )

    neto_intradia_locked = portfolio.retorno_variante_serie(
        sel_winner_locked,
        ret_intradia_fwd,
        dir_win,
        costo_por_lado=costo_por_lado,
    )

    spy_bh = baselines.baseline_spy_buy_hold(spy_cierre)
    spy_locked = spy_bh.reindex(locked_eval_dates)
    cash_locked = baselines.baseline_cash(locked_eval_dates)

    neto_winner_locked = neto_winner_locked.reindex(locked_eval_dates)
    neto_trad_locked = neto_trad_locked.reindex(locked_eval_dates)
    neto_intradia_locked = neto_intradia_locked.reindex(locked_eval_dates)

    # --- 9. DSR --------------------------------------------------------
    dsr = float(
        evaluation.dsr_variante(neto_winner_locked, n_trials=n_trials_dsr)
    )

    # --- 10. Bootstrap -------------------------------------------------
    boot_spy = evaluation.bootstrap_comparacion(
        neto_winner_locked,
        spy_locked,
        tamano_bloque=tamano_bloque_bootstrap,
        n_replicas=n_replicas_bootstrap,
        seed=seed,
    )
    boot_trad = evaluation.bootstrap_comparacion(
        neto_winner_locked,
        neto_trad_locked,
        tamano_bloque=tamano_bloque_bootstrap,
        n_replicas=n_replicas_bootstrap,
        seed=seed,
    )

    # --- 11. Placebo ---------------------------------------------------
    fwd_locked = ret_overnight_fwd.reindex(index=locked_eval_dates)
    elig_locked = elegible_panel.reindex(index=locked_eval_dates)

    pool_parts: list[pd.Series] = []
    for t in locked_eval_dates:
        row_fwd = fwd_locked.loc[t]
        row_elig = elig_locked.loc[t]
        mask = row_elig.fillna(False).astype(bool)
        vals = row_fwd[mask].dropna()
        if len(vals) > 0:
            pool_parts.append(vals)

    if pool_parts:
        pool_serie = pd.concat(pool_parts, ignore_index=True)
    else:
        pool_serie = pd.Series(dtype=float)

    n_senales = 0
    selected_vals: list[float] = []
    for t, sel in sel_winner_locked.items():
        fwd_row = ret_overnight_fwd.loc[t]
        longs = sel["long"]
        shorts = sel["short"]
        for sym in longs:
            if sym in fwd_row.index:
                val = fwd_row.loc[sym]
                if pd.notna(val):
                    selected_vals.append(float(val))
        for sym in shorts:
            if sym in fwd_row.index:
                val = fwd_row.loc[sym]
                if pd.notna(val):
                    # Retorno en la direccion operada (short: signo invertido)
                    selected_vals.append(-float(val))
        n_senales += len(longs) + len(shorts)

    if selected_vals:
        media_real_bruta = float(np.mean(selected_vals))
    else:
        media_real_bruta = float("nan")

    placebo = evaluation.control_placebo(
        pool_serie,
        n_senales,
        media_real_bruta,
        n_placebos=n_placebos,
        seed=seed,
    )

    # --- 12. CAGR y etiqueta -------------------------------------------
    cagr_ganador = float(evaluation.cagr(neto_winner_locked))
    cagr_spy = float(evaluation.cagr(spy_locked))
    cagr_trad = float(evaluation.cagr(neto_trad_locked))
    label, motivo = evaluation.etiqueta(
        cagr_ganador,
        cagr_spy,
        cagr_trad,
        dsr,
        placebo.get("placebo_distingue"),
    )

    # --- 13. Metricas y results.json -----------------------------------
    def _frac_pos(seleccion: dict) -> float:
        if len(seleccion) == 0:
            return 0.0
        with_pos = sum(
            1
            for t in seleccion
            if (len(seleccion[t]["long"]) + len(seleccion[t]["short"])) > 0
        )
        return float(with_pos) / float(len(seleccion))

    def _metrica_serie(serie: pd.Series, frac_pos: float) -> dict:
        return {
            "cagr": float(evaluation.cagr(serie)),
            "sharpe_anualizado": float(evaluation.sharpe_anualizado(serie)),
            "media_diaria": (
                float(serie.mean()) if len(serie) > 0 else float("nan")
            ),
            "frac_dias_con_posicion": float(frac_pos),
        }

    frac_winner = _frac_pos(sel_winner_locked)
    frac_trad = _frac_pos(sel_trad_locked)

    metricas_locked = {
        "ganador": _metrica_serie(neto_winner_locked, frac_winner),
        "spy_buy_hold": _metrica_serie(spy_locked, 1.0),
        "cash": _metrica_serie(cash_locked, 0.0),
        "momentum_tradicional": _metrica_serie(neto_trad_locked, frac_trad),
        "intradia_equivalente": _metrica_serie(
            neto_intradia_locked, frac_winner
        ),
    }

    notes = [
        "El precio de subasta (open) es una aproximacion del precio "
        "ejecutable: limitacion declarada en PREREGISTRATION.md.",
        "Ventanas de 2/5/10 sesiones fuera de alcance en v1.",
        "Dia-de-semana y VIX no se usan como dimension de grilla.",
    ]

    n_simbolos = len(precios)
    results: dict[str, Any] = {
        "experiment": "EXP-021",
        "n_simbolos_universo": n_simbolos,
        "n_simbolos_con_datos": n_simbolos,
        "calendario": {
            "fecha_min": (
                str(calendario[0].date()) if len(calendario) > 0 else None
            ),
            "fecha_max": (
                str(calendario[-1].date()) if len(calendario) > 0 else None
            ),
            "n_discovery": int(len(discovery_dates)),
            "n_validation": int(len(validation_dates)),
            "n_locked": int(len(locked_dates)),
        },
        "n_variantes_grid_total": int(len(variantes)),
        "sharpe_validation_por_variante": sharpe_validation,
        "variant_id_ganador": best_vid,
        "metricas_locked": metricas_locked,
        "dsr": dsr,
        "n_trials_dsr": int(n_trials_dsr),
        "bootstrap_vs_spy": boot_spy,
        "bootstrap_vs_momentum_tradicional": boot_trad,
        "placebo": placebo,
        "label": label,
        "motivo": motivo,
        "notes": notes,
    }

    if run_dir is not None:
        run_path = Path(run_dir)
        run_path.mkdir(parents=True, exist_ok=True)
        (run_path / "results.json").write_text(
            json.dumps(results, indent=2, default=str),
            encoding="utf-8",
        )

    return results
