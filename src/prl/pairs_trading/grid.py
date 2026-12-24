from __future__ import annotations

import itertools
from typing import Any

ENTRADA_Z: tuple[float, ...] = (1.5, 2.0)
VENTANA: tuple[int, ...] = (60, 120)


def build_grid() -> list[dict[str, Any]]:
    """Grilla cerrada 2x2 fijada en PREREGISTRATION.md.

    Orden determinista: primero ``entrada_z``, luego ``ventana``
    (producto cartesiano). Ese orden define el desempate del criterio de
    selección de variante ganadora.
    """
    grid: list[dict[str, Any]] = []
    for entrada_z, ventana in itertools.product(ENTRADA_Z, VENTANA):
        grid.append(
            {
                "variant_id": f"z{entrada_z}_w{ventana}",
                "entrada_z": float(entrada_z),
                "ventana": int(ventana),
            }
        )
    return grid
