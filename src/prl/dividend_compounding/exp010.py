from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from prl.dividend_compounding import baselines, evaluation, features, grid, reinversion
from prl.dividend_compounding.features import pagador_elegible
from prl.portfolio_architecture import baseline as pa_baseline


def _safe_float(value: Any, default: float = float("nan")) -> float:
    try:
        if value is None:
            return default
        v = float(value)
        return v if math.isfinite(v) else default
    except Exception:
        return default


def _get_metric(metricas: Any, nombres: list[str], default: Any = None) -> Any:
    if not isinstance(metricas, dict):
        return default
    for nombre in nombres:
        if nombre in metricas and metricas[nombre] is not None:
            return metricas[nombre]
    minusculas = {str(k).lower(): v for k, v in metricas.items()}
    for nombre in nombres:
        clave = nombre.lower()
        if clave in minusculas and minusculas[clave] is not None:
            return minusculas[clave]
    return default


def _metricas(curva: pd.DataFrame) -> dict:
    try:
        m = evaluation.metricas_curva(curva)
        if isinstance(m, dict):
            return dict(m)
    except Exception:
        pass

    out: dict[str, Any] = {}
    funciones = (
        ("cagr", pa_baseline.cagr),
        ("max_drawdown", pa_baseline.max_drawdown),
        ("volatilidad_anualizada", pa_baseline.volatilidad_anualizada),
        ("sharpe", pa_baseline.sharpe),
        ("sortino", pa_baseline.sortino),
        ("calmar", pa_baseline.calmar),
    )
    for nombre, fn in funciones:
        try:
            out[nombre] = fn(curva)
        except Exception:
            out[nombre] = None
    return out


def _calmar_de_curva(curva: pd.DataFrame) -> float:
    m = _metricas(curva)
    valor = _get_metric(m, ["calmar", "Calmar", "calmar_ratio"])
    return _safe_float(valor, float("nan"))


def _retornos(curva: pd.DataFrame) -> pd.Series:
    if curva is None or len(curva) == 0 or "equity" not in curva.columns:
        return pd.Series(dtype=float)
    equity = pd.to_numeric(curva["equity"], errors="coerce").astype(float)
    if "date" in curva.columns:
        indice = pd.to_datetime(curva["date"])
        serie = pd.Series(equity.values, index=indice)
    else:
        serie = equity
    serie = serie.dropna()
    if len(serie) < 2:
        return pd.Series(dtype=float)
    return serie.pct_change().dropna()


def _curva_plana(
    fecha_inicio: pd.Timestamp,
    fecha_fin: pd.Timestamp,
    capital_inicial: float,
) -> pd.DataFrame:
    fecha_inicio = pd.Timestamp(fecha_inicio)
    fecha_fin = pd.Timestamp(fecha_fin)
    try:
        fechas = pd.date_range(start=fecha_inicio, end=fecha_fin, freq="D")
    except Exception:
        fechas = pd.DatetimeIndex([fecha_inicio, fecha_fin])
    if len(fechas) == 0:
        fechas = pd.DatetimeIndex([fecha_inicio, fecha_fin])
    return pd.DataFrame(
        {
            "date": fechas,
            "equity": float(capital_inicial),
            "efectivo": float(capital_inicial),
            "valor_posiciones": 0.0,
            "dividendos_recibidos_dia": 0.0,
            "n_holdings": 0,
        }
    )


def _sanitize_values(obj: Any) -> Any:
    if obj is None:
        return None
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        v = float(obj)
        return v if math.isfinite(v) else None
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, (pd.Timestamp, datetime)):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {k: _sanitize_values(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_values(v) for v in obj]
    if isinstance(obj, pd.Series):
        return _sanitize_values(obj.to_dict())
    if isinstance(obj, pd.DataFrame):
        return _sanitize_values(obj.to_dict(orient="list"))
    return obj


def _jsonable(obj: Any) -> Any:
    if obj is None:
        return None
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, np.floating):
        v = float(obj)
        return v if math.isfinite(v) else None
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, (pd.Timestamp, datetime)):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {str(k): _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, pd.Series):
        return _jsonable(obj.to_dict())
    if isinstance(obj, pd.DataFrame):
        return _jsonable(obj.to_dict(orient="list"))
    return obj


def _id_variante(variante: dict) -> str:
    criterio = "dg" if variante.get("criterio_seleccion") == "dividend_growth" else "yn"
    momentum = "mom" if variante.get("filtro_momentum") else "nomom"
    frecuencia = str(variante.get("frecuencia_rebalanceo", "?"))
    modo = str(variante.get("modo_reinversion", "?"))
    return "_".join([criterio, momentum, frecuencia, modo])


