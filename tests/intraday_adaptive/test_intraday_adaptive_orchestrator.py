"""Prueba de integración del orquestador con datos SINTÉTICOS (no son datos de mercado)."""
import json

import numpy as np
import pandas as pd
import pytest

from prl.intraday_adaptive import orchestrator


BARRAS_POR_DIA = 20


def _indice_dias(n_dias, barras_por_dia=BARRAS_POR_DIA, inicio="2025-01-02"):
    dias = pd.bdate_range(inicio, periods=n_dias)
    partes = [
        pd.date_range(f"{d.date()} 09:30:00", periods=barras_por_dia, freq="15min", tz="America/New_York")
        for d in dias
    ]
    return partes[0].append(partes[1:]) if len(partes) > 1 else partes[0]


N_DIAS = 90
IDX = _indice_dias(N_DIAS)
N = len(IDX)

DISCOVERY_START = str(IDX[0].date())
DISCOVERY_END = str(IDX[(40 * BARRAS_POR_DIA) - 1].date())
VALIDATION_END = str(IDX[(65 * BARRAS_POR_DIA) - 1].date())
LOCKED_END = str(IDX[-1].date())


def _df_base(closes, highs, lows, vols):
    return pd.DataFrame(
        {
            "open": closes, "high": highs, "low": lows, "close": closes, "volume": vols,
        },
        index=IDX,
    )


def _simbolo_momentum():
    precios = [100.0]
    for i in range(1, N):
        dia = i // 8
        paso = 0.004 if (dia % 2 == 0) else -0.004
        precios.append(precios[-1] * (1 + paso))
    cierres = pd.Series(precios, index=IDX)
    return _df_base(cierres, cierres * 1.001, cierres * 0.999, pd.Series(1000.0, index=IDX))


def _simbolo_reversion():
    precios = [100.0]
    for i in range(1, N):
        base = 100.0
        if i % 20 == 5:
            v = base * 1.03
        elif i % 20 == 15:
            v = base * 0.97
        else:
            v = base + (0.02 if i % 2 == 0 else -0.02)
        precios.append(v)
    cierres = pd.Series(precios, index=IDX)
    return _df_base(cierres, cierres * 1.0005, cierres * 0.9995, pd.Series(1000.0, index=IDX))


def _simbolo_breakout():
    precios = [100.0]
    for i in range(1, N):
        if i % 40 == 39:
            precios.append(precios[-1] * 1.02)
        else:
            precios.append(precios[-1] * (1 + (0.0003 if i % 2 == 0 else -0.0003)))
    cierres = pd.Series(precios, index=IDX)
    altos = cierres * 1.0005
    bajos = cierres * 0.9995
    for i in range(N):
        if i % 40 == 39:
            altos.iloc[i] = cierres.iloc[i] * 1.01
            bajos.iloc[i] = cierres.iloc[i] * 0.999
    return _df_base(cierres, altos, bajos, pd.Series(1000.0, index=IDX))


def _simbolo_agotamiento():
    cierres, altos, bajos, vols = [100.0], [100.2], [99.8], [1000.0]
    for i in range(1, N):
        base = cierres[-1]
        if i % 10 == 5:
            h, c, l, v = base * 1.02, base * 1.001, base * 0.999, 3000.0
        else:
            h, c, l, v = base * 1.0005, base * 1.0001, base * 0.9995, 1000.0
        cierres.append(c); altos.append(h); bajos.append(l); vols.append(v)
    return _df_base(
        pd.Series(cierres, index=IDX), pd.Series(altos, index=IDX),
        pd.Series(bajos, index=IDX), pd.Series(vols, index=IDX),
    )


def _simbolo_mercado():
    # mercado tranquilo, tendencia suave, para el clasificador de régimen
    cierres = [100.0 + i * 0.001 for i in range(N)]
    cierres = pd.Series(cierres, index=IDX)
    return _df_base(cierres, cierres * 1.0003, cierres * 0.9997, pd.Series(500.0, index=IDX))


SIMBOLOS = {
    "MOM": _simbolo_momentum,
    "REV": _simbolo_reversion,
    "BRK": _simbolo_breakout,
    "EXH": _simbolo_agotamiento,
    "MKT": _simbolo_mercado,
}


@pytest.fixture
def datos_dir(tmp_path):
    d = tmp_path / "datos"
    d.mkdir()
    for nombre, fn in SIMBOLOS.items():
        fn().to_parquet(d / f"{nombre}_15min.parquet")
    return d


