import math

import pandas as pd

from prl.data.banxico import parsear_respuesta_banxico


def test_parsear_respuesta_vacia_no_lanza_error():
    df = parsear_respuesta_banxico({"bmx": {"series": [{"idSerie": "X", "datos": []}]}})
    assert df.empty
    assert list(df.columns) == ["valor"]


def test_parsear_respuesta_sin_series_no_lanza_error():
    df = parsear_respuesta_banxico({"bmx": {"series": []}})
    assert df.empty


def test_parsear_respuesta_convierte_fecha_dd_mm_yyyy():
    payload = {
        "bmx": {
            "series": [
                {
                    "idSerie": "SF61745",
                    "datos": [
                        {"fecha": "21/01/2008", "dato": "7.5000"},
                        {"fecha": "14/12/2026", "dato": "6.2500"},
                    ],
                }
            ]
        }
    }
    df = parsear_respuesta_banxico(payload)
    assert len(df) == 2
    assert df.index[0] == pd.Timestamp("2008-01-21")
    assert df.index[1] == pd.Timestamp("2026-12-14")
    assert df["valor"].iloc[0] == 7.5
    assert df["valor"].iloc[1] == 6.25


def test_parsear_respuesta_na_se_convierte_en_nan():
    payload = {
        "bmx": {
            "series": [
                {
                    "idSerie": "SP1",
                    "datos": [
                        {"fecha": "01/01/1990", "dato": "N/E"},
                        {"fecha": "01/02/1990", "dato": "25.123"},
                    ],
                }
            ]
        }
    }
    df = parsear_respuesta_banxico(payload)
    assert math.isnan(df["valor"].iloc[0])
    assert df["valor"].iloc[1] == 25.123


def test_parsear_respuesta_ordena_por_fecha():
    payload = {
        "bmx": {
            "series": [
                {
                    "idSerie": "X",
                    "datos": [
                        {"fecha": "01/06/2020", "dato": "2.0"},
                        {"fecha": "01/01/2020", "dato": "1.0"},
                    ],
                }
            ]
        }
    }
    df = parsear_respuesta_banxico(payload)
    assert df.index[0] < df.index[1]
    assert df["valor"].iloc[0] == 1.0
