import numpy as np
import pandas as pd
import pytest

from prl.intl_factors import orchestrator


def _escribir_jkp(path, region, fechas, valores, direction_col=False):
    df = pd.DataFrame(
        {
            "location": [region] * len(fechas),
            "name": ["x"] * len(fechas),
            "freq": ["monthly"] * len(fechas),
            "weighting": ["ew"] * len(fechas),
            "n_countries": [10] * len(fechas),
            "date": fechas,
            "ret": valores,
        }
    )
    if direction_col:
        df["direction"] = 1
    df.to_parquet(path, index=False)


def _escribir_benchmark(path, fechas_diarias, precios):
    df = pd.DataFrame(
        {
            "open": precios,
            "high": precios,
            "low": precios,
            "close": precios,
            "adj_close": precios,
            "volume": [1000] * len(precios),
        },
        index=pd.DatetimeIndex(fechas_diarias, name="date"),
    )
    df.to_parquet(path)


@pytest.fixture
def entorno_sintetico(tmp_path, monkeypatch):
    dir_jkp = tmp_path / "raw_jkp_exp026"
    dir_placebo = dir_jkp / "placebo_pool"
    dir_bench = tmp_path / "raw"
    dir_jkp.mkdir()
    dir_placebo.mkdir()
    dir_bench.mkdir()

    # 24 meses sintéticos, discovery=12, validation=6, locked=6.
    fechas = pd.date_range("2020-01-31", periods=24, freq="ME")

    rng = np.random.default_rng(0)
    # Valores en decimal (como JKP real, no puntos porcentuales).
    # momentum: sin señal real (ruido). quality: señal fuerte y positiva
    # en validation Y locked (debe ganar). value: señal fuerte solo en
    # discovery (no debe ganar, porque la selección es solo en validation).
    momentum = rng.normal(0.0, 0.02, size=24)
    quality = np.concatenate([rng.normal(0.0, 0.02, 12), rng.normal(0.05, 0.003, 12)])
    value = np.concatenate([rng.normal(0.05, 0.003, 12), rng.normal(0.0, 0.02, 12)])

    _escribir_jkp(dir_jkp / "momentum.parquet", "world_ex_us", fechas, momentum)
    _escribir_jkp(dir_jkp / "qmj.parquet", "world_ex_us", fechas, quality, direction_col=True)
    _escribir_jkp(dir_jkp / "be_me.parquet", "world_ex_us", fechas, value, direction_col=True)

    for factor in orchestrator.grid.POOL_PLACEBO:
        _escribir_jkp(
            dir_placebo / f"{factor}.parquet",
            "world_ex_us",
            fechas,
            rng.normal(0.0, 1.0, 24),
        )

    fechas_diarias = pd.date_range("2019-12-31", periods=24 * 22, freq="B")
    precios = 100.0 * np.cumprod(1.0 + rng.normal(0.0002, 0.01, len(fechas_diarias)))
    _escribir_benchmark(dir_bench / "EFA.parquet", fechas_diarias, precios)

    monkeypatch.setattr(orchestrator, "DIR_JKP", dir_jkp)
    monkeypatch.setattr(orchestrator, "DIR_PLACEBO", dir_placebo)
    monkeypatch.setattr(orchestrator, "DIR_BENCHMARK", dir_bench)

    return fechas


def test_run_familia_selecciona_ganadora_por_validation_no_por_discovery(entorno_sintetico):
    fechas = entorno_sintetico
    resultado = orchestrator.run_familia(
        region="world_ex_us",
        discovery_fin=fechas[11].strftime("%Y-%m-%d"),
        validation_fin=fechas[17].strftime("%Y-%m-%d"),
    )
    # "quality" tiene la señal fuerte en validation -> debe ganar,
    # no "value" (que solo tenía señal fuerte en discovery, fuera de alcance
    # de la selección).
    assert resultado["variante_ganadora"] == "quality"
    assert set(resultado["sharpe_validation_por_variante"].keys()) == {
        "momentum",
        "quality",
        "value",
    }


def test_run_familia_guarda_array_completo_de_sharpes(entorno_sintetico):
    fechas = entorno_sintetico
    resultado = orchestrator.run_familia(
        region="world_ex_us",
        discovery_fin=fechas[11].strftime("%Y-%m-%d"),
        validation_fin=fechas[17].strftime("%Y-%m-%d"),
    )
    svp = resultado["sharpe_validation_por_variante"]
    assert len(svp) == 3
    assert all(isinstance(v, float) for v in svp.values())


def test_run_familia_etiqueta_es_tupla_valida(entorno_sintetico):
    fechas = entorno_sintetico
    resultado = orchestrator.run_familia(
        region="world_ex_us",
        discovery_fin=fechas[11].strftime("%Y-%m-%d"),
        validation_fin=fechas[17].strftime("%Y-%m-%d"),
    )
    assert resultado["etiqueta"][0] in ("VALIDATED", "REJECTED", "INCONCLUSIVE")
    assert resultado["benchmark_symbol"] == "EFA"
    assert resultado["n_trials_dsr"] == 6


def test_run_familia_region_invalida_error(entorno_sintetico):
    fechas = entorno_sintetico
    with pytest.raises(KeyError):
        orchestrator.run_familia(
            region="marte",
            discovery_fin=fechas[11].strftime("%Y-%m-%d"),
            validation_fin=fechas[17].strftime("%Y-%m-%d"),
        )