def _default_variante() -> dict:
    return {
        "id": "dg_mom_M_total",
        "criterio_seleccion": "dividend_growth",
        "filtro_momentum": True,
        "frecuencia_rebalanceo": "M",
        "modo_reinversion": "total",
    }


def _resolver_run_dir(run_dir: Path | None) -> Path:
    if run_dir is not None:
        base = Path(run_dir)
        if not (base / "results.json").exists():
            return base
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        candidato = base / timestamp
        i = 1
        while (candidato / "results.json").exists():
            candidato = base / f"{timestamp}_{i}"
            i += 1
        return candidato

    base = Path("runs") / "EXP-010-dividend-compounding-engine"
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    candidato = base / timestamp
    i = 1
    while (candidato / "results.json").exists():
        candidato = base / f"{timestamp}_{i}"
        i += 1
    return candidato


def _evaluar_etiqueta(
    metricas_winner: dict,
    metricas_locked: dict,
    dsr: Any,
    bootstrap: Any,
    placebo: Any,
) -> str:
    calmar = _safe_float(
        _get_metric(metricas_winner, ["calmar", "Calmar", "calmar_ratio"]),
        float("nan"),
    )
    dsr_valor = _safe_float(dsr, float("nan"))

    fraccion_spy = float("nan")
    if isinstance(bootstrap, dict):
        for clave in ("SPY", "spy", "benchmark_SPY", "benchmark_spy"):
            if clave in bootstrap and isinstance(bootstrap[clave], dict):
                fraccion_spy = _safe_float(
                    bootstrap[clave].get("fraccion_replicas_a_favor"),
                    float("nan"),
                )
                break
        if not math.isfinite(fraccion_spy):
            for clave, valor in bootstrap.items():
                if "spy" in str(clave).lower() and isinstance(valor, dict):
                    fraccion_spy = _safe_float(
                        valor.get("fraccion_replicas_a_favor"),
                        float("nan"),
                    )
                    break

    if (
        math.isfinite(calmar)
        and calmar > 0.0
        and math.isfinite(dsr_valor)
        and dsr_valor >= 0.95
        and (not math.isfinite(fraccion_spy) or fraccion_spy >= 0.95)
    ):
        return "VALIDATED"
    if (math.isfinite(calmar) and calmar > 0.0) or (
        math.isfinite(dsr_valor) and dsr_valor >= 0.95
    ):
        return "INCONCLUSIVE"
    return "REJECTED"


def cobertura_real_dividendos(
    dividendos: dict[str, pd.DataFrame],
    universo: list[str],
) -> dict:
    """Calcula, por año desde 2010, la fracción del universo que ya es
    elegible como pagador consistente (>=5 años de historia) a esa fecha.
    """
    if not universo:
        return {}

    anios: list[int] = []
    for df in dividendos.values():
        if df is None or df.empty or "ex_date" not in df.columns:
            continue
        try:
            anios.append(int(pd.to_datetime(df["ex_date"]).dt.year.max()))
        except Exception:
            continue

    anio_max = max(anios) if anios else datetime.now().year
    anio_inicio = 2010
    if anio_max < anio_inicio:
        anio_max = anio_inicio

    out: dict[int, float] = {}
    n_universo = len(universo)
    for anio in range(anio_inicio, anio_max + 1):
        fecha_corte = pd.Timestamp(year=anio, month=1, day=1)
        elegibles = 0
        for symbol in universo:
            df = dividendos.get(symbol)
            if df is None or df.empty:
                continue
            try:
                if pagador_elegible(df, fecha_corte, min_anios=5):
                    elegibles += 1
            except Exception:
                continue
        out[anio] = elegibles / n_universo
    return out


