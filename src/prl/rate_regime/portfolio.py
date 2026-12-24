from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


# --------------------------------------------------------------------------- #
# Helpers internos
# --------------------------------------------------------------------------- #


def _regla_de(celda: Any, regla: dict[str, dict]) -> dict | None:
    """Devuelve la regla asociada a la celda, o None si no existe/es NaN."""
    if celda is None:
        return None
    try:
        if pd.isna(celda):
            return None
    except (TypeError, ValueError):
        pass
    try:
        return regla.get(celda)
    except TypeError:
        return None


def _pesos_uniforme(activos: list[str]) -> dict[str, float]:
    n = len(activos)
    peso = 1.0 / n
    return {a: peso for a in activos}


def _pesos_cash(activos: list[str], cash_fraction: float) -> dict[str, float]:
    n = len(activos)
    cf = float(cash_fraction)
    peso_activo = (1.0 / n) * (1.0 - cf)
    fila = {a: peso_activo for a in activos}
    fila["cash"] = cf
    return fila


def _pesos_tilt(
    activos: list[str],
    activo_ganador: str,
    tilt_amount: float,
) -> dict[str, float]:
    if activo_ganador not in activos:
        raise ValueError(
            f"activo ganador '{activo_ganador}' no está en activos {activos}"
        )
    n = len(activos)
    fila: dict[str, float] = {}
    if n == 1:
        # Universo de un solo activo: tilt colapsa a "invertido" (peso 1.0).
        fila[activos[0]] = 1.0
    else:
        w_ganador = (1.0 / n) + float(tilt_amount)
        w_otro = (1.0 - w_ganador) / (n - 1)
        for a in activos:
            fila[a] = w_ganador if a == activo_ganador else w_otro
    fila["cash"] = 0.0
    return fila


def _validar_activos(activos: list[str]) -> None:
    if activos is None or len(activos) == 0:
        raise ValueError("activos no puede estar vacío")


# --------------------------------------------------------------------------- #
# API pública
# --------------------------------------------------------------------------- #


