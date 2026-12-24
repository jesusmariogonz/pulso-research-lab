from __future__ import annotations

from typing import Any

VENTANA: tuple[int, ...] = (1, 5, 10)


def build_grid() -> list[dict[str, Any]]:
    """
    Construye la grilla cerrada de variantes de ventana para la
    estrategia lead-lag.

    Orden determinista = el de VENTANA, para que el criterio de
    desempate (primera en el orden de build_grid) sea reproducible.
    """
    return [
        {"variant_id": f"n{ventana}", "ventana": ventana}
        for ventana in VENTANA
    ]
