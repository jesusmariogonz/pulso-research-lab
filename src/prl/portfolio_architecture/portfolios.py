from __future__ import annotations

import itertools
import math
from typing import Dict, List

import numpy as np
import pandas as pd


def _es_entero(x: float) -> bool:
    """True si ``x`` está a menos de 1e-9 de un entero."""
    return abs(x - round(x)) <= 1e-9


def grilla_pesos(
    candidatas: List[str],
    paso: float = 0.1,
    peso_maximo: float = 0.5,
) -> List[Dict[str, float]]:
    """Genera la grilla completa de combinaciones de pesos sobre ``candidatas``.

    Cada combinación es un ``dict`` ``{candidata: peso}`` con pesos en
    fracción (suman 1 dentro de error de punto flotante) y donde ningún
    peso supera ``peso_maximo``. El orden de las combinaciones sigue
    estrictamente el ``itertools.product`` descrito en el contrato para
    las primeras ``len(candidatas) - 1`` candidatas, calculando la
    última por diferencia sobre el total.
    """
    if len(candidatas) < 2:
        raise ValueError(
            "se requieren al menos 2 candidatas para construir la grilla"
        )
    if paso <= 0:
        raise ValueError("'paso' debe ser positivo")

    inv_paso = 1.0 / paso
    um = peso_maximo / paso

    if not _es_entero(inv_paso):
        raise ValueError(
            f"1 / paso debe ser entero (1 / {paso} = {inv_paso})"
        )
    if not _es_entero(um):
        raise ValueError(
            f"peso_maximo / paso debe ser entero "
            f"({peso_maximo} / {paso} = {um})"
        )

    unidades_totales = round(inv_paso)
    unidades_max = round(um)

    resultado: List[Dict[str, float]] = []
    n = len(candidatas)

    for tupla in itertools.product(range(0, unidades_max + 1), repeat=n - 1):
        ultimo = unidades_totales - sum(tupla)
        if ultimo < 0 or ultimo > unidades_max:
            continue
        unidades = list(tupla) + [ultimo]
        resultado.append(
            {candidatas[i]: unidades[i] * paso for i in range(n)}
        )

    return resultado


def pesos_equal_weight(candidatas: List[str]) -> Dict[str, float]:
    """Pesos equiponderados ``1 / len(candidatas)`` para cada candidata."""
    if not candidatas:
        raise ValueError("se requiere al menos una candidata")
    w = 1.0 / len(candidatas)
    return {c: w for c in candidatas}


def pesos_volatility_weight(
    volatilidades: Dict[str, float],
) -> Dict[str, float]:
    """Ponderación por inversa de volatilidad, normalizada a suma 1.0.

    Menor volatilidad → mayor peso. Cada peso resulta
    ``(1 / vol_i) / sum_j(1 / vol_j)``.
    """
    if not volatilidades:
        raise ValueError("se requiere al menos una volatilidad")

    for clave, v in volatilidades.items():
        try:
            vf = float(v)
        except (TypeError, ValueError):
            raise ValueError(
                f"volatilidad no positiva o indefinida para '{clave}'"
            )
        if math.isnan(vf) or math.isinf(vf) or vf <= 0:
            raise ValueError(
                f"volatilidad no positiva o indefinida para '{clave}'"
            )

    inversas = {c: 1.0 / float(v) for c, v in volatilidades.items()}
    total = sum(inversas.values())
    return {c: inv / total for c, inv in inversas.items()}


