from __future__ import annotations

import json
import math
from datetime import date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from prl.intraday_adaptive import baselines, engine, evaluation, features, grid, regime


_CANDIDATOS_VALIDOS = {"A", "B", "C", "D"}
_COLUMNAS_OPERACIONES = ["inicio", "fin", "direccion", "barras", "retorno_operacion"]
_CLAVES_METRICAS = [
    "retorno_neto_total",
    "cagr",
    "max_drawdown",
    "sharpe",
    "sortino",
    "n_barras",
    "n_dias",
]

_GRID_BUILDERS = {
    "A": grid.build_grid_a,
    "B": grid.build_grid_b,
    "C": grid.build_grid_c,
    "D": grid.build_grid_d,
}


def _validar_candidato(candidato: str) -> None:
    if candidato not in _CANDIDATOS_VALIDOS:
        raise ValueError(f"candidato inválido: {candidato!r}")


def _a_date(valor: Any) -> date | None:
    if valor is None or valor is pd.NaT or valor is pd.NA:
        return None
    if isinstance(valor, pd.Timestamp):
        return valor.date()
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    return pd.Timestamp(valor).date()


def _dia_siguiente(valor: Any) -> date | None:
    d = _a_date(valor)
    if d is None:
        return None
    return (pd.Timestamp(d) + pd.Timedelta(days=1)).date()


def _fechas_de_indice(indice: pd.Index) -> np.ndarray:
    if isinstance(indice, pd.DatetimeIndex):
        return indice.date
    try:
        return pd.DatetimeIndex(indice).date
    except Exception:
        return np.array([_a_date(x) for x in indice], dtype=object)


def _filtrar_por_fechas(
    obj: pd.Series | pd.DataFrame | None,
    inicio: date | None,
    fin: date | None,
    inicio_exclusivo: bool = False,
) -> pd.Series | pd.DataFrame | None:
    if obj is None:
        return None
    if len(obj) == 0:
        return obj.copy()
    dias = _fechas_de_indice(obj.index)
    mask = np.ones(len(obj), dtype=bool)
    if inicio is not None:
        if inicio_exclusivo:
            mask = mask & (dias > inicio)
        else:
            mask = mask & (dias >= inicio)
    if fin is not None:
        mask = mask & (dias <= fin)
    return obj.loc[mask]


def _dia_serie(df: pd.DataFrame) -> pd.Series:
    return pd.Series(_fechas_de_indice(df.index), index=df.index)


def _operaciones_en_rango(
    ops: pd.DataFrame | None,
    inicio: date | None,
    fin: date | None,
    inicio_exclusivo: bool = False,
) -> pd.DataFrame:
    if ops is None:
        return pd.DataFrame(columns=_COLUMNAS_OPERACIONES)
    if len(ops) == 0:
        return ops.iloc[0:0].copy()
    if "inicio" not in ops.columns:
        return ops.iloc[0:0].copy()
    inicios = ops["inicio"].map(_a_date)
    mask = np.ones(len(ops), dtype=bool)
    if inicio is not None:
        if inicio_exclusivo:
            mask = mask & (inicios > inicio)
        else:
            mask = mask & (inicios >= inicio)
    if fin is not None:
        mask = mask & (inicios <= fin)
    return ops.loc[mask].copy()


def _concatenar_operaciones(ops_list: list[pd.DataFrame]) -> pd.DataFrame:
    validas = [op for op in ops_list if op is not None and len(op) > 0]
    if not validas:
        return pd.DataFrame(columns=_COLUMNAS_OPERACIONES)
    return pd.concat(validas, ignore_index=True)


def _a_float_o_none(valor: Any) -> float | None:
    try:
        if valor is None or valor is pd.NA or valor is pd.NaT:
            return None
        f = float(valor)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except Exception:
        return None


def _promedio_valores(valores: list[Any]) -> float:
    validos = []
    for v in valores:
        f = _a_float_o_none(v)
        if f is not None:
            validos.append(f)
    if not validos:
        return float("nan")
    return float(sum(validos) / len(validos))


