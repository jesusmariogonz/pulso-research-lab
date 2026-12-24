import io

import pandas as pd
import pytest

from prl.data.openap_quality_value import (
    PREDICTORES,
    extraer_columnas_pre_registradas,
)


def _parquet_bytes(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    df.to_parquet(buf, index=False)
    return buf.getvalue()


def test_extraer_columnas_pre_registradas_conserva_todas_las_columnas_y_ordena_por_fecha():
    df = pd.DataFrame(
        {
            "date": ["1992-02-28", "1990-01-31", "1991-01-31"],
            "BM": [1.0, 2.0, 3.0],
            "GP": [1.1, 2.1, 3.1],
            "PS": [1.2, 2.2, 3.2],
            "AssetGrowth": [1.3, 2.3, 3.3],
            "OtraSenal": [9.9, 9.8, 9.7],
        }
    )
    salida = extraer_columnas_pre_registradas(_parquet_bytes(df))

    # Se conserva "OtraSenal" (pool placebo) — no solo los 4 del grid.
    assert set(salida.columns) == {"date", "BM", "GP", "PS", "AssetGrowth", "OtraSenal"}
    assert list(salida["date"]) == [
        pd.Timestamp("1990-01-31"),
        pd.Timestamp("1991-01-31"),
        pd.Timestamp("1992-02-28"),
    ]
    assert list(salida["BM"]) == [2.0, 3.0, 1.0]
    assert list(salida["OtraSenal"]) == [9.8, 9.7, 9.9]


def test_extraer_columnas_pre_registradas_falla_si_falta_un_predictor():
    df = pd.DataFrame({"date": ["1990-01-31"], "BM": [1.0], "GP": [1.0], "PS": [1.0]})
    with pytest.raises(RuntimeError, match="AssetGrowth"):
        extraer_columnas_pre_registradas(_parquet_bytes(df))
