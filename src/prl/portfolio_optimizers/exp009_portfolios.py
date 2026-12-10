from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd

from prl.portfolio_architecture import baseline as _baseline
from prl.portfolio_optimizers import backtest, cvar, markowitz, monte_carlo
from prl.stats import deflated_sharpe_ratio


# --------------------------------------------------------------------------- #
# Constantes de módulo
# --------------------------------------------------------------------------- #

try:
    # Si el módulo de exp002 existe, es la fuente de verdad del universo.
    from prl.growth_max.exp002 import UNIVERSO as _UNIVERSO_EXP002

    UNIVERSO: list[str] = list(_UNIVERSO_EXP002)
except Exception:
    # Fallback literal: 65 ETFs líquidos, incluyendo los tickers usados por
    # Growth60 (SPY/EFA/EEM/TLT/IEF/LQD) y los de la prueba de humo.
    # La lista real debe venir de prl.growth_max.exp002.UNIVERSO cuando esté
    # disponible; este fallback solo evita que el módulo no importe.
    UNIVERSO = [
        "SPY", "QQQ", "IWM", "DIA", "EFA", "EEM", "VGK", "EWJ", "EWZ",
        "FXI", "INDA", "EWW", "EWC", "EWA", "EWU", "EWG", "EWL", "EWN",
        "EWO", "EWP", "EWQ", "EWS", "EWT", "EWY", "EZU", "ILF", "EPP",
        "EWH", "EWM", "THD", "VTI", "VOO", "IVV", "VEA", "VWO", "BND",
        "AGG", "LQD", "HYG", "JNK", "TLT", "IEF", "SHY", "TIP", "GLD",
        "SLV", "GDX", "VNQ", "IYR", "XLK", "XLF", "XLV", "XLE", "XLI",
        "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC", "SMH", "SOXX", "IBB",
        "XBI", "KRE",
    ]

MC_N_ESCENARIOS: int = 1000
PESO_MAXIMO: float = 0.15

_MC_HORIZONTE_DIAS = 126
_MC_TAMANO_BLOQUE = 20
_MC_SEED = 0
_VENTANA_MESES = 36
_TEST_MESES = 6
_PASO_MESES = 6
_CAPITAL_INICIAL = 100_000.0
_FRICCION_POR_LADO = 0.001
_NIVEL_CVAR = 0.95

# Rango amplio de carga: el rango efectivo lo determina el inner-join de
# cargar_precios. Se usan fechas fijas para que run() sea determinista.
_FECHA_INICIO_CARGA = "1900-01-01"
_FECHA_FIN_CARGA = "2100-12-31"


# --------------------------------------------------------------------------- #
# Optimizadores adaptados a la interfaz de backtest.rebalanceo_mensual
# --------------------------------------------------------------------------- #


def _pesos_ordenados(pesos: dict[str, Any], columnas: list[str]) -> dict[str, float]:
    return {str(activo): float(pesos.get(activo, 0.0)) for activo in columnas}


def _opt_markowitz(retornos: pd.DataFrame) -> dict[str, Any]:
    activos = list(retornos.columns)
    mu = markowitz.retornos_esperados(retornos)
    cov = markowitz.matriz_covarianza(retornos)
    # Corrección de diseño #1 (PREREGISTRATION.md): deja de usar el
    # portafolio tangente (máximo Sharpe, sin ancla de retorno) y pasa a
    # mínima varianza sujeta a retorno mínimo = retorno de Equal Weight en
    # esta ventana -- mismo criterio que ya usaba _opt_cvar (ver su
    # comentario sobre por qué mu.mean() == retorno de Equal Weight).
    retorno_minimo = float(mu.mean())
    res = markowitz.portafolio_minima_varianza_con_retorno_minimo(
        mu=mu,
        cov=cov,
        retorno_minimo=retorno_minimo,
        peso_maximo=PESO_MAXIMO,
    )
    return {"pesos": _pesos_ordenados(res["pesos"], activos)}


