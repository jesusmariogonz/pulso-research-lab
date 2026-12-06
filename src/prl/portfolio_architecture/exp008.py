from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from prl.portfolio_architecture import adapters, baseline, backtest, evaluation, portfolios

CANDIDATAS = [
    "A_time_series_momentum",
    "B_trend_following",
    "C_momentum_breakout",
    "D_mean_reversion_rsi2",
]


def _limpiar_json(obj: Any) -> Any:
    """Convierte NaN/NaT/inf a None y tipos numpy a tipos Python nativos."""
    if isinstance(obj, dict):
        return {str(k): _limpiar_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_limpiar_json(v) for v in obj]
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        obj = float(obj)
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, pd.Timestamp):
        if pd.isna(obj):
            return None
        return obj.isoformat()
    if obj is pd.NaT:
        return None
    try:
        if pd.isna(obj):
            return None
    except (TypeError, ValueError):
        pass
    return obj


def run(data_dir: Path, run_dir: Path) -> dict:
    data_dir = Path(data_dir)
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)

    baseline_path = data_dir / "baseline_p0_full_period.json"
    rolling_path = data_dir / "rolling_windows_por_candidata.json"

    with baseline_path.open("r", encoding="utf-8") as f:
        baseline_json = json.load(f)
    with rolling_path.open("r", encoding="utf-8") as f:
        rolling_json = json.load(f)

    candidatas = CANDIDATAS

    curvas_candidatas: dict[str, pd.DataFrame] = {}
    retornos_candidatas: dict[str, pd.Series] = {}
    for c in candidatas:
        serie = baseline_json["candidatas_a_d_capital_pleno"][c]["serie"]
        curva = adapters.serie_a_dataframe(serie)
        curvas_candidatas[c] = curva
        retornos_candidatas[c] = adapters.retornos_diarios(curva)

    grilla = portfolios.grilla_pesos(candidatas, paso=0.1, peso_maximo=0.5)
    vol = {c: baseline.volatilidad_anualizada(curvas_candidatas[c]) for c in candidatas}
    nombrados = [
        ("P1_equal_weight", portfolios.pesos_equal_weight(candidatas)),
        ("P2_volatility_weight", portfolios.pesos_volatility_weight(vol)),
    ]
    configuraciones = [(f"grilla_{i:03d}", pesos) for i, pesos in enumerate(grilla)] + nombrados
    n_trials = len(configuraciones)

    # Validar que las 5 ventanas compartan test_start/test_end entre candidatas
    ventanas_por_candidata: dict[str, dict[int, dict]] = {}
    for c in candidatas:
        ventanas_por_candidata[c] = {int(v["window"]): v for v in rolling_json[c]}

    numeros_ventana = sorted(ventanas_por_candidata[candidatas[0]].keys())
    if len(numeros_ventana) != 5:
        raise ValueError(f"se esperaban 5 ventanas, se encontraron {len(numeros_ventana)}")

    ventanas_meta: list[dict] = []
    for w in numeros_ventana:
        ref = ventanas_por_candidata[candidatas[0]][w]
        ref_ts = ref["test_start"]
        ref_te = ref["test_end"]
        for c in candidatas[1:]:
            v = ventanas_por_candidata[c].get(w)
            if v is None:
                raise ValueError(f"ventana {w} faltante para candidata '{c}'")
            if v["test_start"] != ref_ts or v["test_end"] != ref_te:
                raise ValueError(
                    f"límites de test inconsistentes en ventana {w} para candidata '{c}': "
                    f"{v['test_start']}..{v['test_end']} != {ref_ts}..{ref_te}"
                )
        ventanas_meta.append(
            {
                "window": w,
                "train_start": pd.Timestamp(ref["train_start"]),
                "test_start": pd.Timestamp(ref_ts),
                "test_end": pd.Timestamp(ref_te),
            }
        )

    resultados_config: list[dict] = []

    for nombre, pesos in configuraciones:
        # Periodo completo
        retornos_combinados = adapters.combinar_portafolio(retornos_candidatas, pesos)
        curva = adapters.equity_desde_retornos(retornos_combinados, 100.0)

        metricas_full = {
            "cagr": baseline.cagr(curva),
            "max_drawdown": baseline.max_drawdown(curva),
            "volatilidad_anualizada": baseline.volatilidad_anualizada(curva),
            "sharpe": baseline.sharpe(curva),
            "sortino": baseline.sortino(curva),
            "calmar": baseline.calmar(curva),
            "var_historico": baseline.var_historico(curva, nivel=0.95),
            "cvar_historico": baseline.cvar_historico(curva, nivel=0.95),
        }

        dsr = evaluation.deflated_sharpe_ratio(retornos_combinados, n_trials)

        metricas_ventanas: list[dict] = []
        for meta in ventanas_meta:
            w = meta["window"]
            retornos_ventana_dict: dict[str, pd.Series] = {}
            for c in candidatas:
                v = ventanas_por_candidata[c][w]
                curva_v = adapters.serie_a_dataframe(v["curva_train_a_test"])
                retornos_ventana_dict[c] = adapters.retornos_diarios(curva_v)

            retornos_ventana = adapters.combinar_portafolio(retornos_ventana_dict, pesos)
            _, oos = backtest.dividir_train_oos(
                retornos_ventana,
                meta["train_start"],
                meta["test_start"],
                meta["test_end"],
            )
            metricas_ventanas.append(backtest.metricas_ventana(oos))

        ventanas_positivas = backtest.ventanas_positivas(metricas_ventanas)
        alguna_insuficiente = any(m["sharpe"] is None for m in metricas_ventanas)
        aporte_max = backtest.aporte_maximo_pct(metricas_ventanas)
        etiqueta = evaluation.etiqueta_walkforward(
            ventanas_positivas, 5, aporte_max, alguna_insuficiente
        )

        resultados_config.append(
            {
                "nombre": nombre,
                "pesos": dict(pesos),
                "metricas_periodo_completo": metricas_full,
                "dsr": dsr,
                "ventanas_oos": metricas_ventanas,
                "ventanas_positivas": ventanas_positivas,
                "aporte_maximo_ventana_pct": aporte_max,
                "etiqueta_walkforward": etiqueta,
            }
        )

    resultado = {
        "n_trials": n_trials,
        "candidatas": candidatas,
        "configuraciones": resultados_config,
    }

    resultado_limpio = _limpiar_json(resultado)
    out_path = run_dir / "results.json"
    out_path.write_text(
        json.dumps(resultado_limpio, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )
    return resultado_limpio
