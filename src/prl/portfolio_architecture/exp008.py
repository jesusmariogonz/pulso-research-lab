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


# =====================================================================
# Adenda (2026-12-24): overlay E, P3-P8 y unificación de n_trials.
#
# A diferencia de `run()` (grilla sin overlay + P1 + P2, 148
# configuraciones, pesos FIJOS sin ninguna selección a partir de
# datos), esta sección agrega:
#
#   - la MISMA grilla de 146 combinaciones con el overlay E encendido
#     (`grilla_overlay_{i:03d}`), 292 en total entre ambas;
#   - P7 (Baseline + Regime Overlay): pesos fijos de producción (P0)
#     con el overlay encendido — tampoco selecciona nada de los datos;
#   - P3 (Risk Parity), P4 (Calmar Optimization), P5 (Sharpe
#     Optimization), P6 (Minimum Drawdown) y P8 (mejor combinación
#     restringida por robustez): estos SÍ seleccionan pesos a partir de
#     datos, y lo hacen POR VENTANA walk-forward (no con un único peso
#     fijo global) — ver razón en el docstring de
#     `_configuracion_por_ventana` más abajo.
#
# `n_trials` final = 146 (grilla) + 146 (grilla+overlay) + 2 (P1, P2)
# + 6 (P3..P8) = 300, calculado como `len(configuraciones)` tal cual
# (sin redondear, mismo criterio que la versión original con 148).
#
# Esta adenda se escribió a mano (no vía el ciclo DeepSeek-TDD que sí
# se usó para las piezas de bajo nivel `adapters.aplicar_overlay`,
# `portfolios.pesos_risk_parity` y `portfolios.vecinos_grilla`): dada
# la importancia crítica de no filtrar información de OOS hacia la
# selección de pesos entre ventanas que se solapan, se priorizó
# verificación directa (tests exhaustivos + comparación manual contra
# `runs/exp008_grilla_20261206/results.json`) sobre el ciclo
# automático. Declarado explícito, no en silencio.
# =====================================================================

METRICAS_PERIODO_COMPLETO_CAMPOS = (
    "cagr",
    "max_drawdown",
    "volatilidad_anualizada",
    "sharpe",
    "sortino",
    "calmar",
    "var_historico",
    "cvar_historico",
)


def _metricas_full(curva: pd.DataFrame) -> dict[str, float]:
    """Las 8 métricas de periodo completo, idénticas a las de `run()`."""
    return {
        "cagr": baseline.cagr(curva),
        "max_drawdown": baseline.max_drawdown(curva),
        "volatilidad_anualizada": baseline.volatilidad_anualizada(curva),
        "sharpe": baseline.sharpe(curva),
        "sortino": baseline.sortino(curva),
        "calmar": baseline.calmar(curva),
        "var_historico": baseline.var_historico(curva, nivel=0.95),
        "cvar_historico": baseline.cvar_historico(curva, nivel=0.95),
    }


def _cargar_exposure(data_dir: Path) -> pd.Series:
    """Carga `overlay_exposure_e.json` como una `pd.Series` indexada por fecha."""
    path = data_dir / "overlay_exposure_e.json"
    with path.open("r", encoding="utf-8") as f:
        datos = json.load(f)
    serie = datos["serie"]
    fechas = pd.to_datetime([fila["date"] for fila in serie])
    valores = [float(fila["exposure"]) for fila in serie]
    exposure = pd.Series(valores, index=fechas, dtype=float)
    exposure.index.name = "date"
    return exposure.sort_index()


def _pesos_p0(baseline_json: dict, candidatas: list[str]) -> dict[str, float]:
    """Pesos fijos de P0 (producción), tomados de `baseline_json["pesos"]`.

    D (Mean Reversion RSI2) nunca es parte de P0: peso 0.0, no se omite.
    """
    mapa_bucket = {
        "A_time_series_momentum": "largo_plazo",
        "B_trend_following": "mediano_plazo",
        "C_momentum_breakout": "riesgo_alto",
    }
    pesos_prod = baseline_json["pesos"]
    pesos = {c: float(pesos_prod[mapa_bucket[c]]) for c in candidatas if c in mapa_bucket}
    pesos["D_mean_reversion_rsi2"] = 0.0
    return {c: pesos[c] for c in candidatas}