def _opt_monte_carlo(retornos: pd.DataFrame) -> dict[str, Any]:
    activos = list(retornos.columns)
    escenarios = monte_carlo.generar_escenarios(
        retornos,
        n_escenarios=MC_N_ESCENARIOS,
        horizonte_dias=_MC_HORIZONTE_DIAS,
        tamano_bloque=_MC_TAMANO_BLOQUE,
        seed=_MC_SEED,
    )
    # Corrección de diseño #1 (PREREGISTRATION.md): cada uno de los
    # escenarios optimiza mínima varianza sujeto al mismo piso de retorno
    # que Markowitz/CVaR (retorno de Equal Weight en la ventana), evaluado
    # con el mu anualizado REAL de la ventana -- no la media de cada
    # escenario sintético -- para que los escenarios compartan la misma
    # ancla y sean promediables.
    mu = markowitz.retornos_esperados(retornos)
    retorno_minimo = float(mu.mean())
    mu_anual = mu.loc[activos].to_numpy(dtype=float)
    res = monte_carlo.pesos_monte_carlo(
        escenarios,
        activos=activos,
        peso_maximo=PESO_MAXIMO,
        mu_anual=mu_anual,
        retorno_minimo=retorno_minimo,
    )
    return {"pesos": _pesos_ordenados(res["pesos"], activos)}


def _opt_cvar(retornos: pd.DataFrame) -> dict[str, Any]:
    activos = list(retornos.columns)
    mu = markowitz.retornos_esperados(retornos)
    # PREREGISTRATION.md (STR-003): el retorno mínimo exigido es el que daría
    # Equal Weight en esta misma ventana -- no el mínimo individual. Usar el
    # mínimo individual vuelve la restricción casi siempre no vinculante y
    # pierde la pregunta real del estudio ("¿se puede bajar el riesgo de cola
    # sin sacrificar lo que ya daría un portafolio ingenuo diversificado?").
    # mu.mean() == retorno anualizado de Equal Weight (promedio de los
    # retornos anualizados de cada activo, por linealidad de la esperanza).
    retorno_minimo = float(mu.mean())
    res = cvar.portafolio_min_cvar(
        retornos=retornos,
        retorno_minimo=retorno_minimo,
        peso_maximo=PESO_MAXIMO,
        nivel=_NIVEL_CVAR,
    )
    return {"pesos": _pesos_ordenados(res["pesos"], activos)}


def _opt_equal_weight(retornos: pd.DataFrame) -> dict[str, Any]:
    activos = list(retornos.columns)
    n = len(activos)
    if n == 0:
        return {"pesos": {}}
    peso = 1.0 / n
    return {"pesos": {activo: peso for activo in activos}}


def _opt_growth60(retornos: pd.DataFrame) -> dict[str, Any]:
    activos = list(retornos.columns)
    pesos = {activo: 0.0 for activo in activos}

    growth = ["SPY", "EFA", "EEM"]
    defensivos = ["TLT", "IEF", "LQD"]

    growth_presentes = [t for t in growth if t in pesos]
    defensivos_presentes = [t for t in defensivos if t in pesos]

    if growth_presentes:
        peso_growth = 0.60 / len(growth_presentes)
        for t in growth_presentes:
            pesos[t] += peso_growth

    if defensivos_presentes:
        peso_defensivo = 0.40 / len(defensivos_presentes)
        for t in defensivos_presentes:
            pesos[t] += peso_defensivo

    return {"pesos": pesos}


_OPTIMIZADORES: dict[str, Callable[[pd.DataFrame], dict[str, Any]]] = {
    "markowitz": _opt_markowitz,
    "monte_carlo": _opt_monte_carlo,
    "cvar": _opt_cvar,
    "equal_weight": _opt_equal_weight,
    "growth60": _opt_growth60,
}

