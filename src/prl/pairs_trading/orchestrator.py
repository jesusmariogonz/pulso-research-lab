from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from prl.growth_max.backtest import ejecutar_backtest, metricas
from prl.pairs_trading import cointegration, evaluation, grid, signals
from prl.stats import percentil_real_vs_placebo  # noqa: F401


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------

def _json_safe(obj: Any) -> Any:
    """Convierte recursivamente objetos pandas/numpy a tipos JSON-serializables."""
    if obj is None:
        return None
    if isinstance(obj, (str, bool, int)):
        return obj
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        valor = float(obj)
        if math.isnan(valor) or math.isinf(valor):
            return None
        return valor
    if isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    if isinstance(obj, np.ndarray):
        return [_json_safe(x) for x in obj.tolist()]
    if isinstance(obj, pd.Series):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, dict):
        salida: dict[str, Any] = {}
        for clave, valor in obj.items():
            if isinstance(clave, tuple):
                clave_str = "-".join(str(x) for x in clave)
            else:
                clave_str = str(clave)
            salida[clave_str] = _json_safe(valor)
        return salida
    if isinstance(obj, (list, tuple, set)):
        return [_json_safe(x) for x in obj]
    return str(obj)


def _escribir_results(run_dir: str | Path | None, payload: Any) -> None:
    if run_dir is None:
        return
    directorio = Path(run_dir)
    directorio.mkdir(parents=True, exist_ok=True)
    ruta = directorio / "results.json"
    contenido = json.dumps(_json_safe(payload), indent=2, ensure_ascii=False)
    ruta.write_text(contenido, encoding="utf-8")


def _calendario_comun(precio_a: pd.Series, precio_b: pd.Series) -> pd.DatetimeIndex:
    return precio_a.index.intersection(precio_b.index).sort_values()


def _tramo_calendario(
    calendario: pd.DatetimeIndex,
    inicio: Any,
    fin: Any,
) -> pd.DatetimeIndex:
    return calendario[(calendario >= inicio) & (calendario <= fin)]


def _extraer_alpha_beta(resultado: dict) -> tuple[float, float]:
    """``prl.pairs_trading.cointegration.hedge_ratio_ols`` siempre devuelve
    un ``dict`` con las claves ``"alpha"``/``"beta"`` — se leen directo."""
    return float(resultado["alpha"]), float(resultado["beta"])


def _extraer_eg(resultado: dict) -> tuple[float, bool]:
    """Devuelve ``(pvalue, cointegrado_p05)`` del dict de ``engle_granger_test``.

    ``prl.pairs_trading.cointegration.engle_granger_test`` siempre devuelve
    un ``dict`` con las claves ``"pvalue"``/``"cointegrado_p05"`` (ver su
    contrato) — se leen directo, sin heurísticas de adivinar forma alguna.
    """
    pvalue = float(resultado["pvalue"])
    return pvalue, bool(resultado["cointegrado_p05"])


def _eg_en_tramo(
    precio_a: pd.Series,
    precio_b: pd.Series,
    inicio: Any,
    fin: Any,
) -> tuple[bool | None, float | None]:
    calendario = _calendario_comun(precio_a, precio_b)
    idx = _tramo_calendario(calendario, inicio, fin)
    if len(idx) < 20:
        return None, None
    try:
        resultado = cointegration.engle_granger_test(
            precio_a.reindex(idx),
            precio_b.reindex(idx),
        )
    except ValueError:
        return None, None

    pvalue, _ = _extraer_eg(resultado)
    if pvalue is None or math.isnan(float(pvalue)):
        return None, None
    return bool(pvalue < 0.05), float(pvalue)


def _sharpe_valor(metr: Any) -> float:
    if isinstance(metr, dict):
        valor = metr.get("sharpe", float("nan"))
    else:
        valor = metr
    if valor is None or pd.isna(valor):
        return -math.inf
    return float(valor)


def _metrica(metr: Any, clave: str) -> Any:
    if isinstance(metr, dict):
        return metr.get(clave, float("nan"))
    return float("nan")


# ---------------------------------------------------------------------------
# Backtests
# ---------------------------------------------------------------------------

