from __future__ import annotations

import numpy as np
import pandas as pd


# --------------------------------------------------------------------------- #
# Utilidades internas
# --------------------------------------------------------------------------- #


def _sin_inf(serie: pd.Series) -> pd.Series:
    """Sustituye ``±inf`` por ``NaN`` (nunca devolvemos inf)."""
    return serie.replace([np.inf, -np.inf], np.nan)


# --------------------------------------------------------------------------- #
# Bloques base
# --------------------------------------------------------------------------- #


def retorno_barra(close: pd.Series) -> pd.Series:
    """Retorno simple barra a barra: ``close.pct_change()``."""
    return close.pct_change()


def momentum_barras(close: pd.Series, ventana: int) -> pd.Series:
    """Momentum de ``ventana`` barras: ``close / close.shift(ventana) - 1``.

    Devuelve ``NaN`` mientras no haya ``ventana`` barras de historia y en
    cualquier caso en que la división produzca ``inf``.
    """
    momentum = close / close.shift(ventana) - 1.0
    return _sin_inf(momentum)


def volumen_relativo(volumen: pd.Series, ventana: int) -> pd.Series:
    """Volumen actual dividido por la media móvil de las ``ventana`` barras
    ANTERIORES (excluye la barra actual: comparación contra el histórico,
    sin look-ahead).

    ``NaN`` antes de completar la ventana y cuando la media es ``0`` o
    ``NaN`` (nunca ``inf`` ni excepción).
    """
    media = volumen.shift(1).rolling(ventana, min_periods=ventana).mean()
    relativo = volumen / media
    relativo = relativo.where(media != 0)
    return _sin_inf(relativo)


def zscore_precio(close: pd.Series, ventana: int) -> pd.Series:
    """Z-score del precio contra su media móvil de ``ventana`` barras.

    ``media``/``sd`` rolling con ``min_periods=ventana`` y ``ddof=1``.
    ``NaN`` antes de completar la ventana y cuando la desviación típica es
    ``0`` o ``NaN``.
    """
    media = close.rolling(ventana, min_periods=ventana).mean()
    sd = close.rolling(ventana, min_periods=ventana).std(ddof=1)
    z = (close - media) / sd
    z = z.where(sd != 0)
    return _sin_inf(z)


def ratio_volatilidad(
    retorno: pd.Series,
    ventana_corta: int,
    ventana_larga: int,
) -> pd.Series:
    """Ratio de volatilidad realizada: ``std_corta / std_larga``.

    Ambas std son rolling con ``ddof=0`` y ``min_periods`` igual a su
    propia ventana. ``NaN`` antes de completar cualquiera de las dos
    ventanas y cuando ``std_larga`` es ``0`` o ``NaN``.
    """
    std_corta = retorno.rolling(ventana_corta, min_periods=ventana_corta).std(ddof=0)
    std_larga = retorno.rolling(ventana_larga, min_periods=ventana_larga).std(ddof=0)
    ratio = std_corta / std_larga
    ratio = ratio.where(std_larga != 0)
    return _sin_inf(ratio)


def maximo_movil_previo(serie: pd.Series, ventana: int) -> pd.Series:
    """Máximo de las ``ventana`` barras ANTERIORES (nunca incluye la actual)."""
    return serie.shift(1).rolling(ventana, min_periods=ventana).max()


def minimo_movil_previo(serie: pd.Series, ventana: int) -> pd.Series:
    """Mínimo de las ``ventana`` barras ANTERIORES (nunca incluye la actual)."""
    return serie.shift(1).rolling(ventana, min_periods=ventana).min()


def rechazo_vela(cierre: pd.Series, alto: pd.Series, bajo: pd.Series) -> pd.Series:
    """Posición del cierre dentro del rango de su propia barra.

    ``(cierre - bajo) / (alto - bajo)``. ``NaN`` cuando ``alto == bajo``
    (rango nulo) o cuando el rango es ``NaN``.
    """
    rango = alto - bajo
    rechazo = (cierre - bajo) / rango
    rechazo = rechazo.where(rango != 0)
    return _sin_inf(rechazo)


# --------------------------------------------------------------------------- #
# Ensambladores por candidato
# --------------------------------------------------------------------------- #


def calcular_features_a(
    df: pd.DataFrame,
    ventana_momentum: int,
    ventana_volumen: int = 20,
) -> pd.DataFrame:
    """Features de H-A (momentum): ``momentum`` y ``volumen_relativo``."""
    return pd.DataFrame(
        {
            "momentum": momentum_barras(df["close"], ventana_momentum),
            "volumen_relativo": volumen_relativo(df["volume"], ventana_volumen),
        },
        index=df.index,
    )


def calcular_features_b(
    df: pd.DataFrame,
    ventana_zscore: int,
    ventana_volumen: int = 20,
) -> pd.DataFrame:
    """Features de H-B (mean reversion): ``zscore`` y ``volumen_relativo``."""
    return pd.DataFrame(
        {
            "zscore": zscore_precio(df["close"], ventana_zscore),
            "volumen_relativo": volumen_relativo(df["volume"], ventana_volumen),
        },
        index=df.index,
    )


def calcular_features_c(
    df: pd.DataFrame,
    ventana_corta: int,
    ventana_larga: int,
    ventana_ruptura: int,
) -> pd.DataFrame:
    """Features de H-C (volatility breakout).

    Columnas: ``ratio_volatilidad`` (sobre el retorno de la barra),
    ``maximo_ruptura`` (máximo previo de ``high``) y ``minimo_ruptura``
    (mínimo previo de ``low``).
    """
    retornos = retorno_barra(df["close"])
    return pd.DataFrame(
        {
            "ratio_volatilidad": ratio_volatilidad(
                retornos, ventana_corta, ventana_larga
            ),
            "maximo_ruptura": maximo_movil_previo(df["high"], ventana_ruptura),
            "minimo_ruptura": minimo_movil_previo(df["low"], ventana_ruptura),
        },
        index=df.index,
    )


def calcular_features_d(
    df: pd.DataFrame,
    ventana_agotamiento: int,
    ventana_volumen: int = 20,
) -> pd.DataFrame:
    """Features de H-D (short pressure intradía).

    Columnas: ``maximo_agotamiento`` (máximo previo de ``high``),
    ``rechazo`` (posición del cierre en el rango de la barra ACTUAL) y
    ``volumen_relativo``.
    """
    return pd.DataFrame(
        {
            "maximo_agotamiento": maximo_movil_previo(
                df["high"], ventana_agotamiento
            ),
            "rechazo": rechazo_vela(df["close"], df["high"], df["low"]),
            "volumen_relativo": volumen_relativo(df["volume"], ventana_volumen),
        },
        index=df.index,
    )
