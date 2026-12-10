from __future__ import annotations

import math
from typing import Optional

import numpy as np
import pandas as pd
from scipy.optimize import minimize


_TOL = 1e-10


def retornos_esperados(retornos: pd.DataFrame) -> pd.Series:
    """Media histórica anualizada (×252) de cada columna."""
    return retornos.mean(axis=0) * 252.0


def matriz_covarianza(retornos: pd.DataFrame) -> pd.DataFrame:
    """Covarianza histórica anualizada (×252) de `retornos`."""
    return retornos.cov() * 252.0


def _validar_y_alinear(
    mu: pd.Series, cov: pd.DataFrame
) -> tuple[list[str], np.ndarray, np.ndarray]:
    """Valida que `mu` y `cov` describan el mismo universo de activos.

    Devuelve los activos en el orden de `mu`, junto con `mu` y `cov`
    alineados numéricamente a ese orden.
    """
    if not isinstance(mu, pd.Series):
        raise ValueError("mu debe ser una pandas.Series.")
    if not isinstance(cov, pd.DataFrame):
        raise ValueError("cov debe ser un pandas.DataFrame.")

    if cov.shape[0] != cov.shape[1]:
        raise ValueError("La matriz de covarianza debe ser cuadrada.")

    activos = list(mu.index)
    if len(activos) == 0:
        raise ValueError("mu no contiene activos.")

    if len(set(activos)) != len(activos):
        raise ValueError("mu contiene activos duplicados.")
    if len(set(cov.index)) != len(cov.index):
        raise ValueError("cov contiene etiquetas duplicadas en el índice.")
    if len(set(cov.columns)) != len(cov.columns):
        raise ValueError("cov contiene etiquetas duplicadas en las columnas.")

    if set(activos) != set(cov.index) or set(activos) != set(cov.columns):
        raise ValueError(
            "mu y cov deben compartir el mismo conjunto de activos "
            "(índice de mu == índice/columnas de cov)."
        )

    mu_alineado = mu.loc[activos].astype(float)
    cov_alineado = cov.loc[activos, activos].astype(float)

    return (
        activos,
        mu_alineado.to_numpy(dtype=float),
        cov_alineado.to_numpy(dtype=float),
    )


def _capacidad_factible(n_activos: int, peso_maximo: float) -> bool:
    """True si existe algún vector long-only que sume 1 con el tope dado."""
    return (
        n_activos > 0
        and peso_maximo >= 0.0
        and float(peso_maximo) * n_activos >= 1.0 - 1e-12
    )


def _retorno_maximo_bajo_bounds(mu_vals: np.ndarray, peso_maximo: float) -> float:
    """Retorno máximo alcanzable con pesos en [0, peso_maximo] que sumen 1."""
    n = len(mu_vals)
    if not _capacidad_factible(n, peso_maximo):
        return -math.inf

    orden = np.argsort(mu_vals)[::-1]
    restante = 1.0
    total = 0.0

    for idx in orden:
        if restante <= 1e-15:
            break
        asignado = min(float(peso_maximo), restante)
        total += asignado * float(mu_vals[idx])
        restante -= asignado

    return total if restante <= 1e-9 else -math.inf


def _pesos_validos(
    w: np.ndarray,
    mu_vals: np.ndarray,
    peso_maximo: float,
    retorno_objetivo: Optional[float],
    tol: float = 5e-6,
) -> bool:
    if w.shape[0] != len(mu_vals):
        return False
    if not np.all(np.isfinite(w)):
        return False
    if abs(float(np.sum(w)) - 1.0) > tol:
        return False
    if np.any(w < -tol):
        return False
    if np.any(w > float(peso_maximo) + tol):
        return False
    if retorno_objetivo is not None:
        if abs(float(np.dot(w, mu_vals)) - float(retorno_objetivo)) > 10.0 * tol:
            return False
    return True


def _optimizar_min_varianza(
    mu_vals: np.ndarray,
    cov_vals: np.ndarray,
    peso_maximo: float,
    retorno_objetivo: Optional[float] = None,
) -> Optional[np.ndarray]:
    """Resuelve min w'Σw sujeto a suma 1, bounds y, opcionalmente, retorno."""
    n = len(mu_vals)
    if not _capacidad_factible(n, peso_maximo):
        return None

    bounds = [(0.0, float(peso_maximo)) for _ in range(n)]
    restricciones = [
        {"type": "eq", "fun": lambda w: float(np.sum(w) - 1.0)},
    ]

    if retorno_objetivo is not None:
        objetivo_retorno = float(retorno_objetivo)
        restricciones.append(
            {
                "type": "eq",
                "fun": lambda w, t=objetivo_retorno: float(
                    np.dot(w, mu_vals) - t
                ),
            }
        )

    x0 = np.full(n, 1.0 / n)

    def funcion_objetivo(w: np.ndarray) -> float:
        return float(w @ cov_vals @ w)

    resultado = minimize(
        funcion_objetivo,
        x0,
        method="SLSQP",
        bounds=bounds,
        constraints=restricciones,
        options={"ftol": 1e-12, "maxiter": 1000, "disp": False},
    )

    w = np.asarray(resultado.x, dtype=float)

    # Aceptamos también soluciones que, aun con status no exitoso, cumplan
    # las restricciones dentro de tolerancia numérica.
    if _pesos_validos(w, mu_vals, peso_maximo, retorno_objetivo):
        return w

    return None


