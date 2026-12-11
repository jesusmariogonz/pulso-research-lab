from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

from prl import stats as prl_stats
from prl.portfolio_architecture import baseline


def _curva_ordenada(curva: pd.DataFrame) -> pd.DataFrame:
    """Devuelve una copia ordenada por fecha si la columna existe."""
    if "date" in curva.columns:
        return curva.sort_values("date").reset_index(drop=True)
    return curva.copy()


def _pagos_diarios(curva: pd.DataFrame) -> pd.Series:
    """Extrae la columna de dividendos diarios, tolerando su ausencia."""
    if "dividendos_recibidos_dia" in curva.columns:
        return pd.to_numeric(curva["dividendos_recibidos_dia"], errors="coerce").fillna(0.0)
    return pd.Series(0.0, index=curva.index)


def metricas_curva(curva: pd.DataFrame) -> dict:
    """CAGR, Max Drawdown, Sharpe, Sortino, Calmar y volatilidad anualizada.

    Llama directamente a ``prl.portfolio_architecture.baseline`` sobre la
    curva estándar del experimento (``date``/``equity``); no reimplementa
    las fórmulas.
    """
    curva_ord = _curva_ordenada(curva)
    claves = (
        "cagr",
        "max_drawdown",
        "sharpe",
        "sortino",
        "calmar",
        "volatilidad_anualizada",
    )
    if curva_ord.empty:
        return {clave: math.nan for clave in claves}

    return {
        "cagr": float(baseline.cagr(curva_ord)),
        "max_drawdown": float(baseline.max_drawdown(curva_ord)),
        "sharpe": float(baseline.sharpe(curva_ord)),
        "sortino": float(baseline.sortino(curva_ord)),
        "calmar": float(baseline.calmar(curva_ord)),
        "volatilidad_anualizada": float(baseline.volatilidad_anualizada(curva_ord)),
    }


def ingreso_por_dividendos(curva: pd.DataFrame) -> dict:
    """Resume el ingreso por dividendos contenido en la curva.

    Devuelve, al menos:
    - ``ingreso_anual``: dict ``{año: ingreso_total}``.
    - ``ingreso_mensual_equivalente``: ingreso anual medio / 12.
    - ``crecimiento_ingreso_anual`` / ``cagr_ingreso_anual``: CAGR entre
      el primer y el último año calendario completo disponible, sin mirar
      el año en curso.
    """
    curva_ord = _curva_ordenada(curva)
    if curva_ord.empty or "date" not in curva_ord.columns:
        return {
            "ingreso_anual": {},
            "ingreso_mensual_equivalente": 0.0,
            "crecimiento_ingreso_anual": math.nan,
            "cagr_ingreso_anual": math.nan,
        }

    fechas = pd.to_datetime(curva_ord["date"])
    pagos = _pagos_diarios(curva_ord)

    datos = pd.DataFrame({"year": fechas.dt.year, "pago": pagos})
    anual = datos.groupby("year")["pago"].sum().sort_index()
    ingreso_anual = {int(year): float(valor) for year, valor in anual.items()}

    if len(anual) > 0:
        ingreso_mensual_equivalente = float(anual.mean() / 12.0)
    else:
        ingreso_mensual_equivalente = 0.0

    fecha_final = fechas.iloc[-1]
    ultimo_anio_completo = int(fecha_final.year) - 1
    anual_completo = anual[anual.index <= ultimo_anio_completo]

    cagr_ingreso = math.nan
    if len(anual_completo) >= 2:
        inicio = int(anual_completo.index.min())
        anios = ultimo_anio_completo - inicio
        if anios > 0:
            pago_inicio = float(anual_completo.get(inicio, 0.0))
            pago_fin = float(anual_completo.get(ultimo_anio_completo, math.nan))
            if pago_inicio > 0.0 and pd.notna(pago_fin) and pago_fin > 0.0:
                cagr_ingreso = (pago_fin / pago_inicio) ** (1.0 / anios) - 1.0

    return {
        "ingreso_anual": ingreso_anual,
        "ingreso_mensual_equivalente": ingreso_mensual_equivalente,
        "crecimiento_ingreso_anual": cagr_ingreso,
        "cagr_ingreso_anual": cagr_ingreso,
    }