def _validar_ventanas(rolling_json: dict, candidatas: list[str]) -> list[dict]:
    """Misma validación de consistencia de ventanas que `run()`, factorizada."""
    ventanas_por_candidata: dict[str, dict[int, dict]] = {}
    for c in candidatas:
        ventanas_por_candidata[c] = {int(v["window"]): v for v in rolling_json[c]}

    numeros_ventana = sorted(ventanas_por_candidata[candidatas[0]].keys())
    if len(numeros_ventana) != 5:
        raise ValueError(f"se esperaban 5 ventanas, se encontraron {len(numeros_ventana)}")

    ventanas_meta: list[dict] = []
    for w in numeros_ventana:
        ref = ventanas_por_candidata[candidatas[0]][w]
        ref_ts, ref_te = ref["test_start"], ref["test_end"]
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
                "datos": {c: ventanas_por_candidata[c][w] for c in candidatas},
            }
        )
    return ventanas_meta


def _retornos_candidata_ventana(meta: dict, c: str) -> pd.Series:
    curva = adapters.serie_a_dataframe(meta["datos"][c]["curva_train_a_test"])
    return adapters.retornos_diarios(curva)


def _train_por_candidata(meta: dict, candidatas: list[str]) -> dict[str, pd.Series]:
    """Retornos de SOLO el tramo TRAIN de esta ventana, por candidata."""
    out: dict[str, pd.Series] = {}
    for c in candidatas:
        r = _retornos_candidata_ventana(meta, c)
        train, _ = backtest.dividir_train_oos(r, meta["train_start"], meta["test_start"], meta["test_end"])
        out[c] = train
    return out


def _oos_de_ventana(
    meta: dict,
    candidatas: list[str],
    pesos: dict[str, float],
    exposure: pd.Series | None = None,
) -> dict:
    """Métricas OOS de una ventana para unos pesos ya elegidos (fijos o por ventana).

    Combina la ventana COMPLETA (train+test) y luego separa OOS — mismo
    orden de operaciones que `run()`, para que los números de las
    configuraciones de peso fijo (grilla/P1/P2/P7) salgan idénticos a
    los ya publicados en `runs/exp008_grilla_20261206/results.json`.
    """
    completa = {c: _retornos_candidata_ventana(meta, c) for c in candidatas}
    ret_ventana = adapters.combinar_portafolio(completa, pesos)
    if exposure is not None and len(ret_ventana) > 0:
        ret_ventana = adapters.aplicar_overlay(ret_ventana, exposure)
    _, oos = backtest.dividir_train_oos(ret_ventana, meta["train_start"], meta["test_start"], meta["test_end"])
    return backtest.metricas_ventana(oos)


def _evaluar_grilla_en_train(train_dict: dict[str, pd.Series], grilla: list[dict[str, float]]) -> dict[str, list[float]]:
    """Calmar, Sharpe y Max DD de TRAIN para cada una de las 146 combinaciones."""
    calmars: list[float] = []
    sharpes: list[float] = []
    maxdds: list[float] = []
    for pesos in grilla:
        ret = adapters.combinar_portafolio(train_dict, pesos)
        if len(ret) < 2:
            calmars.append(float("nan"))
            sharpes.append(float("nan"))
            maxdds.append(float("nan"))
            continue
        curva = adapters.equity_desde_retornos(ret, 100.0)
        calmars.append(baseline.calmar(curva))
        sharpes.append(baseline.sharpe(curva))
        maxdds.append(baseline.max_drawdown(curva))
    return {"calmar": calmars, "sharpe": sharpes, "max_drawdown": maxdds}


def _es_nan(v: float | None) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def _mejor_indice(valores: list[float], maximizar: bool, subconjunto: list[int] | None = None) -> int | None:
    candidatos = subconjunto if subconjunto is not None else list(range(len(valores)))
    validos = [i for i in candidatos if not _es_nan(valores[i])]
    if not validos:
        return None
    if maximizar:
        return max(validos, key=lambda i: valores[i])
    return min(validos, key=lambda i: valores[i])


def _indice_grilla_por_unidades(grilla: list[dict[str, float]], candidatas: list[str], paso: float) -> dict[tuple[int, ...], int]:
    idx: dict[tuple[int, ...], int] = {}
    for i, pesos in enumerate(grilla):
        clave = tuple(round(pesos[c] / paso) for c in candidatas)
        idx[clave] = i
    return idx


