from __future__ import annotations

import pandas as pd

from prl.data.dividends import detectar_outliers, normalizar_dividendos


def test_normalizar_dividendos_ordena_y_limpia():
    serie = pd.Series(
        [0.25, 0.26, -0.01, 0.0, 0.27],
        index=pd.to_datetime(
            ["2024-05-01", "2024-02-01", "2024-08-01", "2024-07-01", "2024-11-01"]
        ).tz_localize("America/New_York"),
    )
    df = normalizar_dividendos(serie)
    assert list(df.columns) == ["ex_date", "monto"]
    # Montos <= 0 se descartan (son artefactos, no dividendos reales).
    assert len(df) == 3
    # Orden ascendente por fecha.
    assert df["ex_date"].is_monotonic_increasing
    # Sin timezone (normalizado a solo fecha).
    assert df["ex_date"].dt.tz is None
    assert list(df["monto"]) == [0.26, 0.25, 0.27]


def test_normalizar_dividendos_serie_vacia():
    df = normalizar_dividendos(pd.Series(dtype=float))
    assert list(df.columns) == ["ex_date", "monto"]
    assert len(df) == 0


def test_normalizar_dividendos_none():
    df = normalizar_dividendos(None)
    assert len(df) == 0


def test_normalizar_dividendos_quita_duplicados_misma_fecha():
    serie = pd.Series(
        [0.25, 0.25],
        index=pd.to_datetime(["2024-05-01", "2024-05-01"]),
    )
    df = normalizar_dividendos(serie)
    assert len(df) == 1


def test_detectar_outliers_pocos_datos_no_falla():
    df = pd.DataFrame({"monto": [0.1] * 5})
    assert detectar_outliers(df) == 0


def test_detectar_outliers_detecta_salto():
    # 8 pagos estables de 0.10 seguidos de uno de 5.0 (50x la mediana trailing).
    montos = [0.10] * 8 + [5.0]
    df = pd.DataFrame({"monto": montos})
    assert detectar_outliers(df) == 1


def test_detectar_outliers_sin_saltos():
    montos = [0.10, 0.11, 0.10, 0.12, 0.11, 0.10, 0.12, 0.11, 0.12]
    df = pd.DataFrame({"monto": montos})
    assert detectar_outliers(df) == 0