def frontera_eficiente(
    mu: pd.Series,
    cov: pd.DataFrame,
    n_puntos: int = 50,
    peso_maximo: float = 0.15,
) -> list[dict]:
    """Frontera eficiente long-only con tope por activo.

    Genera hasta `n_puntos` portafolios de mínima varianza para retornos
    objetivo equiespaciados entre el retorno del portafolio de mínima
    varianza global y el mayor retorno individual de `mu`. Los objetivos
    infactibles bajo el tope `peso_maximo` se omiten.
    """
    activos, mu_vals, cov_vals = _validar_y_alinear(mu, cov)

    if n_puntos <= 0:
        return []

    n_activos = len(activos)
    if not _capacidad_factible(n_activos, peso_maximo):
        return []

    w_global = _optimizar_min_varianza(
        mu_vals=mu_vals,
        cov_vals=cov_vals,
        peso_maximo=peso_maximo,
        retorno_objetivo=None,
    )
    if w_global is None:
        return []

    retorno_min_varianza = float(np.dot(w_global, mu_vals))
    retorno_maximo_individual = float(np.max(mu_vals))

    if n_puntos == 1:
        objetivos = np.array([retorno_min_varianza], dtype=float)
    else:
        objetivos = np.linspace(
            retorno_min_varianza,
            retorno_maximo_individual,
            int(n_puntos),
        )

    retorno_maximo_factible = _retorno_maximo_bajo_bounds(
        mu_vals, peso_maximo
    )

    puntos: list[dict] = []

    for retorno_objetivo in objetivos:
        objetivo = float(retorno_objetivo)

        # Evita llamar al optimizador con objetivos que exceden el máximo
        # retorno alcanzable bajo el tope por activo.
        if objetivo > retorno_maximo_factible + 1e-9:
            continue

        w = _optimizar_min_varianza(
            mu_vals=mu_vals,
            cov_vals=cov_vals,
            peso_maximo=peso_maximo,
            retorno_objetivo=objetivo,
        )
        if w is None:
            continue

        varianza = float(w @ cov_vals @ w)
        volatilidad = math.sqrt(max(varianza, 0.0))

        puntos.append(
            {
                "retorno_objetivo": objetivo,
                "pesos": {
                    activo: float(w[i])
                    for i, activo in enumerate(activos)
                },
                "volatilidad": float(volatilidad),
            }
        )

    return puntos


