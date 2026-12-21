from __future__ import annotations

import itertools
import math
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import norm


# --------------------------------------------------------------------------- #
# Bootstrap de bloques
# --------------------------------------------------------------------------- #


def bootstrap_bloques(
    df: pd.DataFrame,
    tamano_bloque: int,
    n_replicas: int,
    seed: int,
) -> np.ndarray:
    """Bootstrap móvil por bloques sobre las filas de ``df``.

    Devuelve un array de forma ``(n_replicas, len(df), n_columnas)``.
    Cada réplica conserva las columnas emparejadas por fila.
    """
    if tamano_bloque <= 0:
        raise ValueError("tamano_bloque debe ser positiva")
    if n_replicas < 0:
        raise ValueError("n_replicas no puede ser negativo")

    n = len(df)
    if n < tamano_bloque:
        raise ValueError(
            "El número de filas debe ser al menos tamano_bloque"
        )

    valores = df.to_numpy()
    if valores.ndim == 1:
        valores = valores.reshape(-1, 1)

    n_columnas = valores.shape[1]
    n_bloques = int(math.ceil(n / tamano_bloque))
    max_inicio = n - tamano_bloque

    rng = np.random.default_rng(seed)
    salida = np.empty(
        (n_replicas, n, n_columnas),
        dtype=valores.dtype,
    )

    for r in range(n_replicas):
        inicios = rng.integers(0, max_inicio + 1, size=n_bloques)
        bloques = [
            valores[inicio : inicio + tamano_bloque]
            for inicio in inicios
        ]
        secuencia = np.concatenate(bloques, axis=0)[:n]
        salida[r] = secuencia

    return salida


def comparacion_bootstrap(
    serie_a: pd.Series,
    serie_b: pd.Series,
    tamano_bloque: int,
    n_replicas: int,
    seed: int,
) -> dict[str, float]:
    """Compara ``serie_a`` frente a ``serie_b`` mediante bootstrap emparejado.

    Retorna la fracción de réplicas en las que la media de A supera a la de B.
    """
    if len(serie_a) != len(serie_b) or not serie_a.index.equals(serie_b.index):
        raise ValueError("Las series deben tener el mismo índice")

    df = pd.DataFrame(
        {
            "a": serie_a.to_numpy(),
            "b": serie_b.to_numpy(),
        },
        index=serie_a.index,
    )

    muestras = bootstrap_bloques(
        df,
        tamano_bloque=tamano_bloque,
        n_replicas=n_replicas,
        seed=seed,
    )

    medias_a = muestras[:, :, 0].mean(axis=1)
    medias_b = muestras[:, :, 1].mean(axis=1)
    frac = float(np.mean(medias_a > medias_b))

    return {"frac_supera_baseline": frac}


# --------------------------------------------------------------------------- #
# Deflated Sharpe Ratio
# --------------------------------------------------------------------------- #


def deflated_sharpe_ratio(
    returns: pd.Series,
    n_trials: int,
) -> float:
    """Deflated Sharpe Ratio (Bailey & López de Prado)."""
    if n_trials < 1:
        raise ValueError("n_trials debe ser >= 1")

    n = len(returns)
    if n < 2:
        return float("nan")

    mu = returns.mean()
    sd = returns.std(ddof=1)
    if sd == 0 or pd.isna(sd):
        return float("nan")

    sr = float(mu / sd)
    g3 = float(returns.skew())
    g4 = float(returns.kurt()) + 3.0

    varianza = (
        1.0
        - g3 * sr
        + (g4 - 1.0) / 4.0 * (sr ** 2)
    ) / (n - 1)

    if varianza <= 0 or pd.isna(varianza):
        return float("nan")

    sr_std = math.sqrt(varianza)

    if n_trials == 1:
        sr0 = 0.0
    else:
        euler_mascheroni = 0.5772156649015329
        z1 = float(norm.ppf(1.0 - 1.0 / n_trials))
        z2 = float(norm.ppf(1.0 - 1.0 / (n_trials * math.e)))
        max_z = (
            (1.0 - euler_mascheroni) * z1
            + euler_mascheroni * z2
        )
        sr0 = sr_std * max_z

    return float(norm.cdf((sr - sr0) / sr_std))


# --------------------------------------------------------------------------- #
# Probability of Backtest Overfitting (CSCV)
# --------------------------------------------------------------------------- #


