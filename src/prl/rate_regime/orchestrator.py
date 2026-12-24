from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from prl.growth_max.backtest import ejecutar_backtest, metricas
from prl.rate_regime import evaluation, grid, portfolio, regime, rules
from prl.rate_regime.evaluation import dsr_modelo_b
from prl.stats import percentil_real_vs_placebo  # noqa: F401


def _es_nan(valor: Any) -> bool:
    if valor is None:
        return True
    try:
        return bool(pd.isna(valor))
    except Exception:
        return False


def _es_none(valor: Any) -> bool:
    if valor is None:
        return True
    try:
        return bool(pd.isna(valor))
    except Exception:
        return False


def _a_nativo(obj: Any) -> Any:
    if obj is None:
        return None
    if isinstance(obj, dict):
        return {str(k): _a_nativo(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_a_nativo(v) for v in obj]
    if isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    if isinstance(obj, np.generic):
        try:
            return obj.item()
        except Exception:
            return str(obj)
    if isinstance(obj, pd.Series):
        return {str(k): _a_nativo(v) for k, v in obj.items()}
    if isinstance(obj, pd.DataFrame):
        return _a_nativo(obj.to_dict(orient="list"))
    if isinstance(obj, (str, int, float, bool)):
        return obj
    return str(obj)


def _json_default(obj: Any) -> Any:
    return _a_nativo(obj)


def _ts(valor: Any) -> pd.Timestamp:
    return pd.Timestamp(valor)


def _extraer_ret(resultado: Any) -> pd.Series:
    if isinstance(resultado, pd.DataFrame):
        if "ret" in resultado.columns:
            return resultado["ret"]
        return resultado.iloc[:, 0]
    if isinstance(resultado, pd.Series):
        return resultado
    return pd.Series(resultado)


def _metricas_seguro(ret: pd.Series) -> dict[str, Any]:
    if ret is None or len(ret) == 0:
        return {"sharpe": float("nan"), "cagr": float("nan")}
    resultado = metricas(ret)
    if isinstance(resultado, dict):
        return resultado
    return {"sharpe": float("nan"), "cagr": float("nan")}


def _sharpe_para_seleccion(metricas_dict: dict[str, Any]) -> float:
    sharpe = metricas_dict.get("sharpe", float("nan"))
    if sharpe is None or _es_nan(sharpe):
        return -math.inf
    return float(sharpe)


def _cagr_de(metricas_dict: dict[str, Any]) -> float:
    cagr = metricas_dict.get("cagr", float("nan"))
    if cagr is None:
        return float("nan")
    return float(cagr)


def _backtest(
    pesos_diarios: pd.DataFrame,
    retornos: pd.DataFrame,
    columnas: list[str],
    calendario: pd.DatetimeIndex,
    costo_por_lado: float,
) -> Any:
    ceros = pd.Series(0.0, index=calendario, dtype=float)
    return ejecutar_backtest(
        pesos_diarios[columnas],
        retornos[columnas],
        costo_apalancamiento=ceros,
        costo_por_lado=costo_por_lado,
    )


def _contar_cash(celda_serie: pd.Series, regla: dict[str, dict]) -> int:
    n = 0
    for celda in celda_serie.values:
        if _es_none(celda):
            continue
        if celda in regla and regla[celda].get("tipo") == "cash":
            n += 1
    return n


def _mascara_cash_regimen(celda_serie: pd.Series, regla: dict[str, dict]) -> pd.Series:
    mascara = pd.Series(False, index=celda_serie.index, dtype=bool)
    for fecha, celda in celda_serie.items():
        if _es_none(celda):
            continue
        if celda in regla and regla[celda].get("tipo") == "cash":
            mascara.loc[fecha] = True
    return mascara


def _celdas_activas_por_dia(
    ret_index: pd.DatetimeIndex,
    fechas_rebalanceo: pd.DatetimeIndex,
    celda_en_rebalanceo: pd.Series,
) -> pd.Series:
    if len(ret_index) == 0:
        return pd.Series(dtype=object, index=ret_index)
    if len(fechas_rebalanceo) == 0:
        return pd.Series([None] * len(ret_index), index=ret_index, dtype=object)

    valores_reb = fechas_rebalanceo.values
    valores_dias = ret_index.values
    posiciones = np.searchsorted(valores_reb, valores_dias, side="left") - 1

    celdas: list[Any] = []
    for pos in posiciones:
        if pos < 0:
            celdas.append(None)
        else:
            fecha = fechas_rebalanceo[int(pos)]
            if fecha in celda_en_rebalanceo.index:
                celdas.append(celda_en_rebalanceo.loc[fecha])
            else:
                celdas.append(None)
    return pd.Series(celdas, index=ret_index, dtype=object)


def _motivo_global(
    label: str,
    cagr_b: float,
    cagr_a: float,
    dsr: float,
    control: dict[str, Any],
) -> str:
    if label == "VALIDATED":
        return "ok"
    if label == "REJECTED":
        if not (cagr_b > cagr_a):
            return "cagr_no_supera_modelo_a"
        if not _es_nan(dsr) and dsr <= 0.5:
            return "dsr_bajo"
        return "rechazado"
    if _es_nan(dsr):
        return "dsr_no_definido"
    if dsr <= 0.95:
        return "dsr_no_significativo"
    if not bool(control.get("control_aplicable")):
        return "control_no_aplicable"
    if not bool(control.get("regimen_distingue")):
        return "placebo_no_distingue"
    return "inconcluso"


def _motivo_celda(
    label: str,
    cagr_b: float,
    cagr_a: float,
    dsr: float,
    placebo_distingue: bool | None,
    n_episodios: int,
    min_episodios_veredicto: int = 5,
) -> str:
    if n_episodios < min_episodios_veredicto:
        return "observaciones_independientes_insuficientes"
    if label == "VALIDATED":
        return "ok"
    if label == "REJECTED":
        if not (cagr_b > cagr_a):
            return "cagr_no_supera_modelo_a"
        if not _es_nan(dsr) and dsr <= 0.5:
            return "dsr_bajo"
        return "rechazado"
    if _es_nan(dsr):
        return "dsr_no_definido"
    if dsr <= 0.95:
        return "dsr_no_significativo"
    if placebo_distingue is not True:
        return "placebo_no_distingue"
    return "inconcluso"


def correr_modelo_b(
    precios: dict[str, pd.Series],
    dgs10: pd.Series,
    dtb3: pd.Series,
    discovery_start: Any,
    discovery_end: Any,
    validation_end: Any,
    locked_end: Any,
    activos: list[str],
    run_dir: Path | None,
    costo_por_lado: float = 0.001,
    n_placebos: int = 1000,
    seed: int = 0,
) -> dict[str, Any]:
    activos = list(activos)
    if len(activos) == 0:
        raise ValueError("activos no puede estar vacío")

    discovery_start = _ts(discovery_start)
    discovery_end = _ts(discovery_end)
    validation_end = _ts(validation_end)
    locked_end = _ts(locked_end)

    indices = [precios[a].index for a in activos]
    interseccion = indices[0]
    for indice in indices[1:]:
        interseccion = interseccion.intersection(indice)
    interseccion = interseccion.sort_values()

    calendario = interseccion[
        (interseccion >= discovery_start) & (interseccion <= locked_end)
    ]
    if len(calendario) == 0:
        raise ValueError("calendario vacío tras intersección y recorte")

    precios_alineados = {a: precios[a].reindex(calendario) for a in activos}
    dgs10_alineado = regime.alinear_serie_a_calendario(dgs10, calendario)
    dtb3_alineado = regime.alinear_serie_a_calendario(dtb3, calendario)

    retornos = pd.DataFrame(index=calendario)
    for activo in activos:
        retornos[activo] = precios_alineados[activo].pct_change()
    retorno_cash = (1.0 + dtb3_alineado / 100.0) ** (1.0 / 252.0) - 1.0
    retornos["cash"] = retorno_cash
    retornos = retornos[activos + ["cash"]]

    nivel = regime.clasificar_nivel(dgs10_alineado)
    direccion = regime.clasificar_direccion(dgs10_alineado)
    celda = regime.clasificar_celda(nivel, direccion)

    fechas_rebalanceo = portfolio.fechas_de_rebalanceo(calendario)
    celda_en_rebalanceo = celda.reindex(fechas_rebalanceo)

    discovery_rebalanceo = fechas_rebalanceo[
        (fechas_rebalanceo >= discovery_start)
        & (fechas_rebalanceo <= discovery_end)
    ]

    retornos_adelantados: dict[str, pd.Series] = {}
    if len(discovery_rebalanceo) >= 2:
        for activo in activos:
            retornos_adelantados[activo] = (
                rules.retorno_adelantado_por_rebalanceo(
                    precios_alineados[activo], discovery_rebalanceo
                )
            )
    else:
        indice_vacio = pd.DatetimeIndex([])
        for activo in activos:
            retornos_adelantados[activo] = pd.Series(dtype=float, index=indice_vacio)

    indice_retornos_discovery = retornos_adelantados[activos[0]].index
    celda_discovery = celda_en_rebalanceo.reindex(indice_retornos_discovery)

    variantes = grid.build_grid()
    columnas_b = activos + ["cash"]

    mejor: dict[str, Any] | None = None
    mejor_sharpe = -math.inf

    for variante in variantes:
        regla = rules.derivar_regla(
            celda_discovery,
            retornos_adelantados,
            int(variante["min_obs_cell"]),
            float(variante["cash_trigger_umbral"]),
            float(variante["cash_fraction"]),
            float(variante["tilt_amount"]),
        )

        pesos_b = portfolio.pesos_modelo_b(celda_en_rebalanceo, regla, activos)
        pesos_diarios_b = portfolio.aplicar_pesos_diarios(pesos_b, calendario)
        resultado_b = _backtest(
            pesos_diarios_b,
            retornos,
            columnas_b,
            calendario,
            costo_por_lado,
        )
        ret_b = _extraer_ret(resultado_b)
        ret_validacion = ret_b.loc[
            (ret_b.index > discovery_end) & (ret_b.index <= validation_end)
        ]
        metricas_validacion = _metricas_seguro(ret_validacion)
        sharpe_validacion = _sharpe_para_seleccion(metricas_validacion)

        if mejor is None or sharpe_validacion > mejor_sharpe:
            mejor_sharpe = sharpe_validacion
            mejor = {
                "variante": variante,
                "regla": regla,
                "ret": ret_b,
                "sharpe_validacion": sharpe_validacion,
            }

    if mejor is None:
        raise RuntimeError("la grilla no produjo variantes")

    variante_ganadora = mejor["variante"]
    regla_ganadora = mejor["regla"]
    ret_b = mejor["ret"]

    pesos_a = portfolio.pesos_modelo_a(fechas_rebalanceo, activos)
    pesos_diarios_a = portfolio.aplicar_pesos_diarios(pesos_a, calendario)
    resultado_a = _backtest(
        pesos_diarios_a,
        retornos,
        activos,
        calendario,
        costo_por_lado,
    )
    ret_a = _extraer_ret(resultado_a)

    mascara_locked_b = (ret_b.index > validation_end) & (ret_b.index <= locked_end)
    ret_b_locked = ret_b.loc[mascara_locked_b]
    mascara_locked_a = (ret_a.index > validation_end) & (ret_a.index <= locked_end)
    ret_a_locked = ret_a.loc[mascara_locked_a]

    metricas_locked_modelo_b = _metricas_seguro(ret_b_locked)
    metricas_locked_modelo_a = _metricas_seguro(ret_a_locked)

    cagr_modelo_b = _cagr_de(metricas_locked_modelo_b)
    cagr_modelo_a = _cagr_de(metricas_locked_modelo_a)
    sharpe_real = metricas_locked_modelo_b.get("sharpe", float("nan"))

    if len(ret_b_locked) > 0:
        try:
            dsr = dsr_modelo_b(ret_b_locked, 24)
        except Exception:
            dsr = float("nan")
    else:
        dsr = float("nan")

    rebalanceo_locked = fechas_rebalanceo[
        (fechas_rebalanceo > validation_end) & (fechas_rebalanceo <= locked_end)
    ]
    celda_locked = celda_en_rebalanceo.reindex(rebalanceo_locked)

    n_cash_locked = _contar_cash(celda_locked, regla_ganadora)
    cash_fraction_ganadora = float(variante_ganadora["cash_fraction"])

    if n_cash_locked == 0:
        control = evaluation.control_placebo(sharpe_real, [])
    else:
        sharpes_placebo: list[float] = []
        for i in range(int(n_placebos)):
            mascara_locked_placebo = portfolio.control_exposicion_aleatoria(
                celda_locked, regla_ganadora, seed + i
            )
            mascara_full = _mascara_cash_regimen(celda_en_rebalanceo, regla_ganadora)
            mascara_full.loc[mascara_locked_placebo.index] = (
                mascara_locked_placebo.values
            )

            pesos_placebo = portfolio.pesos_con_mascara_cash(
                celda_en_rebalanceo,
                regla_ganadora,
                mascara_full,
                cash_fraction_ganadora,
                activos,
            )
            pesos_diarios_placebo = portfolio.aplicar_pesos_diarios(
                pesos_placebo, calendario
            )
            resultado_placebo = _backtest(
                pesos_diarios_placebo,
                retornos,
                columnas_b,
                calendario,
                costo_por_lado,
            )
            ret_placebo = _extraer_ret(resultado_placebo)
            ret_placebo_locked = ret_placebo.loc[
                (ret_placebo.index > validation_end)
                & (ret_placebo.index <= locked_end)
            ]
            metricas_placebo = _metricas_seguro(ret_placebo_locked)
            sharpes_placebo.append(
                metricas_placebo.get("sharpe", float("nan"))
            )
        control = evaluation.control_placebo(sharpe_real, sharpes_placebo)

    label_global = evaluation.etiqueta_global(
        cagr_modelo_b, cagr_modelo_a, dsr, control
    )
    motivo_global = _motivo_global(
        label_global, cagr_modelo_b, cagr_modelo_a, dsr, control
    )

    episodios_locked = regime.episodios_independientes(celda_locked)
    celdas_activas_dia = _celdas_activas_por_dia(
        ret_b_locked.index, rebalanceo_locked, celda_locked
    )

    n_placebos_celda = int(min(int(n_placebos), 200))
    celdas_resultado: dict[str, dict[str, Any]] = {}

    for celda_actual in regime.CELDAS:
        n_episodios = int(episodios_locked.get(celda_actual, 0))
        mascara_celda = celdas_activas_dia == celda_actual
        dias_celda = int(mascara_celda.sum())

        if dias_celda == 0:
            n_episodios = 0

        if n_episodios == 0 or dias_celda == 0:
            cagr_celda_b = float("nan")
            cagr_celda_a = float("nan")
            dsr_celda = float("nan")
            placebo_distingue: bool | None = None
            label_celda = evaluation.etiqueta_celda(
                cagr_celda_b,
                cagr_celda_a,
                dsr_celda,
                placebo_distingue,
                n_episodios,
            )
            motivo_celda = "observaciones_independientes_insuficientes"
        else:
            ret_b_celda = ret_b_locked.loc[mascara_celda]
            ret_a_celda = ret_a_locked.reindex(ret_b_celda.index)

            metricas_celda_b = _metricas_seguro(ret_b_celda)
            metricas_celda_a = _metricas_seguro(ret_a_celda)
            cagr_celda_b = _cagr_de(metricas_celda_b)
            cagr_celda_a = _cagr_de(metricas_celda_a)

            if len(ret_b_celda) > 0:
                try:
                    dsr_celda = dsr_modelo_b(ret_b_celda, 216)
                except Exception:
                    dsr_celda = float("nan")
            else:
                dsr_celda = float("nan")

            regla_celda = regla_ganadora.get(
                celda_actual, {"tipo": "sin_regla"}
            )
            placebo_distingue = None

            if (
                regla_celda.get("tipo") == "cash"
                and n_placebos_celda > 0
                and len(rebalanceo_locked) > 0
            ):
                fechas_celda_cash = rebalanceo_locked[
                    (celda_locked == celda_actual).values
                ]
                n_cash_celda = len(fechas_celda_cash)
                if n_cash_celda > 0:
                    sharpes_celda: list[float] = []
                    for i in range(n_placebos_celda):
                        fake_celda = pd.Series(
                            "P", index=rebalanceo_locked, dtype=object
                        )
                        fake_celda.iloc[:n_cash_celda] = "C"
                        fake_regla = {
                            "C": {"tipo": "cash"},
                            "P": {"tipo": "sin_regla"},
                        }
                        mascara_locked_celda = (
                            portfolio.control_exposicion_aleatoria(
                                fake_celda,
                                fake_regla,
                                seed + 1000 + i,
                            )
                        )
                        mascara_full_celda = _mascara_cash_regimen(
                            celda_en_rebalanceo, regla_ganadora
                        )
                        mascara_full_celda.loc[
                            mascara_locked_celda.index
                        ] = mascara_locked_celda.values

                        pesos_celda_placebo = portfolio.pesos_con_mascara_cash(
                            celda_en_rebalanceo,
                            regla_ganadora,
                            mascara_full_celda,
                            cash_fraction_ganadora,
                            activos,
                        )
                        pesos_diarios_celda_placebo = (
                            portfolio.aplicar_pesos_diarios(
                                pesos_celda_placebo, calendario
                            )
                        )
                        resultado_celda_placebo = _backtest(
                            pesos_diarios_celda_placebo,
                            retornos,
                            columnas_b,
                            calendario,
                            costo_por_lado,
                        )
                        ret_celda_placebo = _extraer_ret(
                            resultado_celda_placebo
                        )
                        ret_celda_placebo = ret_celda_placebo.reindex(
                            ret_b_celda.index
                        )
                        metricas_celda_placebo = _metricas_seguro(
                            ret_celda_placebo
                        )
                        sharpes_celda.append(
                            metricas_celda_placebo.get(
                                "sharpe", float("nan")
                            )
                        )

                    control_celda = evaluation.control_placebo(
                        metricas_celda_b.get("sharpe", float("nan")),
                        sharpes_celda,
                    )
                    placebo_distingue = control_celda.get("regimen_distingue")

            label_celda = evaluation.etiqueta_celda(
                cagr_celda_b,
                cagr_celda_a,
                dsr_celda,
                placebo_distingue,
                n_episodios,
            )
            motivo_celda = _motivo_celda(
                label_celda,
                cagr_celda_b,
                cagr_celda_a,
                dsr_celda,
                placebo_distingue,
                n_episodios,
            )

        celdas_resultado[celda_actual] = {
            "n_episodios": int(n_episodios),
            "cagr_modelo_a": _a_nativo(cagr_celda_a),
            "cagr_modelo_b": _a_nativo(cagr_celda_b),
            "dsr": _a_nativo(dsr_celda),
            "placebo": _a_nativo(placebo_distingue),
            "label": label_celda,
            "motivo": motivo_celda,
        }

    parametros_ganador = {
        "tilt_amount": float(variante_ganadora["tilt_amount"]),
        "cash_fraction": float(variante_ganadora["cash_fraction"]),
        "cash_trigger_umbral": float(variante_ganadora["cash_trigger_umbral"]),
        "min_obs_cell": int(variante_ganadora["min_obs_cell"]),
    }

    resultado = {
        "activos": activos,
        "n_trials_dsr": 24,
        "variant_id_ganador": variante_ganadora["variant_id"],
        "parametros_ganador": parametros_ganador,
        "regla_ganadora": regla_ganadora,
        "metricas_locked_modelo_a": metricas_locked_modelo_a,
        "metricas_locked_modelo_b": metricas_locked_modelo_b,
        "dsr": dsr,
        "control_exposicion_aleatoria": control,
        "celdas": celdas_resultado,
        "label_global": label_global,
        "motivo_global": motivo_global,
        "fechas": {
            "discovery_start": discovery_start.isoformat(),
            "discovery_end": discovery_end.isoformat(),
            "validation_end": validation_end.isoformat(),
            "locked_end": locked_end.isoformat(),
        },
        "notes": [
            (
                "placebo por celda usa n_placebos_celda = "
                "min(n_placebos, 200) por costo computacional de "
                "9 celdas × 24 variantes"
            ),
            "DSR global con n_trials=24; DSR por celda con n_trials=216",
            (
                "control de exposicion aleatoria se declara no aplicable "
                "cuando no hay fechas de rebalanceo con regla cash en el tramo"
            ),
        ],
    }

    resultado = _a_nativo(resultado)

    if run_dir is not None:
        ruta = Path(run_dir)
        ruta.mkdir(parents=True, exist_ok=True)
        (ruta / "results.json").write_text(
            json.dumps(
                resultado,
                indent=2,
                sort_keys=True,
                default=_json_default,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    return resultado