def _promedio_metricas(dicts: list[dict[str, Any]]) -> dict[str, float]:
    if not dicts:
        return {k: float("nan") for k in _CLAVES_METRICAS}
    resultado: dict[str, float] = {}
    for clave in _CLAVES_METRICAS:
        valores = []
        for d in dicts:
            if isinstance(d, dict) and clave in d:
                valores.append(d[clave])
        resultado[clave] = _promedio_valores(valores)
    return resultado


def _metricas_bh_vacias() -> dict[str, float]:
    d = {k: float("nan") for k in _CLAVES_METRICAS}
    d["n_barras"] = 0.0
    d["n_dias"] = 0.0
    return d


def _cargar_datos(
    datos_dir: Path,
    universo: list[str],
    notas: dict[str, Any],
) -> dict[str, pd.DataFrame]:
    datos: dict[str, pd.DataFrame] = {}
    omitidos: list[str] = []
    for simbolo in universo:
        if simbolo in datos:
            continue
        path = datos_dir / f"{simbolo}_15min.parquet"
        if not path.is_file():
            omitidos.append(simbolo)
            continue
        df = pd.read_parquet(path)
        if not isinstance(df.index, pd.DatetimeIndex):
            df.index = pd.to_datetime(df.index)
        df = df.sort_index()
        datos[simbolo] = df
    notas["simbolos_omitidos"] = omitidos
    return datos


def _cargar_simbolo_mercado(
    datos_dir: Path,
    simbolo_mercado: str,
    datos: dict[str, pd.DataFrame],
) -> pd.DataFrame | None:
    if simbolo_mercado in datos:
        return datos[simbolo_mercado]
    path = datos_dir / f"{simbolo_mercado}_15min.parquet"
    if not path.is_file():
        return None
    df = pd.read_parquet(path)
    if not isinstance(df.index, pd.DatetimeIndex):
        df.index = pd.to_datetime(df.index)
    return df.sort_index()


def _clave_features(candidato: str, parametros: dict[str, Any]) -> tuple:
    if candidato == "A":
        return ("A", int(parametros["ventana_momentum"]))
    if candidato == "B":
        return ("B", int(parametros["ventana_zscore"]))
    if candidato == "C":
        return (
            "C",
            int(parametros["ventana_corta"]),
            int(parametros["ventana_larga"]),
            int(parametros["ventana_ruptura"]),
        )
    return ("D", int(parametros["ventana_agotamiento"]))


def _calcular_features(
    candidato: str,
    df: pd.DataFrame,
    parametros: dict[str, Any],
) -> pd.DataFrame:
    if candidato == "A":
        return features.calcular_features_a(df, int(parametros["ventana_momentum"]))
    if candidato == "B":
        return features.calcular_features_b(df, int(parametros["ventana_zscore"]))
    if candidato == "C":
        return features.calcular_features_c(
            df,
            int(parametros["ventana_corta"]),
            int(parametros["ventana_larga"]),
            int(parametros["ventana_ruptura"]),
        )
    return features.calcular_features_d(df, int(parametros["ventana_agotamiento"]))


def _obtener_features(
    cache: dict[tuple, pd.DataFrame],
    candidato: str,
    df: pd.DataFrame,
    parametros: dict[str, Any],
    simbolo: str,
) -> pd.DataFrame:
    clave = (simbolo, _clave_features(candidato, parametros))
    if clave not in cache:
        cache[clave] = _calcular_features(candidato, df, parametros)
    return cache[clave]


def _aplicar_variante(
    candidato: str,
    variante: dict[str, Any],
    feats: pd.DataFrame,
    df: pd.DataFrame,
) -> tuple[pd.Series, pd.Series]:
    if candidato == "A":
        return grid.aplicar_variante_a(variante, feats)
    if candidato == "B":
        return grid.aplicar_variante_b(variante, feats)
    if candidato == "C":
        return grid.aplicar_variante_c(variante, feats, df)
    return grid.aplicar_variante_d(variante, feats, df)


def _backtest_simbolo(
    candidato: str,
    variante: dict[str, Any],
    feats: pd.DataFrame,
    df: pd.DataFrame,
    retorno: pd.Series,
    dia: pd.Series,
    costo_por_lado: float,
) -> pd.DataFrame:
    entra_long, entra_short = _aplicar_variante(candidato, variante, feats, df)
    posicion_decidida = engine.generar_posicion_objetivo(
        entra_long,
        entra_short,
        dia,
        int(variante["barras_de_tenencia"]),
    )
    return engine.ejecutar_backtest(
        posicion_decidida,
        retorno,
        dia,
        costo_por_lado=costo_por_lado,
    )


