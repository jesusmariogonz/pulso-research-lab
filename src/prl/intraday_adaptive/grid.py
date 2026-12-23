from __future__ import annotations

import itertools
from typing import Any

import pandas as pd

VENTANAS_MOMENTUM_A: tuple[int, ...] = (2, 4, 8)
UMBRALES_MOMENTUM_A: tuple[float, ...] = (0.0015, 0.0030, 0.0050)
UMBRALES_VOLUMEN_A: tuple[float, ...] = (0.0, 1.5, 2.0)
BARRAS_TENENCIA_A: tuple[int, ...] = (1, 2, 4)

VENTANAS_ZSCORE_B: tuple[int, ...] = (8, 16, 26)
UMBRALES_ZSCORE_B: tuple[float, ...] = (1.5, 2.0, 2.5)
UMBRALES_VOLUMEN_B: tuple[float, ...] = (0.0, 1.5)
BARRAS_TENENCIA_B: tuple[int, ...] = (1, 2, 4)

VENTANAS_CORTA_C: tuple[int, ...] = (8, 16)
VENTANAS_LARGA_C: tuple[int, ...] = (78, 130)
UMBRALES_COMPRESION_C: tuple[float, ...] = (0.5, 0.7)
VENTANAS_RUPTURA_C: tuple[int, ...] = (8, 16)
BARRAS_TENENCIA_C: tuple[int, ...] = (1, 2, 4)

VENTANAS_AGOTAMIENTO_D: tuple[int, ...] = (8, 16, 26)
UMBRALES_RECHAZO_D: tuple[float, ...] = (0.25, 0.35)
UMBRALES_VOLUMEN_D: tuple[float, ...] = (1.5, 2.0)
BARRAS_TENENCIA_D: tuple[int, ...] = (1, 2, 4)


def build_grid_a() -> list[dict[str, Any]]:
    grid: list[dict[str, Any]] = []
    for ventana_momentum, umbral_momentum, umbral_volumen, barras_de_tenencia in itertools.product(
        VENTANAS_MOMENTUM_A,
        UMBRALES_MOMENTUM_A,
        UMBRALES_VOLUMEN_A,
        BARRAS_TENENCIA_A,
    ):
        grid.append(
            {
                "variant_id": (
                    f"a_v{ventana_momentum}_m{umbral_momentum}"
                    f"_vol{umbral_volumen}_h{barras_de_tenencia}"
                ),
                "ventana_momentum": ventana_momentum,
                "umbral_momentum": umbral_momentum,
                "umbral_volumen": umbral_volumen,
                "barras_de_tenencia": barras_de_tenencia,
            }
        )
    return grid


def build_grid_b() -> list[dict[str, Any]]:
    grid: list[dict[str, Any]] = []
    for ventana_zscore, umbral_zscore, umbral_volumen, barras_de_tenencia in itertools.product(
        VENTANAS_ZSCORE_B,
        UMBRALES_ZSCORE_B,
        UMBRALES_VOLUMEN_B,
        BARRAS_TENENCIA_B,
    ):
        grid.append(
            {
                "variant_id": (
                    f"b_v{ventana_zscore}_z{umbral_zscore}"
                    f"_vol{umbral_volumen}_h{barras_de_tenencia}"
                ),
                "ventana_zscore": ventana_zscore,
                "umbral_zscore": umbral_zscore,
                "umbral_volumen": umbral_volumen,
                "barras_de_tenencia": barras_de_tenencia,
            }
        )
    return grid


