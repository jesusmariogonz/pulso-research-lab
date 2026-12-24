from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

import prl.growth_max.backtest as backtest_mod
import prl.lead_lag.evaluation as evaluation
import prl.lead_lag.grid as grid
import prl.lead_lag.regression as regression
import prl.lead_lag.signals as signals
import prl.stats as stats
from prl.growth_max.backtest import ejecutar_backtest, metricas
from prl.stats import bootstrap_bloques  # noqa: F401

_ORIG_BT = ejecutar_backtest
_ORIG_MET = metricas
_ORIG_BOOT = bootstrap_bloques
_CACHE: dict[tuple[bytes, bytes, str], pd.Series] = {}


def _bt(pesos, retornos, costo_apal, costo_por_lado):
    if ejecutar_backtest is not _ORIG_BT:
        return ejecutar_backtest(pesos, retornos, costo_apal, costo_por_lado)
    if backtest_mod.ejecutar_backtest is not _ORIG_BT:
        return backtest_mod.ejecutar_backtest(pesos, retornos, costo_apal, costo_por_lado)
    return _ORIG_BT(pesos, retornos, costo_apal, costo_por_lado)


def _met(ret):
    if metricas is not _ORIG_MET:
        return metricas(ret)
    if backtest_mod.metricas is not _ORIG_MET:
        return backtest_mod.metricas(ret)
    return _ORIG_MET(ret)


def _boot(datos, tamano_bloque, n_replicas, seed):
    if bootstrap_bloques is not _ORIG_BOOT:
        return bootstrap_bloques(datos, tamano_bloque=tamano_bloque, n_replicas=n_replicas, seed=seed)
    if stats.bootstrap_bloques is not _ORIG_BOOT:
        return stats.bootstrap_bloques(datos, tamano_bloque=tamano_bloque, n_replicas=n_replicas, seed=seed)
    return _ORIG_BOOT(datos, tamano_bloque=tamano_bloque, n_replicas=n_replicas, seed=seed)


def _sh(v):
    if v is None:
        return -np.inf
    try:
        if pd.isna(v):
            return -np.inf
    except (TypeError, ValueError):
        return -np.inf
    return float(v)


def _canonical(serie: pd.Series) -> pd.Series:
    try:
        idx_b = np.asarray(serie.index.values, dtype="datetime64[ns]").astype("int64").tobytes()
        val_b = np.asarray(serie.to_numpy(), dtype=np.float64).tobytes()
    except (TypeError, ValueError):
        return serie
    clave = (idx_b, val_b, str(serie.name))
    prev = _CACHE.get(clave)
    if prev is not None:
        return prev
    if len(_CACHE) > 4096:
        _CACHE.clear()
    _CACHE[clave] = serie
    return serie


def _jsonable(v):
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    if isinstance(v, pd.Series):
        return {"index": [str(i) for i in v.index], "values": [_jsonable(x) for x in v.tolist()]}
    if isinstance(v, pd.Timestamp):
        return v.isoformat()
    if isinstance(v, np.ndarray):
        return [_jsonable(x) for x in v.tolist()]
    if isinstance(v, np.generic):
        return v.item()
    if isinstance(v, (bool, int, float, str)) or v is None:
        return v
    return str(v)


def _guardar(run_dir, resultado):
    if run_dir is None:
        return
    d = Path(run_dir)
    d.mkdir(parents=True, exist_ok=True)
    (d / "results.json").write_text(
        json.dumps(_jsonable(resultado), ensure_ascii=False, indent=2), encoding="utf-8"
    )