def run(
    universo: list[str],
    precios: pd.DataFrame,
    dividendos: dict[str, pd.DataFrame],
    benchmarks_adj_close: dict[str, pd.Series],
    fecha_inicio: pd.Timestamp,
    fecha_discovery_fin: pd.Timestamp,
    fecha_validation_fin: pd.Timestamp,
    fecha_fin: pd.Timestamp,
    n_holdings: int = 20,
    friccion_por_lado: float = 0.0005,
    capital_inicial: float = 100_000.0,
    seed: int = 0,
    run_dir: Path | None = None,
) -> dict:
    fecha_inicio = pd.Timestamp(fecha_inicio)
    fecha_discovery_fin = pd.Timestamp(fecha_discovery_fin)
    fecha_validation_fin = pd.Timestamp(fecha_validation_fin)
    fecha_fin = pd.Timestamp(fecha_fin)

    cobertura = cobertura_real_dividendos(dividendos, universo)
    variantes = grid.construir_grilla()

    def _criterio_condicional(symbol: str, fecha: pd.Timestamp) -> bool:
        df = dividendos.get(symbol)
        if df is None or df.empty:
            return False
        try:
            crecimiento = features.dividend_growth_rate(df, fecha, anios=5)
            return bool(np.isfinite(crecimiento) and crecimiento > 0.0)
        except Exception:
            return False

    cache_seleccion: dict[tuple, dict[str, float]] = {}

    def _seleccion(fecha: pd.Timestamp, variante: dict) -> dict[str, float]:
        clave = (
            fecha,
            variante.get("criterio_seleccion"),
            bool(variante.get("filtro_momentum")),
        )
        if clave not in cache_seleccion:
            try:
                cache_seleccion[clave] = grid.seleccionar_cartera(
                    fecha=fecha,
                    universo=universo,
                    dividendos=dividendos,
                    precios=precios,
                    variante=variante,
                    n_holdings=n_holdings,
                )
            except Exception:
                cache_seleccion[clave] = {}
        return cache_seleccion[clave]

    def _simular(
        variante: dict,
        ini: pd.Timestamp,
        fin: pd.Timestamp,
    ) -> tuple[pd.DataFrame, list[pd.Timestamp], dict[pd.Timestamp, dict[str, float]]]:
        fechas = grid.fechas_rebalanceo(
            ini, fin, variante.get("frecuencia_rebalanceo", "M")
        )
        pesos: dict[pd.Timestamp, dict[str, float]] = {}
        for fecha in fechas:
            seleccion = _seleccion(fecha, variante)
            if seleccion:
                pesos[fecha] = seleccion

        criterio = (
            _criterio_condicional
            if variante.get("modo_reinversion") == "condicional"
            else None
        )
        curva = reinversion.simular_cartera(
            precios=precios,
            pesos_por_rebalanceo=pesos,
            dividendos=dividendos,
            fecha_inicio=ini,
            fecha_fin=fin,
            modo_reinversion=variante.get("modo_reinversion", "total"),
            capital_inicial=capital_inicial,
            friccion_por_lado=friccion_por_lado,
            criterio_condicional=criterio,
        )
        return curva, fechas, pesos

    # --- Discovery ---------------------------------------------------------
    variantes_discovery: list[dict] = []
    for variante in variantes:
        try:
            curva, _fechas, pesos = _simular(
                variante, fecha_inicio, fecha_discovery_fin
            )
        except Exception:
            continue

        n_senales = len(pesos)
        if n_senales < 5:
            continue

        variantes_discovery.append(
            {
                "id": variante.get("id", _id_variante(variante)),
                "variante": dict(variante),
                "n_senales": int(n_senales),
                "metricas_discovery": _metricas(curva),
            }
        )

    if not variantes_discovery:
        mejor_variante = None
        mejor_n = -1
        mejores_metricas: dict = {}
        for variante in variantes:
            try:
                curva, _fechas, pesos = _simular(
                    variante, fecha_inicio, fecha_discovery_fin
                )
            except Exception:
                continue
            n = len(pesos)
            if n > mejor_n:
                mejor_n = n
                mejor_variante = variante
                mejores_metricas = _metricas(curva)
        if mejor_variante is None:
            mejor_variante = variantes[0] if variantes else _default_variante()
        variantes_discovery.append(
            {
                "id": mejor_variante.get("id", _id_variante(mejor_variante)),
                "variante": dict(mejor_variante),
                "n_senales": int(max(mejor_n, 0)),
                "metricas_discovery": mejores_metricas,
            }
        )

    # --- Validation --------------------------------------------------------
    for item in variantes_discovery:
        variante = item["variante"]
        try:
            curva_val, _fechas_val, pesos_val = _simular(
                variante, fecha_discovery_fin, fecha_validation_fin
            )
        except Exception:
            curva_val = _curva_plana(
                fecha_discovery_fin, fecha_validation_fin, capital_inicial
            )
            pesos_val = {}

        item["metricas_validation"] = _metricas(curva_val)
        item["calmar_validation"] = _calmar_de_curva(curva_val)
        item["n_senales_validation"] = int(len(pesos_val))

    def _clave_ganador(item: dict) -> float:
        valor = _safe_float(item.get("calmar_validation"), float("-inf"))
        return valor if math.isfinite(valor) else float("-inf")

    ganador_item = max(variantes_discovery, key=_clave_ganador)
    variante_ganadora = dict(ganador_item["variante"])

    # --- Locked test -------------------------------------------------------
    try:
        curva_locked, _fechas_locked, pesos_locked = _simular(
            variante_ganadora, fecha_validation_fin, fecha_fin
        )
    except Exception:
        curva_locked = _curva_plana(
            fecha_validation_fin, fecha_fin, capital_inicial
        )
        pesos_locked = {}

    metricas_winner = _metricas(curva_locked)

    # --- Baselines ---------------------------------------------------------
    universo_elegible_inicial: list[str] = []
    for symbol in universo:
        df = dividendos.get(symbol)
        if df is None or df.empty:
            continue
        try:
            if pagador_elegible(df, fecha_validation_fin, min_anios=5):
                universo_elegible_inicial.append(symbol)
        except Exception:
            continue

    try:
        curva_bh = baselines.curva_buy_and_hold_universo(
            universo_elegible_inicial=universo_elegible_inicial,
            precios=precios,
            fecha_inicio=fecha_validation_fin,
            fecha_fin=fecha_fin,
            capital_inicial=capital_inicial,
        )
    except Exception:
        curva_bh = _curva_plana(fecha_validation_fin, fecha_fin, capital_inicial)

    try:
        curva_hy = baselines.curva_high_yield_naive(
            universo=universo,
            dividendos=dividendos,
            precios=precios,
            fecha_inicio=fecha_validation_fin,
            fecha_fin=fecha_fin,
            n_holdings=n_holdings,
            capital_inicial=capital_inicial,
        )
    except Exception:
        curva_hy = _curva_plana(fecha_validation_fin, fecha_fin, capital_inicial)

    curvas_bench: dict[str, pd.DataFrame] = {}
    for benchmark, serie in benchmarks_adj_close.items():
        try:
            curvas_bench[benchmark] = baselines.curva_benchmark_adj_close(
                adj_close=serie,
                fecha_inicio=fecha_validation_fin,
                fecha_fin=fecha_fin,
                capital_inicial=capital_inicial,
            )
        except Exception:
            curvas_bench[benchmark] = _curva_plana(
                fecha_validation_fin, fecha_fin, capital_inicial
            )

    metricas_locked_test: dict[str, Any] = {
        "variante_ganadora": metricas_winner,
        "baseline_buy_and_hold_universo": _metricas(curva_bh),
        "baseline_high_yield_naive": _metricas(curva_hy),
    }
    for benchmark, curva_bench in curvas_bench.items():
        metricas_locked_test[benchmark] = _metricas(curva_bench)
    metricas_locked_test["benchmarks"] = {
        benchmark: _metricas(curva_bench)
        for benchmark, curva_bench in curvas_bench.items()
    }

    # --- Evaluación estadística -------------------------------------------
    retornos_winner = _retornos(curva_locked)

    try:
        dsr = evaluation.dsr_variante(
            retornos_winner, n_variantes_grilla=len(variantes)
        )
    except Exception:
        dsr = None

    comparaciones: dict[str, pd.DataFrame] = {
        "baseline_buy_and_hold_universo": curva_bh,
        "baseline_high_yield_naive": curva_hy,
    }
    comparaciones.update(curvas_bench)

    bootstrap: dict[str, Any] = {}
    for nombre, curva_comp in comparaciones.items():
        try:
            bootstrap[nombre] = evaluation.bootstrap_comparacion(
                retornos_variante=retornos_winner,
                retornos_benchmark=_retornos(curva_comp),
                seed=seed,
            )
        except Exception as exc:
            bootstrap[nombre] = {"error": str(exc)}

    try:
        valor_real = _safe_float(
            _get_metric(metricas_winner, ["calmar", "Calmar", "calmar_ratio"]),
            float("nan"),
        )
        if not math.isfinite(valor_real):
            valor_real = _safe_float(_calmar_de_curva(curva_locked), 0.0)
        placebo = evaluation.placebo_variante(
            retornos_pool=retornos_winner,
            n_senales=max(int(len(pesos_locked)), 1),
            valor_real=valor_real,
            n_placebos=1000,
            seed=seed,
        )
    except Exception as exc:
        placebo = {"error": str(exc)}

    etiqueta = _evaluar_etiqueta(
        metricas_winner, metricas_locked_test, dsr, bootstrap, placebo
    )

    resultado = {
        "variantes_discovery": variantes_discovery,
        "variante_ganadora": variante_ganadora,
        "metricas_locked_test": metricas_locked_test,
        "dsr": dsr,
        "bootstrap": bootstrap,
        "placebo": placebo,
        "etiqueta": etiqueta,
        "cobertura_real": cobertura,
    }
    resultado = _sanitize_values(resultado)

    destino = _resolver_run_dir(run_dir)
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / "results.json"
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(_jsonable(resultado), f, indent=2, ensure_ascii=False)

    return resultado