def portafolio_minima_varianza_con_retorno_minimo(
    mu: pd.Series,
    cov: pd.DataFrame,
    retorno_minimo: float,
    peso_maximo: float = 0.15,
) -> dict:
    """Portafolio long-only de mínima varianza sujeto a retorno >= piso.

    Reutiliza el mismo optimizador de mínima varianza con restricción de
    retorno (`_optimizar_min_varianza`) que construye cada punto de
    `frontera_eficiente`, pero resuelve directamente para el objetivo de
    retorno pedido (`retorno_minimo`) en vez de discretizar la frontera en
    `n_puntos` tramos y elegir el más cercano: así el piso exigido queda
    exactamente en el punto de la frontera (hasta la tolerancia numérica
    de SLSQP), no en el punto de grilla más cercano.

    Casos:
    - Si `retorno_minimo` es menor o igual al retorno del portafolio de
      mínima varianza GLOBAL (el piso no es vinculante), se devuelve ese
      portafolio de mínima varianza global sin forzar el retorno hacia
      arriba -- es, por definición, el de menor varianza que ya cumple
      el piso.
    - Si `retorno_minimo` es alcanzable bajo `peso_maximo` pero por
      encima del mínimo-varianza global, se resuelve el punto exacto de
      la frontera con ese retorno objetivo (restricción vinculante).
    - Caso borde: si ni el portafolio de máximo retorno disponible bajo
      `peso_maximo` alcanza `retorno_minimo`, la restricción es
      infactible bajo el tope de concentración. Se devuelve entonces el
      portafolio de máximo retorno disponible (la mejor aproximación
      long-only posible) y se marca explícitamente
      `retorno_minimo_no_alcanzable=True` en el resultado -- documentado,
      nunca silencioso.
    """
    activos, mu_vals, cov_vals = _validar_y_alinear(mu, cov)
    n_activos = len(activos)

    if not _capacidad_factible(n_activos, peso_maximo):
        raise ValueError(
            "No existe portafolio factible: peso_maximo * n_activos < 1.0."
        )

    retorno_minimo = float(retorno_minimo)

    w_global = _optimizar_min_varianza(
        mu_vals=mu_vals,
        cov_vals=cov_vals,
        peso_maximo=peso_maximo,
        retorno_objetivo=None,
    )
    if w_global is None:
        raise ValueError(
            "El optimizador no encontró un portafolio de mínima varianza "
            "factible (sin restricción de retorno)."
        )
    retorno_min_varianza = float(np.dot(w_global, mu_vals))

    retorno_minimo_no_alcanzable = False

    if retorno_minimo <= retorno_min_varianza + 1e-9:
        # Piso no vinculante: el mínimo-varianza global ya lo cumple.
        w = w_global
    else:
        retorno_maximo_factible = _retorno_maximo_bajo_bounds(mu_vals, peso_maximo)

        if retorno_minimo > retorno_maximo_factible + 1e-9:
            # Caso borde documentado: ningún portafolio long-only bajo
            # peso_maximo alcanza retorno_minimo. Usamos el de máximo
            # retorno disponible.
            retorno_minimo_no_alcanzable = True
            w = _optimizar_min_varianza(
                mu_vals=mu_vals,
                cov_vals=cov_vals,
                peso_maximo=peso_maximo,
                retorno_objetivo=retorno_maximo_factible,
            )
            if w is None:
                # Construcción directa (misma asignación greedy que usa
                # _retorno_maximo_bajo_bounds para calcular ese retorno):
                # tope a los activos de mayor mu hasta sumar 1.
                orden = np.argsort(mu_vals)[::-1]
                w = np.zeros(n_activos, dtype=float)
                restante = 1.0
                for idx in orden:
                    if restante <= 1e-15:
                        break
                    asignado = min(float(peso_maximo), restante)
                    w[idx] = asignado
                    restante -= asignado
        else:
            w = _optimizar_min_varianza(
                mu_vals=mu_vals,
                cov_vals=cov_vals,
                peso_maximo=peso_maximo,
                retorno_objetivo=retorno_minimo,
            )
            if w is None:
                raise ValueError(
                    "El optimizador no encontró un portafolio factible para "
                    "retorno_minimo, aunque la frontera indica que debería "
                    "serlo."
                )

    retorno_logrado = float(np.dot(w, mu_vals))
    varianza = float(w @ cov_vals @ w)
    volatilidad = math.sqrt(max(varianza, 0.0))

    return {
        "pesos": {activo: float(w[i]) for i, activo in enumerate(activos)},
        "retorno_esperado": retorno_logrado,
        "volatilidad": float(volatilidad),
        "retorno_minimo_no_alcanzable": retorno_minimo_no_alcanzable,
    }


def portafolio_tangente(
    mu: pd.Series,
    cov: pd.DataFrame,
    peso_maximo: float = 0.15,
    tasa_libre_riesgo: float = 0.0,
) -> dict:
    """Portafolio long-only de máximo Sharpe bajo tope por activo."""
    activos, mu_vals, cov_vals = _validar_y_alinear(mu, cov)

    n_activos = len(activos)
    if not _capacidad_factible(n_activos, peso_maximo):
        raise ValueError(
            "No existe portafolio factible: peso_maximo * n_activos < 1.0."
        )

    bounds = [(0.0, float(peso_maximo)) for _ in range(n_activos)]
    restricciones = [
        {"type": "eq", "fun": lambda w: float(np.sum(w) - 1.0)},
    ]
    x0 = np.full(n_activos, 1.0 / n_activos)

    def sharpe_negativo(w: np.ndarray) -> float:
        retorno = float(np.dot(w, mu_vals))
        varianza = float(w @ cov_vals @ w)
        volatilidad = math.sqrt(max(varianza, 0.0))

        if volatilidad <= 1e-15:
            # Función proxy para evitar inf en SLSQP. Si el exceso de
            # retorno es positivo, un portafolio de volatilidad nula es
            # artificialmente muy atractivo.
            exceso = retorno - float(tasa_libre_riesgo)
            return -1e12 if exceso > 0.0 else 0.0

        return -((retorno - float(tasa_libre_riesgo)) / volatilidad)

    resultado = minimize(
        sharpe_negativo,
        x0,
        method="SLSQP",
        bounds=bounds,
        constraints=restricciones,
        options={"ftol": 1e-12, "maxiter": 1000, "disp": False},
    )

    w = np.asarray(resultado.x, dtype=float)

    if not _pesos_validos(
        w=w,
        mu_vals=mu_vals,
        peso_maximo=peso_maximo,
        retorno_objetivo=None,
    ):
        raise ValueError("El optimizador no encontró un portafolio factible.")

    retorno = float(np.dot(w, mu_vals))
    varianza = float(w @ cov_vals @ w)
    volatilidad = math.sqrt(max(varianza, 0.0))

    exceso = retorno - float(tasa_libre_riesgo)
    if volatilidad > 1e-15:
        sharpe = exceso / volatilidad
    else:
        sharpe = math.inf if exceso > 0.0 else 0.0

    return {
        "pesos": {
            activo: float(w[i]) for i, activo in enumerate(activos)
        },
        "retorno_esperado": float(retorno),
        "volatilidad": float(volatilidad),
        "sharpe": float(sharpe),
    }