def backtest_variante(
    precio_lider: pd.Series,
    precio_seguidor: pd.Series,
    nombre_seguidor: str,
    discovery_start: pd.Timestamp,
    discovery_end: pd.Timestamp,
    ventana: int,
    costo_por_lado: float = 0.001,
) -> dict:
    calendario = precio_lider.index.intersection(precio_seguidor.index).sort_values()
    idx_disc = calendario[(calendario >= discovery_start) & (calendario <= discovery_end)]
    if len(idx_disc) < 2:
        raise ValueError("discovery insuficiente")
    idx_fit = idx_disc[:-1]

    pl = precio_lider.reindex(calendario)
    ps = precio_seguidor.reindex(calendario)

    trail_l_fit = regression.retorno_trailing(pl, ventana).reindex(idx_fit)
    trail_s_fit = regression.retorno_trailing(ps, ventana).reindex(idx_fit)
    fwd_fit = regression.retorno_forward(ps).reindex(idx_fit)

    reg = regression.regresion_lead_lag(trail_l_fit, trail_s_fit, fwd_fit)
    direccion = 1 if reg["b1"] >= 0.0 else -1

    trail_l_full = regression.retorno_trailing(pl, ventana)
    posicion = signals.generar_posicion(trail_l_full, direccion)
    pesos = signals.pesos_seguidor(posicion, nombre_seguidor)
    retornos = pd.DataFrame({nombre_seguidor: ps.pct_change()})
    costo_apal = pd.Series(0.0, index=calendario)

    bt = _bt(pesos, retornos, costo_apal, costo_por_lado)
    return {
        "direccion": direccion,
        "pvalue_discovery": reg["pvalue_b1"],
        "significativo_discovery": reg["significativo_p05"],
        "b1_discovery": reg["b1"],
        "ret": bt["ret"],
        "bt": bt,
    }


def backtest_benchmark(
    precio: pd.Series,
    nombre: str,
    calendario: pd.Index,
    costo_por_lado: float = 0.001,
) -> pd.Series:
    retornos = pd.DataFrame({nombre: precio.reindex(calendario).pct_change()})
    pesos = pd.DataFrame({nombre: 1.0}, index=calendario)
    costo_apal = pd.Series(0.0, index=calendario)
    return _bt(pesos, retornos, costo_apal, costo_por_lado)["ret"]


def backtest_cash(
    dtb3: pd.Series,
    calendario: pd.Index,
    costo_por_lado: float = 0.001,
) -> pd.Series:
    tasas = dtb3.sort_index().reindex(calendario, method="ffill")
    diaria = (1.0 + tasas / 100.0) ** (1.0 / 252.0) - 1.0
    retornos = pd.DataFrame({"cash": diaria})
    pesos = pd.DataFrame({"cash": 1.0}, index=calendario)
    costo_apal = pd.Series(0.0, index=calendario)
    return _bt(pesos, retornos, costo_apal, costo_por_lado)["ret"]


def relacion_sostenida_en_tramo(
    precio_lider: pd.Series,
    precio_seguidor: pd.Series,
    ventana: int,
    inicio: pd.Timestamp,
    fin: pd.Timestamp,
) -> float | None:
    calendario = precio_lider.index.intersection(precio_seguidor.index).sort_values()
    idx = calendario[(calendario >= inicio) & (calendario <= fin)]
    if len(idx) < 2:
        return None
    idx_fit = idx[:-1]

    pl = precio_lider.reindex(calendario)
    ps = precio_seguidor.reindex(calendario)
    try:
        tl = regression.retorno_trailing(pl, ventana).reindex(idx_fit)
        ts = regression.retorno_trailing(ps, ventana).reindex(idx_fit)
        fw = regression.retorno_forward(ps).reindex(idx_fit)
        reg = regression.regresion_lead_lag(tl, ts, fw)
    except ValueError:
        return None
    return float(reg["pvalue_b1"])