def _bts_para_variante(
    candidato: str,
    variante: dict[str, Any],
    datos: dict[str, pd.DataFrame],
    cache_features: dict[tuple, pd.DataFrame],
    retornos: dict[str, pd.Series],
    dias: dict[str, pd.Series],
    costo_por_lado: float,
) -> dict[str, pd.DataFrame]:
    bts: dict[str, pd.DataFrame] = {}
    for simbolo, df in datos.items():
        feats = _obtener_features(
            cache_features,
            candidato,
            df,
            variante,
            simbolo,
        )
        bts[simbolo] = _backtest_simbolo(
            candidato,
            variante,
            feats,
            df,
            retornos[simbolo],
            dias[simbolo],
            costo_por_lado,
        )
    return bts


def _regimen_para_operaciones(
    ops: pd.DataFrame,
    regimen_vigente_diario: pd.Series | None,
) -> pd.Series:
    if ops is None or len(ops) == 0:
        return pd.Series(dtype=object)
    mapa: dict[Any, Any] = {}
    if regimen_vigente_diario is not None:
        for clave, valor in regimen_vigente_diario.items():
            mapa[_a_date(clave)] = valor
    valores = []
    if "inicio" in ops.columns:
        for inicio in ops["inicio"]:
            valores.append(mapa.get(_a_date(inicio), None))
    else:
        valores = [None] * len(ops)
    return pd.Series(valores, index=ops.index, dtype=object)


def _to_json_safe(obj: Any) -> Any:
    if obj is None:
        return None
    if obj is pd.NaT or obj is pd.NA:
        return None
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    if isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, date):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {str(k): _to_json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_to_json_safe(v) for v in obj]
    return str(obj)


def _escribir_results(run_dir: Path | None, resultado: dict[str, Any]) -> None:
    if run_dir is None:
        return
    ruta = Path(run_dir)
    ruta.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(
        _to_json_safe(resultado),
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=True,
    )
    (ruta / "results.json").write_text(texto, encoding="utf-8")


def _devolver_resultado(
    resultado: dict[str, Any],
    run_dir: Path | None,
) -> dict[str, Any]:
    _escribir_results(run_dir, resultado)
    return resultado


def _resultado_sin_soporte(
    candidato: str,
    n_variantes: int,
    notas: dict[str, Any],
    motivo: str,
) -> dict[str, Any]:
    return {
        "candidato": candidato,
        "variant_id_ganador": None,
        "parametros_ganador": None,
        "n_variantes_grid_total": int(n_variantes),
        "n_trials_dsr": int(n_variantes),
        "metricas_locked_ganadora": {},
        "metricas_bh_universo": {},
        "metricas_bh_spy": {},
        "metricas_cash": {},
        "dsr": None,
        "placebo": {
            "n_placebos_generados": 0,
            "percentil_real": float("nan"),
            "placebo_distingue": None,
        },
        "desempeno_por_regimen_locked": {},
        "desempeno_por_regimen_discovery_validation": {},
        "n_operaciones_locked": 0,
        "n_operaciones_independientes_locked": 0,
        "exposicion_locked": None,
        "label": "INCONCLUSIVE",
        "motivo": motivo,
        "notes": notas,
    }


