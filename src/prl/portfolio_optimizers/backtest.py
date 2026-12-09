from __future__ import annotations

from typing import Callable, List

import pandas as pd


def _ultimo_dia_habil_por_mes(indice: pd.DatetimeIndex) -> List[pd.Timestamp]:
    """Devuelve el último día de cada mes presente en `indice`."""
    if len(indice) == 0:
        return []

    df = pd.DataFrame({"date": indice})
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    ultimos = df.groupby(["year", "month"])["date"].max()
    return list(ultimos.values)


def rebalanceo_mensual(
    precios: pd.DataFrame,
    optimizador_fn: Callable[[pd.DataFrame], dict],
    fecha_inicio: pd.Timestamp,
    fecha_fin: pd.Timestamp,
    ventana_meses: int = 36,
    capital_inicial: float = 100_000.0,
    friccion_por_lado: float = 0.001,
) -> pd.DataFrame:
    """
    Simula un portafolio con rebalanceo mensual.

    En cada rebalanceo se usan únicamente los retornos diarios anteriores a la
    fecha de rebalanceo (ventana móvil de `ventana_meses` meses), se obtienen
    los pesos con `optimizador_fn` y se aplica una fricción proporcional al
    valor nocional que cambia. Entre rebalanceos cada posición flota con el
    precio (buy-and-hold).

    Devuelve un DataFrame con columnas ``date`` y ``equity``, una fila por día
    hábil del índice de `precios` entre `fecha_inicio` y `fecha_fin`.
    """
    # Normalización básica de entradas
    if not isinstance(precios.index, pd.DatetimeIndex):
        precios = precios.copy()
        precios.index = pd.to_datetime(precios.index)
    precios = precios.sort_index()

    fecha_inicio = pd.Timestamp(fecha_inicio)
    fecha_fin = pd.Timestamp(fecha_fin)

    if fecha_inicio > fecha_fin:
        raise ValueError("fecha_inicio debe ser menor o igual que fecha_fin")
    if precios.empty:
        raise ValueError("precios está vacío")

    # Verificar historia suficiente para la primera ventana
    inicio_ventana_primera = fecha_inicio - pd.DateOffset(months=int(ventana_meses))
    if precios.index.min() > inicio_ventana_primera or precios.index.min() >= fecha_inicio:
        raise ValueError(
            f"precios tiene menos de {ventana_meses} meses de historia antes de "
            f"{fecha_inicio}; no se puede estimar la primera ventana"
        )

    retornos = precios.pct_change()

    # Días hábiles a simular (según el índice de precios)
    dias = precios.loc[fecha_inicio:fecha_fin].index
    if len(dias) == 0:
        return pd.DataFrame(columns=["date", "equity"])

    primer_dia = dias[0]

    # Fechas de rebalanceo: primer día + último día hábil de cada mes
    ultimos_por_mes = _ultimo_dia_habil_por_mes(precios.index)
    fechas_rebalanceo = {
        d for d in ultimos_por_mes if fecha_inicio <= d <= fecha_fin
    }
    fechas_rebalanceo.add(primer_dia)
    fechas_rebalanceo = sorted(
        d for d in fechas_rebalanceo if fecha_inicio <= d <= fecha_fin
    )
    set_rebalanceo = set(fechas_rebalanceo)

    # Estado del portafolio
    cash = float(capital_inicial)
    posiciones = {col: 0.0 for col in precios.columns}
    registros: list[dict] = []

    dia_previo: pd.Timestamp | None = None

    for dia in dias:
        # 1) Actualizar el valor de las posiciones con el retorno del día
        if dia_previo is not None:
            for col in precios.columns:
                if posiciones[col] != 0.0:
                    r = retornos.loc[dia, col]
                    if not pd.isna(r):
                        posiciones[col] *= 1.0 + float(r)

        # 2) Equity antes de un eventual rebalanceo
        equity_pre = cash + sum(posiciones.values())

        # 3) Rebalanceo si corresponde
        if dia in set_rebalanceo:
            inicio_ventana = dia - pd.DateOffset(months=int(ventana_meses))
            ventana = retornos.loc[
                (retornos.index >= inicio_ventana) & (retornos.index < dia)
            ].copy()
            ventana = ventana.dropna(how="any")

            if ventana.empty:
                raise ValueError(
                    f"No hay retornos suficientes para la ventana del rebalanceo {dia}"
                )

            resultado = optimizador_fn(ventana)
            if not isinstance(resultado, dict) or "pesos" not in resultado:
                raise ValueError(
                    "optimizador_fn debe devolver un dict con la clave 'pesos'"
                )

            pesos_raw = resultado["pesos"]
            if not isinstance(pesos_raw, dict):
                raise ValueError("'pesos' debe ser un dict")

            extras = set(pesos_raw) - set(precios.columns)
            if extras:
                raise ValueError(
                    f"pesos contiene activos no presentes en precios: {sorted(extras)}"
                )

            pesos = {
                col: float(pesos_raw.get(col, 0.0)) for col in precios.columns
            }

            # Valores objetivo a los precios de hoy
            target = {col: equity_pre * pesos[col] for col in precios.columns}

            # Fricción sobre el valor nocional que cambia
            turnover = sum(
                abs(target[col] - posiciones[col]) for col in precios.columns
            )
            coste = friccion_por_lado * turnover

            # Ajustar posiciones y caja
            for col in precios.columns:
                cash -= target[col] - posiciones[col]
                posiciones[col] = target[col]
            cash -= coste

        equity = cash + sum(posiciones.values())
        registros.append({"date": dia, "equity": float(equity)})
        dia_previo = dia

    return pd.DataFrame(registros, columns=["date", "equity"])
