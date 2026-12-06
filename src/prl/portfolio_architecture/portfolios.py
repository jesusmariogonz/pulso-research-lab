from __future__ import annotations

import itertools
import math
from typing import Dict, List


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