def yield_on_cost_vs_rendimiento_real(curva: pd.DataFrame, capital_inicial: float) -> dict:
    """Separa explícitamente yield-on-cost de yield actual.

    ``yield_on_cost`` usa el costo ORIGINAL (``capital_inicial``).
    ``yield_actual`` usa el valor de mercado de HOY (último ``equity``).

    Confundir ambas cifras es precisamente el error que el programa
    original pide evitar: una cartera puede mostrar un yield-on-cost
    atractivo porque se compró barata, sin que el rendimiento actual
    sobre el patrimonio de hoy sea equivalente.
    """
    curva_ord = _curva_ordenada(curva)
    if curva_ord.empty or "date" not in curva_ord.columns or "equity" not in curva_ord.columns:
        return {
            "yield_on_cost": math.nan,
            "yield_actual": math.nan,
            "ingreso_ultimo_anio_completo": 0.0,
            "anio_referencia": None,
        }

    fechas = pd.to_datetime(curva_ord["date"])
    pagos = _pagos_diarios(curva_ord)

    datos = pd.DataFrame({"year": fechas.dt.year, "pago": pagos})
    anual = datos.groupby("year")["pago"].sum().sort_index()

    anio_referencia = int(fechas.iloc[-1].year) - 1
    ingreso = float(anual.get(anio_referencia, 0.0))
    equity_final = float(curva_ord["equity"].iloc[-1])

    if capital_inicial is not None and capital_inicial > 0.0:
        yield_on_cost = ingreso / float(capital_inicial)
    else:
        yield_on_cost = math.nan

    if np.isfinite(equity_final) and equity_final > 0.0:
        yield_actual = ingreso / equity_final
    else:
        yield_actual = math.nan

    return {
        "yield_on_cost": float(yield_on_cost),
        "yield_actual": float(yield_actual),
        "ingreso_ultimo_anio_completo": ingreso,
        "anio_referencia": anio_referencia,
    }


def dsr_variante(retornos_variante: pd.Series, n_variantes_grilla: int) -> float:
    """Deflated Sharpe Ratio usando ``prl.stats`` sin reimplementarlo."""
    return float(
        prl_stats.deflated_sharpe_ratio(
            retornos_variante,
            n_trials=int(n_variantes_grilla),
        )
    )


def _a_vector(x: Any) -> np.ndarray:
    """Convierte arrays, Series o DataFrames numéricos a un vector 1-D."""
    if isinstance(x, pd.DataFrame):
        if x.shape[1] == 0:
            return np.array([], dtype=float)
        if x.shape[1] == 1:
            serie = pd.to_numeric(x.iloc[:, 0], errors="coerce").dropna()
            return serie.to_numpy(dtype=float)
        try:
            return x.to_numpy(dtype=float).ravel()
        except (TypeError, ValueError):
            return np.array([], dtype=float)

    if isinstance(x, pd.Series):
        serie = pd.to_numeric(x, errors="coerce").dropna()
        return serie.to_numpy(dtype=float)

    try:
        arr = np.asarray(x, dtype=float)
    except (TypeError, ValueError):
        return np.array([], dtype=float)
    return arr.ravel()


def _parece_vector(x: Any) -> bool:
    return isinstance(x, (pd.Series, pd.DataFrame, np.ndarray, list, tuple))