_NOMBRES_CANDIDATOS = [
    "markowitz",
    "monte_carlo",
    "cvar",
    "equal_weight",
    "growth60",
]

_NOMBRES_CON_DSR = {"markowitz", "monte_carlo", "cvar"}


# --------------------------------------------------------------------------- #
# Utilidades de métricas
# --------------------------------------------------------------------------- #


def _es_finito(x: Any) -> bool:
    try:
        return x is not None and np.isfinite(float(x))
    except Exception:
        return False


def _baseline_cagr(equity: pd.Series) -> float | None:
    try:
        valor = _baseline.cagr(equity)
        if _es_finito(valor):
            return float(valor)
    except Exception:
        pass

    # Fallback defensivo, solo si la función del baseline no está disponible.
    if len(equity) < 2:
        return None
    v0 = float(equity.iloc[0])
    v1 = float(equity.iloc[-1])
    if v0 <= 0.0 or v1 <= 0.0:
        return None
    try:
        dias = (equity.index[-1] - equity.index[0]).days
    except Exception:
        return None
    if dias <= 0:
        return None
    return float((v1 / v0) ** (365.25 / dias) - 1.0)


def _baseline_max_dd_pct(equity: pd.Series) -> float | None:
    try:
        valor = _baseline.max_drawdown(equity)
        if _es_finito(valor):
            dd = abs(float(valor))
            # La convención habitual de baseline.max_drawdown es fracción
            # negativa (-0.20). Si ya viniera en porcentaje (>1), se respeta.
            if dd <= 1.0:
                dd *= 100.0
            return float(dd)
    except Exception:
        pass

    if equity.empty:
        return 0.0
    running_max = equity.cummax()
    dd = (equity / running_max - 1.0).min()
    if not _es_finito(dd):
        return None
    return float(abs(float(dd)) * 100.0)


def _baseline_sharpe(retornos: pd.Series) -> float | None:
    if len(retornos) < 2:
        return None
    try:
        valor = _baseline.sharpe(retornos)
        if _es_finito(valor):
            return float(valor)
    except TypeError:
        try:
            valor = _baseline.sharpe(retornos, 0.0)
            if _es_finito(valor):
                return float(valor)
        except Exception:
            pass
    except Exception:
        pass

    std = retornos.std(ddof=0)
    if not _es_finito(std) or float(std) == 0.0:
        return None
    return float(retornos.mean() / std * np.sqrt(252.0))


def _baseline_calmar(
    equity: pd.Series,
    retornos: pd.Series,
    cagr_valor: float | None,
    max_dd_pct: float | None,
) -> float | None:
    try:
        valor = _baseline.calmar(equity)
        if _es_finito(valor):
            return float(valor)
    except TypeError:
        try:
            valor = _baseline.calmar(retornos)
            if _es_finito(valor):
                return float(valor)
        except Exception:
            pass
    except Exception:
        pass

    if cagr_valor is None or max_dd_pct is None or max_dd_pct == 0.0:
        return None
    # cagr_valor es fracción; max_dd_pct está en porcentaje.
    return float(cagr_valor * 100.0 / max_dd_pct)


def _retornos_desde_equity(equity_df: pd.DataFrame) -> pd.Series:
    if equity_df is None or equity_df.empty:
        return pd.Series(dtype=float)
    if "date" in equity_df.columns:
        eq = equity_df.sort_values("date").set_index("date")["equity"]
    elif "equity" in equity_df.columns:
        eq = equity_df["equity"]
    else:
        return pd.Series(dtype=float)
    eq = pd.to_numeric(eq, errors="coerce").dropna().astype(float)
    return eq.pct_change().dropna()