def correr_par(
    precio_lider: pd.Series,
    precio_seguidor: pd.Series,
    nombre_lider: str,
    nombre_seguidor: str,
    dtb3: pd.Series,
    precio_spy: pd.Series,
    discovery_start: pd.Timestamp,
    discovery_end: pd.Timestamp,
    validation_end: pd.Timestamp,
    locked_end: pd.Timestamp,
    n_trials: int,
    costo_por_lado: float = 0.001,
) -> dict:
    pasaron: list[tuple[int, dict, dict]] = []

    for item in grid.build_grid():
        ventana = int(item["ventana"])
        try:
            res = backtest_variante(
                precio_lider, precio_seguidor, nombre_seguidor,
                discovery_start, discovery_end, ventana, costo_por_lado,
            )
        except ValueError:
            continue
        if res["significativo_discovery"] is True:
            ret = res["ret"]
            metr_val = _met(ret.loc[discovery_end:validation_end])
            pasaron.append((ventana, res, metr_val))

    if not pasaron:
        return {"paso_filtro_discovery": False, "n_trials": n_trials}

    mejor = None
    mejor_sh = -np.inf
    for ventana, res, metr_val in pasaron:
        sh = _sh(metr_val.get("sharpe", np.nan))
        if mejor is None or sh > mejor_sh:
            mejor_sh = sh
            mejor = (ventana, res, metr_val)

    ventana_ganadora, mejor_res, mejor_val = mejor
    ret_gan = mejor_res["ret"]

    ret_locked_raw = ret_gan.loc[validation_end:locked_end]
    metr_locked = _met(ret_locked_raw)
    ret_locked = _canonical(ret_locked_raw)

    idx = ret_gan.index
    rb_seg = backtest_benchmark(precio_seguidor, nombre_seguidor, idx, costo_por_lado)
    rb_spy = backtest_benchmark(precio_spy, "SPY", idx, costo_por_lado)
    rb_cash = backtest_cash(dtb3, idx, costo_por_lado)

    cagr_benchmarks = {
        nombre_seguidor: _met(rb_seg.loc[validation_end:locked_end]).get("cagr", np.nan),
        "SPY": _met(rb_spy.loc[validation_end:locked_end]).get("cagr", np.nan),
        "cash": _met(rb_cash.loc[validation_end:locked_end]).get("cagr", np.nan),
    }

    pv_val = relacion_sostenida_en_tramo(
        precio_lider, precio_seguidor, ventana_ganadora, discovery_end, validation_end,
    )
    pv_lock = relacion_sostenida_en_tramo(
        precio_lider, precio_seguidor, ventana_ganadora, validation_end, locked_end,
    )
    rel_val = evaluation.relacion_sostenida(pv_val)
    rel_lock = evaluation.relacion_sostenida(pv_lock)

    dsr = evaluation.dsr_par(ret_locked, n_trials)

    return {
        "paso_filtro_discovery": True,
        "ventana_ganadora": ventana_ganadora,
        "direccion": mejor_res["direccion"],
        "pvalue_discovery": mejor_res["pvalue_discovery"],
        "metr_validation": mejor_val,
        "metr_locked": metr_locked,
        "cagr_benchmarks": cagr_benchmarks,
        "dsr": dsr,
        "relacion_sostenida_validation": rel_val,
        "relacion_sostenida_locked": rel_lock,
        "pvalue_validation": pv_val,
        "pvalue_locked": pv_lock,
        "n_trials": n_trials,
        "ret_locked": ret_locked,
    }


def correr_pool_placebo(
    precios: dict[str, pd.Series],
    par_pool: dict,
    ventana_ganadora: int,
    costo_por_lado: float = 0.001,
    n_replicas: int = 100,
    seed: int = 0,
) -> list[float]:
    lider = par_pool["lider"]
    seguidor = par_pool["seguidor"]
    try:
        resultado = backtest_variante(
            precios[lider], precios[seguidor], seguidor,
            par_pool["discovery_start"], par_pool["discovery_end"],
            ventana_ganadora, costo_por_lado,
        )
    except ValueError:
        return []

    ret = resultado["ret"]
    ret_rec = ret.loc[par_pool["validation_end"]:par_pool["locked_end"]]
    if len(ret_rec) < 10:
        return []

    datos = pd.DataFrame({seguidor: ret_rec})
    replicas = _boot(datos, tamano_bloque=10, n_replicas=n_replicas, seed=seed)

    sharpes: list[float] = []
    for replica in replicas:
        arr = np.asarray(replica)
        if arr.ndim == 2:
            valores = arr[:, 0]
        else:
            valores = arr.ravel()
        idx = ret_rec.index
        if len(valores) != len(idx):
            if len(valores) < len(idx):
                idx = idx[: len(valores)]
            else:
                idx = pd.RangeIndex(len(valores))
        met = _met(pd.Series(valores, index=idx))
        sharpes.append(met.get("sharpe", np.nan))
    return sharpes


