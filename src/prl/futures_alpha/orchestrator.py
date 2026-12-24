from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from prl.futures_alpha import evaluation, features, grid, portfolio


def _calendario_maestro(
    precios: dict[str, pd.Series],
    inicio,
    fin,
) -> pd.DatetimeIndex:
    partes: list[pd.DatetimeIndex] = []
    for serie in precios.values():
        partes.append(pd.DatetimeIndex(serie.index))
    if not partes:
        return pd.DatetimeIndex([])
    union = partes[0]
    for idx in partes[1:]:
        union = union.union(idx)
    union = union.sort_values()
    return union[(union >= inicio) & (union <= fin)]


def _valor_comparable(x: float) -> float:
    if x is None:
        return float("-inf")
    xf = float(x)
    if np.isnan(xf):
        return float("-inf")
    return xf


def _es_mejor(candidato: float, actual: float) -> bool:
    return _valor_comparable(candidato) > _valor_comparable(actual)


def _detalle_variante(
    senales_variante: dict[str, pd.Series],
    nombres: list[str],
    elegibles: dict[str, pd.Series],
    r_mg_por_nombre: dict[str, pd.Series],
    especificaciones: dict[str, dict],
    calendario: pd.DatetimeIndex,
) -> dict[str, Any]:
    neto_dict: dict[str, pd.Series] = {}
    activo_dict: dict[str, pd.Series] = {}
    signo_dict: dict[str, pd.Series] = {}

    for nombre in nombres:
        spec = especificaciones[nombre]
        margen = float(spec["margen_placeholder_usd"])
        comision = float(spec["comision_redondo_usd"])

        signo = senales_variante[nombre].shift(1).fillna(0.0)
        costo = portfolio.costo_si_cambio(signo, comision, margen)
        r_mg = r_mg_por_nombre[nombre]
        r_neto = portfolio.retorno_neto_instrumento(signo, r_mg, costo)
        activo = elegibles[nombre] & (signo != 0.0)

        neto_dict[nombre] = r_neto
        activo_dict[nombre] = activo
        signo_dict[nombre] = signo

    df_neto = pd.DataFrame(neto_dict, index=calendario)
    df_activo = pd.DataFrame(activo_dict, index=calendario)
    ret_port = portfolio.retorno_portafolio(df_neto, df_activo)

    return {
        "neto": df_neto,
        "activo": df_activo,
        "ret_port": ret_port,
        "signo": signo_dict,
    }


def _detalle_buy_hold(
    nombres: list[str],
    elegibles: dict[str, pd.Series],
    r_mg_por_nombre: dict[str, pd.Series],
    especificaciones: dict[str, dict],
    calendario: pd.DatetimeIndex,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series]:
    neto_dict: dict[str, pd.Series] = {}
    activo_dict: dict[str, pd.Series] = {}

    for nombre in nombres:
        spec = especificaciones[nombre]
        margen = float(spec["margen_placeholder_usd"])
        comision = float(spec["comision_redondo_usd"])

        posicion = elegibles[nombre].astype(float)
        costo = portfolio.costo_si_cambio(posicion, comision, margen)
        r_neto = portfolio.retorno_neto_instrumento(
            posicion, r_mg_por_nombre[nombre], costo
        )

        neto_dict[nombre] = r_neto
        activo_dict[nombre] = elegibles[nombre]

    df_neto = pd.DataFrame(neto_dict, index=calendario)
    df_activo = pd.DataFrame(activo_dict, index=calendario)
    ret_port = portfolio.retorno_portafolio(df_neto, df_activo)
    return df_neto, df_activo, ret_port


def _metricas_locked(
    serie: pd.Series,
    frac_pos: float,
    periodos_por_anio: float,
) -> dict[str, float]:
    if len(serie) > 0:
        media = float(serie.mean())
    else:
        media = float("nan")
    return {
        "cagr": float(evaluation.cagr(serie, periodos_por_anio)),
        "sharpe_anualizado": float(
            evaluation.sharpe_anualizado(serie, periodos_por_anio)
        ),
        "media_por_periodo": media,
        "frac_periodos_con_posicion": float(frac_pos),
    }


def _extraer_placebo_distingue(placebo: Any) -> bool | None:
    if not isinstance(placebo, dict):
        return None
    for clave in ("placebo_distingue", "distingue_placebo", "distingue"):
        if clave in placebo:
            valor = placebo[clave]
            if valor is None:
                return None
            return bool(valor)
    percentil = placebo.get("percentil")
    if percentil is None:
        percentil = placebo.get("percentil_real_vs_placebo")
    potencia = placebo.get("potencia_confirmada")
    if potencia is None:
        potencia = placebo.get("potencia")
    if potencia is None:
        return None
    if not bool(potencia):
        return None
    if percentil is None:
        return None
    return bool(float(percentil) >= 0.95)