def _indices_robustos(
    calmars: list[float],
    grilla: list[dict[str, float]],
    candidatas: list[str],
    paso: float,
    peso_maximo: float,
) -> list[int]:
    """Índices de la grilla cuyo Calmar de TRAIN no colapsa frente a sus vecinos.

    Ver sección "P8" de la adenda 2026-12-24 de `IMPLEMENTATION_SPEC.md`
    para la definición operacional exacta de "robusto" usada aquí.
    """
    idx_por_unidades = _indice_grilla_por_unidades(grilla, candidatas, paso)
    robustos: list[int] = []
    for i, pesos in enumerate(grilla):
        v = calmars[i]
        if _es_nan(v) or v <= 0:
            continue
        vecinos = portfolios.vecinos_grilla(pesos, candidatas, paso=paso, peso_maximo=peso_maximo)
        if not vecinos:
            continue
        valores_vecinos: list[float] = []
        ok = True
        for vecino in vecinos:
            clave = tuple(round(vecino[c] / paso) for c in candidatas)
            j = idx_por_unidades.get(clave)
            if j is None:
                ok = False
                break
            vj = calmars[j]
            if _es_nan(vj) or vj <= 0:
                ok = False
                break
            valores_vecinos.append(vj)
        if not ok:
            continue
        peor_vecino = min(valores_vecinos)
        if v <= 2.0 * peor_vecino:
            robustos.append(i)
    return robustos


def _seleccionar_pesos_ventana(
    nombre_portafolio: str,
    candidatas: list[str],
    train_dict: dict[str, pd.Series],
    grilla: list[dict[str, float]],
) -> tuple[dict[str, float], dict]:
    """Pesos seleccionados usando SOLO el TRAIN de una ventana, para P3-P6/P8."""
    if nombre_portafolio == "P3_risk_parity":
        df = pd.concat(train_dict, axis=1).dropna(how="any")
        if len(df) < 2:
            return (
                portfolios.pesos_equal_weight(candidatas),
                {"respaldo_equal_weight": True, "motivo": "menos de 2 observaciones de TRAIN alineadas entre las 4 candidatas"},
            )
        cov = df.cov().loc[candidatas, candidatas]
        pesos = portfolios.pesos_risk_parity(cov, peso_maximo=0.5)
        return pesos, {"respaldo_equal_weight": False}

    evaluaciones = _evaluar_grilla_en_train(train_dict, grilla)

    if nombre_portafolio == "P4_calmar_optimization":
        i = _mejor_indice(evaluaciones["calmar"], maximizar=True)
    elif nombre_portafolio == "P5_sharpe_optimization":
        i = _mejor_indice(evaluaciones["sharpe"], maximizar=True)
    elif nombre_portafolio == "P6_minimum_drawdown":
        i = _mejor_indice(evaluaciones["max_drawdown"], maximizar=False)
    elif nombre_portafolio == "P8_mejor_restringido_por_robustez":
        robustos = _indices_robustos(evaluaciones["calmar"], grilla, candidatas, 0.1, 0.5)
        if not robustos:
            return (
                portfolios.pesos_equal_weight(candidatas),
                {"respaldo_equal_weight": True, "motivo": "ninguna combinación de la grilla es robusta en esta ventana"},
            )
        i = _mejor_indice(evaluaciones["calmar"], maximizar=True, subconjunto=robustos)
        return grilla[i], {"respaldo_equal_weight": False, "n_combinaciones_robustas": len(robustos)}
    else:
        raise ValueError(f"portafolio desconocido para selección por ventana: {nombre_portafolio}")

    if i is None:
        return (
            portfolios.pesos_equal_weight(candidatas),
            {"respaldo_equal_weight": True, "motivo": "todas las combinaciones de la grilla dieron NaN en TRAIN para esta ventana"},
        )
    return grilla[i], {"respaldo_equal_weight": False}


def _curva_oos_realizada(
    ventanas_meta: list[dict],
    candidatas: list[str],
    pesos_por_ventana: list[dict[str, float]],
    exposure: pd.Series | None = None,
) -> pd.Series:
    """Serie de retornos OOS walk-forward SIN solape, cambiando de pesos
    en cada `test_start` de la ventana siguiente.

    Las 5 ventanas de test se solapan entre sí (paso de 4 meses, test de
    6 meses). Para tener una única curva "realizada" que simule un
    despliegue walk-forward real, cada ventana aporta solo el tramo
    `[test_start(ventana), test_start(ventana siguiente))`; la última
    ventana aporta hasta su propio `test_end` completo.
    """
    tramos: list[pd.Series] = []
    n = len(ventanas_meta)
    for i, meta in enumerate(ventanas_meta):
        completa = {c: _retornos_candidata_ventana(meta, c) for c in candidatas}
        ret_ventana = adapters.combinar_portafolio(completa, pesos_por_ventana[i])
        if exposure is not None and len(ret_ventana) > 0:
            ret_ventana = adapters.aplicar_overlay(ret_ventana, exposure)
        inicio = meta["test_start"]
        es_ultima = i == n - 1
        fin = meta["test_end"] if es_ultima else ventanas_meta[i + 1]["test_start"]
        if es_ultima:
            tramo = ret_ventana[(ret_ventana.index >= inicio) & (ret_ventana.index <= fin)]
        else:
            tramo = ret_ventana[(ret_ventana.index >= inicio) & (ret_ventana.index < fin)]
        tramos.append(tramo)
    if not tramos:
        return pd.Series([], dtype="float64")
    return pd.concat(tramos).sort_index()


