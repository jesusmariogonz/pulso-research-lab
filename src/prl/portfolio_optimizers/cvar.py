from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import linprog, minimize


def cvar_escenarios(retornos_portafolio: np.ndarray, nivel: float = 0.95) -> float:
    """CVaR histórico/escenario: promedio del (1 - nivel) peor tramo.

    Devuelve un número negativo (pérdida esperada en la cola) y lanza
    ``ValueError`` si no hay suficientes observaciones para estimar la cola.
    """
    if not 0.0 < nivel < 1.0:
        raise ValueError("nivel debe estar estrictamente entre 0 y 1")

    valores = np.asarray(retornos_portafolio, dtype=float).ravel()
    if valores.size == 0:
        raise ValueError("retornos_portafolio no puede estar vacío")

    min_observaciones = 1.0 / (1.0 - nivel)
    if valores.size + 1e-12 < min_observaciones:
        raise ValueError(
            "No hay suficientes observaciones para estimar el CVaR: "
            f"se requieren al menos {min_observaciones:.2f} y hay {valores.size}"
        )

    n_cola = max(1, int(round(valores.size * (1.0 - nivel))))
    n_cola = min(n_cola, valores.size)

    peores = np.partition(valores, n_cola - 1)[:n_cola]
    return float(np.mean(peores))


def _max_return_weights(medias: np.ndarray, peso_maximo: float) -> np.ndarray:
    """Pesos long-only que maximizan el retorno esperado bajo el tope."""
    n_activos = medias.size
    cap = float(peso_maximo)

    if cap <= 0.0:
        raise ValueError("peso_maximo debe ser positivo")
    if n_activos * cap < 1.0 - 1e-12:
        raise ValueError(
            "peso_maximo es demasiado pequeño para que los pesos sumen 1.0"
        )

    pesos = np.zeros(n_activos, dtype=float)
    restante = 1.0

    for idx in np.argsort(-medias):
        if restante <= 1e-15:
            break
        asignacion = min(cap, restante)
        pesos[idx] = asignacion
        restante -= asignacion

    return pesos


def _clip_and_fix_sum(w: np.ndarray, peso_maximo: float, objetivo: float = 1.0) -> np.ndarray:
    """Proyecta aproximadamente ``w`` a [0, peso_maximo] con suma ``objetivo``."""
    w = np.asarray(w, dtype=float).copy()
    w = np.nan_to_num(w, nan=0.0, posinf=peso_maximo, neginf=0.0)
    w = np.clip(w, 0.0, peso_maximo)

    for _ in range(20):
        diff = float(objetivo - w.sum())
        if abs(diff) <= 1e-13:
            break

        if diff > 0.0:
            capacidad = peso_maximo - w
            mascara = capacidad > 1e-15
            if not np.any(mascara):
                break
            rem = capacidad[mascara]
            w[mascara] += diff * (rem / rem.sum())
        else:
            mascara = w > 1e-15
            if not np.any(mascara):
                break
            actual = w[mascara]
            w[mascara] -= (-diff) * (actual / actual.sum())

        w = np.clip(w, 0.0, peso_maximo)

    return w


def _reparar_retorno(
    w: np.ndarray,
    pesos_max_retorno: np.ndarray,
    medias_anuales: np.ndarray,
    retorno_minimo: float,
    peso_maximo: float,
) -> np.ndarray:
    """Mueve ``w`` hacia la cartera de máximo retorno hasta cumplir el mínimo."""
    retorno_actual = float(np.dot(medias_anuales, w))
    if retorno_actual >= retorno_minimo - 1e-10:
        return w

    retorno_maximo = float(np.dot(medias_anuales, pesos_max_retorno))
    if retorno_maximo < retorno_minimo - 1e-9:
        raise ValueError(
            "La restricción de retorno mínimo es infactible bajo peso_maximo"
        )

    denominador = retorno_maximo - retorno_actual
    if denominador <= 1e-15:
        x = pesos_max_retorno.copy()
    else:
        t = (retorno_minimo - retorno_actual) / denominador
        t = min(1.0, max(0.0, t + 1e-12))
        x = (1.0 - t) * w + t * pesos_max_retorno

    x = _clip_and_fix_sum(x, peso_maximo)
    if float(np.dot(medias_anuales, x)) < retorno_minimo - 1e-8:
        x = pesos_max_retorno.copy()

    return x