def backtest_variante(
    precio_a: pd.Series,
    precio_b: pd.Series,
    nombre_a: str,
    nombre_b: str,
    discovery_start: Any,
    discovery_end: Any,
    entrada_z: float,
    ventana: int,
    costo_por_lado: float = 0.001,
) -> dict:
    calendario = _calendario_comun(precio_a, precio_b)
    pa_cal = precio_a.reindex(calendario)
    pb_cal = precio_b.reindex(calendario)

    idx_disc = _tramo_calendario(calendario, discovery_start, discovery_end)

    hr = cointegration.hedge_ratio_ols(
        pa_cal.reindex(idx_disc),
        pb_cal.reindex(idx_disc),
    )
    alpha, beta = _extraer_alpha_beta(hr)

    spread = cointegration.spread(pa_cal, pb_cal, alpha, beta)
    if not isinstance(spread, pd.Series):
        spread = pd.Series(spread, index=calendario)
    else:
        spread = spread.reindex(calendario)

    z = signals.zscore_movil(spread, ventana)
    posiciones = signals.generar_posiciones(z, entrada_z)
    pesos = signals.pesos_del_par(posiciones, beta, nombre_a, nombre_b)

    ret_a = precio_a.pct_change().reindex(calendario)
    ret_b = precio_b.pct_change().reindex(calendario)
    retornos = pd.DataFrame(
        {nombre_a: ret_a, nombre_b: ret_b},
        index=calendario,
    )
    retornos = retornos[[nombre_a, nombre_b]]

    costo_apalancamiento = pd.Series(0.0, index=retornos.index)

    resultado_bt = ejecutar_backtest(
        pesos,
        retornos,
        costo_apalancamiento,
        costo_por_lado,
    )

    return {
        "alpha": alpha,
        "beta": beta,
        "ret": resultado_bt["ret"],
        "bt": resultado_bt,
    }


def backtest_benchmark(
    precio: pd.Series,
    nombre: str,
    calendario: pd.DatetimeIndex,
    costo_por_lado: float = 0.001,
) -> pd.Series:
    cal = pd.DatetimeIndex(calendario)
    retorno = precio.pct_change().reindex(cal)

    pesos = pd.DataFrame({nombre: 1.0}, index=cal)
    retornos = pd.DataFrame({nombre: retorno}, index=cal)
    costo_apalancamiento = pd.Series(0.0, index=cal)

    resultado_bt = ejecutar_backtest(
        pesos,
        retornos,
        costo_apalancamiento,
        costo_por_lado,
    )
    return resultado_bt["ret"]


def backtest_cash(
    dtb3: pd.Series,
    calendario: pd.DatetimeIndex,
    costo_por_lado: float = 0.001,
) -> pd.Series:
    cal = pd.DatetimeIndex(calendario)

    serie = pd.Series(dtb3).copy()
    if not isinstance(serie.index, pd.DatetimeIndex):
        serie.index = pd.to_datetime(serie.index)
    serie = serie.sort_index()

    union = serie.index.union(cal).sort_values()
    alineada = serie.reindex(union).ffill().reindex(cal)

    ret_diario = (1.0 + alineada / 100.0) ** (1.0 / 252.0) - 1.0

    pesos = pd.DataFrame({"cash": 1.0}, index=cal)
    retornos = pd.DataFrame({"cash": ret_diario}, index=cal)
    costo_apalancamiento = pd.Series(0.0, index=cal)

    resultado_bt = ejecutar_backtest(
        pesos,
        retornos,
        costo_apalancamiento,
        costo_por_lado,
    )
    return resultado_bt["ret"]


# ---------------------------------------------------------------------------
# Corrida por par
# ---------------------------------------------------------------------------