def _configuracion_fija(
    nombre: str,
    pesos: dict[str, float],
    candidatas: list[str],
    retornos_candidatas: dict[str, pd.Series],
    ventanas_meta: list[dict],
    n_trials: int,
    exposure: pd.Series | None = None,
) -> dict:
    """Una configuración de peso FIJO (grilla con/sin overlay, P1, P2, P7)."""
    ret_full = adapters.combinar_portafolio(retornos_candidatas, pesos)
    if exposure is not None and len(ret_full) > 0:
        ret_full = adapters.aplicar_overlay(ret_full, exposure)
    curva = adapters.equity_desde_retornos(ret_full, 100.0)
    metricas_full = _metricas_full(curva)
    dsr = evaluation.deflated_sharpe_ratio(ret_full, n_trials)

    ventanas_oos = [_oos_de_ventana(meta, candidatas, pesos, exposure=exposure) for meta in ventanas_meta]
    ventanas_positivas = backtest.ventanas_positivas(ventanas_oos)
    alguna_insuficiente = any(m["sharpe"] is None for m in ventanas_oos)
    aporte_max = backtest.aporte_maximo_pct(ventanas_oos)
    etiqueta = evaluation.etiqueta_walkforward(ventanas_positivas, 5, aporte_max, alguna_insuficiente)

    return {
        "nombre": nombre,
        "tipo": "fijo",
        "pesos": dict(pesos),
        "metricas_periodo_completo": metricas_full,
        "dsr": dsr,
        "ventanas_oos": ventanas_oos,
        "ventanas_positivas": ventanas_positivas,
        "aporte_maximo_ventana_pct": aporte_max,
        "etiqueta_walkforward": etiqueta,
    }


def _configuracion_por_ventana(
    nombre: str,
    candidatas: list[str],
    grilla: list[dict[str, float]],
    retornos_candidatas: dict[str, pd.Series],
    ventanas_meta: list[dict],
    n_trials: int,
    exposure: pd.Series | None = None,
) -> dict:
    """Una configuración (P3-P6, P8) cuyos pesos se seleccionan POR VENTANA.

    Por qué por ventana y no con una única selección global: las 5
    ventanas de TRAIN se solapan entre sí, y el TRAIN de una ventana
    posterior se solapa con el OOS de una ventana anterior (ej. el
    TRAIN de la ventana 4 empieza exactamente donde empieza el OOS de
    la ventana 1). Agrupar las 5 TRAIN en una sola selección filtraría
    información de OOS de ventanas anteriores hacia la selección de
    pesos, violando la regla de `PREREGISTRATION.md`/`PROPUESTA.md`
    ("ningún resultado OOS de una ventana retroalimenta la selección de
    pesos de otra"). Cada ventana selecciona sus propios pesos usando
    EXCLUSIVAMENTE su propio TRAIN.
    """
    pesos_por_ventana: list[dict[str, float]] = []
    meta_seleccion: list[dict] = []
    for meta in ventanas_meta:
        train_dict = _train_por_candidata(meta, candidatas)
        pesos, info = _seleccionar_pesos_ventana(nombre, candidatas, train_dict, grilla)
        pesos_por_ventana.append(pesos)
        meta_seleccion.append(info)

    ventanas_oos = [
        _oos_de_ventana(meta, candidatas, pesos_por_ventana[i], exposure=exposure)
        for i, meta in enumerate(ventanas_meta)
    ]
    ventanas_positivas = backtest.ventanas_positivas(ventanas_oos)
    alguna_insuficiente = any(m["sharpe"] is None for m in ventanas_oos)
    aporte_max = backtest.aporte_maximo_pct(ventanas_oos)
    etiqueta = evaluation.etiqueta_walkforward(ventanas_positivas, 5, aporte_max, alguna_insuficiente)

    curva_oos_real = _curva_oos_realizada(ventanas_meta, candidatas, pesos_por_ventana, exposure=exposure)
    if len(curva_oos_real) >= 2:
        curva_eq = adapters.equity_desde_retornos(curva_oos_real, 100.0)
        metricas_oos_realizado = _metricas_full(curva_eq)
        dsr = evaluation.deflated_sharpe_ratio(curva_oos_real, n_trials)
    else:
        metricas_oos_realizado = {campo: float("nan") for campo in METRICAS_PERIODO_COMPLETO_CAMPOS}
        dsr = float("nan")

    pesos_descriptivos = pesos_por_ventana[-1]
    ret_full = adapters.combinar_portafolio(retornos_candidatas, pesos_descriptivos)
    if exposure is not None and len(ret_full) > 0:
        ret_full = adapters.aplicar_overlay(ret_full, exposure)
    curva_full = adapters.equity_desde_retornos(ret_full, 100.0)
    metricas_full = _metricas_full(curva_full)

    return {
        "nombre": nombre,
        "tipo": "seleccionado_por_ventana",
        "pesos_por_ventana": [
            {"window": meta["window"], "pesos": dict(pesos), **info}
            for meta, pesos, info in zip(ventanas_meta, pesos_por_ventana, meta_seleccion)
        ],
        "pesos_descriptivos_full_period": dict(pesos_descriptivos),
        "metricas_periodo_completo": metricas_full,
        "metricas_periodo_completo_es_descriptivo": True,
        "oos_realizado": {"metricas": metricas_oos_realizado, "n_dias": len(curva_oos_real)},
        "dsr": dsr,
        "ventanas_oos": ventanas_oos,
        "ventanas_positivas": ventanas_positivas,
        "aporte_maximo_ventana_pct": aporte_max,
        "etiqueta_walkforward": etiqueta,
    }


