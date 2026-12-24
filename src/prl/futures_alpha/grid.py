from __future__ import annotations

from itertools import count
from typing import Iterable

VENTANAS_DIARIO: tuple[int, ...] = (21, 63, 126, 189, 252)
VENTANAS_INTRADIA: tuple[int, ...] = (8, 32, 96, 192)


def build_grid(ventanas: tuple[int, ...] | Iterable[int]) -> list[dict]:
    """Construye la grilla de variantes a partir de las ventanas dadas.

    Cada elemento es ``{"variant_id": f"w{ventana}", "ventana": int}``,
    preservando el orden recibido. Tupla vacía -> lista vacía.
    """
    grilla: list[dict] = []
    for ventana in ventanas:
        v = int(ventana)
        grilla.append({"variant_id": f"w{v}", "ventana": v})
    return grilla