def _calcular_metricas_ventana(equity_df: pd.DataFrame) -> dict[str, Any]:
    if equity_df is None or equity_df.empty:
        return {
            "cagr": None,
            "max_dd_pct": 0.0,
            "sharpe": None,
            "calmar": None,
            "n_observaciones": 0,
        }

    if "date" in equity_df.columns:
        eq = equity_df.sort_values("date").set_index("date")["equity"]
    else:
        eq = equity_df["equity"]

    eq = pd.to_numeric(eq, errors="coerce").dropna().astype(float)
    retornos = eq.pct_change().dropna()

    cagr_val = _baseline_cagr(eq)
    max_dd_pct = _baseline_max_dd_pct(eq)
    sharpe_val = _baseline_sharpe(retornos)
    calmar_val = _baseline_calmar(eq, retornos, cagr_val, max_dd_pct)

    return {
        "cagr": float(cagr_val) if cagr_val is not None else None,
        "max_dd_pct": float(max_dd_pct) if max_dd_pct is not None else None,
        "sharpe": float(sharpe_val) if sharpe_val is not None else None,
        "calmar": float(calmar_val) if calmar_val is not None else None,
        "n_observaciones": int(len(eq)),
    }


def _promedio_metricas(metricas_ventanas: list[dict[str, Any]]) -> dict[str, Any]:
    salida: dict[str, Any] = {}
    for clave in ("cagr", "max_dd_pct", "sharpe", "calmar"):
        valores = [
            float(m[clave])
            for m in metricas_ventanas
            if m.get(clave) is not None and _es_finito(m.get(clave))
        ]
        salida[clave] = float(np.mean(valores)) if valores else None
    return salida


def _calcular_dsr(retornos: pd.Series) -> float | None:
    if retornos is None or len(retornos) < 2:
        return None

    retornos = pd.to_numeric(retornos, errors="coerce").dropna().astype(float)
    if len(retornos) < 2:
        return None

    valor: Any = None
    try:
        valor = deflated_sharpe_ratio(retornos, n_trials=3)
    except TypeError:
        try:
            valor = deflated_sharpe_ratio(retornos.values, n_trials=3)
        except Exception:
            try:
                valor = deflated_sharpe_ratio(retornos, 3)
            except Exception:
                return None
    except Exception:
        return None

    if isinstance(valor, tuple) and valor:
        valor = valor[0]
    if not _es_finito(valor):
        return None
    return float(valor)


def _retornos_ventana(
    precios: pd.DataFrame, inicio: pd.Timestamp, fin: pd.Timestamp
) -> pd.DataFrame:
    retornos = precios.pct_change().dropna()
    if retornos.empty:
        return retornos
    mascara = (retornos.index >= inicio) & (retornos.index < fin)
    return retornos.loc[mascara].copy()


# --------------------------------------------------------------------------- #
# API pública
# --------------------------------------------------------------------------- #


def cargar_precios(
    data_dir: Path,
    universo: list[str],
    fecha_inicio: str,
    fecha_fin: str,
) -> pd.DataFrame:
    """Carga adj_close de cada ticker, recorta y alinea por inner-join."""
    data_dir = Path(data_dir)
    inicio = pd.Timestamp(fecha_inicio)
    fin = pd.Timestamp(fecha_fin)

    series: list[pd.Series] = []
    for ticker in universo:
        ruta = data_dir / f"{ticker}.parquet"
        if not ruta.exists():
            raise ValueError(f"Falta el archivo de precios para {ticker}: {ruta}")

        df = pd.read_parquet(ruta)
        if "adj_close" not in df.columns:
            raise ValueError(f"{ruta} no contiene la columna 'adj_close'")

        if not isinstance(df.index, pd.DatetimeIndex):
            df.index = pd.to_datetime(df.index)

        serie = df["adj_close"].loc[(df.index >= inicio) & (df.index <= fin)]
        if serie.empty:
            raise ValueError(
                f"{ticker} no tiene datos en el rango [{fecha_inicio}, {fecha_fin}]"
            )

        serie = serie.copy()
        serie.name = ticker
        series.append(serie)

    if not series:
        raise ValueError("El universo está vacío")

    precios = pd.concat(series, axis=1, join="inner")
    precios = precios.sort_index().dropna(how="any")
    if precios.empty:
        raise ValueError(
            "No hay fechas comunes para todos los tickers en el rango solicitado"
        )
    return precios


