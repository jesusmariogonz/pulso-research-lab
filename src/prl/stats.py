"""Infraestructura estadística compartida, hacia adelante, para EXP-009 y
experimentos posteriores.

Por qué existe como módulo nuevo y no como refactor de lo viejo: ver
`experiments/EXP-009-institutional-strategies-lab/AUDITORIA.md`. Las
funciones con el mismo nombre en `prl.reverse_winners.evaluation`,
`prl.short_pressure.evaluation` y `prl.growth_max.evaluation` tienen
diferencias reales de fórmula en casos borde (y, en el caso de
``bootstrap_bloques``, orden de consumo del RNG) — fusionarlas habría
arriesgado cambiar cifras ya publicadas de EXP-002/004/005. Este módulo
no las toca; es el punto de partida para lo que sigue, empezando solo
por lo que EXP-009 (STR-007) necesita hoy, no un refactor especulativo
de todo lo demás.

``deflated_sharpe_ratio`` es una copia textual de la versión de
`prl.short_pressure.evaluation` (la más defensiva de las 3 existentes:
guarda contra ``n<2``, ``sd==0`` y varianza no finita en vez de
propagar NaN/inf silenciosamente) — se adopta como la fórmula canónica
para todo lo nuevo.

``bootstrap_bloques``/``placebo_aleatorio``/``percentil_real_vs_placebo``
(agregadas para EXP-010) son copias textuales de las versiones de
`prl.short_pressure.evaluation` — misma lógica exacta, solo movidas
aquí hacia adelante para que EXP-010 no escriba una sexta copia. No se
tocan las de `short_pressure` (sus resultados publicados no cambian).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from scipy.stats import norm


def bootstrap_bloques(retornos: pd.DataFrame, tamano_bloque: int, n_replicas: int, seed: int) -> np.ndarray:
    """Bootstrap de bloques móviles sobre las filas de ``retornos``.

    Devuelve un array de forma ``(n_replicas, n_observaciones, n_columnas)``.
    Cada réplica conserva la relación fila a fila entre columnas.
    """
    if tamano_bloque <= 0:
        raise ValueError("tamano_bloque debe ser positivo")

    arr = retornos.to_numpy(dtype=float)
    n = arr.shape[0]

    if n < tamano_bloque:
        raise ValueError("n de observaciones menor que tamano_bloque")

    n_bloques = int(math.ceil(n / tamano_bloque))
    max_start = n - tamano_bloque

    rng = np.random.default_rng(seed)
    inicios = rng.integers(low=0, high=max_start + 1, size=(n_replicas, n_bloques))

    salida = np.empty((n_replicas, n, arr.shape[1]), dtype=float)
    for r in range(n_replicas):
        partes = [arr[inicio : inicio + tamano_bloque] for inicio in inicios[r]]
        salida[r] = np.concatenate(partes, axis=0)[:n]

    return salida


def placebo_aleatorio(pool_retornos: pd.Series, n_senales: int, n_placebos: int = 1000, seed: int = 0) -> np.ndarray:
    """Genera medias de señales placebo muestreadas sin reemplazo del pool."""
    if n_senales <= 0:
        raise ValueError("n_senales debe ser positivo")

    pool = pool_retornos.dropna().to_numpy(dtype=float)
    if len(pool) < n_senales:
        raise ValueError("n_senales mayor que el tamaño del pool")

    if n_placebos <= 0:
        return np.empty(0, dtype=float)

    rng = np.random.default_rng(seed)
    salida = np.empty(n_placebos, dtype=float)
    for i in range(n_placebos):
        muestra = rng.choice(pool, size=n_senales, replace=False)
        salida[i] = float(np.mean(muestra))

    return salida


def percentil_real_vs_placebo(valor_real: float, placebos: np.ndarray) -> float:
    """Percentil del valor real dentro de la distribución placebo."""
    arr = np.asarray(placebos, dtype=float)
    if arr.size == 0:
        return float("nan")
    return float(np.mean(arr <= valor_real))


def deflated_sharpe_ratio(returns: pd.Series, n_trials: int) -> float:
    """Deflated Sharpe Ratio de Bailey & López de Prado.

    Devuelve NaN si hay menos de 2 observaciones válidas, si la
    desviación estándar es cero/no finita, o si la varianza estimada
    del Sharpe no es positiva y finita.
    """
    r = returns.dropna().to_numpy(dtype=float)
    n = r.size

    if n < 2:
        return float("nan")

    mu = float(np.mean(r))
    sd = float(np.std(r, ddof=1))

    if sd == 0.0 or not np.isfinite(sd):
        return float("nan")

    sr = mu / sd

    serie = pd.Series(r)
    g3 = float(serie.skew())
    g4 = float(serie.kurt()) + 3.0

    var_sr = (
        1.0
        - g3 * sr
        + (g4 - 1.0) / 4.0 * sr**2
    ) / (n - 1)

    if var_sr <= 0.0 or not np.isfinite(var_sr):
        return float("nan")

    sr_std = math.sqrt(var_sr)

    if n_trials <= 1:
        return float(norm.cdf(sr / sr_std))

    euler = 0.5772156649015329
    n_trials_f = float(n_trials)

    z1 = float(norm.ppf(1.0 - 1.0 / n_trials_f))
    z2 = float(norm.ppf(1.0 - 1.0 / (n_trials_f * math.e)))

    sr0 = sr_std * ((1.0 - euler) * z1 + euler * z2)

    return float(norm.cdf((sr - sr0) / sr_std))