def _calcular_benchmarks_y_regimen(
    datos: dict[str, pd.DataFrame],
    df_mercado: pd.DataFrame | None,
    validation_end: date,
    locked_end: date,
    costo_por_lado: float,
) -> tuple[dict[str, float], dict[str, Any], pd.Series | None, pd.Series | None]:
    lock_start = _dia_siguiente(validation_end)

    metricas_bh_lista: list[dict[str, Any]] = []
    for _, df in datos.items():
        cierres = baselines.extraer_cierres_diarios(df)
        m = baselines.metricas_buy_hold(
            cierres,
            lock_start,
            locked_end,
            costo_por_lado=costo_por_lado,
        )
        metricas_bh_lista.append(m)
    metricas_bh_universo = _promedio_metricas(metricas_bh_lista)

    cierres_mercado: pd.Series | None = None
    if df_mercado is not None and len(df_mercado) > 0:
        cierres_mercado = baselines.extraer_cierres_diarios(df_mercado)
        metricas_bh_spy = baselines.metricas_buy_hold(
            cierres_mercado,
            lock_start,
            locked_end,
            costo_por_lado=costo_por_lado,
        )
    else:
        metricas_bh_spy = _metricas_bh_vacias()

    regimen_vigente: pd.Series | None = None
    if cierres_mercado is not None and len(cierres_mercado) > 0:
        regimen_calculado = regime.clasificar_regimen_diario(cierres_mercado)
        regimen_vigente = regime.regimen_vigente(regimen_calculado)

    return metricas_bh_universo, metricas_bh_spy, cierres_mercado, regimen_vigente