def pesos_risk_parity(
    covarianza: pd.DataFrame,
    peso_maximo: float = 0.5,
    tol: float = 1e-10,
    max_iter: int = 500,
) -> Dict[str, float]:
    """Pesos de contribución de riesgo igualitaria (Equal Risk Contribution).

    Recibe una matriz de covarianza cuadrada con el mismo conjunto y orden
    de nombres en índice y columnas. Itera un update multiplicativo hasta
    que las contribuciones a la varianza del portafolio se igualan (o se
    agota ``max_iter``) y luego recorta al tope ``peso_maximo``,
    redistribuyendo el excedente proporcionalmente entre las candidatas
    que quedan por debajo del tope. Devuelve pesos que suman 1.0.
    """
    if covarianza.shape[0] != covarianza.shape[1]:
        raise ValueError(
            "la matriz de covarianza debe ser cuadrada "
            f"(shape={covarianza.shape})"
        )
    if list(covarianza.index) != list(covarianza.columns):
        raise ValueError(
            "el índice y las columnas de la covarianza deben coincidir "
            "en el mismo orden"
        )
    n = len(covarianza)
    if n < 2:
        raise ValueError(
            "se requieren al menos 2 candidatas para risk parity"
        )

    C = covarianza.to_numpy(dtype=float)
    w = np.ones(n, dtype=float) / n

    for _ in range(max_iter):
        marginal = C @ w
        contribucion = w * marginal
        var_port = float(w @ C @ w)
        objetivo = var_port / n

        if not np.isfinite(objetivo) or objetivo <= 0.0:
            break

        w_nuevo = w.copy()
        for i in range(n):
            if contribucion[i] > 0.0:
                w_nuevo[i] = w[i] * math.sqrt(objetivo / contribucion[i])
            else:
                w_nuevo[i] = w[i]

        suma = float(w_nuevo.sum())
        if suma <= 0.0 or not np.isfinite(suma):
            break

        w_nuevo = w_nuevo / suma
        cambio = float(np.max(np.abs(w_nuevo - w)))
        w = w_nuevo
        if cambio < tol:
            break

    # Recorte al tope con redistribución proporcional del excedente.
    for _ in range(n):
        if not np.any(w > peso_maximo + 1e-9):
            break

        excedente = float(np.sum(np.maximum(0.0, w - peso_maximo)))
        en_tope = w > peso_maximo
        w[en_tope] = peso_maximo

        debajo = w < peso_maximo
        if np.any(debajo):
            suma_debajo = float(np.sum(w[debajo]))
            if suma_debajo > 0.0:
                w[debajo] = w[debajo] + excedente * (w[debajo] / suma_debajo)
            else:
                w[debajo] = w[debajo] + excedente / int(np.sum(debajo))
        else:
            w = w + excedente / n

    suma_final = float(w.sum())
    if suma_final > 0.0 and np.isfinite(suma_final):
        w = w / suma_final

    return {
        str(candidata): float(w[i])
        for i, candidata in enumerate(covarianza.index)
    }


def vecinos_grilla(
    pesos: Dict[str, float],
    candidatas: List[str],
    paso: float = 0.1,
    peso_maximo: float = 0.5,
) -> List[Dict[str, float]]:
    """Vecinos inmediatos de ``pesos`` en la grilla de ``grilla_pesos``.

    Cada vecino se obtiene moviendo exactamente ``+paso`` en una candidata
    y ``-paso`` en otra distinta, manteniendo la suma en 1.0 y cada peso
    dentro de ``[0, peso_maximo]``. ``ValueError`` si ``pesos`` no es un
    punto válido de la grilla. El orden sigue ``itertools.product`` sobre
    ``candidatas`` filtrado a ``i != j`` y se deduplica conservando la
    primera aparición.
    """
    if len(candidatas) < 2:
        raise ValueError("se requieren al menos 2 candidatas")
    if paso <= 0:
        raise ValueError("'paso' debe ser positivo")

    inv_paso = 1.0 / paso
    um = peso_maximo / paso
    if not _es_entero(inv_paso):
        raise ValueError(
            f"1 / paso debe ser entero (1 / {paso} = {inv_paso})"
        )
    if not _es_entero(um):
        raise ValueError(
            f"peso_maximo / paso debe ser entero "
            f"({peso_maximo} / {paso} = {um})"
        )
    unidades_max = round(um)

    if set(pesos.keys()) != set(candidatas):
        raise ValueError(
            "pesos debe contener exactamente las mismas candidatas"
        )

    suma = sum(float(pesos[c]) for c in candidatas)
    if abs(suma - 1.0) > 1e-9:
        raise ValueError(
            f"los pesos deben sumar 1.0 (suman {suma})"
        )

    unidades: Dict[str, int] = {}
    for c in candidatas:
        valor = float(pesos[c])
        if valor < -1e-9 or valor > peso_maximo + 1e-9:
            raise ValueError(
                f"peso fuera de [0, peso_maximo] para '{c}': {valor}"
            )
        u = valor / paso
        if not _es_entero(u):
            raise ValueError(
                f"peso para '{c}' no cae sobre la grilla de paso {paso}: {valor}"
            )
        unidades[c] = round(u)

    resultado: List[Dict[str, float]] = []
    vistos = set()

    for i in candidatas:
        for j in candidatas:
            if i == j:
                continue

            u_nuevo = dict(unidades)
            u_nuevo[i] += 1
            u_nuevo[j] -= 1

            if u_nuevo[i] < 0 or u_nuevo[j] < 0:
                continue
            if u_nuevo[i] > unidades_max or u_nuevo[j] > unidades_max:
                continue

            clave = tuple(u_nuevo[c] for c in candidatas)
            if clave in vistos:
                continue
            vistos.add(clave)

            resultado.append(
                {c: u_nuevo[c] * paso for c in candidatas}
            )

    return resultado
