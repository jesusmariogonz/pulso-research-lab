from __future__ import annotations

from typing import List, Optional

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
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


# --------------------------------------------------------------------------- #
# Solución analítica (sin topes por activo) del problema de mínima varianza
# con piso de retorno opcional -- "teorema de los dos fondos" (Merton 1972).
# Se usa como atajo vectorizado: si la solución analítica ya respeta
# [0, peso_maximo] no hace falta llamar a SLSQP para ese escenario (por KKT,
# agregar una restricción de caja que no está activa no cambia el óptimo).
# Cuando no se respeta, se cae al optimizador numérico de la sección
# siguiente, que sí impone la caja como restricción dura.
# --------------------------------------------------------------------------- #


def _resolver_cerrado_min_var_batch(
    covs: np.ndarray,
    mu_anual: Optional[np.ndarray],
    retorno_minimo: Optional[float],
) -> np.ndarray:
    """Resuelve, para cada escenario de ``covs`` (E, N, N), el problema de
    mínima varianza sin caja (sum(w)=1 y, si aplica, mu_anual·w>=retorno_minimo
    tratado como igualdad vinculante cuando el piso no se cumple en el
    mínimo-varianza global) usando álgebra lineal por lotes de numpy.

    Devuelve un array (E, N) que puede contener NaN en las filas donde la
    covarianza del escenario resultó singular o casi singular (el llamador
    debe filtrar esas filas y resolverlas con el camino numérico).
    """
    covs = np.asarray(covs, dtype=float)
    n_escenarios, n_activos, _ = covs.shape

    # Regularización numérica mínima (misma magnitud que el resto del
    # módulo) para evitar que ruido de punto flotante vuelva la matriz
    # exactamente singular.
    covs_reg = covs + np.eye(n_activos)[None, :, :] * 1e-10

    unos = np.ones(n_activos, dtype=float)
    rhs_unos = np.broadcast_to(unos, (n_escenarios, n_activos)).copy()

    sigma_inv_unos = _solve_batch(covs_reg, rhs_unos)
    valido_unos = np.all(np.isfinite(sigma_inv_unos), axis=1)

    A = np.full(n_escenarios, np.nan, dtype=float)
    A[valido_unos] = np.einsum(
        "en,en->e", rhs_unos[valido_unos], sigma_inv_unos[valido_unos]
    )

    with np.errstate(invalid="ignore", divide="ignore"):
        w_global = sigma_inv_unos / A[:, None]

    if mu_anual is None or retorno_minimo is None:
        return w_global

    mu_anual = np.asarray(mu_anual, dtype=float)
    rhs_mu = np.broadcast_to(mu_anual, (n_escenarios, n_activos)).copy()
    sigma_inv_mu = _solve_batch(covs_reg, rhs_mu)
    valido_mu = np.all(np.isfinite(sigma_inv_mu), axis=1)

    valido = valido_unos & valido_mu

    B = np.full(n_escenarios, np.nan, dtype=float)
    C = np.full(n_escenarios, np.nan, dtype=float)
    B[valido] = np.einsum("en,en->e", rhs_unos[valido], sigma_inv_mu[valido])
    C[valido] = np.einsum("n,en->e", mu_anual, sigma_inv_mu[valido])
    D = A * C - B * B

    retorno_min_varianza_global = B / A
    piso_vinculante = retorno_minimo > retorno_min_varianza_global

    with np.errstate(invalid="ignore", divide="ignore"):
        lam = (C - B * float(retorno_minimo)) / D
        gam = (A * float(retorno_minimo) - B) / D
        w_piso = lam[:, None] * sigma_inv_unos + gam[:, None] * sigma_inv_mu

    w = np.where(piso_vinculante[:, None], w_piso, w_global)
    w[~valido] = np.nan
    # D casi cero (mu_anual ~ proporcional a 1): la solución con piso no está
    # bien definida; que caiga al camino numérico.
    w[np.abs(D) < 1e-10] = np.nan
    return w


