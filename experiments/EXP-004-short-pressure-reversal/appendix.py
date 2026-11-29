"""Apéndice de verificación e inferencia detallada de EXP-004.

No es parte de la corrida oficial (`prl.short_pressure.exp004.run`):
reutiliza sus mismas piezas privadas (construcción de tablas por
fecha, grilla, evaluación) para (1) verificar primero que reproduce
exactamente los números ya publicados en `results.json`, y solo
después (2) calcular la derivación paso a paso del Deflated Sharpe
Ratio y la sensibilidad completa de las 140 variantes por cada
dimensión de la grilla — detalle que `run()` no expone porque no lo
necesita para la etiqueta final.

Uso:
    python experiments/EXP-004-short-pressure-reversal/appendix.py \
        data/raw \
        data/raw/finra_short_volume/short_volume_consolidado.parquet \
        data/raw/finra_short_interest/short_interest_consolidado.parquet \
        data/universes/sp1500_short_pressure.txt \
        experiments/EXP-004-short-pressure-reversal/run_real/results.json \
        experiments/EXP-004-short-pressure-reversal/appendix.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from prl.short_pressure import exp004, evaluation, features, grid


def _preparar(inputs_dir, short_volume_path, short_interest_path, universo_path):
    inputs_dir = Path(inputs_dir)
    universo = exp004._leer_universo(universo_path)

    precios: dict[str, pd.DataFrame] = {}
    for simbolo in universo:
        ruta = inputs_dir / f"{simbolo}.parquet"
        if not ruta.exists():
            continue
        df = pd.read_parquet(ruta)
        if df.empty:
            continue
        df = df.sort_index()
        if not isinstance(df.index, pd.DatetimeIndex):
            df.index = pd.to_datetime(df.index)
        df = exp004.ajustar_ohlc(df)
        precios[simbolo] = df

    calendario = pd.DatetimeIndex(
        sorted(set().union(*[set(df.index) for df in precios.values()]))
    )

    sv = pd.read_parquet(short_volume_path)
    si = pd.read_parquet(short_interest_path)
    sv_grupos = {str(k): v for k, v in sv.groupby("symbol", sort=False)} if not sv.empty else {}
    si_grupos = {str(k): v for k, v in si.groupby("symbol", sort=False)} if not si.empty else {}

    horizontes = (5, 10, 20)
    features_por_simbolo: dict[str, pd.DataFrame] = {}
    retornos_forward: dict[str, dict[int, pd.Series]] = {}

    for simbolo, df in precios.items():
        sv_simbolo = exp004._grupo_o_vacio(
            sv_grupos, simbolo, ["date", "symbol", "short_volume_ratio"]
        )
        si_simbolo = exp004._grupo_o_vacio(
            si_grupos,
            simbolo,
            ["symbol", "settlement_date", "days_to_cover", "short_interest_change_pct"],
        )
        feats = features.calcular_features_simbolo(df, sv_simbolo, si_simbolo).copy()
        for col in ("short_volume_ratio", "days_to_cover", "short_interest_change_pct"):
            if col in feats.columns:
                feats[col] = feats[col].ffill()
        features_por_simbolo[simbolo] = feats
        retornos_forward[simbolo] = {
            h: exp004.retorno_forward(df["close"], h) for h in horizontes
        }

    discovery_start_ts = pd.Timestamp("2019-02-01")
    discovery_end_ts = pd.Timestamp("2022-12-31")
    validation_end_ts = pd.Timestamp("2024-06-30")
    locked_end_ts = pd.Timestamp("2026-11-01")
    paso_dias = 10
    min_historia = 252
    max_h = max(horizontes)

    candidatas = calendario[
        (calendario >= discovery_start_ts) & (calendario <= locked_end_ts)
    ][::paso_dias]
    fechas_corte = [
        pd.Timestamp(f)
        for f in candidatas
        if int(calendario.searchsorted(f)) + max_h < len(calendario)
    ]
    fechas_discovery = [f for f in fechas_corte if f < discovery_end_ts]
    fechas_validation = [
        f for f in fechas_corte if discovery_end_ts <= f <= validation_end_ts
    ]

    datos_por_fecha = {}
    for fecha in fechas_corte:
        d = exp004._construir_tabla_fecha(
            fecha, precios, features_por_simbolo, retornos_forward, horizontes, min_historia
        )
        if d is not None:
            datos_por_fecha[fecha] = d

    return datos_por_fecha, fechas_discovery, fechas_validation


def _media_validation(variante, fechas_validation, datos_por_fecha, col_principal):
    valores = {}
    for fecha in fechas_validation:
        datos_fecha = datos_por_fecha.get(fecha)
        if datos_fecha is None:
            continue
        mask = grid.aplicar_bucket(variante, datos_fecha["tabla"])
        seleccionados = mask[mask].index
        if len(seleccionados) == 0:
            continue
        vals = datos_fecha["retornos"].loc[seleccionados, col_principal].dropna()
        if len(vals) > 0:
            valores[fecha] = float(vals.mean())
    serie = pd.Series(valores, dtype=float).sort_index()
    media = float(serie.mean()) if len(serie) > 0 else float("nan")
    return media, serie


def main(inputs_dir, short_volume_path, short_interest_path, universo_path, results_path, salida_path):
    resultado_publicado = json.loads(Path(results_path).read_text())
    vid_ganador = resultado_publicado["variant_id_ganador"]
    dsr_publicado = resultado_publicado["dsr"]

    datos_por_fecha, fechas_discovery, fechas_validation = _preparar(
        inputs_dir, short_volume_path, short_interest_path, universo_path
    )
    col_principal = "retorno_10d"
    todas = grid.build_grid()

    # ---------------------------------------------------------------- #
    # Verificación: reproducir el ganador y su DSR antes de calcular
    # nada nuevo.
    # ---------------------------------------------------------------- #
    medias_todas = {}
    series_todas = {}
    for v in todas:
        vid = str(v["variant_id"])
        media, serie = _media_validation(v, fechas_validation, datos_por_fecha, col_principal)
        medias_todas[vid] = media
        series_todas[vid] = serie

    serie_ganador = series_todas[vid_ganador]
    dsr_recalculado = evaluation.deflated_sharpe_ratio(serie_ganador, n_trials=len(todas))

    assert abs(dsr_recalculado - dsr_publicado) < 1e-6, (
        f"DSR recalculado ({dsr_recalculado}) no coincide con el publicado ({dsr_publicado})"
    )
    print(f"Verificación OK: DSR recalculado {dsr_recalculado:.10f} == publicado {dsr_publicado:.10f}")

    # ---------------------------------------------------------------- #
    # Derivación paso a paso del DSR del ganador.
    # ---------------------------------------------------------------- #
    r = serie_ganador.dropna().to_numpy(dtype=float)
    n = r.size
    mean_daily = float(np.mean(r))
    std_daily = float(np.std(r, ddof=1))
    sr = mean_daily / std_daily
    s = pd.Series(r)
    g3 = float(s.skew())
    g4 = float(s.kurt()) + 3.0
    term_one = 1.0
    term_skew = -g3 * sr
    term_kurt = (g4 - 1.0) / 4.0 * sr**2
    numerator = term_one + term_skew + term_kurt
    denominator = n - 1
    variance_sr = numerator / denominator
    sr_std = math.sqrt(variance_sr)
    n_trials = len(todas)
    euler = 0.5772156649015329
    z1 = float(norm.ppf(1.0 - 1.0 / n_trials))
    z2 = float(norm.ppf(1.0 - 1.0 / (n_trials * math.e)))
    part1 = (1.0 - euler) * z1
    part2 = euler * z2
    expected_max_z = part1 + part2
    sr0 = sr_std * expected_max_z
    z_stat = (sr - sr0) / sr_std
    dsr = float(norm.cdf(z_stat))

    dsr_derivacion = {
        "n": n, "mean": mean_daily, "std": std_daily, "sr": sr,
        "skew": g3, "kurtosis": g4,
        "term_one": term_one, "term_skew": term_skew, "term_kurt": term_kurt,
        "numerator": numerator, "denominator": denominator,
        "variance_sr": variance_sr, "sr_std": sr_std,
        "n_trials": n_trials, "z1": z1, "z2": z2,
        "part1": part1, "part2": part2, "expected_max_z": expected_max_z,
        "sr0": sr0, "z_stat": z_stat, "dsr": dsr,
    }

    # Sensibilidad por n_trials declarado (igual criterio que EXP-002).
    sensitivity_n_trials = []
    for nt in (1, 10, 50, 140, 500):
        if nt == 1:
            sensitivity_n_trials.append({"n_trials": 1, "dsr": float(norm.cdf(sr / sr_std))})
        else:
            dsr_nt = evaluation.deflated_sharpe_ratio(serie_ganador, n_trials=nt)
            sensitivity_n_trials.append({"n_trials": nt, "dsr": float(dsr_nt)})

    # ---------------------------------------------------------------- #
    # Sensibilidad completa de las 140 variantes, agrupada por cada
    # dimensión de la grilla (media de validación en el horizonte
    # principal, 10 días).
    # ---------------------------------------------------------------- #
    filas = []
    for v in todas:
        vid = str(v["variant_id"])
        filas.append({
            "variant_id": vid,
            "umbral_short_pressure": v["umbral_short_pressure"],
            "umbral_price_exhaustion": v["umbral_price_exhaustion"],
            "n_confirmaciones": len(v["confirmaciones"]),
            "media_validation": medias_todas[vid],
        })
    df_sens = pd.DataFrame(filas)
    df_validas = df_sens.dropna(subset=["media_validation"])

    def _agrupar(col):
        g = df_validas.groupby(col)["media_validation"]
        return {
            str(k): {"n": int(v.count()), "media": float(v.mean()), "mediana": float(v.median())}
            for k, v in g
        }

    sensibilidad_grilla = {
        "umbral_short_pressure": _agrupar("umbral_short_pressure"),
        "umbral_price_exhaustion": _agrupar("umbral_price_exhaustion"),
        "n_confirmaciones": _agrupar("n_confirmaciones"),
        "n_variantes_con_senal_en_validation": int(len(df_validas)),
        "n_variantes_sin_senal_en_validation": int(len(df_sens) - len(df_validas)),
        "mejor_variante": str(df_validas.loc[df_validas["media_validation"].idxmax(), "variant_id"]),
        "mejor_media": float(df_validas["media_validation"].max()),
        "peor_variante": str(df_validas.loc[df_validas["media_validation"].idxmin(), "variant_id"]),
        "peor_media": float(df_validas["media_validation"].min()),
    }

    apendice = {
        "verificado_contra_results_json": True,
        "dsr_derivacion": dsr_derivacion,
        "sensitivity_n_trials": sensitivity_n_trials,
        "sensibilidad_grilla": sensibilidad_grilla,
    }
    Path(salida_path).write_text(json.dumps(apendice, indent=2, sort_keys=True), encoding="utf-8")
    print(f"Escrito: {salida_path}")


if __name__ == "__main__":
    main(*sys.argv[1:7])
