from __future__ import annotations

from typing import List

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from prl.growth_max.evaluation import bootstrap_bloques_retornos


def generar_escenarios(
    retornos: pd.DataFrame,
    n_escenarios: int = 1000,
    horizonte_dias: int = 126,
    tamano_bloque: int = 20,
    seed: int = 0,
) -> np.ndarray:
    """Genera escenarios Monte Carlo por bootstrap de bloques.

    Delega en ``prl.growth_max.evaluation.bootstrap_bloques_retornos`` y
    recorta cada réplica a los primeros ``horizonte_dias`` días. No
    extrapola: si se piden más días que la longitud de ``retornos``,
    lanza ``ValueError``.
    """
    if horizonte_dias <= 0:
        raise ValueError("horizonte_dias debe ser positivo")
    if horizonte_dias > len(retornos):
        raise ValueError(
            "horizonte_dias no puede ser mayor que la longitud de retornos "
            f"({horizonte_dias} > {len(retornos)})"
        )

    replicas = bootstrap_bloques_retornos(
        retornos,
        tamano_bloque=tamano_bloque,
        n_replicas=n_escenarios,
        seed=seed,
    )

    # bootstrap_bloques_retornos devuelve (n_escenarios, n_dias, n_activos).
    if horizonte_dias < replicas.shape[1]:
        return replicas[:, :horizonte_dias, :]
    return replicas


def _pesos_minima_varianza_para_cov(
    cov: np.ndarray, peso_maximo: float
) -> np.ndarray | None:
    """Resuelve mínima varianza long-only con tope por activo.

    Devuelve ``None`` si el problema es infactible o si SLSQP no converge.
    No invierte la matriz de covarianza directamente.
    """
    n_activos = cov.shape[0]
    if n_activos == 0:
        return None

    if n_activos == 1:
        if peso_maximo >= 1.0 - 1e-12:
            return np.ones(1, dtype=float)
        return None

    # Infactible si, aun poniendo todos los activos al tope, no se llega a 1.
    if n_activos * peso_maximo < 1.0 - 1e-12:
        return None

    # Punto de partida factible.
    x0 = np.full(n_activos, 1.0 / n_activos, dtype=float)
    if np.any(x0 > peso_maximo + 1e-12):
        x0 = np.minimum(x0, peso_maximo)
        suma = x0.sum()
        if suma <= 0:
            return None
        x0 = x0 / suma
        # Si el rescale deja algún peso fuera de cota, no podemos partir de
        # un punto estrictamente factible; SLSQP puede corregirlo, pero si
        # no, caeremos en fallback.
        x0 = np.clip(x0, 0.0, peso_maximo)

    cov = np.asarray(cov, dtype=float)
    cov = (cov + cov.T) / 2.0

    def _objetivo(w: np.ndarray) -> float:
        return float(w @ cov @ w)

    restricciones = [{"type": "eq", "fun": lambda w: float(np.sum(w) - 1.0)}]
    limites = [(0.0, peso_maximo)] * n_activos

    resultado = minimize(
        _objetivo,
        x0,
        method="SLSQP",
        bounds=limites,
        constraints=restricciones,
        options={"ftol": 1e-12, "maxiter": 1000},
    )

    if not resultado.success:
        return None

    pesos = np.asarray(resultado.x, dtype=float)
    # Limpieza numérica de violaciones minúsculas.
    pesos = np.where(np.abs(pesos) < 1e-12, 0.0, pesos)
    pesos = np.clip(pesos, 0.0, peso_maximo)

    if abs(float(pesos.sum()) - 1.0) > 1e-6:
        return None

    return pesos


def _pesos_minima_varianza_por_escenario_con_conteo(
    escenarios: np.ndarray, activos: List[str], peso_maximo: float
) -> tuple[np.ndarray, int]:
    """Versión interna que también devuelve el número de fallbacks."""
    escenarios = np.asarray(escenarios, dtype=float)
    if escenarios.ndim != 3:
        raise ValueError("escenarios debe tener forma (n_escenarios, n_dias, n_activos)")

    n_escenarios, _, n_activos = escenarios.shape
    if len(activos) != n_activos:
        raise ValueError(
            f"len(activos)={len(activos)} no coincide con n_activos={n_activos}"
        )

    pesos = np.empty((n_escenarios, n_activos), dtype=float)
    n_fallbacks = 0

    for i in range(n_escenarios):
        escenario = escenarios[i]
        cov = np.cov(escenario, rowvar=False)
        cov = np.atleast_2d(cov)

        w = _pesos_minima_varianza_para_cov(cov, peso_maximo)
        if w is None:
            # Fallback documentado: equal-weight para ESTE escenario.
            w = np.full(n_activos, 1.0 / n_activos, dtype=float)
            n_fallbacks += 1

        pesos[i] = w

    return pesos, n_fallbacks


def pesos_minima_varianza_por_escenario(
    escenarios: np.ndarray, activos: list[str], peso_maximo: float = 0.15
) -> np.ndarray:
    """Calcula pesos de mínima varianza para cada escenario.

    Devuelve un array ``(n_escenarios, n_activos)`` en el orden de
    ``activos``. Si la covarianza de un escenario es singular o el
    optimizador no converge, usa equal-weight para ese escenario.
    """
    pesos, _ = _pesos_minima_varianza_por_escenario_con_conteo(
        escenarios, activos, peso_maximo
    )
    return pesos


def pesos_monte_carlo(
    escenarios: np.ndarray, activos: list[str], peso_maximo: float = 0.15
) -> dict:
    """Promedia los pesos de mínima varianza a través de los escenarios.

    Devuelve los pesos promedio renormalizados, la desviación estándar de
    cada peso entre escenarios y el número de escenarios que cayeron en
    equal-weight por fallo del optimizador.
    """
    pesos_por_escenario, n_fallbacks = _pesos_minima_varianza_por_escenario_con_conteo(
        escenarios, activos, peso_maximo
    )

    pesos_promedio = pesos_por_escenario.mean(axis=0)
    suma = float(pesos_promedio.sum())
    if suma > 0:
        pesos_promedio = pesos_promedio / suma
    else:
        pesos_promedio = np.full(len(activos), 1.0 / len(activos), dtype=float)

    desviacion = pesos_por_escenario.std(axis=0)

    return {
        "pesos": {activo: float(w) for activo, w in zip(activos, pesos_promedio)},
        "desviacion_por_activo": {
            activo: float(sd) for activo, sd in zip(activos, desviacion)
        },
        "n_escenarios_equal_weight_fallback": int(n_fallbacks),
    }