def run_estudio_completo(data_dir: Path, run_dir: Path) -> dict:
    """Corre el estudio COMPLETO de EXP-008: 292 (grilla con/sin overlay)
    + P1 + P2 + P3..P8 = 300 configuraciones, con un único `n_trials`
    final para la corrección DSR de TODAS. Escribe `run_dir/results.json`.
    """
    data_dir = Path(data_dir)
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)

    with (data_dir / "baseline_p0_full_period.json").open("r", encoding="utf-8") as f:
        baseline_json = json.load(f)
    with (data_dir / "rolling_windows_por_candidata.json").open("r", encoding="utf-8") as f:
        rolling_json = json.load(f)
    exposure = _cargar_exposure(data_dir)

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
    pesos_p0 = _pesos_p0(baseline_json, candidatas)

    ventanas_meta = _validar_ventanas(rolling_json, candidatas)

    nombres_configuraciones: list[tuple[str, str]] = (
        [(f"grilla_{i:03d}", "grilla") for i in range(len(grilla))]
        + [(f"grilla_overlay_{i:03d}", "grilla_overlay") for i in range(len(grilla))]
        + [("P1_equal_weight", "fijo_p1"), ("P2_volatility_weight", "fijo_p2")]
        + [
            ("P3_risk_parity", "por_ventana"),
            ("P4_calmar_optimization", "por_ventana"),
            ("P5_sharpe_optimization", "por_ventana"),
            ("P6_minimum_drawdown", "por_ventana"),
            ("P7_baseline_overlay", "fijo_p7"),
            ("P8_mejor_restringido_por_robustez", "por_ventana"),
        ]
    )
    n_trials = len(nombres_configuraciones)

    resultados_config: list[dict] = []
    for nombre, clase in nombres_configuraciones:
        if clase == "grilla":
            i = int(nombre.rsplit("_", 1)[1])
            cfg = _configuracion_fija(nombre, grilla[i], candidatas, retornos_candidatas, ventanas_meta, n_trials, exposure=None)
        elif clase == "grilla_overlay":
            i = int(nombre.rsplit("_", 1)[1])
            cfg = _configuracion_fija(nombre, grilla[i], candidatas, retornos_candidatas, ventanas_meta, n_trials, exposure=exposure)
        elif clase == "fijo_p1":
            cfg = _configuracion_fija(nombre, portfolios.pesos_equal_weight(candidatas), candidatas, retornos_candidatas, ventanas_meta, n_trials, exposure=None)
        elif clase == "fijo_p2":
            cfg = _configuracion_fija(nombre, portfolios.pesos_volatility_weight(vol), candidatas, retornos_candidatas, ventanas_meta, n_trials, exposure=None)
        elif clase == "fijo_p7":
            cfg = _configuracion_fija(nombre, pesos_p0, candidatas, retornos_candidatas, ventanas_meta, n_trials, exposure=exposure)
        elif clase == "por_ventana":
            cfg = _configuracion_por_ventana(nombre, candidatas, grilla, retornos_candidatas, ventanas_meta, n_trials, exposure=None)
        else:
            raise ValueError(f"clase de configuración desconocida: {clase}")
        resultados_config.append(cfg)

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