_UNIVERSO_POR_CANDIDATO = {
    "A": ["MOM", "MKT"],
    "B": ["REV", "MKT"],
    "C": ["BRK", "MKT"],
    "D": ["EXH", "MKT"],
}

_KWARGS_COMUNES = dict(
    discovery_start=DISCOVERY_START,
    discovery_end=DISCOVERY_END,
    validation_end=VALIDATION_END,
    locked_end=LOCKED_END,
    costo_por_lado=0.001,
    min_senales_discovery=3,
    n_placebos=20,
    seed=0,
)


@pytest.mark.parametrize("candidato", ["A", "B", "C", "D"])
def test_correr_candidato_escribe_results_con_claves_esperadas(candidato, datos_dir, tmp_path):
    out = tmp_path / f"run_{candidato}"
    out.mkdir()
    r = orchestrator.correr_candidato(
        candidato, datos_dir, _UNIVERSO_POR_CANDIDATO[candidato], "MKT",
        run_dir=out, **_KWARGS_COMUNES,
    )
    guardado = json.loads((out / "results.json").read_text())

    for k in [
        "candidato", "variant_id_ganador", "parametros_ganador", "n_variantes_grid_total",
        "n_trials_dsr", "metricas_locked_ganadora", "metricas_bh_universo", "metricas_bh_spy",
        "metricas_cash", "dsr", "placebo", "desempeno_por_regimen_locked",
        "desempeno_por_regimen_discovery_validation", "n_operaciones_locked",
        "n_operaciones_independientes_locked", "exposicion_locked", "label", "motivo", "notes",
    ]:
        assert k in guardado, k

    assert guardado["candidato"] == candidato
    assert guardado["label"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}
    assert r["label"] == guardado["label"]
    tamanos = {"A": 81, "B": 54, "C": 48, "D": 36}
    assert guardado["n_variantes_grid_total"] == tamanos[candidato]
    assert guardado["n_trials_dsr"] == tamanos[candidato]


def test_correr_candidato_es_determinista(datos_dir, tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(); b.mkdir()
    orchestrator.correr_candidato("A", datos_dir, _UNIVERSO_POR_CANDIDATO["A"], "MKT", run_dir=a, **_KWARGS_COMUNES)
    orchestrator.correr_candidato("A", datos_dir, _UNIVERSO_POR_CANDIDATO["A"], "MKT", run_dir=b, **_KWARGS_COMUNES)
    assert (a / "results.json").read_text() == (b / "results.json").read_text()


def test_correr_candidato_sin_variante_sobreviviente(datos_dir, tmp_path):
    out = tmp_path / "run_sin_soporte"
    out.mkdir()
    kwargs = dict(_KWARGS_COMUNES)
    kwargs["min_senales_discovery"] = 1_000_000
    r = orchestrator.correr_candidato(
        "A", datos_dir, _UNIVERSO_POR_CANDIDATO["A"], "MKT", run_dir=out, **kwargs,
    )
    assert r["label"] == "INCONCLUSIVE"
    assert r["motivo"] == "ninguna_variante_pasa_el_filtro_de_soporte"
    assert r["variant_id_ganador"] is None


def test_correr_candidato_simbolo_sin_parquet_no_lanza_excepcion(datos_dir, tmp_path):
    out = tmp_path / "run_falta_simbolo"
    out.mkdir()
    r = orchestrator.correr_candidato(
        "A", datos_dir, ["MOM", "MKT", "NO_EXISTE"], "MKT", run_dir=out, **_KWARGS_COMUNES,
    )
    assert r["label"] in {"VALIDATED", "REJECTED", "INCONCLUSIVE"}
    assert any("NO_EXISTE" in str(n) for n in r["notes"].get("simbolos_omitidos", []))


def test_correr_candidato_invalido_lanza(datos_dir, tmp_path):
    out = tmp_path / "run_invalido"
    out.mkdir()
    with pytest.raises(ValueError):
        orchestrator.correr_candidato(
            "Z", datos_dir, ["MOM", "MKT"], "MKT", run_dir=out, **_KWARGS_COMUNES,
        )


def test_posiciones_variante_devuelve_historia_completa(datos_dir):
    parametros = {
        "ventana_momentum": 2, "umbral_momentum": 0.0015, "umbral_volumen": 0.0,
        "barras_de_tenencia": 2,
    }
    posiciones = orchestrator.posiciones_variante("A", datos_dir, ["MOM", "MKT"], parametros)
    assert set(posiciones.keys()) == {"MOM", "MKT"}
    for df in posiciones.values():
        assert {"posicion_aplicada", "ret_neto", "equity", "turnover", "costo_transaccion"} <= set(df.columns)
        assert len(df) == N