def _extraer_medias_bootstrap(resultado: Any) -> tuple[np.ndarray, np.ndarray] | None:
    """Extrae dos vectores de medias bootstrap variante/benchmark.

    Tolera que ``prl.stats.bootstrap_bloques`` devuelva un DataFrame,
    una tupla/lista, un ndarray o un dict. El contrato espera dos series
    de medias por réplica, una por columna.
    """
    if isinstance(resultado, pd.DataFrame):
        df = resultado

        # Formato largo: columnas tipo ['replica', 'columna', 'media'].
        col_col = None
        val_col = None
        id_col = None
        for col in df.columns:
            nombre = str(col).lower()
            if nombre in ("columna", "column", "serie", "variable", "nombre", "name"):
                col_col = col
            if nombre in ("media", "mean", "valor", "value", "retorno", "retornos"):
                val_col = col
            if nombre in ("replica", "replicate", "replica_id", "bootstrap", "i", "idx"):
                id_col = col

        if col_col is not None and val_col is not None:
            try:
                if id_col is not None:
                    pivote = df.pivot_table(
                        index=id_col,
                        columns=col_col,
                        values=val_col,
                        aggfunc="first",
                    )
                    extraido = _extraer_medias_bootstrap(pivote)
                    if extraido is not None:
                        return extraido
            except (KeyError, ValueError, TypeError):
                pass

        # Formato ancho con nombres explícitos.
        col_var = None
        col_ben = None
        for col in df.columns:
            nombre = str(col).lower()
            if "variante" in nombre or "variant" in nombre:
                col_var = col
            if "benchmark" in nombre or "bench" in nombre:
                col_ben = col
        if col_var is not None and col_ben is not None:
            return _a_vector(df[col_var]), _a_vector(df[col_ben])

        # Formato con índices que identifican filas.
        indices = [str(idx).lower() for idx in df.index]
        fila_var = None
        fila_ben = None
        for idx, nombre in zip(df.index, indices):
            if "variante" in nombre or "variant" in nombre:
                fila_var = idx
            if "benchmark" in nombre or "bench" in nombre:
                fila_ben = idx
        if fila_var is not None and fila_ben is not None:
            return _a_vector(df.loc[fila_var]), _a_vector(df.loc[fila_ben])

        # Formato ancho sin nombres claros: asumir las dos primeras columnas.
        if df.shape[1] >= 2:
            return _a_vector(df.iloc[:, 0]), _a_vector(df.iloc[:, 1])

        return None

    if isinstance(resultado, dict):
        claves = list(resultado.keys())
        clave_var = None
        clave_ben = None
        for clave in claves:
            nombre = str(clave).lower()
            if "variante" in nombre or "variant" in nombre:
                clave_var = clave
            if "benchmark" in nombre or "bench" in nombre:
                clave_ben = clave

        if clave_var is not None and clave_ben is not None:
            return _a_vector(resultado[clave_var]), _a_vector(resultado[clave_ben])

        if len(claves) == 1:
            return _extraer_medias_bootstrap(resultado[claves[0]])

        if len(claves) >= 2:
            nombres = [str(clave).lower() for clave in claves]
            if not any("columna" in nombre or "column" in nombre for nombre in nombres):
                if _parece_vector(resultado[claves[0]]) and _parece_vector(resultado[claves[1]]):
                    return _a_vector(resultado[claves[0]]), _a_vector(resultado[claves[1]])

        return None

    if isinstance(resultado, (tuple, list)) and len(resultado) >= 2:
        if _parece_vector(resultado[0]) and _parece_vector(resultado[1]):
            return _a_vector(resultado[0]), _a_vector(resultado[1])
        return None

    if isinstance(resultado, np.ndarray):
        arr = np.asarray(resultado, dtype=float)
        # Forma real de prl.stats.bootstrap_bloques: (n_replicas,
        # n_observaciones, n_columnas) — cada réplica es una serie
        # remuestreada completa, no una media por columna. Hay que
        # promediar sobre las observaciones (axis=1) para obtener la
        # media por réplica/columna que pide el contrato. Promediar
        # sobre el eje equivocado (o no promediar) produce una
        # comparación que no es el bootstrap pedido.
        if arr.ndim == 3 and arr.shape[2] >= 2:
            medias = arr.mean(axis=1)  # (n_replicas, n_columnas)
            return medias[:, 0].ravel(), medias[:, 1].ravel()
        if arr.ndim == 2 and arr.shape[1] >= 2:
            return arr[:, 0].ravel(), arr[:, 1].ravel()
        return None

    return None


