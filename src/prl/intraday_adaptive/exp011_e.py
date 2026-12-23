from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from prl.intraday_adaptive import baselines, engine, evaluation, orchestrator, regime

REGIMENES = [
    "alcista_alta_vol",
    "alcista_baja_vol",
    "bajista_alta_vol",
    "bajista_baja_vol",
]

_BH_KEYS = [
    "retorno_neto_total",
    "cagr",
    "max_drawdown",
    "sharpe",
    "sortino",
    "n_barras",
    "n_dias",
]


def _a_fecha(valor: Any) -> datetime.date:
    if isinstance(valor, pd.Timestamp):
        return valor.date()
    if isinstance(valor, datetime.datetime):
        return valor.date()
    if isinstance(valor, datetime.date):
        return valor
    return pd.Timestamp(valor).date()


def _normalizar_indice_fechas(serie: pd.Series) -> pd.Series:
    if serie is None:
        return pd.Series(dtype=object)
    if len(serie) == 0:
        return pd.Series(dtype=serie.dtype)
    fechas = [_a_fecha(x) for x in serie.index]
    return pd.Series(serie.values, index=pd.Index(fechas), dtype=serie.dtype)


def _cargar_dataframe_symbol(datos_dir: Path, simbolo: str) -> pd.DataFrame | None:
    ruta = Path(datos_dir) / f"{simbolo}_15min.parquet"
    if not ruta.exists():
        return None
    return pd.read_parquet(ruta)


def _empty_ops() -> pd.DataFrame:
    return pd.DataFrame(
        columns=["inicio", "fin", "direccion", "barras", "retorno_operacion"]
    )


def _concat_ops(partes: list[pd.DataFrame]) -> pd.DataFrame:
    utiles = [p for p in partes if p is not None and not p.empty]
    if not utiles:
        return _empty_ops()
    return pd.concat(utiles, ignore_index=True)


def _filtrar_ops_por_inicio(
    ops: pd.DataFrame,
    inicio_incl: datetime.date,
    fin_incl: datetime.date,
) -> pd.DataFrame:
    if ops is None or ops.empty:
        return _empty_ops()
    fechas = pd.Series([_a_fecha(x) for x in ops["inicio"]], index=ops.index)
    mascara = (fechas >= inicio_incl) & (fechas <= fin_incl)
    return ops.loc[mascara].reset_index(drop=True)


def _filtrar_serie_por_fechas(
    serie: pd.Series,
    inicio_incl: datetime.date,
    fin_incl: datetime.date,
) -> pd.Series:
    if serie is None or len(serie) == 0:
        return pd.Series(dtype=float)
    fechas = pd.Series([_a_fecha(x) for x in serie.index], index=serie.index)
    mascara = (fechas >= inicio_incl) & (fechas <= fin_incl)
    return serie.loc[mascara]


def _regimen_por_operacion(
    ops: pd.DataFrame,
    regimen_vigente_diario: pd.Series,
) -> pd.Series:
    if ops is None or ops.empty:
        return pd.Series(dtype=object)
    mapa: dict[datetime.date, Any] = {}
    if regimen_vigente_diario is not None and len(regimen_vigente_diario) > 0:
        for clave, valor in regimen_vigente_diario.items():
            mapa[_a_fecha(clave)] = valor
    valores = [mapa.get(_a_fecha(ts), None) for ts in ops["inicio"]]
    return pd.Series(valores, index=ops.index, dtype=object)


def _desempeno_por_regimen_con_clusters(
    ops: pd.DataFrame,
    regimen_vigente_diario: pd.Series,
) -> dict[str, dict[str, Any]]:
    if ops is None or ops.empty:
        return {}
    reg_ops = _regimen_por_operacion(ops, regimen_vigente_diario)
    desempeno = evaluation.desempeno_por_regimen(ops, reg_ops)
    resultado: dict[str, dict[str, Any]] = {}
    for clave, valores in desempeno.items():
        if clave == "sin_clasificar":
            mascara = reg_ops.isna()
        else:
            mascara = reg_ops == clave
        ops_grupo = ops.loc[mascara]
        n_clusters = evaluation.contar_clusters_independientes(ops_grupo)
        fila = dict(valores)
        fila["n_clusters"] = int(n_clusters)
        resultado[clave] = fila
    return resultado


def _metricas_bh_vacias() -> dict[str, float]:
    return {clave: float("nan") for clave in _BH_KEYS}