def build_grid_c() -> list[dict[str, Any]]:
    grid: list[dict[str, Any]] = []
    for (
        ventana_corta,
        ventana_larga,
        umbral_compresion,
        ventana_ruptura,
        barras_de_tenencia,
    ) in itertools.product(
        VENTANAS_CORTA_C,
        VENTANAS_LARGA_C,
        UMBRALES_COMPRESION_C,
        VENTANAS_RUPTURA_C,
        BARRAS_TENENCIA_C,
    ):
        grid.append(
            {
                "variant_id": (
                    f"c_vc{ventana_corta}_vl{ventana_larga}"
                    f"_c{umbral_compresion}_r{ventana_ruptura}"
                    f"_h{barras_de_tenencia}"
                ),
                "ventana_corta": ventana_corta,
                "ventana_larga": ventana_larga,
                "umbral_compresion": umbral_compresion,
                "ventana_ruptura": ventana_ruptura,
                "barras_de_tenencia": barras_de_tenencia,
            }
        )
    return grid


def build_grid_d() -> list[dict[str, Any]]:
    grid: list[dict[str, Any]] = []
    for (
        ventana_agotamiento,
        umbral_rechazo,
        umbral_volumen,
        barras_de_tenencia,
    ) in itertools.product(
        VENTANAS_AGOTAMIENTO_D,
        UMBRALES_RECHAZO_D,
        UMBRALES_VOLUMEN_D,
        BARRAS_TENENCIA_D,
    ):
        grid.append(
            {
                "variant_id": (
                    f"d_v{ventana_agotamiento}_r{umbral_rechazo}"
                    f"_vol{umbral_volumen}_h{barras_de_tenencia}"
                ),
                "ventana_agotamiento": ventana_agotamiento,
                "umbral_rechazo": umbral_rechazo,
                "umbral_volumen": umbral_volumen,
                "barras_de_tenencia": barras_de_tenencia,
            }
        )
    return grid


def aplicar_variante_a(
    variant: dict[str, Any],
    features: pd.DataFrame,
) -> tuple[pd.Series, pd.Series]:
    umbral_momentum = variant["umbral_momentum"]
    umbral_volumen = variant["umbral_volumen"]

    filtro_volumen = features["volumen_relativo"] >= umbral_volumen
    entra_long = (
        (features["momentum"] >= umbral_momentum) & filtro_volumen
    ).fillna(False)
    entra_short = (
        (features["momentum"] <= -umbral_momentum) & filtro_volumen
    ).fillna(False)
    return entra_long, entra_short


def aplicar_variante_b(
    variant: dict[str, Any],
    features: pd.DataFrame,
) -> tuple[pd.Series, pd.Series]:
    umbral_zscore = variant["umbral_zscore"]
    umbral_volumen = variant["umbral_volumen"]

    filtro_volumen = features["volumen_relativo"] >= umbral_volumen
    entra_long = (
        (features["zscore"] <= -umbral_zscore) & filtro_volumen
    ).fillna(False)
    entra_short = (
        (features["zscore"] >= umbral_zscore) & filtro_volumen
    ).fillna(False)
    return entra_long, entra_short


def aplicar_variante_c(
    variant: dict[str, Any],
    features: pd.DataFrame,
    df: pd.DataFrame,
) -> tuple[pd.Series, pd.Series]:
    umbral_compresion = variant["umbral_compresion"]

    comprimido = (features["ratio_volatilidad"].shift(1) <= umbral_compresion).fillna(False)
    entra_long = (
        comprimido & (df["high"] > features["maximo_ruptura"])
    ).fillna(False)
    entra_short = (
        comprimido & (df["low"] < features["minimo_ruptura"])
    ).fillna(False)
    return entra_long, entra_short


def aplicar_variante_d(
    variant: dict[str, Any],
    features: pd.DataFrame,
    df: pd.DataFrame,
) -> tuple[pd.Series, pd.Series]:
    umbral_rechazo = variant["umbral_rechazo"]
    umbral_volumen = variant["umbral_volumen"]

    entra_short = (
        (df["high"] > features["maximo_agotamiento"])
        & (features["rechazo"] <= umbral_rechazo)
        & (features["volumen_relativo"] >= umbral_volumen)
    ).fillna(False)
    entra_long = pd.Series(False, index=features.index, dtype=bool)
    return entra_long, entra_short