def probabilidad_backtest_overfitting(
    df: pd.DataFrame,
    n_particiones: int,
) -> float:
    """PBO mediante Combinatorially Symmetric Cross-Validation."""
    if n_particiones < 2 or n_particiones % 2 != 0:
        raise ValueError("n_particiones debe ser par y >= 2")

    n = len(df)
    if n < n_particiones:
        raise ValueError(
            "El número de filas debe ser al menos n_particiones"
        )
    if df.shape[1] == 0:
        return 0.0

    indices_particiones = np.array_split(np.arange(n), n_particiones)
    mitad = n_particiones // 2
    combinaciones = list(
        itertools.combinations(range(n_particiones), mitad)
    )

    overfit = 0
    total = 0

    for comb in combinaciones:
        is_idx = np.concatenate(
            [indices_particiones[i] for i in comb]
        )
        oos_idx = np.concatenate(
            [
                indices_particiones[i]
                for i in range(n_particiones)
                if i not in comb
            ]
        )

        if len(is_idx) == 0 or len(oos_idx) == 0:
            continue

        is_perf = (
            df.iloc[is_idx]
            .mean(axis=0)
            .to_numpy(dtype=float)
        )
        oos_perf = (
            df.iloc[oos_idx]
            .mean(axis=0)
            .to_numpy(dtype=float)
        )

        if np.all(np.isnan(is_perf)):
            mejor = 0
        else:
            mejor = int(np.nanargmax(is_perf))

        seleccionado_oos = oos_perf[mejor]
        validos = oos_perf[~np.isnan(oos_perf)]

        if len(validos) == 0 or np.isnan(seleccionado_oos):
            overfit += 1
            total += 1
            continue

        menores = int(np.sum(validos < seleccionado_oos))
        iguales = int(np.sum(validos == seleccionado_oos))
        rango = menores + (iguales + 1) / 2.0
        rango_relativo = rango / (len(validos) + 1.0)

        if rango_relativo <= 0.5:
            overfit += 1

        total += 1

    if total == 0:
        return 0.0
    return float(overfit / total)


# --------------------------------------------------------------------------- #
# Concentración y robustez
# --------------------------------------------------------------------------- #


def concentracion_maxima(df: pd.DataFrame) -> dict[str, Any]:
    """Concentración máxima por ticker."""
    if len(df) == 0 or "ticker" not in df.columns:
        return {"frac_max_ticker": 0.0, "ticker_max": None}

    conteos = df["ticker"].value_counts()
    if conteos.empty:
        return {"frac_max_ticker": 0.0, "ticker_max": None}

    max_conteo = int(conteos.max())
    candidatos = conteos[conteos == max_conteo].index.tolist()
    ticker_max = min(candidatos)

    return {
        "frac_max_ticker": float(max_conteo / len(df)),
        "ticker_max": ticker_max,
    }


def _signo(valor: float) -> int:
    if pd.isna(valor):
        return 0
    if valor > 0:
        return 1
    if valor < 0:
        return -1
    return 0


def leave_one_ticker_out_signo(
    df: pd.DataFrame,
    columna_retorno: str = "retorno_10d",
) -> dict[str, Any]:
    """Comprueba si al eliminar un ticker se invierte el signo de la media."""
    if columna_retorno not in df.columns:
        raise KeyError(columna_retorno)

    media_original = df[columna_retorno].mean()
    signo_original = _signo(media_original)

    reversiones = 0
    if "ticker" in df.columns:
        tickers = sorted(df["ticker"].dropna().unique().tolist())
        for ticker in tickers:
            sub = df.loc[df["ticker"] != ticker, columna_retorno]
            if len(sub) == 0:
                continue
            signo_sin = _signo(sub.mean())
            if signo_sin != signo_original:
                reversiones += 1

    return {
        "signo_original": int(signo_original),
        "revierte_con_algun_ticker": bool(reversiones > 0),
        "reversiones": int(reversiones),
    }


# --------------------------------------------------------------------------- #
# Placebo
# --------------------------------------------------------------------------- #


def placebo_aleatorio(
    pool: pd.Series,
    n_senales: int,
    n_placebos: int,
    seed: int,
) -> np.ndarray:
    """Genera medias de ``n_senales`` extraídas aleatoriamente del pool."""
    if n_placebos < 0:
        raise ValueError("n_placebos no puede ser negativo")

    valores = pd.Series(pool).dropna().to_numpy(dtype=float)
    if n_senales <= 0 or n_senales > len(valores):
        raise ValueError("n_senales fuera de rango")

    rng = np.random.default_rng(seed)
    salida = np.empty(n_placebos, dtype=float)

    for i in range(n_placebos):
        idx = rng.choice(len(valores), size=n_senales, replace=False)
        salida[i] = float(valores[idx].mean())

    return salida


def percentil_real_vs_placebo(
    real: float,
    placebos: np.ndarray,
) -> float:
    """Percentil empírico del valor real frente a los placebos."""
    arr = np.asarray(placebos, dtype=float)
    if arr.size == 0:
        return float("nan")
    return float(np.mean(arr <= real))


# --------------------------------------------------------------------------- #
# Etiqueta de evaluación
# --------------------------------------------------------------------------- #


def etiqueta(
    n_horizontes_superados: int,
    mejor_frac_bootstrap: float,
    dsr: float,
    n_senales_locked: int,
    frac_max_ticker: float,
    vecino_revierte_signo: bool,
    vecino_destruye_mas_50pct: bool,
    placebo_distingue: bool | None,
) -> str:
    """Clasifica el resultado como VALIDATED, REJECTED o INCONCLUSIVE."""
    if (
        n_horizontes_superados == 0
        or (dsr <= 0.5)
        or (frac_max_ticker > 0.20)
        or (placebo_distingue is False)
    ):
        return "REJECTED"

    if (
        n_horizontes_superados >= 2
        and mejor_frac_bootstrap >= 0.80
        and dsr > 0.95
        and not vecino_revierte_signo
        and not vecino_destruye_mas_50pct
        and frac_max_ticker <= 0.20
        and n_senales_locked >= 20
    ):
        return "VALIDATED"

    return "INCONCLUSIVE"