def ventanas_walkforward(
    fecha_inicio: pd.Timestamp,
    fecha_fin: pd.Timestamp,
    train_meses: int = 36,
    test_meses: int = 6,
    paso_meses: int = 6,
) -> list[dict[str, Any]]:
    """Genera ventanas walk-forward ancladas hacia adelante desde fecha_inicio."""
    fecha_inicio = pd.Timestamp(fecha_inicio)
    fecha_fin = pd.Timestamp(fecha_fin)

    if fecha_inicio >= fecha_fin:
        return []

    ventanas: list[dict[str, Any]] = []
    k = 1

    while True:
        train_start = fecha_inicio + pd.DateOffset(months=paso_meses * (k - 1))
        test_start = train_start + pd.DateOffset(months=train_meses)

        if test_start >= fecha_fin:
            break

        test_end = test_start + pd.DateOffset(months=test_meses)
        if test_end > fecha_fin:
            test_end = fecha_fin

        # Si la ventana recortada no tiene al menos 20 días hábiles, no hay
        # sentido práctico en medir Sharpe/Calmar. Como las ventanas avanzan
        # hacia adelante, no puede aparecer después otra ventana válida.
        if len(pd.bdate_range(test_start, test_end)) < 20:
            break

        ventanas.append(
            {
                "window": int(k),
                "train_start": train_start,
                "test_start": test_start,
                "test_end": test_end,
            }
        )
        k += 1

    return ventanas


def _pesos_ultimo_rebalanceo(
    nombre: str, retornos_ventana: pd.DataFrame
) -> dict[str, float]:
    columnas = list(retornos_ventana.columns)
    if retornos_ventana.empty:
        if not columnas:
            return {}
        peso = 1.0 / len(columnas)
        return {str(c): peso for c in columnas}

    res = _OPTIMIZADORES[nombre](retornos_ventana)
    return _pesos_ordenados(res.get("pesos", {}), columnas)