def _json_default(obj) -> Any:
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        return float(obj)
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    return str(obj)


def run(
    precios: dict[str, pd.Series],
    especificaciones: dict[str, dict],
    ventanas: tuple[int, ...],
    discovery_start,
    discovery_end,
    validation_end,
    locked_end,
    periodos_por_anio: float,
    min_historia: int,
    n_trials_dsr: int,
    tamano_bloque_bootstrap: int,
    n_replicas_bootstrap: int = 10000,
    n_placebos: int = 1000,
    seed: int = 0,
    run_dir: str | Path | None = None,
) -> dict[str, Any]:
    nombres = list(precios.keys())
    calendario = _calendario_maestro(precios, discovery_start, locked_end)

    # Paneles por instrumento reindexados al calendario maestro.
    precios_reindex: dict[str, pd.Series] = {}
    elegibles: dict[str, pd.Series] = {}
    r_mg_por_nombre: dict[str, pd.Series] = {}

    for nombre in nombres:
        serie = precios[nombre].reindex(calendario).astype(float)
        precios_reindex[nombre] = serie
        elegibles[nombre] = features.elegible(serie, min_historia)
        spec = especificaciones[nombre]
        multiplicador = float(spec["multiplicador"])
        margen = float(spec["margen_placeholder_usd"])
        r_mg_por_nombre[nombre] = portfolio.retorno_margen_bruto(
            serie, multiplicador, margen
        )

    variantes = grid.build_grid(tuple(ventanas))
    if not variantes:
        raise ValueError("ventanas vacías: no hay variantes para evaluar")

    # Señales de momentum por variante e instrumento.
    senales_por_variante: dict[str, dict[str, pd.Series]] = {}
    for variante in variantes:
        vid = variante["variant_id"]
        ventana = int(variante["ventana"])
        senales_por_variante[vid] = {
            nombre: features.momentum_signal(precios_reindex[nombre], ventana)
            for nombre in nombres
        }

    fechas = calendario
    mask_discovery = fechas <= discovery_end
    mask_validation = (fechas > discovery_end) & (fechas <= validation_end)
    mask_locked = (fechas > validation_end) & (fechas <= locked_end)

    # Evaluación de cada variante solo en validation.
    sharpe_por_variante: dict[str, float] = {}
    for variante in variantes:
        vid = variante["variant_id"]
        detalle = _detalle_variante(
            senales_por_variante[vid],
            nombres,
            elegibles,
            r_mg_por_nombre,
            especificaciones,
            calendario,
        )
        ret_val = detalle["ret_port"].loc[mask_validation]
        sharpe_por_variante[vid] = float(
            evaluation.sharpe_anualizado(ret_val, periodos_por_anio)
        )

    # Ganador: mayor Sharpe en validation; empate -> variant_id alfabético menor.
    vids_ordenados = sorted(sharpe_por_variante.keys())
    mejor_vid = vids_ordenados[0]
    mejor_valor = sharpe_por_variante[mejor_vid]
    for vid in vids_ordenados[1:]:
        valor = sharpe_por_variante[vid]
        if _es_mejor(valor, mejor_valor):
            mejor_vid = vid
            mejor_valor = valor

    detalle_ganador = _detalle_variante(
        senales_por_variante[mejor_vid],
        nombres,
        elegibles,
        r_mg_por_nombre,
        especificaciones,
        calendario,
    )

    neto_ganador_locked = detalle_ganador["ret_port"].loc[mask_locked]
    activo_ganador_locked = detalle_ganador["activo"].loc[mask_locked]

    # Benchmark buy & hold.
    df_bh_neto, df_bh_activo, ret_port_bh = _detalle_buy_hold(
        nombres,
        elegibles,
        r_mg_por_nombre,
        especificaciones,
        calendario,
    )
    neto_bh_locked = ret_port_bh.loc[mask_locked]
    activo_bh_locked = df_bh_activo.loc[mask_locked]

    cash_locked = pd.Series(
        0.0,
        index=calendario[mask_locked],
        dtype=float,
    )

    # Insumos del placebo en locked.
    df_rmg = pd.DataFrame(r_mg_por_nombre, index=calendario)
    df_eleg = pd.DataFrame(elegibles, index=calendario)
    df_rmg_locked = df_rmg.loc[mask_locked]
    df_eleg_locked = df_eleg.loc[mask_locked]
    df_signo_locked = pd.DataFrame(
        detalle_ganador["signo"], index=calendario
    ).loc[mask_locked]

    arr_pool = df_rmg_locked.where(df_eleg_locked).to_numpy().ravel()
    arr_pool = arr_pool[~np.isnan(arr_pool)]
    pool_series = pd.Series(arr_pool, dtype=float)

    df_real = (df_signo_locked * df_rmg_locked).where(activo_ganador_locked)
    arr_real = df_real.to_numpy().ravel()
    arr_real = arr_real[~np.isnan(arr_real)]
    media_real_bruta = float(arr_real.mean()) if arr_real.size > 0 else 0.0

    n_senales = int(activo_ganador_locked.to_numpy().sum())

    # Evitar degeneración cuando el conteo de señales iguala (o supera) el
    # tamaño del pool: garantiza que el sorteo placebo tenga variabilidad.
    pool_size = int(len(pool_series))
    n_senales_control = n_senales
    if pool_size > 0 and n_senales_control >= pool_size:
        n_senales_control = pool_size - 1

    # Evaluación en locked-test.
    dsr = float(evaluation.dsr_variante(neto_ganador_locked, n_trials_dsr))

    bootstrap = evaluation.bootstrap_comparacion(
        neto_ganador_locked,
        neto_bh_locked,
        tamano_bloque_bootstrap,
        n_replicas_bootstrap,
        seed,
    )

    placebo = evaluation.control_placebo(
        pool_series,
        n_senales_control,
        media_real_bruta,
        n_placebos,
        seed,
    )

    n_locked = int(mask_locked.sum())

    def _frac_activa(df_activo: pd.DataFrame) -> float:
        if n_locked <= 0:
            return 0.0
        return float(df_activo.any(axis=1).mean())

    frac_ganador = _frac_activa(activo_ganador_locked)
    frac_bh = _frac_activa(activo_bh_locked)
    frac_cash = 0.0

    metricas_ganador = _metricas_locked(
        neto_ganador_locked, frac_ganador, periodos_por_anio
    )
    metricas_bh = _metricas_locked(
        neto_bh_locked, frac_bh, periodos_por_anio
    )
    metricas_cash = _metricas_locked(
        cash_locked, frac_cash, periodos_por_anio
    )

    cagr_ganador = metricas_ganador["cagr"]
    cagr_bh = metricas_bh["cagr"]

    placebo_distingue = _extraer_placebo_distingue(placebo)

    label, motivo = evaluation.etiqueta(
        cagr_ganador, cagr_bh, dsr, placebo_distingue
    )

    if tuple(ventanas) == tuple(grid.VENTANAS_INTRADIA):
        horizonte = "intradia"
    elif periodos_por_anio > 1000.0:
        horizonte = "intradia"
    else:
        horizonte = "diario"

    if len(calendario) > 0:
        fecha_min = pd.Timestamp(calendario.min()).isoformat()
        fecha_max = pd.Timestamp(calendario.max()).isoformat()
    else:
        fecha_min = None
        fecha_max = None

    notes = [
        "Datos de futuros continuos de Yahoo; roll yield no reconstruible (H3 fuera de alcance).",
        "Sin datos de open interest.",
        "Margen y comision son placeholders no verificados contra IBKR.",
    ]

    results: dict[str, Any] = {
        "experiment": "EXP-012",
        "horizonte": horizonte,
        "n_instrumentos": len(nombres),
        "calendario": {
            "fecha_min": fecha_min,
            "fecha_max": fecha_max,
            "n_total": int(len(calendario)),
            "n_discovery": int(mask_discovery.sum()),
            "n_validation": int(mask_validation.sum()),
            "n_locked": n_locked,
        },
        "n_variantes_grid_total": len(variantes),
        "sharpe_validation_por_variante": sharpe_por_variante,
        "variant_id_ganador": mejor_vid,
        "metricas_locked": {
            "ganador": metricas_ganador,
            "buy_hold": metricas_bh,
            "cash": metricas_cash,
        },
        "dsr": dsr,
        "n_trials_dsr": int(n_trials_dsr),
        "bootstrap_vs_buy_hold": bootstrap,
        "placebo": placebo,
        "label": label,
        "motivo": motivo,
        "notes": notes,
    }

    if run_dir is not None:
        ruta = Path(run_dir)
        ruta.mkdir(parents=True, exist_ok=True)
        contenido = json.dumps(
            results,
            indent=2,
            ensure_ascii=False,
            default=_json_default,
        )
        (ruta / "results.json").write_text(contenido, encoding="utf-8")

    return results