def _solve_min_cvar_lp(
    matriz: np.ndarray,
    medias_anuales: np.ndarray,
    retorno_minimo: float,
    peso_maximo: float,
    nivel: float,
) -> np.ndarray | None:
    """Resuelve la formulación LP de Rockafellar-Uryasev (mínimo CVaR).

    Minimiza ``alpha + 1/((1-nivel)*N) * sum(u_i)`` sujeto a
    ``u_i >= -x_i . w - alpha``, ``u_i >= 0``, ``sum w = 1``,
    ``0 <= w <= peso_maximo`` y ``medias . w >= retorno_minimo``.
    Este problema es convexo (LP) y su óptimo ``w`` maximiza
    ``cvar_escenarios(w)`` (i.e. minimiza la pérdida de cola).
    """
    n_obs, n_activos = matriz.shape
    coef_u = 1.0 / ((1.0 - nivel) * n_obs)

    n_var = n_activos + 1 + n_obs
    idx_alpha = n_activos
    idx_u0 = n_activos + 1

    c = np.zeros(n_var)
    c[idx_alpha] = 1.0
    c[idx_u0:] = coef_u

    # Igualdad: sum(w) = 1
    A_eq = np.zeros((1, n_var))
    A_eq[0, :n_activos] = 1.0
    b_eq = np.array([1.0])

    filas = []
    rhs = []

    # Restricción de retorno: -medias . w <= -retorno_minimo
    fila = np.zeros(n_var)
    fila[:n_activos] = -medias_anuales
    filas.append(fila)
    rhs.append(-float(retorno_minimo))

    # Restricciones de cola: -x_i . w - alpha - u_i <= 0
    for i in range(n_obs):
        fila = np.zeros(n_var)
        fila[:n_activos] = -matriz[i, :]
        fila[idx_alpha] = -1.0
        fila[idx_u0 + i] = -1.0
        filas.append(fila)
        rhs.append(0.0)

    A_ub = np.array(filas)
    b_ub = np.array(rhs)

    bounds = (
        [(0.0, float(peso_maximo))] * n_activos
        + [(None, None)]
        + [(0.0, None)] * n_obs
    )

    try:
        res = linprog(
            c,
            A_ub=A_ub,
            b_ub=b_ub,
            A_eq=A_eq,
            b_eq=b_eq,
            bounds=bounds,
            method="highs",
        )
    except Exception:
        return None

    if not res.success or res.x is None:
        return None

    w = np.asarray(res.x[:n_activos], dtype=float)
    if w.size != n_activos or not np.all(np.isfinite(w)):
        return None
    return w


def _solve_min_cvar_slsqp(
    matriz: np.ndarray,
    medias_anuales: np.ndarray,
    retorno_minimo: float,
    peso_maximo: float,
    nivel: float,
) -> np.ndarray:
    """Fallback numérico (SLSQP) maximizando ``cvar_escenarios``."""
    n_obs, n_activos = matriz.shape

    def objetivo(w: np.ndarray) -> float:
        # Minimizar -CVaR = maximizar el CVaR (menos negativo).
        return -cvar_escenarios(matriz @ w, nivel=nivel)

    restricciones = (
        {"type": "eq", "fun": lambda w: float(np.sum(w) - 1.0)},
        {
            "type": "ineq",
            "fun": lambda w: float(np.dot(medias_anuales, w) - retorno_minimo),
        },
    )
    limites = [(0.0, float(peso_maximo))] * n_activos

    base = _clip_and_fix_sum(np.full(n_activos, 1.0 / n_activos), peso_maximo)
    mejor = base
    mejor_valor = objetivo(base)

    for x0 in (base,):
        try:
            res = minimize(
                objetivo,
                x0,
                method="SLSQP",
                bounds=limites,
                constraints=restricciones,
                options={"ftol": 1e-12, "maxiter": 1000},
            )
            candidato = _clip_and_fix_sum(res.x, peso_maximo)
        except Exception:
            continue
        if float(np.dot(medias_anuales, candidato)) < retorno_minimo - 1e-6:
            continue
        valor = objetivo(candidato)
        if valor < mejor_valor:
            mejor, mejor_valor = candidato, valor

    return mejor