def correr_candidato(
    candidato: str,
    datos_dir: Path,
    universo: list[str],
    simbolo_mercado: str,
    discovery_start,
    discovery_end,
    validation_end,
    locked_end,
    run_dir: Path | None,
    costo_por_lado: float = 0.001,
    min_senales_discovery: int = 30,
    n_placebos: int = 1000,
    seed: int = 0,
    barras_por_anio: float = 6552.0,
) -> dict:
    _validar_candidato(candidato)

    datos_dir = Path(datos_dir)
    notas: dict[str, Any] = {}
    datos = _cargar_datos(datos_dir, universo, notas)

    variantes = _GRID_BUILDERS[candidato]()
    n_variantes = len(variantes)
    n_trials = n_variantes

    disc_start = _a_date(discovery_start)
    disc_end = _a_date(discovery_end)
    val_end = _a_date(validation_end)
    lock_end = _a_date(locked_end)

    if not datos:
        resultado = _resultado_sin_soporte(
            candidato,
            n_variantes,
            notas,
            "ninguna_variante_pasa_el_filtro_de_soporte",
        )
        return _devolver_resultado(resultado, run_dir)

    retornos: dict[str, pd.Series] = {}
    dias: dict[str, pd.Series] = {}
    for simbolo, df in datos.items():
        retornos[simbolo] = features.retorno_barra(df["close"])
        dias[simbolo] = _dia_serie(df)

    cache_features: dict[tuple, pd.DataFrame] = {}

    resumen_variantes: list[dict[str, Any]] = []
    for variante in variantes:
        bts = _bts_para_variante(
            candidato,
            variante,
            datos,
            cache_features,
            retornos,
            dias,
            costo_por_lado,
        )

        ops_disc_lista: list[pd.DataFrame] = []
        for bt in bts.values():
            ops = engine.extraer_operaciones(
                bt["posicion_aplicada"],
                bt["ret_neto"],
            )
            ops_disc_lista.append(
                _operaciones_en_rango(ops, disc_start, disc_end)
            )
        ops_disc = _concatenar_operaciones(ops_disc_lista)
        n_ops_disc = len(ops_disc)

        ret_por_simbolo = {s: bt["ret_neto"] for s, bt in bts.items()}
        ret_combinado = engine.combinar_retornos_equiponderado(ret_por_simbolo)

        sobrevive = n_ops_disc >= int(min_senales_discovery)
        sharpe_validacion: float | None = None
        if sobrevive:
            ret_validacion = _filtrar_por_fechas(
                ret_combinado,
                disc_end,
                val_end,
                inicio_exclusivo=True,
            )
            if ret_validacion is not None:
                metricas_val = engine.metricas_desempeno(
                    ret_validacion,
                    barras_por_anio=barras_por_anio,
                )
                sharpe_validacion = metricas_val.get("sharpe", float("nan"))

        resumen_variantes.append(
            {
                "variante": variante,
                "variant_id": variante["variant_id"],
                "n_ops_disc": n_ops_disc,
                "sobrevive": sobrevive,
                "sharpe_validacion": sharpe_validacion,
            }
        )

    supervivientes = [r for r in resumen_variantes if r["sobrevive"]]
    if not supervivientes:
        resultado = _resultado_sin_soporte(
            candidato,
            n_variantes,
            notas,
            "ninguna_variante_pasa_el_filtro_de_soporte",
        )
        return _devolver_resultado(resultado, run_dir)

    candidatos_con_sharpe: list[tuple[float, dict[str, Any]]] = []
    for r in supervivientes:
        s = r["sharpe_validacion"]
        f = _a_float_o_none(s)
        if f is not None:
            candidatos_con_sharpe.append((f, r))

    if not candidatos_con_sharpe:
        resultado = _resultado_sin_soporte(
            candidato,
            n_variantes,
            notas,
            "ninguna_variante_con_sharpe_validation_definido",
        )
        return _devolver_resultado(resultado, run_dir)

    _, mejor = max(candidatos_con_sharpe, key=lambda item: item[0])
    mejor_variante = mejor["variante"]
    mejor_variant_id = mejor["variant_id"]

    pool_valores: list[float] = []
    ops_full_ganadora: list[tuple[str, pd.DataFrame]] | None = None
    bt_ganadora: dict[str, pd.DataFrame] | None = None
    ret_combinado_ganadora: pd.Series | None = None

    for variante in variantes:
        bts = _bts_para_variante(
            candidato,
            variante,
            datos,
            cache_features,
            retornos,
            dias,
            costo_por_lado,
        )

        ops_full_por_simbolo: list[tuple[str, pd.DataFrame]] = []
        for simbolo, bt in bts.items():
            ops = engine.extraer_operaciones(
                bt["posicion_aplicada"],
                bt["ret_neto"],
            )
            ops_full_por_simbolo.append((simbolo, ops))
            ops_lock = _operaciones_en_rango(
                ops,
                val_end,
                lock_end,
                inicio_exclusivo=True,
            )
            if len(ops_lock) > 0:
                for val in ops_lock["retorno_operacion"].tolist():
                    try:
                        pool_valores.append(float(val))
                    except Exception:
                        pool_valores.append(float("nan"))

        if variante["variant_id"] == mejor_variant_id:
            bt_ganadora = bts
            ops_full_ganadora = ops_full_por_simbolo
            ret_por_simbolo = {s: bt["ret_neto"] for s, bt in bts.items()}
            ret_combinado_ganadora = engine.combinar_retornos_equiponderado(
                ret_por_simbolo
            )

    if (
        ret_combinado_ganadora is None
        or ops_full_ganadora is None
        or bt_ganadora is None
    ):
        resultado = _resultado_sin_soporte(
            candidato,
            n_variantes,
            notas,
            "ganadora_no_encontrada",
        )
        return _devolver_resultado(resultado, run_dir)

    ret_neto_locked = _filtrar_por_fechas(
        ret_combinado_ganadora,
        val_end,
        lock_end,
        inicio_exclusivo=True,
    )
    if ret_neto_locked is None:
        ret_neto_locked = pd.Series(dtype=float)

    ops_locked_lista = [
        _operaciones_en_rango(ops, val_end, lock_end, inicio_exclusivo=True)
        for _, ops in ops_full_ganadora
    ]
    ops_locked = _concatenar_operaciones(ops_locked_lista)

    ops_dv_lista = [
        _operaciones_en_rango(ops, disc_start, val_end)
        for _, ops in ops_full_ganadora
    ]
    ops_dv = _concatenar_operaciones(ops_dv_lista)

    metricas_des_locked = engine.metricas_desempeno(
        ret_neto_locked,
        barras_por_anio=barras_por_anio,
    )
    metricas_ops_locked = engine.metricas_operaciones(ops_locked)
    metricas_locked_ganadora = dict(metricas_des_locked)
    metricas_locked_ganadora.update(metricas_ops_locked)

    exposiciones: list[float] = []
    for bt in bt_ganadora.values():
        bt_lock = _filtrar_por_fechas(
            bt,
            val_end,
            lock_end,
            inicio_exclusivo=True,
        )
        if bt_lock is not None and len(bt_lock) > 0:
            exposiciones.append(
                engine.exposicion(bt_lock["posicion_aplicada"])
            )
        else:
            exposiciones.append(float("nan"))
    exposicion_locked = _promedio_valores(exposiciones)

    df_mercado = _cargar_simbolo_mercado(
        datos_dir,
        simbolo_mercado,
        datos,
    )
    (
        metricas_bh_universo,
        metricas_bh_spy,
        _cierres_mercado,
        regimen_vigente,
    ) = _calcular_benchmarks_y_regimen(
        datos=datos,
        df_mercado=df_mercado,
        validation_end=val_end,
        locked_end=lock_end,
        costo_por_lado=costo_por_lado,
    )

    metricas_cash = baselines.metricas_cash(len(ret_neto_locked))

    dsr_val = evaluation.dsr_variante(ret_neto_locked, n_trials)

    n_ops_reales = len(ops_locked)
    if n_ops_reales > 0:
        retorno_medio_real = float(ops_locked["retorno_operacion"].mean())
    else:
        retorno_medio_real = float("nan")

    pool_series = pd.Series(pool_valores, dtype=float)
    placebo = evaluation.placebo_operaciones(
        pool_series,
        n_ops_reales,
        retorno_medio_real,
        n_placebos=n_placebos,
        seed=seed,
    )

    regimen_ops_locked = _regimen_para_operaciones(
        ops_locked,
        regimen_vigente,
    )
    desempeno_regimen_locked = evaluation.desempeno_por_regimen(
        ops_locked,
        regimen_ops_locked,
    )

    regimen_ops_dv = _regimen_para_operaciones(
        ops_dv,
        regimen_vigente,
    )
    desempeno_regimen_dv = evaluation.desempeno_por_regimen(
        ops_dv,
        regimen_ops_dv,
    )

    n_operaciones_independientes_locked = (
        evaluation.contar_clusters_independientes(ops_locked)
    )

    cagr_ganadora = metricas_locked_ganadora.get("cagr", float("nan"))
    cagr_bh_universo = metricas_bh_universo.get("cagr", float("nan"))
    cagr_bh_spy = metricas_bh_spy.get("cagr", float("nan"))

    supera_bh_universo = bool(cagr_ganadora > cagr_bh_universo)
    supera_spy = bool(cagr_ganadora > cagr_bh_spy)

    label = evaluation.etiqueta(
        supera_bh_universo,
        supera_spy,
        dsr_val,
        placebo.get("placebo_distingue"),
        n_operaciones_independientes_locked,
    )

    parametros_ganador = {
        k: v for k, v in mejor_variante.items() if k != "variant_id"
    }

    resultado = {
        "candidato": candidato,
        "variant_id_ganador": mejor_variant_id,
        "parametros_ganador": parametros_ganador,
        "n_variantes_grid_total": int(n_variantes),
        "n_trials_dsr": int(n_trials),
        "metricas_locked_ganadora": metricas_locked_ganadora,
        "metricas_bh_universo": metricas_bh_universo,
        "metricas_bh_spy": metricas_bh_spy,
        "metricas_cash": metricas_cash,
        "dsr": dsr_val,
        "placebo": placebo,
        "desempeno_por_regimen_locked": desempeno_regimen_locked,
        "desempeno_por_regimen_discovery_validation": desempeno_regimen_dv,
        "n_operaciones_locked": int(len(ops_locked)),
        "n_operaciones_independientes_locked": int(
            n_operaciones_independientes_locked
        ),
        "exposicion_locked": exposicion_locked,
        "label": label,
        "motivo": None,
        "notes": notas,
    }

    return _devolver_resultado(resultado, run_dir)


def posiciones_variante(
    candidato: str,
    datos_dir: Path,
    universo: list[str],
    parametros: dict,
) -> dict[str, pd.DataFrame]:
    _validar_candidato(candidato)

    datos_dir = Path(datos_dir)
    notas: dict[str, Any] = {}
    datos = _cargar_datos(datos_dir, universo, notas)

    resultados: dict[str, pd.DataFrame] = {}
    cache_features: dict[tuple, pd.DataFrame] = {}

    for simbolo, df in datos.items():
        retorno = features.retorno_barra(df["close"])
        dia = _dia_serie(df)
        feats = _obtener_features(
            cache_features,
            candidato,
            df,
            parametros,
            simbolo,
        )
        bt = _backtest_simbolo(
            candidato,
            parametros,
            feats,
            df,
            retorno,
            dia,
            costo_por_lado=0.001,
        )
        resultados[simbolo] = bt

    return resultados