def fechas_de_rebalanceo(calendario: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """Último día de trading de cada mes calendario presente en el calendario."""
    cal = pd.DatetimeIndex(calendario).sort_values()
    if len(cal) == 0:
        return pd.DatetimeIndex([])
    df = pd.DataFrame({"fecha": cal}, index=cal)
    agrupado = df.groupby([df.index.year, df.index.month])["fecha"].max()
    return pd.DatetimeIndex(agrupado.to_numpy()).sort_values()


def pesos_modelo_a(
    fechas_rebalanceo: pd.DatetimeIndex,
    activos: list[str],
) -> pd.DataFrame:
    """Modelo A (baseline): pesos constantes 1/len(activos) por activo."""
    _validar_activos(activos)
    n = len(activos)
    peso = 1.0 / n
    idx = pd.DatetimeIndex(fechas_rebalanceo)
    columnas = list(activos)
    if len(idx) == 0:
        return pd.DataFrame(index=idx, columns=columnas, dtype=float)
    data = np.full((len(idx), len(columnas)), peso, dtype=float)
    return pd.DataFrame(data, index=idx, columns=columnas)


def pesos_modelo_b(
    celda_en_rebalanceo: pd.Series,
    regla: dict[str, dict],
    activos: list[str],
) -> pd.DataFrame:
    """Pesos de Modelo B dados los pesos decididos en fechas de rebalanceo."""
    _validar_activos(activos)
    columnas = list(activos) + ["cash"]
    idx = celda_en_rebalanceo.index

    filas: list[dict[str, float]] = []
    for celda in celda_en_rebalanceo.to_numpy():
        r = _regla_de(celda, regla)
        tipo = r.get("tipo") if r is not None else None
        if tipo == "cash":
            fila = _pesos_cash(activos, float(r["cash_fraction"]))
        elif tipo == "tilt":
            fila = _pesos_tilt(
                activos,
                r["activo"],
                float(r["tilt_amount"]),
            )
        else:
            # "sin_regla", celda None, celda ausente o tipo desconocido
            fila = _pesos_uniforme(activos)
            fila["cash"] = 0.0
        filas.append(fila)

    if len(filas) == 0:
        return pd.DataFrame(index=idx, columns=columnas, dtype=float)
    return pd.DataFrame(filas, index=idx, columns=columnas)


def aplicar_pesos_diarios(
    pesos_rebalanceo: pd.DataFrame,
    calendario: pd.DatetimeIndex,
) -> pd.DataFrame:
    """Expande pesos de rebalanceo al calendario diario vía forward-fill.

    Fechas anteriores al primer rebalanceo → 0.0 en todas las columnas.
    """
    cal = pd.DatetimeIndex(calendario)
    p = pesos_rebalanceo.sort_index()
    if len(cal) == 0:
        return pd.DataFrame(index=cal, columns=p.columns, dtype=float)
    if len(p) == 0:
        return pd.DataFrame(0.0, index=cal, columns=p.columns, dtype=float)

    union = p.index.union(cal)
    extendido = p.reindex(union).ffill().reindex(cal)
    extendido = extendido.fillna(0.0)
    return extendido


def control_exposicion_aleatoria(
    celda_en_rebalanceo: pd.Series,
    regla: dict[str, dict],
    seed: int,
) -> pd.Series:
    """Máscara booleana con la misma cantidad de True que fechas "cash".

    Si no hay ninguna fecha "cash", devuelve todo False. Si hay, elige
    esa misma cantidad de fechas al azar sin reemplazo de entre TODAS las
    fechas del índice.
    """
    idx = celda_en_rebalanceo.index
    n = len(idx)

    es_cash = np.zeros(n, dtype=bool)
    for i, celda in enumerate(celda_en_rebalanceo.to_numpy()):
        r = _regla_de(celda, regla)
        tipo = r.get("tipo") if r is not None else None
        es_cash[i] = tipo == "cash"

    n_cash = int(es_cash.sum())
    if n_cash == 0 or n == 0:
        return pd.Series(False, index=idx, dtype=bool)

    rng = np.random.default_rng(int(seed))
    elegidos = rng.choice(n, size=n_cash, replace=False)
    mascara = np.zeros(n, dtype=bool)
    mascara[elegidos] = True
    return pd.Series(mascara, index=idx, dtype=bool)


def pesos_con_mascara_cash(
    celda_en_rebalanceo: pd.Series,
    regla: dict[str, dict],
    mascara_cash: pd.Series,
    cash_fraction: float,
    activos: list[str],
) -> pd.DataFrame:
    """Pesos de Modelo B pero con el paso "cash" gobernado por la máscara.

    - Donde `mascara_cash` es True: se aplica `cash_fraction` (el valor
      explícito pasado, no el de la regla), sin importar el tipo de la
      celda vigente.
    - Donde `mascara_cash` es False: si la celda es "tilt", se mantiene
      el tilt normal; si la celda es "cash" o "sin_regla" (o None), se
      usa el peso uniforme de Modelo A con cash 0.
    """
    _validar_activos(activos)
    columnas = list(activos) + ["cash"]
    idx = celda_en_rebalanceo.index

    mascara = (
        mascara_cash.reindex(idx)
        .fillna(False)
        .astype(bool)
        .to_numpy()
    )

    filas: list[dict[str, float]] = []
    for i, celda in enumerate(celda_en_rebalanceo.to_numpy()):
        if bool(mascara[i]):
            fila = _pesos_cash(activos, float(cash_fraction))
        else:
            r = _regla_de(celda, regla)
            tipo = r.get("tipo") if r is not None else None
            if tipo == "tilt":
                fila = _pesos_tilt(
                    activos,
                    r["activo"],
                    float(r["tilt_amount"]),
                )
            else:
                # "cash" con máscara False, "sin_regla", None o ausente:
                # pesos de Modelo A (nunca se inventa un activo ganador).
                fila = _pesos_uniforme(activos)
                fila["cash"] = 0.0
        filas.append(fila)

    if len(filas) == 0:
        return pd.DataFrame(index=idx, columns=columnas, dtype=float)
    return pd.DataFrame(filas, index=idx, columns=columnas)