def _solve_batch(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """``np.linalg.solve`` por lotes, con fallback por-fila si el lote
    completo falla (una sola matriz singular no debe invalidar las demás).

    ``a`` tiene forma ``(E, N, N)`` y ``b`` forma ``(E, N)``. Se agrega un
    eje final a ``b`` (``(E, N, 1)``) porque esta versión de numpy exige
    que, al pasar un lote de matrices, el lado derecho también lo sea
    explícitamente (no basta con que tenga un eje menos que ``a``).
    """
    try:
        return np.linalg.solve(a, b[..., None])[..., 0]
    except np.linalg.LinAlgError:
        n_escenarios = a.shape[0]
        salida = np.full_like(b, np.nan, dtype=float)
        for i in range(n_escenarios):
            try:
                salida[i] = np.linalg.solve(a[i], b[i])
            except np.linalg.LinAlgError:
                pass
        return salida


# --------------------------------------------------------------------------- #
# Camino numérico (SLSQP) -- exacto, respeta la caja [0, peso_maximo] como
# restricción dura. Es el único camino cuando la solución analítica de
# arriba viola la caja, o cuando Σ resultó (casi) singular.
# --------------------------------------------------------------------------- #


def _pesos_minima_varianza_para_cov(
    cov: np.ndarray,
    peso_maximo: float,
    mu_anual: Optional[np.ndarray] = None,
    retorno_minimo: Optional[float] = None,
) -> np.ndarray | None:
    """Resuelve mínima varianza long-only con tope por activo y, de forma
    opcional, un piso de retorno esperado (evaluado con ``mu_anual``, no con
    la media del propio escenario -- así todos los escenarios comparten la
    misma ancla y son promediables, como exige la corrección de diseño).

    Devuelve ``None`` si el problema es infactible o si SLSQP no converge.
    No invierte la matriz de covarianza directamente.
    """
    n_activos = cov.shape[0]
    if n_activos == 0:
        return None

    usa_piso = retorno_minimo is not None
    if usa_piso and mu_anual is None:
        raise ValueError("mu_anual es requerido cuando se pasa retorno_minimo")

    if n_activos == 1:
        if peso_maximo >= 1.0 - 1e-12:
            w = np.ones(1, dtype=float)
            if usa_piso and float(mu_anual[0]) < float(retorno_minimo) - 1e-9:
                return None
            return w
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
        x0 = np.clip(x0, 0.0, peso_maximo)

    cov = np.asarray(cov, dtype=float)
    cov = (cov + cov.T) / 2.0

    def _objetivo(w: np.ndarray) -> float:
        return float(w @ cov @ w)

    restricciones = [{"type": "eq", "fun": lambda w: float(np.sum(w) - 1.0)}]
    if usa_piso:
        mu_arr = np.asarray(mu_anual, dtype=float)
        objetivo_retorno = float(retorno_minimo)
        restricciones.append(
            {
                "type": "ineq",
                "fun": lambda w, m=mu_arr, t=objetivo_retorno: float(
                    np.dot(m, w) - t
                ),
            }
        )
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

    if usa_piso and float(np.dot(mu_anual, pesos)) < float(retorno_minimo) - 1e-6:
        return None

    return pesos


def _pesos_maximo_retorno_bajo_tope(
    mu_anual: np.ndarray, peso_maximo: float
) -> np.ndarray:
    """Pesos long-only que maximizan ``mu_anual · w`` bajo el tope por
    activo (asignación greedy: tope a los activos de mayor retorno hasta
    sumar 1). Usado como fallback cuando el piso de retorno es vinculante
    y SLSQP no converge para un escenario puntual -- a diferencia de
    equal-weight, este fallback SIEMPRE respeta el piso si la restricción
    es globalmente factible.
    """
    n_activos = len(mu_anual)
    pesos = np.zeros(n_activos, dtype=float)
    restante = 1.0
    for idx in np.argsort(mu_anual)[::-1]:
        if restante <= 1e-15:
            break
        asignado = min(float(peso_maximo), restante)
        pesos[idx] = asignado
        restante -= asignado
    return pesos


def _retorno_maximo_bajo_tope(mu_anual: np.ndarray, peso_maximo: float) -> float:
    pesos = _pesos_maximo_retorno_bajo_tope(mu_anual, peso_maximo)
    return float(np.dot(mu_anual, pesos))


def _pesos_minima_varianza_por_escenario_con_conteo(
    escenarios: np.ndarray,
    activos: List[str],
    peso_maximo: float,
    mu_anual: Optional[np.ndarray] = None,
    retorno_minimo: Optional[float] = None,
    n_jobs: int = -1,
) -> tuple[np.ndarray, int]:
    """Versión interna que también devuelve el número de fallbacks.

    El loop por escenario está vectorizado: se intenta primero la
    solución analítica por lotes (`_resolver_cerrado_min_var_batch`, sin
    caja) para los ``n_escenarios`` a la vez; solo los escenarios cuya
    solución analítica viola [0, peso_maximo] (o cuya covarianza resultó
    singular) se resuelven con SLSQP -- en paralelo entre procesos vía
    ``joblib`` -- que sí impone la caja como restricción dura. Por KKT,
    cuando la solución analítica sin caja ya respeta la caja, es también
    la solución óptima del problema con caja, así que no hace falta
    verificarla con SLSQP.
    """
    escenarios = np.asarray(escenarios, dtype=float)
    if escenarios.ndim != 3:
        raise ValueError("escenarios debe tener forma (n_escenarios, n_dias, n_activos)")

    n_escenarios, n_dias, n_activos = escenarios.shape
    if len(activos) != n_activos:
        raise ValueError(
            f"len(activos)={len(activos)} no coincide con n_activos={n_activos}"
        )

    usa_piso = retorno_minimo is not None
    if usa_piso and mu_anual is None:
        raise ValueError("mu_anual es requerido cuando se pasa retorno_minimo")
    if mu_anual is not None and retorno_minimo is None:
        raise ValueError("retorno_minimo es requerido cuando se pasa mu_anual")

    mu_arr: Optional[np.ndarray] = None
    pesos_fallback_piso: Optional[np.ndarray] = None
    if usa_piso:
        mu_arr = np.asarray(mu_anual, dtype=float)
        if mu_arr.shape[0] != n_activos:
            raise ValueError(
                f"len(mu_anual)={mu_arr.shape[0]} no coincide con "
                f"n_activos={n_activos}"
            )
        retorno_minimo = float(retorno_minimo)
        retorno_maximo_factible = _retorno_maximo_bajo_tope(mu_arr, peso_maximo)
        if retorno_minimo > retorno_maximo_factible + 1e-9:
            raise ValueError(
                "retorno_minimo es infactible bajo peso_maximo: ningún "
                "portafolio long-only con ese tope lo alcanza "
                f"(máximo alcanzable={retorno_maximo_factible:.6f})"
            )
        # Fallback seguro si SLSQP no converge para un escenario puntual:
        # equal-weight si ya respeta el piso (caso usual, pues en este
        # proyecto retorno_minimo == retorno de Equal Weight en la
        # ventana), si no, el de máximo retorno bajo el tope (siempre
        # respeta el piso si la restricción es factible, como ya se
        # validó arriba).
        ew = np.full(n_activos, 1.0 / n_activos, dtype=float)
        if n_activos * peso_maximo >= 1.0 - 1e-12 and np.all(ew <= peso_maximo + 1e-12):
            if float(np.dot(mu_arr, ew)) >= retorno_minimo - 1e-6:
                pesos_fallback_piso = ew
        if pesos_fallback_piso is None:
            pesos_fallback_piso = _pesos_maximo_retorno_bajo_tope(mu_arr, peso_maximo)
    else:
        pesos_fallback_piso = np.full(n_activos, 1.0 / n_activos, dtype=float)

    # --- Paso 1: covarianzas por escenario, vectorizado (sin loop Python). ---
    medias = escenarios.mean(axis=1, keepdims=True)
    centrado = escenarios - medias
    covs = np.einsum("etn,etm->enm", centrado, centrado) / max(n_dias - 1, 1)

    # --- Paso 2: solución analítica por lotes (sin caja). ---
    w_cerrado = _resolver_cerrado_min_var_batch(covs, mu_arr, retorno_minimo if usa_piso else None)

    tol = 1e-6
    finito = np.all(np.isfinite(w_cerrado), axis=1)
    suma_ok = finito & (np.abs(w_cerrado.sum(axis=1) - 1.0) < 1e-4)
    caja_ok = suma_ok & np.all(w_cerrado >= -tol, axis=1) & np.all(
        w_cerrado <= peso_maximo + tol, axis=1
    )
    if usa_piso:
        piso_ok = caja_ok & (
            np.einsum("n,en->e", mu_arr, np.clip(w_cerrado, 0.0, peso_maximo))
            >= retorno_minimo - 1e-5
        )
    else:
        piso_ok = caja_ok

    pesos = np.empty((n_escenarios, n_activos), dtype=float)
    pesos[piso_ok] = np.clip(w_cerrado[piso_ok], 0.0, peso_maximo)
    # Renormaliza el recorte numérico mínimo del paso anterior.
    sumas = pesos[piso_ok].sum(axis=1, keepdims=True)
    pesos[piso_ok] = pesos[piso_ok] / np.where(sumas == 0, 1.0, sumas)

    indices_numericos = np.where(~piso_ok)[0]
    n_fallbacks = 0

    if indices_numericos.size > 0:
        def _resolver_uno(i: int) -> tuple[np.ndarray, bool]:
            w = _pesos_minima_varianza_para_cov(
                covs[i],
                peso_maximo,
                mu_anual=mu_arr,
                retorno_minimo=retorno_minimo if usa_piso else None,
            )
            if w is None:
                return pesos_fallback_piso, True
            return w, False

        n_jobs_efectivo = 1 if indices_numericos.size == 1 else n_jobs
        resultados = Parallel(n_jobs=n_jobs_efectivo, prefer="processes")(
            delayed(_resolver_uno)(int(i)) for i in indices_numericos
        )
        for i, (w, fue_fallback) in zip(indices_numericos, resultados):
            pesos[i] = w
            if fue_fallback:
                n_fallbacks += 1

    return pesos, n_fallbacks


def pesos_minima_varianza_por_escenario(
    escenarios: np.ndarray,
    activos: list[str],
    peso_maximo: float = 0.15,
    mu_anual: Optional[np.ndarray] = None,
    retorno_minimo: Optional[float] = None,
) -> np.ndarray:
    """Calcula pesos de mínima varianza para cada escenario.

    Devuelve un array ``(n_escenarios, n_activos)`` en el orden de
    ``activos``. Si la covarianza de un escenario es singular o el
    optimizador no converge, usa un fallback de respaldo (equal-weight si
    no hay piso de retorno o si equal-weight ya lo cumple; si no, el
    portafolio de máximo retorno bajo el tope) para ese escenario.

    ``mu_anual`` y ``retorno_minimo`` son opcionales y deben pasarse
    juntos: cuando se pasan, cada escenario optimiza mínima varianza
    sujeto a ``mu_anual · w >= retorno_minimo`` -- usando el ``mu_anual``
    de la ventana REAL (no la media del propio escenario), para que los
    escenarios compartan la misma ancla de retorno y sean promediables.
    Sin ellos, el comportamiento es idéntico al de antes de esta
    corrección (mínima varianza sin restricción de retorno).
    """
    pesos, _ = _pesos_minima_varianza_por_escenario_con_conteo(
        escenarios, activos, peso_maximo, mu_anual=mu_anual, retorno_minimo=retorno_minimo
    )
    return pesos


def pesos_monte_carlo(
    escenarios: np.ndarray,
    activos: list[str],
    peso_maximo: float = 0.15,
    mu_anual: Optional[np.ndarray] = None,
    retorno_minimo: Optional[float] = None,
) -> dict:
    """Promedia los pesos de mínima varianza a través de los escenarios.

    Devuelve los pesos promedio renormalizados, la desviación estándar de
    cada peso entre escenarios y el número de escenarios que cayeron en
    el fallback de respaldo por fallo del optimizador.

    ``mu_anual`` y ``retorno_minimo`` tienen el mismo significado que en
    `pesos_minima_varianza_por_escenario`: opcionales, deben pasarse
    juntos, y sin ellos el comportamiento es idéntico al de antes de esta
    corrección.
    """
    pesos_por_escenario, n_fallbacks = _pesos_minima_varianza_por_escenario_con_conteo(
        escenarios, activos, peso_maximo, mu_anual=mu_anual, retorno_minimo=retorno_minimo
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
