from __future__ import annotations

import itertools
from typing import Any

TILT_AMOUNT: tuple[float, ...] = (0.05, 0.10, 0.15)
CASH_FRACTION: tuple[float, ...] = (0.15, 0.30)
CASH_TRIGGER_UMBRAL: tuple[float, ...] = (0.0, -0.01)
MIN_OBS_CELL: tuple[int, ...] = (2, 3)


def build_grid() -> list[dict[str, Any]]:
    """Grilla cerrada de hiperparámetros (24 variantes).

    Producto cartesiano de ``TILT_AMOUNT`` x ``CASH_FRACTION`` x
    ``CASH_TRIGGER_UMBRAL`` x ``MIN_OBS_CELL``, en ese orden, con un
    ``variant_id`` único y determinista por variante.
    """
    variantes: list[dict[str, Any]] = []
    for tilt_amount, cash_fraction, cash_trigger_umbral, min_obs_cell in itertools.product(
        TILT_AMOUNT,
        CASH_FRACTION,
        CASH_TRIGGER_UMBRAL,
        MIN_OBS_CELL,
    ):
        variantes.append(
            {
                "variant_id": (
                    f"t{tilt_amount}_c{cash_fraction}"
                    f"_u{cash_trigger_umbral}_m{min_obs_cell}"
                ),
                "tilt_amount": float(tilt_amount),
                "cash_fraction": float(cash_fraction),
                "cash_trigger_umbral": float(cash_trigger_umbral),
                "min_obs_cell": int(min_obs_cell),
            }
        )
    return variantes
