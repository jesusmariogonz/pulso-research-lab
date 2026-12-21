from __future__ import annotations

import datetime
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy.stats import norm

from prl.short_squeeze import baselines, evaluation, features, grid

FINRA_COLS = [
    "short_volume_ratio",
    "short_volume_ratio_zscore_20d",
    "days_to_cover",
    "short_interest_change_pct",
]
DISPARADOR_COLS = ["disparador_a", "disparador_b", "disparador_c", "disparador_d"]
BASELINE_KEYS = [
    "baseline_buy_hold",
    "baseline_solo_short_pressure",
    "baseline_solo_demand_trigger",
    "baseline_combo_ingenuo",
]


def ajustar_ohlc(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    if "adj_close" in out.columns and "close" in out.columns:
        close = pd.to_numeric(out["close"], errors="coerce").astype(float)
        adj = pd.to_numeric(out["adj_close"], errors="coerce").astype(float)
        factor = adj / close.replace(0.0, np.nan)
        for col in ["open", "high", "low", "close"]:
            if col in out.columns:
                out[col] = pd.to_numeric(out[col], errors="coerce").astype(float) * factor
    return out


def retorno_forward(precio: pd.Series, h: int) -> pd.Series:
    base = pd.to_numeric(precio, errors="coerce").astype(float).replace(0.0, np.nan)
    return base.shift(-int(h)) / base - 1.0


def _num(x: Any) -> Optional[float]:
    if x is None:
        return None
    try:
        v = float(x)
    except Exception:
        return None
    if math.isnan(v) or math.isinf(v):
        return None
    return v


def _score(x: Any) -> float:
    v = _num(x)
    return -float("inf") if v is None else v


def _to_jsonable(x: Any) -> Any:
    if x is None or x is pd.NA or x is pd.NaT:
        return None
    if isinstance(x, (np.bool_, bool)):
        return bool(x)
    if isinstance(x, (np.integer, int)) and not isinstance(x, bool):
        return int(x)
    if isinstance(x, (np.floating, float)):
        v = float(x)
        if math.isnan(v) or math.isinf(v):
            return None
        return v
    if isinstance(x, (pd.Timestamp, datetime.datetime, datetime.date)):
        return x.isoformat()
    if isinstance(x, dict):
        return {
            str(k): _to_jsonable(v)
            for k, v in sorted(x.items(), key=lambda kv: str(kv[0]))
        }
    if isinstance(x, (list, tuple, set)):
        if isinstance(x, set):
            x = sorted(x, key=lambda v: str(v))
        return [_to_jsonable(v) for v in x]
    if isinstance(x, np.ndarray):
        return [_to_jsonable(v) for v in x.tolist()]
    if isinstance(x, pd.Series):
        return [_to_jsonable(v) for v in x.tolist()]
    if isinstance(x, str):
        return x
    return x


def _indice_local_ny(idx: Any) -> pd.DatetimeIndex:
    if isinstance(idx, pd.DatetimeIndex):
        if idx.tz is not None:
            return idx.tz_convert("America/New_York")
        return idx.tz_localize("America/New_York")
    idx2 = pd.to_datetime(idx)
    if idx2.tz is not None:
        return idx2.tz_convert("America/New_York")
    return idx2.tz_localize("America/New_York")


def _apertura_regular_massive(df15: pd.DataFrame) -> pd.Series:
    if df15 is None or df15.empty or "open" not in df15.columns:
        return pd.Series(dtype=float)
    df = df15.sort_index()
    local = _indice_local_ny(df.index)
    mask = (local.hour * 60 + local.minute) >= 570
    if not mask.any():
        return pd.Series(dtype=float)
    sub = df.iloc[np.where(mask)[0]]
    local_sub = local[mask]
    dates = pd.Index(pd.to_datetime(pd.Series(local_sub).dt.date))
    grouped = sub.groupby(dates).first()
    if "open" not in grouped.columns:
        return pd.Series(dtype=float)
    out = pd.to_numeric(grouped["open"], errors="coerce").astype(float)
    out.index = pd.to_datetime(out.index)
    return out.sort_index()


def _fechas_de_indice(idx: Any) -> set:
    local = _indice_local_ny(idx)
    return set(pd.to_datetime(pd.Series(local).dt.date).tolist())


def _subset_symbol(df: Optional[pd.DataFrame], sym: str, required_cols: List[str]) -> pd.DataFrame:
    if df is None or df.empty or "symbol" not in df.columns:
        return pd.DataFrame(columns=required_cols)
    return df[df["symbol"] == sym].copy()


def _bool_series(s: Any, index: pd.Index) -> pd.Series:
    if s is None:
        return pd.Series(False, index=index, dtype=bool)
    ser = pd.Series(s)
    ser = ser.reindex(index)
    ser = ser.fillna(False)
    return ser.astype(bool)


def _mask_variant(variant: Dict[str, Any], table: pd.DataFrame) -> pd.Series:
    if table is None or table.empty:
        return pd.Series(dtype=bool)
    try:
        mask = grid.aplicar_bucket(variant, table)
    except Exception:
        mask = pd.Series(False, index=table.index)
    return _bool_series(mask, table.index)


def _mask_baseline(name: Optional[str], table: pd.DataFrame) -> pd.Series:
    if table is None or table.empty:
        return pd.Series(dtype=bool)
    try:
        if name == "baseline_buy_hold":
            s = baselines.baseline_buy_hold(list(table.index))
        elif name == "baseline_solo_short_pressure":
            s = baselines.baseline_solo_short_pressure(table)
        elif name == "baseline_solo_demand_trigger":
            s = baselines.baseline_solo_demand_trigger(table)
        elif name == "baseline_combo_ingenuo":
            s = baselines.baseline_combo_ingenuo(table)
        else:
            s = pd.Series(True, index=table.index)
    except Exception:
        s = pd.Series(False, index=table.index)
    return _bool_series(s, table.index)


def _retornos_para_mascara(
    tables: Sequence[pd.DataFrame],
    mask_func: Any,
    horizonte: int,
) -> Tuple[pd.Series, int]:
    rets: List[pd.Series] = []
    n_senales = 0
    col = f"retorno_{int(horizonte)}d"
    for table in tables:
        if table is None or table.empty:
            continue
        mask = _bool_series(mask_func(table), table.index)
        n_senales += int(mask.sum())
        if col in table.columns:
            vals = table.loc[mask, col]
            vals = pd.to_numeric(vals, errors="coerce").dropna()
            if len(vals):
                rets.append(vals.astype(float))
    if rets:
        arr = pd.concat(rets)
    else:
        arr = pd.Series(dtype=float)
    return arr, n_senales


def _metricas(arr: pd.Series, n_senales: int) -> Dict[str, Any]:
    if arr is None or len(arr) == 0:
        return {
            "n_senales": int(n_senales),
            "n_retornos": 0,
            "media": None,
            "mediana": None,
            "frac_positivo": None,
        }
    x = pd.to_numeric(arr, errors="coerce").dropna().astype(float)
    if len(x) == 0:
        return {
            "n_senales": int(n_senales),
            "n_retornos": 0,
            "media": None,
            "mediana": None,
            "frac_positivo": None,
        }
    return {
        "n_senales": int(n_senales),
        "n_retornos": int(len(x)),
        "media": _num(x.mean()),
        "mediana": _num(x.median()),
        "frac_positivo": _num((x > 0.0).mean()),
    }


def _contar_senales(variant: Dict[str, Any], tables: Sequence[pd.DataFrame]) -> int:
    total = 0
    for table in tables:
        if table is None or table.empty:
            continue
        mask = _mask_variant(variant, table)
        total += int(mask.sum())
    return total


def _serie_por_fecha(
    mask_func: Any,
    tablas: Dict[pd.Timestamp, pd.DataFrame],
    fechas: Sequence[pd.Timestamp],
    horizonte: int,
) -> pd.Series:
    """Serie indexada por fecha de corte = media de retorno_{h}d de las
    señales de esa fecha (mismo criterio que EXP-004) — necesaria para
    pasarle datos correctamente indexados a `evaluation.comparacion_bootstrap`
    (requiere índices idénticos) y a `evaluation.deflated_sharpe_ratio`."""
    col = f"retorno_{int(horizonte)}d"
    valores: Dict[pd.Timestamp, float] = {}
    for d in fechas:
        table = tablas.get(d)
        if table is None or table.empty:
            continue
        mask = _bool_series(mask_func(table), table.index)
        if not mask.any():
            continue
        vals = pd.to_numeric(table.loc[mask, col], errors="coerce").dropna()
        if len(vals):
            valores[d] = float(vals.mean())
    return pd.Series(valores, dtype=float).sort_index()


def _media_validacion(
    variant: Dict[str, Any],
    tables: Sequence[pd.DataFrame],
    horizonte: int,
) -> float:
    arr, _ = _retornos_para_mascara(
        tables, lambda t, v=variant: _mask_variant(v, t), horizonte
    )
    if len(arr) == 0:
        return -float("inf")
    m = _num(arr.mean())
    return -float("inf") if m is None else m


def _retornos_con_ticker(
    tables: Sequence[pd.DataFrame],
    mask_func: Any,
    horizonte: int,
) -> pd.DataFrame:
    col = f"retorno_{int(horizonte)}d"
    rows: List[pd.DataFrame] = []
    for table in tables:
        if table is None or table.empty or col not in table.columns:
            continue
        mask = _bool_series(mask_func(table), table.index)
        if not mask.any():
            continue
        sub = table.loc[mask, [col]].copy()
        sub["ticker"] = [str(x) for x in sub.index]
        sub = sub.dropna(subset=[col])
        if len(sub):
            rows.append(sub)
    if not rows:
        return pd.DataFrame(columns=[col, "ticker"])
    return pd.concat(rows)


def _sensibilidad_vecinos(
    winner: Dict[str, Any],
    tables: Sequence[pd.DataFrame],
    horizonte: int,
    media_winner: Optional[float],
) -> Dict[str, Any]:
    if winner is None:
        return {
            "vecino_revierte_signo": False,
            "vecino_destruye_mas_50pct": False,
            "vecinos": [],
        }
    thr_winner = float(winner["umbral_short_pressure"])
    demanda = tuple(winner["demand_trigger"])
    vecinos: List[Dict[str, Any]] = []
    revierte = False
    destruye = False
    for thr in grid.UMBRALES_SHORT_PRESSURE:
        thr_f = float(thr)
        if abs(thr_f - thr_winner) < 1e-12:
            continue
        var = {
            "variant_id": f"sp{int(round(thr_f * 100))}_dt{''.join(demanda) if demanda else 'ninguna'}",
            "umbral_short_pressure": thr_f,
            "demand_trigger": demanda,
        }
        arr, n = _retornos_para_mascara(
            tables, lambda t, v=var: _mask_variant(v, t), horizonte
        )
        media = _num(arr.mean()) if len(arr) else None
        if media is not None and media_winner is not None:
            if media_winner > 0.0 and media < 0.0:
                revierte = True
            if media_winner < 0.0 and media > 0.0:
                revierte = True
            if media_winner > 0.0 and media < 0.5 * media_winner:
                destruye = True
        vecinos.append(
            {
                "umbral_short_pressure": thr_f,
                "n_senales": int(n),
                "media": media,
            }
        )
    return {
        "vecino_revierte_signo": bool(revierte),
        "vecino_destruye_mas_50pct": bool(destruye),
        "vecinos": vecinos,
    }


def _construir_tabla_fecha(
    fecha: pd.Timestamp,
    simbolos: Sequence[str],
    precios: Dict[str, pd.DataFrame],
    features_ff: Dict[str, pd.DataFrame],
    min_historia: int,
    horizontes: Sequence[int],
) -> pd.DataFrame:
    data: List[Dict[str, Any]] = []
    idxs: List[str] = []
    for sym in simbolos:
        dfp = precios.get(sym)
        if dfp is None or dfp.empty:
            continue
        pos = int(dfp.index.searchsorted(fecha, side="right"))
        if pos < int(min_historia):
            continue
        feat = features_ff.get(sym)
        if feat is None or fecha not in feat.index:
            continue
        row = feat.loc[fecha]
        rec: Dict[str, Any] = {"symbol": sym}
        for c in FINRA_COLS:
            rec[c] = row[c] if c in row.index else np.nan
        for h in horizontes:
            col = f"retorno_{int(h)}d"
            rec[col] = row[col] if col in row.index else np.nan
        for c in DISPARADOR_COLS:
            rec[c] = row[c] if c in row.index else pd.NA
        data.append(rec)
        idxs.append(sym)
    if not data:
        cols = (
            ["symbol"]
            + FINRA_COLS
            + ["SHORT_PRESSURE_SCORE"]
            + [f"retorno_{int(h)}d" for h in horizontes]
            + DISPARADOR_COLS
        )
        return pd.DataFrame(columns=cols)
    tabla = pd.DataFrame(data, index=pd.Index(idxs, name="symbol"))
    tabla_pct = tabla.copy()
    for c in FINRA_COLS:
        tabla_pct[c] = pd.to_numeric(tabla[c], errors="coerce").rank(pct=True, method="average")
    try:
        score = features.SHORT_PRESSURE_SCORE(tabla_pct)
    except Exception:
        score = tabla_pct[FINRA_COLS].mean(axis=1, skipna=False)
    tabla_pct["SHORT_PRESSURE_SCORE"] = score
    for c in DISPARADOR_COLS:
        if c in tabla_pct.columns:
            try:
                tabla_pct[c] = tabla_pct[c].astype("boolean")
            except Exception:
                pass
    return tabla_pct


def _read_price(path: Path) -> Optional[pd.DataFrame]:
    try:
        df = pd.read_parquet(path)
    except Exception:
        return None
    if df is None or df.empty:
        return None
    if not isinstance(df.index, pd.DatetimeIndex):
        try:
            df.index = pd.to_datetime(df.index)
        except Exception:
            return None
    df = df.sort_index()
    df = ajustar_ohlc(df)
    for c in ["open", "high", "low", "close", "volume"]:
        if c not in df.columns:
            df[c] = np.nan
    return df


def _read_massive(path: Path) -> Optional[pd.DataFrame]:
    if not path.exists():
        return None
    try:
        df = pd.read_parquet(path)
    except Exception:
        return None
    if df is None or df.empty:
        return None
    return df


def run(
    inputs_dir: Any,
    short_volume_path: Any,
    short_interest_path: Any,
    massive_dir: Any,
    universo_path: Any,
    run_dir: Any,
    discovery_start: str = "2025-02-01",
    discovery_end: str = "2025-09-30",
    validation_end: str = "2026-03-31",
    locked_end: str = "2026-11-30",
    paso_dias: int = 5,
    min_historia: int = 60,
    horizontes: Sequence[int] = (5, 10, 20),
    horizonte_principal: int = 10,
    min_senales_discovery: int = 20,
    max_frac_ticker: float = 0.20,
    n_particiones_pbo: int = 10,
    n_boot: int = 10000,
    n_placebos: int = 1000,
    seed: int = 0,
) -> Dict[str, Any]:
    inputs_dir = Path(inputs_dir)
    massive_dir = Path(massive_dir)
    universo_path = Path(universo_path)
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)

    d_start = pd.Timestamp(discovery_start)
    d_end = pd.Timestamp(discovery_end)
    v_end = pd.Timestamp(validation_end)
    l_end = pd.Timestamp(locked_end)
    horizontes = tuple(int(h) for h in horizontes)
    max_h = max(horizontes) if horizontes else 0

    raw_uni = universo_path.read_text(encoding="utf-8").splitlines()
    universo = [line.strip() for line in raw_uni if line.strip()]
    notes: List[str] = []
    notes.append("MFE/MAE/drawdown/tiempo-a-objetivo fuera de alcance v1.")
    notes.append("DEMAND_TRIGGER usa gap premarket real de Massive.")

    # 1. Precios diarios
    precios: Dict[str, pd.DataFrame] = {}
    for sym in universo:
        path = inputs_dir / f"{sym}.parquet"
        if not path.exists():
            notes.append(f"simbolo_sin_datos_precio: {sym}")
            continue
        df = _read_price(path)
        if df is None:
            notes.append(f"simbolo_sin_datos_precio: {sym}")
            continue
        precios[sym] = df

    # 2. Datos FINRA
    sv = pd.read_parquet(Path(short_volume_path)) if Path(short_volume_path).exists() else pd.DataFrame()
    si = pd.read_parquet(Path(short_interest_path)) if Path(short_interest_path).exists() else pd.DataFrame()
    if sv is not None and not sv.empty and "date" in sv.columns:
        sv["date"] = pd.to_datetime(sv["date"])
    if si is not None and not si.empty and "settlement_date" in si.columns:
        si["settlement_date"] = pd.to_datetime(si["settlement_date"])

    # 3. Datos Massive
    aperturas_massive: Dict[str, pd.Series] = {}
    massive_dates_any: set = set()
    n_simbolos_con_massive = 0
    for sym in universo:
        df15 = _read_massive(massive_dir / f"{sym}_15min.parquet")
        if df15 is None or df15.empty:
            continue
        fechas = _fechas_de_indice(df15.index)
        massive_dates_any.update(fechas)
        en_rango = any(d_start <= f <= l_end for f in fechas)
        if en_rango:
            n_simbolos_con_massive += 1
        if sym in precios:
            aperturas_massive[sym] = _apertura_regular_massive(df15)

    # Calendario maestro: unión de índices de precio recortado por cobertura Massive
    union_fechas: set = set()
    for df in precios.values():
        union_fechas.update(df.index.tolist())
    calendario = pd.DatetimeIndex(
        sorted([d for d in union_fechas if d in massive_dates_any])
    )

    # 4. Features por símbolo
    features_ff: Dict[str, pd.DataFrame] = {}
    for sym, dfp in precios.items():
        sv_sym = _subset_symbol(sv, sym, ["date", "symbol", "short_volume_ratio"])
        si_sym = _subset_symbol(
            si,
            sym,
            ["symbol", "settlement_date", "days_to_cover", "short_interest_change_pct"],
        )
        ap = aperturas_massive.get(sym)
        if ap is None or len(ap) == 0:
            ap_alg = pd.Series(np.nan, index=dfp.index, dtype=float)
        else:
            ap_alg = ap.reindex(dfp.index)
        df_feat = dfp[["open", "high", "low", "close", "volume"]].copy()
        try:
            feat = features.calcular_features_simbolo(df_feat, sv_sym, si_sym, ap_alg)
        except Exception:
            feat = pd.DataFrame(index=dfp.index)
            for c in FINRA_COLS:
                feat[c] = np.nan
            for c in ["ret_5d", "rel_volume", "gap_premarket_pct"]:
                feat[c] = np.nan
            for c in DISPARADOR_COLS:
                feat[c] = pd.NA
        if not isinstance(feat.index, pd.DatetimeIndex):
            feat.index = pd.to_datetime(feat.index)
        feat = feat.sort_index()
        for h in horizontes:
            feat[f"retorno_{int(h)}d"] = retorno_forward(dfp["close"], int(h))
        for c in ["short_volume_ratio", "days_to_cover", "short_interest_change_pct"]:
            if c in feat.columns:
                feat[c] = pd.to_numeric(feat[c], errors="coerce").ffill(limit=5)
        features_ff[sym] = feat

    # 5. Fechas de corte
    if len(calendario) > 0:
        pos0 = int(calendario.searchsorted(d_start, side="left"))
        candidatas = list(calendario[pos0::max(1, int(paso_dias))])
    else:
        candidatas = []
    pos_map = {d: i for i, d in enumerate(calendario)}
    fechas_t0: List[pd.Timestamp] = []
    for d in candidatas:
        if d > l_end:
            continue
        pos = pos_map.get(d)
        if pos is None:
            continue
        if max_h > 0 and pos + max_h >= len(calendario):
            continue
        fechas_t0.append(pd.Timestamp(d))
    fechas_t0 = sorted(fechas_t0)

    discovery_dates = [d for d in fechas_t0 if d_start <= d <= d_end]
    validation_dates = [d for d in fechas_t0 if d_end < d <= v_end]
    locked_dates = [d for d in fechas_t0 if v_end < d <= l_end]

    simbolos_ordenados = list(precios.keys())

    # 6. Tabla cross-sectional por fecha
    tablas: Dict[pd.Timestamp, pd.DataFrame] = {}
    for d in fechas_t0:
        tablas[d] = _construir_tabla_fecha(
            d, simbolos_ordenados, precios, features_ff, min_historia, horizontes
        )

    discovery_tables = [tablas[d] for d in discovery_dates]
    validation_tables = [tablas[d] for d in validation_dates]
    locked_tables = [tablas[d] for d in locked_dates]

    # 7. Grilla
    variantes = grid.build_grid()

    # 8. Filtro de soporte
    sobrevivientes: List[Dict[str, Any]] = []
    for var in variantes:
        n_sen = _contar_senales(var, discovery_tables)
        if n_sen >= int(min_senales_discovery):
            sobrevivientes.append(var)

    # Base de resultados
    res: Dict[str, Any] = {
        "experiment": "EXP-017",
        "n_simbolos_universo": int(len(universo)),
        "n_simbolos_con_datos": int(len(precios)),
        "n_simbolos_con_massive": int(n_simbolos_con_massive),
        "fechas_t0": [d.strftime("%Y-%m-%d") for d in fechas_t0],
        "n_variantes_grid_total": int(len(variantes)),
        "n_variantes_sobreviven_filtro_soporte": int(len(sobrevivientes)),
        "variant_id_ganador": None,
        "motivo": None,
        "metricas_locked": {},
        "n_horizontes_superados": 0,
        "mejor_baseline_10d": None,
        "comparacion_bootstrap_vs_mejor_baseline": None,
        "dsr": None,
        "n_trials_dsr": int(len(variantes)),
        "pbo": None,
        "n_variantes_pbo": None,
        "concentracion": None,
        "leave_one_ticker_out": None,
        "sensibilidad_vecinos": None,
        "placebo": None,
        "label": "INCONCLUSIVE",
        "notes": notes,
    }
    notes.append(f"n_simbolos_con_massive: {int(n_simbolos_con_massive)}")

    if len(sobrevivientes) == 0:
        res["motivo"] = "ninguna_variante_pasa_el_filtro_de_soporte"
        res["label"] = "INCONCLUSIVE"
        res_json = _to_jsonable(res)
        (run_dir / "results.json").write_text(
            json.dumps(res_json, sort_keys=True, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return res_json

    # Selección en validation, horizonte principal
    best_var: Optional[Dict[str, Any]] = None
    best_score = -float("inf")
    for var in sobrevivientes:
        sc = _media_validacion(var, validation_tables, int(horizonte_principal))
        if sc > best_score:
            best_score = sc
            best_var = var
    if best_var is None:
        best_var = sobrevivientes[0]
    winner = best_var

    # 9-10. Señales locked y métricas
    def _mask_winner(table: pd.DataFrame) -> pd.Series:
        return _mask_variant(winner, table)

    metricas_locked: Dict[str, Dict[str, Any]] = {}
    metricas_locked["ganador"] = {}
    for h in horizontes:
        arr, n = _retornos_para_mascara(locked_tables, _mask_winner, h)
        metricas_locked["ganador"][str(int(h))] = _metricas(arr, n)

    for bk in BASELINE_KEYS:
        metricas_locked[bk] = {}
        for h in horizontes:
            arr, n = _retornos_para_mascara(
                locked_tables, lambda t, b=bk: _mask_baseline(b, t), h
            )
            metricas_locked[bk][str(int(h))] = _metricas(arr, n)

    # 11. n_horizontes_superados
    n_horizontes_superados = 0
    for h in horizontes:
        hk = str(int(h))
        w = _num(metricas_locked["ganador"][hk]["media"])
        if w is None:
            continue
        ok = True
        for bk in BASELINE_KEYS:
            b = _num(metricas_locked[bk][hk]["media"])
            if b is None:
                continue
            if not (w > b):
                ok = False
                break
        if ok:
            n_horizontes_superados += 1

    # 12. Bootstrap vs mejor baseline principal
    hk_princ = str(int(horizonte_principal))
    mejor_bk = BASELINE_KEYS[0]
    mejor_val = -float("inf")
    for bk in BASELINE_KEYS:
        v = _score(metricas_locked[bk][hk_princ]["media"])
        if v > mejor_val:
            mejor_val = v
            mejor_bk = bk

    # Series indexadas por fecha de corte (requeridas por evaluation.* —
    # bootstrap/DSR necesitan índices alineados, no retornos pooled de
    # señales individuales, que es lo que pasa EL MISMO EXPERIMENTO en
    # concentración/leave-one-out, donde sí es correcto usar señal a señal).
    tamano_bloque_boot = max(1, round(20 / max(1, int(paso_dias))))

    serie_ganador_locked = _serie_por_fecha(
        _mask_winner, tablas, locked_dates, int(horizonte_principal)
    )
    serie_mejor_baseline_locked = _serie_por_fecha(
        lambda t, b=mejor_bk: _mask_baseline(b, t), tablas, locked_dates, int(horizonte_principal)
    )
    idx_comun = serie_ganador_locked.index.intersection(serie_mejor_baseline_locked.index)
    if len(idx_comun) >= 2 * tamano_bloque_boot:
        try:
            boot = evaluation.comparacion_bootstrap(
                serie_ganador_locked.loc[idx_comun],
                serie_mejor_baseline_locked.loc[idx_comun],
                tamano_bloque=tamano_bloque_boot,
                n_replicas=int(n_boot),
                seed=int(seed),
            )
        except Exception:
            boot = {"frac_supera_baseline": None}
    else:
        boot = {"frac_supera_baseline": None, "motivo": "fechas_comunes_insuficientes_para_bootstrap"}
    mejor_frac_bootstrap_raw = boot.get("frac_supera_baseline")
    mejor_frac_bootstrap = float(mejor_frac_bootstrap_raw) if mejor_frac_bootstrap_raw is not None else 0.0

    mejor_baseline_10d = {
        "nombre": mejor_bk,
        "horizonte": int(horizonte_principal),
        "metricas": metricas_locked[mejor_bk][hk_princ],
    }

    # 13. DSR — sobre la serie del GANADOR en VALIDATION (la ventana usada
    # para elegirlo), no en locked: mide si la ventaja ya era distinguible
    # del azar, corregida por las n_trials variantes, ANTES de tocar locked.
    serie_ganador_validation = _serie_por_fecha(
        _mask_winner, tablas, validation_dates, int(horizonte_principal)
    )
    dsr_val = evaluation.deflated_sharpe_ratio(serie_ganador_validation, n_trials=len(variantes))

    # 14. PBO sobre discovery+validation — matriz solo con las variantes que
    # sobrevivieron el filtro de soporte (igual que EXP-004).
    dv_dates = sorted(discovery_dates + validation_dates)
    pbo_val: Optional[float] = None
    n_var_pbo = 0
    if len(dv_dates) >= max(2, int(n_particiones_pbo)):
        columnas_pbo: Dict[str, pd.Series] = {}
        for var in sobrevivientes:
            s = _serie_por_fecha(
                lambda t, v=var: _mask_variant(v, t), tablas, dv_dates, int(horizonte_principal)
            )
            if len(s) > 0:
                columnas_pbo[var["variant_id"]] = s.reindex(dv_dates)
        if len(columnas_pbo) >= 2:
            matriz_desempeno = pd.DataFrame(columnas_pbo, index=pd.Index(dv_dates))
            try:
                pbo_val = evaluation.probabilidad_backtest_overfitting(
                    matriz_desempeno, n_particiones=int(n_particiones_pbo)
                )
            except Exception:
                pbo_val = None
            n_var_pbo = len(columnas_pbo)

    # 15. Concentración y leave-one-ticker-out — sobre señales individuales
    # del ganador en locked (aquí sí corresponde pooled señal a señal).
    col_principal = f"retorno_{int(horizonte_principal)}d"
    senales_ganador_locked = _retornos_con_ticker(locked_tables, _mask_winner, int(horizonte_principal))
    conc = evaluation.concentracion_maxima(senales_ganador_locked)
    conc["n_senales"] = int(len(senales_ganador_locked))
    lto = evaluation.leave_one_ticker_out_signo(senales_ganador_locked, columna_retorno=col_principal)

    # 16. Sensibilidad a vecinos
    media_winner_princ = _num(metricas_locked["ganador"][hk_princ]["media"])
    sens = _sensibilidad_vecinos(
        winner, locked_tables, int(horizonte_principal), media_winner_princ
    )

    # 17. Placebo — pool = retorno_{h}d de TODAS las señales elegibles en
    # locked (sin estructura de bucket), igual que EXP-004.
    pool_retornos: List[float] = []
    for table in locked_tables:
        if table is None or table.empty or col_principal not in table.columns:
            continue
        pool_retornos.extend(
            pd.to_numeric(table[col_principal], errors="coerce").dropna().astype(float).tolist()
        )
    pool_series = pd.Series(pool_retornos, dtype=float)
    n_senales_locked_ganador = int(conc.get("n_senales", 0))
    real_vals = pd.to_numeric(senales_ganador_locked[col_principal], errors="coerce").dropna() if len(senales_ganador_locked) else pd.Series(dtype=float)
    if n_senales_locked_ganador > 0 and n_senales_locked_ganador <= len(pool_series) and len(real_vals) > 0:
        try:
            placebos_arr = evaluation.placebo_aleatorio(
                pool_series, n_senales=n_senales_locked_ganador, n_placebos=int(n_placebos), seed=int(seed)
            )
            real_media = float(real_vals.mean())
            percentil = evaluation.percentil_real_vs_placebo(real_media, placebos_arr)
            varianza_no_trivial = bool(np.nanstd(placebos_arr) > 0.0) if len(placebos_arr) else False
            placebo = {
                "placebo_distingue": bool(percentil >= 0.95) if varianza_no_trivial else None,
                "percentil": _num(percentil),
                "n_placebos": int(n_placebos),
                "media_real": _num(real_media),
                "media_placebos": _num(float(np.nanmean(placebos_arr))) if len(placebos_arr) else None,
                "varianza_no_trivial": varianza_no_trivial,
            }
        except Exception:
            placebo = {"placebo_distingue": None, "percentil": None, "n_placebos": int(n_placebos)}
    else:
        placebo = {
            "placebo_distingue": None,
            "percentil": None,
            "n_placebos": int(n_placebos),
            "motivo": "pool_o_senales_insuficientes",
        }

    # 18. Etiqueta
    n_senales_locked = int(conc.get("n_senales", 0))
    frac_max_ticker = float(conc.get("frac_max_ticker", 0.0) or 0.0)
    revierte_ticker = bool(lto.get("revierte_con_algun_ticker", False))
    vecino_revierte = bool(sens.get("vecino_revierte_signo", False)) or revierte_ticker
    vecino_destruye = bool(sens.get("vecino_destruye_mas_50pct", False))
    placebo_distingue = placebo.get("placebo_distingue")

    dsr_para_etiqueta = float("nan") if dsr_val is None else float(dsr_val)
    label = evaluation.etiqueta(
        int(n_horizontes_superados),
        float(mejor_frac_bootstrap),
        dsr_para_etiqueta,
        int(n_senales_locked),
        float(frac_max_ticker),
        bool(vecino_revierte),
        bool(vecino_destruye),
        placebo_distingue,
    )

    res["variant_id_ganador"] = winner.get("variant_id")
    res["metricas_locked"] = metricas_locked
    res["n_horizontes_superados"] = int(n_horizontes_superados)
    res["mejor_baseline_10d"] = mejor_baseline_10d
    res["comparacion_bootstrap_vs_mejor_baseline"] = boot
    res["dsr"] = dsr_val
    res["pbo"] = pbo_val
    res["n_variantes_pbo"] = int(n_var_pbo)
    res["concentracion"] = conc
    res["leave_one_ticker_out"] = lto
    res["sensibilidad_vecinos"] = sens
    res["placebo"] = placebo
    res["label"] = label

    res_json = _to_jsonable(res)
    (run_dir / "results.json").write_text(
        json.dumps(res_json, sort_keys=True, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return res_json