def portafolio_min_cvar(
    retornos: pd.DataFrame,
    retorno_minimo: float,
    peso_maximo: float = 0.15,
    nivel: float = 0.95,
) -> dict:
    """Minimiza la pérdida CVaR histórica diaria bajo restricciones long-only.

    Restricciones:
    - pesos suman 1.0,
    - cada peso está en [0, peso_maximo],
    - retorno esperado anualizado >= retorno_minimo.

    El portafolio elegido maximiza ``cvar_escenarios`` (el CVaR de retornos,
    negativo, más cercano a cero), lo que equivale a minimizar la pérdida
    esperada en la cola izquierda.
    """
    if not isinstance(retornos, pd.DataFrame):
        raise TypeError("retornos debe ser un pandas.DataFrame")
    if retornos.empty:
        raise ValueError("retornos no puede estar vacío")
    if not 0.0 < nivel < 1.0:
        raise ValueError("nivel debe estar estrictamente entre 0 y 1")

    activos = list(retornos.columns)
    matriz = retornos.to_numpy(dtype=float)

    if matriz.ndim != 2 or matriz.shape[1] == 0:
        raise ValueError("retornos debe tener al menos un activo")
    if not np.all(np.isfinite(matriz)):
        raise ValueError("retornos contiene valores no finitos")

    n_observaciones, n_activos = matriz.shape
    min_observaciones = 1.0 / (1.0 - nivel)
    if n_observaciones + 1e-12 < min_observaciones:
        raise ValueError(
            "No hay suficientes observaciones para estimar el CVaR: "
            f"se requieren al menos {min_observaciones:.2f} y hay {n_observaciones}"
        )

    cap = float(peso_maximo)
    if cap <= 0.0:
        raise ValueError("peso_maximo debe ser positivo")
    if n_activos * cap < 1.0 - 1e-12:
        raise ValueError(
            "peso_maximo es demasiado pequeño para que los pesos sumen 1.0"
        )

    retorno_minimo = float(retorno_minimo)
    medias_anuales = matriz.mean(axis=0) * 252.0
    pesos_max_retorno = _max_return_weights(medias_anuales, cap)
    retorno_maximo = float(np.dot(medias_anuales, pesos_max_retorno))

    if retorno_maximo < retorno_minimo - 1e-9:
        raise ValueError(
            "La restricción de retorno mínimo es infactible bajo peso_maximo: "
            "ningún portafolio long-only con ese tope alcanza retorno_minimo"
        )

    # Solución principal: LP convexo (Rockafellar-Uryasev).
    pesos = _solve_min_cvar_lp(
        matriz, medias_anuales, retorno_minimo, cap, nivel
    )

    # Fallback numérico si el LP falla por razones numéricas.
    if pesos is None:
        pesos = _solve_min_cvar_slsqp(
            matriz, medias_anuales, retorno_minimo, cap, nivel
        )

    pesos = _clip_and_fix_sum(pesos, cap)

    if float(np.dot(medias_anuales, pesos)) < retorno_minimo - 1e-7:
        pesos = _reparar_retorno(
            pesos, pesos_max_retorno, medias_anuales, retorno_minimo, cap
        )

    cvar_final = cvar_escenarios(matriz @ pesos, nivel=nivel)
    retorno_final = float(np.dot(medias_anuales, pesos))

    return {
        "pesos": {activos[i]: float(pesos[i]) for i in range(n_activos)},
        "cvar": cvar_final,
        "retorno_esperado": retorno_final,
    }