def correr_par(
    precio_a: pd.Series,
    precio_b: pd.Series,
    nombre_a: str,
    nombre_b: str,
    dtb3: pd.Series,
    precio_spy: pd.Series,
    discovery_start: Any,
    discovery_end: Any,
    validation_end: Any,
    locked_end: Any,
    n_trials: int,
    costo_por_lado: float = 0.001,
    run_dir: str | Path | None = None,
) -> dict:
    resultados_variantes: list[tuple[float, dict, dict, dict]] = []

    for variante in grid.build_grid():
        res = backtest_variante(
            precio_a,
            precio_b,
            nombre_a,
            nombre_b,
            discovery_start,
            discovery_end,
            variante["entrada_z"],
            variante["ventana"],
            costo_por_lado,
        )
        ret_variante = res["ret"]
        metr_val = metricas(ret_variante.loc[discovery_end:validation_end])
        sharpe_val = _sharpe_valor(metr_val)
        resultados_variantes.append((sharpe_val, variante, res, metr_val))

    mejor: tuple[float, dict, dict, dict] | None = None
    for item in resultados_variantes:
        if mejor is None or item[0] > mejor[0]:
            mejor = item

    assert mejor is not None
    _, mejor_variante, mejor_res, metr_validation = mejor

    ret_ganadora = mejor_res["ret"]
    metr_locked = metricas(ret_ganadora.loc[validation_end:locked_end])

    calendario_par = _calendario_comun(precio_a, precio_b)
    calendario_locked = _tramo_calendario(
        calendario_par,
        validation_end,
        locked_end,
    )

    ret_bench_a = backtest_benchmark(
        precio_a,
        nombre_a,
        calendario_locked,
        costo_por_lado,
    )
    ret_bench_b = backtest_benchmark(
        precio_b,
        nombre_b,
        calendario_locked,
        costo_por_lado,
    )

    calendario_spy = calendario_locked.intersection(precio_spy.index)
    if len(calendario_spy) > 0:
        ret_bench_spy = backtest_benchmark(
            precio_spy,
            "SPY",
            calendario_spy,
            costo_por_lado,
        )
        cagr_spy = _metrica(metricas(ret_bench_spy), "cagr")
    else:
        cagr_spy = float("nan")

    ret_bench_cash = backtest_cash(dtb3, calendario_locked, costo_por_lado)

    cagr_benchmarks = {
        nombre_a: _metrica(metricas(ret_bench_a), "cagr"),
        nombre_b: _metrica(metricas(ret_bench_b), "cagr"),
        "SPY": cagr_spy,
        "cash": _metrica(metricas(ret_bench_cash), "cagr"),
    }

    cointegra_validation, pvalue_validation = _eg_en_tramo(
        precio_a,
        precio_b,
        discovery_end,
        validation_end,
    )
    cointegra_locked, pvalue_locked = _eg_en_tramo(
        precio_a,
        precio_b,
        validation_end,
        locked_end,
    )

    dsr = evaluation.dsr_par(
        ret_ganadora.loc[validation_end:locked_end],
        n_trials,
    )

    resultado = {
        "variant_id_ganador": mejor_variante["variant_id"],
        "parametros_ganador": {
            "entrada_z": float(mejor_variante["entrada_z"]),
            "ventana": int(mejor_variante["ventana"]),
        },
        "alpha": float(mejor_res["alpha"]),
        "beta": float(mejor_res["beta"]),
        "metr_validation": metr_validation,
        "metr_locked": metr_locked,
        "cagr_benchmarks": cagr_benchmarks,
        "dsr": dsr,
        "cointegra_validation": cointegra_validation,
        "cointegra_locked": cointegra_locked,
        "pvalue_validation": pvalue_validation,
        "pvalue_locked": pvalue_locked,
    }

    if run_dir is not None:
        _escribir_results(run_dir, resultado)

    return resultado


# ---------------------------------------------------------------------------
# Orquestador EXP-023
# ---------------------------------------------------------------------------