def _promedio_metricas_bh(metricas_lista: list[dict]) -> dict[str, float]:
    claves = list(_BH_KEYS)
    for metricas in metricas_lista:
        if isinstance(metricas, dict):
            for clave in metricas.keys():
                if clave not in claves:
                    claves.append(clave)
    salida: dict[str, float] = {}
    for clave in claves:
        valores: list[float] = []
        for metricas in metricas_lista:
            if not isinstance(metricas, dict) or clave not in metricas:
                continue
            valor = metricas[clave]
            try:
                numero = float(valor)
            except (TypeError, ValueError):
                continue
            if not pd.isna(numero) and np.isfinite(numero):
                valores.append(numero)
        salida[clave] = float(np.mean(valores)) if valores else float("nan")
    return salida


def _to_builtin(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {str(k): _to_builtin(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_builtin(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return [_to_builtin(v) for v in obj.tolist()]
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    if isinstance(obj, datetime.datetime):
        return obj.isoformat()
    if isinstance(obj, datetime.date):
        return obj.isoformat()
    if obj is pd.NA or obj is pd.NaT:
        return None
    if isinstance(obj, pd.Series):
        return {str(k): _to_builtin(v) for k, v in obj.items()}
    return obj


def decidir_mapa_regimen(
    desempeno_por_regimen_dv: dict[str, dict],
    min_operaciones_independientes: int = 10,
) -> dict[str, str]:
    mapa: dict[str, str] = {}
    for regimen in REGIMENES:
        mejor_candidato: str | None = None
        mejor_retorno = -np.inf
        for candidato in ("A", "B", "C", "D"):
            bloque = desempeno_por_regimen_dv.get(candidato, {})
            if not isinstance(bloque, dict):
                continue
            info = bloque.get(regimen)
            if not isinstance(info, dict):
                continue
            n_clusters = info.get("n_clusters", 0)
            retorno = info.get("retorno_medio", np.nan)
            if n_clusters is None or pd.isna(n_clusters):
                continue
            try:
                n_clusters_num = float(n_clusters)
            except (TypeError, ValueError):
                continue
            if n_clusters_num < float(min_operaciones_independientes):
                continue
            if retorno is None or pd.isna(retorno):
                continue
            try:
                retorno_num = float(retorno)
            except (TypeError, ValueError):
                continue
            if retorno_num <= 0.0:
                continue
            if retorno_num > mejor_retorno:
                mejor_retorno = retorno_num
                mejor_candidato = candidato
        mapa[regimen] = mejor_candidato if mejor_candidato is not None else "cash"
    return mapa


def seleccionar_posicion_por_regimen(
    posiciones_por_candidato: dict[str, pd.Series],
    regimen_vigente_por_barra: pd.Series,
    mapa_regimen: dict[str, str],
) -> pd.Series:
    if regimen_vigente_por_barra is None or len(regimen_vigente_por_barra) == 0:
        return pd.Series(dtype=int)

    caches: dict[str, dict[Any, Any]] = {}
    for candidato, serie in posiciones_por_candidato.items():
        if serie is None:
            caches[candidato] = {}
        else:
            caches[candidato] = serie.to_dict()

    valores: list[Any] = []
    for ts, reg in regimen_vigente_por_barra.items():
        if reg is None or pd.isna(reg):
            valores.append(0)
            continue
        if reg not in mapa_regimen:
            valores.append(0)
            continue
        elegido = mapa_regimen[reg]
        if elegido == "cash":
            valores.append(0)
            continue
        cache = caches.get(elegido)
        if cache is None:
            valores.append(0)
            continue
        valor = cache.get(ts, 0)
        if valor is None or pd.isna(valor):
            valores.append(0)
        else:
            try:
                valores.append(int(valor))
            except (TypeError, ValueError):
                valores.append(valor)

    return pd.Series(valores, index=regimen_vigente_por_barra.index)


def run(
    datos_dir: Path,
    universo: list[str],
    simbolo_mercado: str,
    parametros_ganadores: dict[str, dict],
    discovery_start,
    discovery_end,
    validation_end,
    locked_end,
    run_dir: Path | None,
    costo_por_lado: float = 0.001,
    n_trials_conservador: int = 625,
    n_placebos: int = 1000,
    seed: int = 0,
    min_operaciones_independientes_regimen: int = 10,
) -> dict:
    datos_dir = Path(datos_dir)
    discovery_start_d = _a_fecha(discovery_start)
    discovery_end_d = _a_fecha(discovery_end)
    validation_end_d = _a_fecha(validation_end)
    locked_end_d = _a_fecha(locked_end)
    locked_start_d = validation_end_d + datetime.timedelta(days=1)

    notes: dict[str, Any] = {"simbolos_omitidos": []}
    datos_por_simbolo: dict[str, pd.DataFrame] = {}
    for simbolo in universo:
        df = _cargar_dataframe_symbol(datos_dir, simbolo)
        if df is None:
            notes["simbolos_omitidos"].append(simbolo)
            continue
        datos_por_simbolo[simbolo] = df

    simbolos_disponibles = list(datos_por_simbolo.keys())
    notes["n_simbolos_usados"] = len(simbolos_disponibles)

    # Posiciones/bakctests completos de cada candidato ganador de A-D.
    posiciones_por_candidato_completo: dict[str, dict[str, pd.DataFrame]] = {}
    for candidato in ("A", "B", "C", "D"):
        parametros = (
            parametros_ganadores.get(candidato, {})
            if isinstance(parametros_ganadores, dict)
            else {}
        )
        if not isinstance(parametros, dict) or not parametros:
            posiciones_por_candidato_completo[candidato] = {}
            continue
        posiciones_por_candidato_completo[candidato] = orchestrator.posiciones_variante(
            candidato, datos_dir, universo, parametros
        )

    # Operaciones completas por candidato y símbolo (para pool de placebo y mapa).
    ops_full: dict[str, dict[str, pd.DataFrame]] = {
        c: {} for c in ("A", "B", "C", "D")
    }
    for candidato in ("A", "B", "C", "D"):
        resultado_candidato = posiciones_por_candidato_completo.get(candidato, {})
        for simbolo, backtest in resultado_candidato.items():
            if (
                backtest is None
                or backtest.empty
                or "posicion_aplicada" not in backtest.columns
                or "ret_neto" not in backtest.columns
            ):
                ops_full[candidato][simbolo] = _empty_ops()
            else:
                ops_full[candidato][simbolo] = engine.extraer_operaciones(
                    backtest["posicion_aplicada"], backtest["ret_neto"]
                )

    # Régimen diario de mercado (SPY) y régimen vigente con shift de 1 día.
    df_spy = datos_por_simbolo.get(simbolo_mercado)
    if df_spy is not None and not df_spy.empty:
        cierres_spy = baselines.extraer_cierres_diarios(df_spy)
        regimen_calculado = regime.clasificar_regimen_diario(cierres_spy)
        regimen_vigente = regime.regimen_vigente(regimen_calculado)
        regimen_vigente = _normalizar_indice_fechas(regimen_vigente)
    else:
        regimen_vigente = pd.Series(dtype=object)

    # Desempeño por régimen de cada candidato en discovery+validation.
    desempeno_por_regimen_dv: dict[str, dict] = {}
    for candidato in ("A", "B", "C", "D"):
        partes: list[pd.DataFrame] = []
        for simbolo in simbolos_disponibles:
            ops_simbolo = ops_full[candidato].get(simbolo)
            if ops_simbolo is None or ops_simbolo.empty:
                continue
            ops_filtradas = _filtrar_ops_por_inicio(
                ops_simbolo, discovery_start_d, validation_end_d
            )
            if not ops_filtradas.empty:
                partes.append(ops_filtradas)
        ops_dv = _concat_ops(partes)
        desempeno_por_regimen_dv[candidato] = _desempeno_por_regimen_con_clusters(
            ops_dv, regimen_vigente
        )

    mapa_regimen = decidir_mapa_regimen(
        desempeno_por_regimen_dv,
        min_operaciones_independientes=min_operaciones_independientes_regimen,
    )

    # Aplicar H-E símbolo por símbolo: selección de candidato según régimen vigente.
    bt_final_por_simbolo: dict[str, pd.DataFrame] = {}
    retornos_finales: dict[str, pd.Series] = {}
    for simbolo, df in datos_por_simbolo.items():
        if df.empty:
            continue
        indice = df.index
        dia = pd.Series([_a_fecha(x) for x in indice], index=indice, dtype=object)
        retorno = df["close"].pct_change()

        posiciones_simbolo: dict[str, pd.Series] = {}
        for candidato in ("A", "B", "C", "D"):
            backtest_candidato = posiciones_por_candidato_completo.get(
                candidato, {}
            ).get(simbolo)
            if (
                backtest_candidato is not None
                and not backtest_candidato.empty
                and "posicion_aplicada" in backtest_candidato.columns
            ):
                pos_serie = (
                    backtest_candidato["posicion_aplicada"]
                    .reindex(indice)
                    .fillna(0)
                )
                try:
                    pos_serie = pos_serie.astype(int)
                except (TypeError, ValueError):
                    pass
                posiciones_simbolo[candidato] = pos_serie
            else:
                posiciones_simbolo[candidato] = pd.Series(0, index=indice, dtype=int)

        if len(regimen_vigente) > 0:
            regimen_por_barra = regime.asignar_regimen_a_barras(
                regimen_vigente, dia
            )
            regimen_por_barra = pd.Series(
                regimen_por_barra.values, index=indice, dtype=object
            )
        else:
            regimen_por_barra = pd.Series(
                [None] * len(indice), index=indice, dtype=object
            )

        posicion_seleccionada = seleccionar_posicion_por_regimen(
            posiciones_simbolo, regimen_por_barra, mapa_regimen
        )
        posicion_seleccionada = posicion_seleccionada.reindex(indice).fillna(0)
        try:
            posicion_seleccionada = posicion_seleccionada.astype(int)
        except (TypeError, ValueError):
            pass

        backtest_final = engine.ejecutar_backtest(
            posicion_seleccionada, retorno, dia, costo_por_lado
        )
        bt_final_por_simbolo[simbolo] = backtest_final
        retornos_finales[simbolo] = backtest_final["ret_neto"]

    if retornos_finales:
        retorno_combinado = engine.combinar_retornos_equiponderado(retornos_finales)
    else:
        retorno_combinado = pd.Series(dtype=float)

    retorno_locked = _filtrar_serie_por_fechas(
        retorno_combinado, locked_start_d, locked_end_d
    )
    metricas_locked = engine.metricas_desempeno(retorno_locked)

    ops_final_por_simbolo: dict[str, pd.DataFrame] = {}
    for simbolo, backtest in bt_final_por_simbolo.items():
        ops_final_por_simbolo[simbolo] = engine.extraer_operaciones(
            backtest["posicion_aplicada"], backtest["ret_neto"]
        )

    ops_final_locked = _concat_ops(
        [
            _filtrar_ops_por_inicio(ops, locked_start_d, locked_end_d)
            for ops in ops_final_por_simbolo.values()
        ]
    )
    ops_final_dv = _concat_ops(
        [
            _filtrar_ops_por_inicio(ops, discovery_start_d, validation_end_d)
            for ops in ops_final_por_simbolo.values()
        ]
    )

    metricas_operaciones_locked = engine.metricas_operaciones(ops_final_locked)
    n_operaciones_locked = int(len(ops_final_locked))
    n_operaciones_independientes_locked = int(
        evaluation.contar_clusters_independientes(ops_final_locked)
    )

    posiciones_locked_por_simbolo: dict[str, pd.Series] = {}
    for simbolo, backtest in bt_final_por_simbolo.items():
        posiciones_locked_por_simbolo[simbolo] = _filtrar_serie_por_fechas(
            backtest["posicion_aplicada"], locked_start_d, locked_end_d
        )
    if posiciones_locked_por_simbolo:
        posicion_combinada_locked = engine.combinar_retornos_equiponderado(
            posiciones_locked_por_simbolo
        )
    else:
        posicion_combinada_locked = pd.Series(dtype=float)
    exposicion_locked = engine.exposicion(posicion_combinada_locked)

    # Benchmarks locked-test.
    metricas_bh_por_simbolo: dict[str, dict] = {}
    for simbolo, df in datos_por_simbolo.items():
        cierres_diarios = baselines.extraer_cierres_diarios(df)
        metricas_bh_por_simbolo[simbolo] = baselines.metricas_buy_hold(
            cierres_diarios,
            locked_start_d,
            locked_end_d,
            costo_por_lado,
        )
    metricas_bh_universo = _promedio_metricas_bh(
        list(metricas_bh_por_simbolo.values())
    )
    if simbolo_mercado in metricas_bh_por_simbolo:
        metricas_bh_spy = metricas_bh_por_simbolo[simbolo_mercado]
    else:
        metricas_bh_spy = _metricas_bh_vacias()
    metricas_cash = baselines.metricas_cash(len(retorno_locked))

    cagr_ganadora = metricas_locked.get("cagr", float("nan"))
    cagr_bh_universo = metricas_bh_universo.get("cagr", float("nan"))
    cagr_bh_spy = metricas_bh_spy.get("cagr", float("nan"))
    supera_bh_universo = (
        bool(cagr_ganadora > cagr_bh_universo)
        if not pd.isna(cagr_ganadora) and not pd.isna(cagr_bh_universo)
        else False
    )
    supera_spy = (
        bool(cagr_ganadora > cagr_bh_spy)
        if not pd.isna(cagr_ganadora) and not pd.isna(cagr_bh_spy)
        else False
    )

    if len(retorno_locked) > 0:
        dsr = evaluation.dsr_variante(retorno_locked, n_trials_conservador)
    else:
        dsr = float("nan")

    # Pool para placebo: operaciones en locked-test de los 4 candidatos insumo.
    pool_partes: list[pd.Series] = []
    for candidato in ("A", "B", "C", "D"):
        ops_candidato_partes: list[pd.DataFrame] = []
        for simbolo in simbolos_disponibles:
            ops_simbolo = ops_full[candidato].get(simbolo)
            if ops_simbolo is None or ops_simbolo.empty:
                continue
            ops_filtradas = _filtrar_ops_por_inicio(
                ops_simbolo, locked_start_d, locked_end_d
            )
            if not ops_filtradas.empty:
                ops_candidato_partes.append(ops_filtradas)
        ops_candidato_locked = _concat_ops(ops_candidato_partes)
        if not ops_candidato_locked.empty:
            pool_partes.append(ops_candidato_locked["retorno_operacion"])

    if pool_partes:
        pool_retornos = pd.concat(pool_partes, ignore_index=True)
    else:
        pool_retornos = pd.Series(dtype=float)

    if not ops_final_locked.empty:
        retorno_medio_real = float(ops_final_locked["retorno_operacion"].mean())
    else:
        retorno_medio_real = float("nan")

    placebo = evaluation.placebo_operaciones(
        pool_retornos,
        n_operaciones_locked,
        retorno_medio_real,
        n_placebos=n_placebos,
        seed=seed,
    )

    if not ops_final_locked.empty:
        regimen_ops_locked = _regimen_por_operacion(ops_final_locked, regimen_vigente)
        desempeno_regimen_locked = evaluation.desempeno_por_regimen(
            ops_final_locked, regimen_ops_locked
        )
    else:
        desempeno_regimen_locked = {}

    if not ops_final_dv.empty:
        regimen_ops_dv = _regimen_por_operacion(ops_final_dv, regimen_vigente)
        desempeno_regimen_dv_final = evaluation.desempeno_por_regimen(
            ops_final_dv, regimen_ops_dv
        )
    else:
        desempeno_regimen_dv_final = {}

    placebo_distingue = (
        placebo.get("placebo_distingue") if isinstance(placebo, dict) else None
    )
    label = evaluation.etiqueta(
        supera_bh_universo,
        supera_spy,
        dsr,
        placebo_distingue,
        n_operaciones_independientes_locked,
    )

    candidatos_insumo: dict[str, Any] = {}
    for candidato in ("A", "B", "C", "D"):
        parametros = (
            parametros_ganadores.get(candidato, {})
            if isinstance(parametros_ganadores, dict)
            else {}
        )
        if isinstance(parametros, dict):
            variant_id = parametros.get("variant_id") or candidato
        else:
            variant_id = candidato
        candidatos_insumo[candidato] = variant_id

    results: dict[str, Any] = {
        "candidato": "E",
        "variant_id_ganador": "E",
        "parametros_ganadores": parametros_ganadores,
        "n_variantes_grid_total": 4,
        "n_trials_dsr": int(n_trials_conservador),
        "metricas_locked_ganadora": metricas_locked,
        "metricas_operaciones_locked": metricas_operaciones_locked,
        "metricas_bh_universo": metricas_bh_universo,
        "metricas_bh_spy": metricas_bh_spy,
        "metricas_cash": metricas_cash,
        "dsr": dsr,
        "placebo": placebo,
        "desempeno_por_regimen_locked": desempeno_regimen_locked,
        "desempeno_por_regimen_discovery_validation": desempeno_regimen_dv_final,
        "n_operaciones_locked": n_operaciones_locked,
        "n_operaciones_independientes_locked": n_operaciones_independientes_locked,
        "exposicion_locked": exposicion_locked,
        "label": label,
        "motivo": None,
        "notes": notes,
        "mapa_regimen": mapa_regimen,
        "candidatos_insumo": candidatos_insumo,
        "supera_bh_universo": bool(supera_bh_universo),
        "supera_spy": bool(supera_spy),
    }

    if run_dir is not None:
        run_dir = Path(run_dir)
        run_dir.mkdir(parents=True, exist_ok=True)
        serializable = _to_builtin(results)
        with open(run_dir / "results.json", "w", encoding="utf-8") as archivo:
            json.dump(serializable, archivo, ensure_ascii=False, indent=2, allow_nan=True)

    return results