def run(data_dir: Path, run_dir: Path) -> dict[str, Any]:
    """Orquesta STR-001/002/003 y escribe resultados.json."""
    data_dir = Path(data_dir)
    run_dir = Path(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)

    precios = cargar_precios(
        data_dir=data_dir,
        universo=UNIVERSO,
        fecha_inicio=_FECHA_INICIO_CARGA,
        fecha_fin=_FECHA_FIN_CARGA,
    )

    fecha_inicio = pd.Timestamp(precios.index.min())
    fecha_fin = pd.Timestamp(precios.index.max())

    ventanas = ventanas_walkforward(
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        train_meses=_VENTANA_MESES,
        test_meses=_TEST_MESES,
        paso_meses=_PASO_MESES,
    )

    metricas_por_candidato: dict[str, list[dict[str, Any]]] = {
        nombre: [] for nombre in _NOMBRES_CANDIDATOS
    }
    retornos_oos_por_candidato: dict[str, list[pd.Series]] = {
        nombre: [] for nombre in _NOMBRES_CANDIDATOS
    }

    for ventana in ventanas:
        for nombre in _NOMBRES_CANDIDATOS:
            equity_df = backtest.rebalanceo_mensual(
                precios=precios,
                optimizador_fn=_OPTIMIZADORES[nombre],
                fecha_inicio=ventana["test_start"],
                fecha_fin=ventana["test_end"],
                ventana_meses=_VENTANA_MESES,
                capital_inicial=_CAPITAL_INICIAL,
                friccion_por_lado=_FRICCION_POR_LADO,
            )

            metricas = _calcular_metricas_ventana(equity_df)
            metricas["window"] = int(ventana["window"])
            metricas_por_candidato[nombre].append(metricas)

            retornos = _retornos_desde_equity(equity_df)
            if not retornos.empty:
                retornos_oos_por_candidato[nombre].append(retornos)

    # Ventana exacta para recalcular los pesos del último rebalanceo global.
    if ventanas:
        test_end_global = pd.Timestamp(ventanas[-1]["test_end"])
    else:
        test_end_global = fecha_fin

    inicio_ultima_ventana = test_end_global - pd.DateOffset(months=_VENTANA_MESES)
    retornos_ultima_ventana = _retornos_ventana(
        precios, inicio_ultima_ventana, test_end_global
    )
    if retornos_ultima_ventana.empty:
        # Fallback defensivo para series demasiado cortas.
        retornos_ultima_ventana = precios.pct_change().dropna()
    if retornos_ultima_ventana.empty:
        columnas = list(precios.columns)
        peso = 1.0 / len(columnas) if columnas else 0.0
        retornos_ultima_ventana = pd.DataFrame(
            np.zeros((2, len(columnas))), columns=columnas
        )
        # Los optimizadores no pueden operar con varianza cero de forma útil;
        # los benchmarks sí. En la práctica esta rama no se alcanza con datos
        # reales, solo se deja como salvaguarda.
        pesos_fallback = {str(c): peso for c in columnas}
    else:
        pesos_fallback = {}

    candidatos: dict[str, dict[str, Any]] = {}

    for nombre in _NOMBRES_CANDIDATOS:
        metricas_ventanas = metricas_por_candidato[nombre]
        metricas_promedio = _promedio_metricas(metricas_ventanas)

        if pesos_fallback:
            pesos_ultimo = pesos_fallback
        else:
            pesos_ultimo = _pesos_ultimo_rebalanceo(nombre, retornos_ultima_ventana)

        candidato: dict[str, Any] = {
            "pesos_ultimo_rebalanceo": pesos_ultimo,
            "metricas_ventanas": metricas_ventanas,
            "metricas_promedio": metricas_promedio,
        }

        if nombre in _NOMBRES_CON_DSR:
            series = retornos_oos_por_candidato[nombre]
            retornos_concat = (
                pd.concat(series).sort_index()
                if series
                else pd.Series(dtype=float)
            )
            candidato["dsr"] = _calcular_dsr(retornos_concat)

        candidatos[nombre] = candidato

    # Criterio de éxito de los 3 optimizadores nuevos.
    calmar_equal_weight = candidatos["equal_weight"]["metricas_promedio"]["calmar"]

    for nombre in _NOMBRES_CON_DSR:
        candidato = candidatos[nombre]
        metricas_ventanas = candidato["metricas_ventanas"]
        metricas_promedio = candidato["metricas_promedio"]

        calmar_promedio = metricas_promedio["calmar"]
        condicion_calmar = (
            calmar_promedio is not None
            and calmar_equal_weight is not None
            and calmar_promedio > calmar_equal_weight
        )

        n_ventanas = len(metricas_ventanas)
        n_sharpe_positivos = sum(
            1
            for m in metricas_ventanas
            if m.get("sharpe") is not None and m["sharpe"] > 0.0
        )
        condicion_sharpe = (
            n_ventanas > 0 and (n_sharpe_positivos / n_ventanas) >= 0.65
        )

        dsr_valor = candidato.get("dsr")
        condicion_dsr = dsr_valor is not None and dsr_valor > 0.80

        candidato["cumple_criterio_exito"] = bool(
            condicion_calmar and condicion_sharpe and condicion_dsr
        )

    resultado: dict[str, Any] = {
        "n_trials": 3,
        "ventanas": ventanas,
        "candidatos": candidatos,
    }

    with open(run_dir / "resultados.json", "w", encoding="utf-8") as f:
        json.dump(resultado, f, indent=2, ensure_ascii=False, default=str)

    return resultado