def correr_exp023(
    precios: dict[str, pd.Series],
    dtb3: pd.Series,
    precio_spy: pd.Series,
    pares_candidatos: list[tuple[str, str]],
    par_control: tuple[str, str],
    discovery_start: Any,
    discovery_end: Any,
    validation_end: Any,
    locked_end: Any,
    costo_por_lado: float = 0.001,
    run_dir: str | Path | None = None,
) -> dict:
    discovery: dict[tuple[str, str], dict] = {}
    sobrevivientes: list[tuple[str, str]] = []
    control_tupla = (par_control[0], par_control[1])

    for nombre_a, nombre_b in pares_candidatos:
        precio_a = precios[nombre_a]
        precio_b = precios[nombre_b]

        calendario = _calendario_comun(precio_a, precio_b)
        idx_disc = _tramo_calendario(
            calendario,
            discovery_start,
            discovery_end,
        )

        try:
            res_eg = cointegration.engle_granger_test(
                precio_a.reindex(idx_disc),
                precio_b.reindex(idx_disc),
            )
            pvalue, cointegrado = _extraer_eg(res_eg)
        except ValueError:
            pvalue, cointegrado = float("nan"), False

        cointegrado_bool = bool(cointegrado)
        discovery[(nombre_a, nombre_b)] = {
            "pvalue": pvalue,
            "cointegrado_p05": cointegrado_bool,
        }

        es_control = (nombre_a, nombre_b) == control_tupla
        if cointegrado_bool and not es_control:
            sobrevivientes.append((nombre_a, nombre_b))

    if len(sobrevivientes) == 0:
        resultado_sin = {
            "label_global": "INCONCLUSIVE",
            "motivo_global": "ningun_par_paso_filtro_discovery",
            "discovery": discovery,
        }
        if run_dir is not None:
            _escribir_results(run_dir, resultado_sin)
        return resultado_sin

    n_trials = len(sobrevivientes) * 4

    resultados_por_par: dict[tuple[str, str], dict] = {}
    mejor_par: tuple[str, str] | None = None
    mejor_sharpe = -math.inf
    mejor_resultado: dict | None = None

    for nombre_a, nombre_b in sobrevivientes:
        resultado_par = correr_par(
            precios[nombre_a],
            precios[nombre_b],
            nombre_a,
            nombre_b,
            dtb3,
            precio_spy,
            discovery_start,
            discovery_end,
            validation_end,
            locked_end,
            n_trials=n_trials,
            costo_por_lado=costo_por_lado,
            run_dir=None,
        )
        resultados_por_par[(nombre_a, nombre_b)] = resultado_par

        sharpe_val = _sharpe_valor(resultado_par.get("metr_validation", {}))
        if mejor_resultado is None or sharpe_val > mejor_sharpe:
            mejor_sharpe = sharpe_val
            mejor_resultado = resultado_par
            mejor_par = (nombre_a, nombre_b)

    assert mejor_resultado is not None

    control_a, control_b = par_control
    resultado_control = correr_par(
        precios[control_a],
        precios[control_b],
        control_a,
        control_b,
        dtb3,
        precio_spy,
        discovery_start,
        discovery_end,
        validation_end,
        locked_end,
        n_trials=n_trials,
        costo_por_lado=costo_por_lado,
        run_dir=None,
    )

    cagr_control = _metrica(
        resultado_control.get("metr_locked", {}),
        "cagr",
    )
    cagr_benchmarks_mejor = mejor_resultado.get("cagr_benchmarks")
    if not isinstance(cagr_benchmarks_mejor, dict):
        cagr_benchmarks_mejor = {}
        mejor_resultado["cagr_benchmarks"] = cagr_benchmarks_mejor
    cagr_benchmarks_mejor["par_aleatorio"] = cagr_control

    sobrevivientes_set = set(sobrevivientes)
    pool: list[tuple[str, str]] = []
    for par in pares_candidatos:
        par_tupla = (par[0], par[1])
        if par_tupla not in sobrevivientes_set and par_tupla != control_tupla:
            pool.append(par_tupla)

    parametros_ganador = mejor_resultado["parametros_ganador"]
    entrada_z_ganadora = parametros_ganador["entrada_z"]
    ventana_ganadora = parametros_ganador["ventana"]

    sharpes_placebo: list[float] = []
    for nombre_a, nombre_b in pool:
        res_placebo = backtest_variante(
            precios[nombre_a],
            precios[nombre_b],
            nombre_a,
            nombre_b,
            discovery_start,
            discovery_end,
            entrada_z_ganadora,
            ventana_ganadora,
            costo_por_lado,
        )
        ret_placebo = res_placebo["ret"].loc[validation_end:locked_end]
        metr_placebo = metricas(ret_placebo)
        sharpes_placebo.append(_metrica(metr_placebo, "sharpe"))

    sharpe_real = _metrica(mejor_resultado["metr_locked"], "sharpe")
    placebo = evaluation.placebo_percentil(sharpe_real, sharpes_placebo)
    placebo["pool"] = list(pool)
    placebo["pool_ids"] = [f"{a}-{b}" for a, b in pool]

    etiqueta = evaluation.etiqueta_par(
        _metrica(mejor_resultado["metr_locked"], "cagr"),
        mejor_resultado["cagr_benchmarks"],
        mejor_resultado["dsr"],
        placebo,
        mejor_resultado["cointegra_validation"],
        mejor_resultado["cointegra_locked"],
    )

    mejor_par_id = (
        f"{mejor_par[0]}-{mejor_par[1]}" if mejor_par is not None else None
    )

    fechas = {
        "discovery_start": pd.Timestamp(discovery_start).isoformat(),
        "discovery_end": pd.Timestamp(discovery_end).isoformat(),
        "validation_end": pd.Timestamp(validation_end).isoformat(),
        "locked_end": pd.Timestamp(locked_end).isoformat(),
    }

    notes = [
        f"par_control={control_a}-{control_b}",
        f"n_placebos={placebo.get('n_placebos', 0)}",
    ]

    resultado = {
        "discovery": discovery,
        "sobrevivientes": sobrevivientes,
        "n_trials": n_trials,
        "par_control": par_control,
        "resultados_por_par": resultados_por_par,
        "resultado_control": resultado_control,
        "mejor_par_id": mejor_par_id,
        "placebo": placebo,
        "label_global": etiqueta["label"],
        "supera_benchmarks": etiqueta["supera_benchmarks"],
        "fechas": fechas,
        "notes": notes,
    }

    if run_dir is not None:
        _escribir_results(run_dir, resultado)

    return resultado