def bootstrap_comparacion(
    retornos_variante: pd.Series,
    retornos_benchmark: pd.Series,
    tamano_bloque: int = 20,
    n_replicas: int = 1000,
    seed: int = 0,
) -> dict:
    """Comparación bootstrap por bloques variante vs benchmark.

    Usa ``prl.stats.bootstrap_bloques`` sobre un DataFrame de dos columnas
    alineadas por fecha y devuelve la fracción de réplicas en las que la
    media de la variante supera la del benchmark.
    """
    datos = pd.concat(
        [
            pd.Series(retornos_variante, name="variante"),
            pd.Series(retornos_benchmark, name="benchmark"),
        ],
        axis=1,
    ).dropna()

    if datos.empty:
        return {"fraccion_replicas_a_favor": 0.0, "n_replicas": 0}

    resultado: Any = None
    try:
        resultado = prl_stats.bootstrap_bloques(
            datos,
            tamano_bloque=int(tamano_bloque),
            n_replicas=int(n_replicas),
            seed=int(seed),
        )
    except TypeError:
        try:
            resultado = prl_stats.bootstrap_bloques(
                datos,
                int(tamano_bloque),
                int(n_replicas),
                int(seed),
            )
        except TypeError:
            try:
                resultado = prl_stats.bootstrap_bloques(
                    datos,
                    n_replicas=int(n_replicas),
                    seed=int(seed),
                )
            except TypeError:
                # Último recurso: pedir el bootstrap de cada columna por separado.
                res_var = prl_stats.bootstrap_bloques(
                    datos["variante"],
                    tamano_bloque=int(tamano_bloque),
                    n_replicas=int(n_replicas),
                    seed=int(seed),
                )
                res_ben = prl_stats.bootstrap_bloques(
                    datos["benchmark"],
                    tamano_bloque=int(tamano_bloque),
                    n_replicas=int(n_replicas),
                    seed=int(seed),
                )
                resultado = (res_var, res_ben)

    extraido = _extraer_medias_bootstrap(resultado)
    if extraido is not None:
        medias_var, medias_ben = extraido
        n = min(len(medias_var), len(medias_ben))
        if n > 0:
            fraccion = float(np.mean(medias_var[:n] > medias_ben[:n]))
            return {"fraccion_replicas_a_favor": fraccion, "n_replicas": int(n)}

    # Fallback defensivo si el formato de salida no fue reconocido.
    if isinstance(resultado, pd.Series):
        arr = _a_vector(resultado)
        if arr.size > 0:
            return {
                "fraccion_replicas_a_favor": float(np.mean(arr > 0.0)),
                "n_replicas": int(arr.size),
            }

    if isinstance(resultado, pd.DataFrame) and resultado.shape[1] == 1:
        nombre = str(resultado.columns[0]).lower()
        arr = _a_vector(resultado.iloc[:, 0])
        if arr.size > 0 and ("dif" in nombre or "delta" in nombre):
            return {
                "fraccion_replicas_a_favor": float(np.mean(arr > 0.0)),
                "n_replicas": int(arr.size),
            }

    fraccion_puntual = float(datos["variante"].mean() > datos["benchmark"].mean())
    return {"fraccion_replicas_a_favor": fraccion_puntual, "n_replicas": 0}


def _extraer_percentil(resultado: Any) -> float:
    """Normaliza el retorno de ``percentil_real_vs_placebo`` a float."""
    if isinstance(resultado, dict):
        for clave in ("percentil", "percentile", "p_value", "pvalue", "p"):
            if clave in resultado:
                return float(resultado[clave])
        for valor in resultado.values():
            try:
                return float(valor)
            except (TypeError, ValueError):
                continue
        return math.nan

    if isinstance(resultado, pd.DataFrame):
        arr = _a_vector(resultado)
        if arr.size > 0:
            return float(arr[0])
        return math.nan

    if isinstance(resultado, pd.Series):
        if len(resultado) > 0:
            return float(resultado.iloc[0])
        return math.nan

    if isinstance(resultado, (tuple, list)) and len(resultado) > 0:
        return _extraer_percentil(resultado[0])

    return float(resultado)


def placebo_variante(
    retornos_pool: pd.Series,
    n_senales: int,
    valor_real: float,
    n_placebos: int = 1000,
    seed: int = 0,
) -> dict:
    """Placebo test usando ``prl.stats`` sin reimplementar la fórmula."""
    pool = pd.Series(retornos_pool).dropna()

    placebos: Any = None
    try:
        placebos = prl_stats.placebo_aleatorio(
            pool,
            n_senales=int(n_senales),
            n_placebos=int(n_placebos),
            seed=int(seed),
        )
    except TypeError:
        try:
            placebos = prl_stats.placebo_aleatorio(
                pool,
                int(n_senales),
                int(n_placebos),
                int(seed),
            )
        except TypeError:
            try:
                placebos = prl_stats.placebo_aleatorio(
                    pool,
                    n_senales=int(n_senales),
                    seed=int(seed),
                )
            except TypeError:
                placebos = prl_stats.placebo_aleatorio(
                    pool,
                    int(n_senales),
                )

    try:
        percentil_bruto = prl_stats.percentil_real_vs_placebo(float(valor_real), placebos)
    except TypeError:
        percentil_bruto = prl_stats.percentil_real_vs_placebo(placebos, float(valor_real))

    percentil = _extraer_percentil(percentil_bruto)
    if not np.isfinite(percentil):
        percentil = 0.5
    percentil = float(min(1.0, max(0.0, percentil)))

    n_placebos_efectivos = None
    try:
        n_placebos_efectivos = int(len(placebos))
    except TypeError:
        n_placebos_efectivos = None

    return {
        "percentil": percentil,
        "valor_real": float(valor_real),
        "n_placebos": n_placebos_efectivos,
    }
