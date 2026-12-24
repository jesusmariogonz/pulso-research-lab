from __future__ import annotations

import pandas as pd

from prl.overnight_alpha.grid import aplicar_variante, seleccionar_decil  # noqa: F401
from prl.overnight_alpha.portfolio import retorno_variante_noche


def baseline_spy_buy_hold(spy_cierre: pd.Series) -> pd.Series:
    """Benchmark pasivo: retorno cierre-a-cierre del SPY, sin costos."""
    return spy_cierre.pct_change()


def baseline_cash(calendario: pd.DatetimeIndex) -> pd.Series:
    """Benchmark sin riesgo: 0.0 en cada fecha del calendario maestro."""
    return pd.Series(0.0, index=calendario, dtype=float)


def baseline_momentum_tradicional_noche(
    long: pd.Index,
    short: pd.Index,
    retorno_fwd: pd.Series,
    direccion: str,
    costo_por_lado: float = 0.001,
) -> float:
    """Passthrough literal a ``portfolio.retorno_variante_noche``.

    Existe como nombre propio solo para que el orquestador deje explícito
    qué paso corresponde al benchmark de momentum tradicional; no
    reimplementa la fórmula.
    """
    return retorno_variante_noche(
        long, short, retorno_fwd, direccion, costo_por_lado
    )


def baseline_intradia_noche(
    long: pd.Index,
    short: pd.Index,
    retorno_intradia_fwd: pd.Series,
    direccion: str,
    costo_por_lado: float = 0.001,
) -> float:
    """Passthrough literal a ``portfolio.retorno_variante_noche`` con el
    retorno intradía del día siguiente a la señal (decisión 19)."""
    return retorno_variante_noche(
        long, short, retorno_intradia_fwd, direccion, costo_por_lado
    )
