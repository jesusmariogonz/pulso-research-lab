import pandas as pd
import pytest

from prl.data.intraday import agregar_a_15min, parsear_respuesta_aggs

# Epoch ms de 2026-01-05 09:30:00 America/New_York (UTC-5 en enero, sin DST)
_T0 = 1767623400000  # 2026-01-05 09:30:00 America/New_York


def _barra(t_ms: int, o: float, h: float, l: float, c: float, v: float, vw: float) -> dict:
    return {"t": t_ms, "o": o, "h": h, "l": l, "c": c, "v": v, "vw": vw, "n": 10}


def test_parsear_respuesta_vacia_no_lanza_error():
    df = parsear_respuesta_aggs({"status": "OK", "results": []})
    assert df.empty
    assert list(df.columns) == ["open", "high", "low", "close", "volume", "vwap", "n_operaciones"]


def test_parsear_respuesta_sin_clave_results_no_lanza_error():
    df = parsear_respuesta_aggs({"status": "OK"})
    assert df.empty


def test_parsear_respuesta_convierte_epoch_ms_a_america_new_york():
    payload = {"results": [_barra(_T0, 100.0, 101.0, 99.5, 100.5, 1000, 100.2)]}
    df = parsear_respuesta_aggs(payload)
    assert len(df) == 1
    assert str(df.index[0].tz) == "America/New_York"
    assert df.index[0].hour == 9
    assert df.index[0].minute == 30
    assert df["open"].iloc[0] == 100.0
    assert df["volume"].iloc[0] == 1000
    assert df["n_operaciones"].iloc[0] == 10


def test_parsear_respuesta_ordena_por_fecha():
    payload = {
        "results": [
            _barra(_T0 + 60_000, 101.0, 101.5, 100.5, 101.0, 500, 101.0),
            _barra(_T0, 100.0, 101.0, 99.5, 100.5, 1000, 100.2),
        ]
    }
    df = parsear_respuesta_aggs(payload)
    assert df.index[0] < df.index[1]
    assert df["open"].iloc[0] == 100.0


def test_agregar_a_15min_con_dataframe_vacio():
    df = parsear_respuesta_aggs({"results": []})
    out = agregar_a_15min(df)
    assert out.empty


def test_agregar_a_15min_agrega_ohlcv_correctamente():
    # 3 velas de 1 min dentro de la misma ventana de 15 min (09:30-09:45)
    payload = {
        "results": [
            _barra(_T0, 100.0, 102.0, 99.0, 101.0, 1000, 100.0),
            _barra(_T0 + 60_000, 101.0, 103.0, 100.5, 102.0, 2000, 102.0),
            _barra(_T0 + 120_000, 102.0, 102.5, 101.0, 101.5, 1000, 101.5),
        ]
    }
    df_1min = parsear_respuesta_aggs(payload)
    out = agregar_a_15min(df_1min)

    assert len(out) == 1
    fila = out.iloc[0]
    assert fila["open"] == 100.0  # primera
    assert fila["high"] == 103.0  # máximo
    assert fila["low"] == 99.0  # mínimo
    assert fila["close"] == 101.5  # última
    assert fila["volume"] == 4000  # suma
    assert fila["n_operaciones"] == 30  # suma
    # vwap ponderado por volumen real, no promedio simple de los 3 vwap
    dinero = 100.0 * 1000 + 102.0 * 2000 + 101.5 * 1000
    assert fila["vwap"] == pytest.approx(dinero / 4000)


def test_agregar_a_15min_separa_ventanas_distintas():
    payload = {
        "results": [
            _barra(_T0, 100.0, 100.0, 100.0, 100.0, 1000, 100.0),
            # 20 minutos después: cae en la siguiente ventana de 15 min
            _barra(_T0 + 20 * 60_000, 105.0, 105.0, 105.0, 105.0, 500, 105.0),
        ]
    }
    df_1min = parsear_respuesta_aggs(payload)
    out = agregar_a_15min(df_1min)
    assert len(out) == 2


def test_agregar_a_15min_descarta_ventanas_sin_barras():
    """Una ventana de 15 min sin ninguna vela de 1 min dentro (ej. mercado
    cerrado) no debe aparecer como fila con NaN silencioso."""
    payload = {
        "results": [
            _barra(_T0, 100.0, 100.0, 100.0, 100.0, 1000, 100.0),
            _barra(_T0 + 60 * 60_000, 110.0, 110.0, 110.0, 110.0, 500, 110.0),
        ]
    }
    df_1min = parsear_respuesta_aggs(payload)
    out = agregar_a_15min(df_1min)
    # 1 hora de diferencia = 4 ventanas de 15 min, pero solo 2 tienen datos
    assert len(out) == 2
    assert out["open"].notna().all()