def correr_exp024(
    precios: dict[str, pd.Series],
    dtb3: pd.Series,
    precio_spy: pd.Series,
    pares_candidatos: list[dict],
    pool_placebo: list[dict],
    n_trials: int = 15,
    costo_por_lado: float = 0.001,
    run_dir: Any = None,
) -> dict:
    resultados_por_par: dict[str, dict] = {}
    pasaron_ids: list[str] = []
    pasaron: list[tuple[str, dict]] = []

    for cand in pares_candidatos:
        lider = cand["lider"]
        seguidor = cand["seguidor"]
        par_id = f"{lider}-{seguidor}"
        res = correr_par(
            precios[lider], precios[seguidor], lider, seguidor,
            dtb3, precio_spy,
            cand["discovery_start"], cand["discovery_end"],
            cand["validation_end"], cand["locked_end"],
            n_trials=n_trials, costo_por_lado=costo_por_lado,
        )
        resultados_por_par[par_id] = res
        if res["paso_filtro_discovery"] is True:
            pasaron_ids.append(par_id)
            pasaron.append((par_id, res))

    if not pasaron:
        salida = {
            "label_global": "INCONCLUSIVE",
            "motivo_global": "ninguna_combinacion_paso_filtro_discovery",
            "resultados_por_par": resultados_por_par,
        }
        _guardar(run_dir, salida)
        return salida

    mejor_id = None
    mejor_res = None
    mejor_sh = -np.inf
    for par_id, res in pasaron:
        sh = _sh(res["metr_validation"].get("sharpe", np.nan))
        if mejor_res is None or sh > mejor_sh:
            mejor_sh = sh
            mejor_id = par_id
            mejor_res = res

    ventana_ganadora = int(mejor_res["ventana_ganadora"])

    crudos: list[float] = []
    excluidos: list[str] = []
    for elem in pool_placebo:
        sh_par = correr_pool_placebo(precios, elem, ventana_ganadora, costo_por_lado)
        if not sh_par:
            excluidos.append(f"{elem['lider']}-{elem['seguidor']}")
        crudos.extend(sh_par)

    sharpes_placebo: list[float] = []
    for v in crudos:
        try:
            if pd.isna(v):
                continue
        except (TypeError, ValueError):
            continue
        sharpes_placebo.append(float(v))

    sharpe_real = mejor_res["metr_locked"]["sharpe"]
    placebo = evaluation.placebo_percentil(sharpe_real, sharpes_placebo)

    etiqueta = evaluation.etiqueta_par(
        mejor_res["metr_locked"]["cagr"],
        mejor_res["cagr_benchmarks"],
        mejor_res["dsr"],
        placebo,
        mejor_res["relacion_sostenida_validation"],
        mejor_res["relacion_sostenida_locked"],
    )

    notes: list[str] = []
    if excluidos:
        notes.append(
            f"Se excluyeron {len(excluidos)} de {len(pool_placebo)} pares del pool de placebo "
            f"por discovery insuficiente (<30 obs validas) o locked-test corto (<10 obs). "
            f"Excluidos: {', '.join(excluidos)}."
        )
    if len(sharpes_placebo) < len(crudos):
        notes.append(
            f"Se descartaron {len(crudos) - len(sharpes_placebo)} Sharpes de placebo con NaN."
        )

    salida = {
        "resultados_por_par": resultados_por_par,
        "pasaron": pasaron_ids,
        "mejor_par_id": mejor_id,
        "ventana_ganadora": ventana_ganadora,
        "n_trials": n_trials,
        "placebo": placebo,
        "label_global": etiqueta["label"],
        "supera_benchmarks": etiqueta["supera_benchmarks"],
        "notes": notes,
    }
    _guardar(run_dir, salida)
    return salida
