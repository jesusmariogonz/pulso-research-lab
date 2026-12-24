import numpy as np
import pandas as pd

from prl.quality_value_openap import evaluation, grid
from prl.quality_value_openap.orchestrator import run


def _predictores_parquet(tmp_path, fechas):
    rng = np.random.default_rng(7)
    n = len(fechas)
    cols = {
        "BM": rng.normal(0.6, 3.0, n),
        "GP": rng.normal(0.4, 2.5, n),
        "PS": rng.normal(0.7, 5.0, n),
        "AssetGrowth": rng.normal(0.5, 3.0, n),
        "Other1": rng.normal(0.1, 2.0, n),
        "Other2": rng.normal(-0.1, 2.0, n),
        "Other3": rng.normal(0.2, 2.0, n),
        "Other4": rng.normal(0.0, 2.0, n),
        "Other5": rng.normal(0.3, 2.0, n),
    }
    df = pd.DataFrame(cols)
    df.insert(0, "date", fechas)
    ruta = tmp_path / "predictor_ls_returns.parquet"
    df.to_parquet(ruta, index=False)
    return ruta


def _spy_parquet(tmp_path, fecha_inicio, fecha_fin):
    idx = pd.bdate_range(fecha_inicio, fecha_fin)
    rng = np.random.default_rng(11)
    retornos_diarios = rng.normal(0.0003, 0.01, len(idx))
    precio = 100.0 * np.cumprod(1 + retornos_diarios)
    df = pd.DataFrame(
        {
            "open": precio,
            "high": precio * 1.001,
            "low": precio * 0.999,
            "close": precio,
            "adj_close": precio,
            "volume": np.full(len(idx), 1_000_000),
        },
        index=idx,
    )
    df.index.name = "date"
    ruta = tmp_path / "SPY.parquet"
    df.to_parquet(ruta)
    return ruta


def test_run_estructura_y_seleccion_de_ganador_consistente(tmp_path):
    fechas = pd.date_range("2000-01-31", "2009-12-31", freq="ME")
    ruta_predictores = _predictores_parquet(tmp_path, fechas)
    ruta_spy = _spy_parquet(tmp_path, "2000-01-01", "2009-12-31")

    ventana_inicio = "2000-01-31"
    ventana_fin = "2009-12-31"
    discovery_fin = "2006-12-31"
    validation_fin = "2008-12-31"

    out = run(
        ruta_predictores=ruta_predictores,
        ruta_spy=ruta_spy,
        ventana_inicio=ventana_inicio,
        ventana_fin=ventana_fin,
        discovery_fin=discovery_fin,
        validation_fin=validation_fin,
    )

    # --- estructura minima ---
    assert out["variante_ganadora"] in grid.GRID
    assert set(out["sharpe_validation"].keys()) == set(grid.GRID.keys())
    for clave in ("cagr", "sharpe", "sortino", "calmar", "dsr"):
        assert clave in out
    assert "cagr" in out["benchmarks"]["spy"] and "sharpe" in out["benchmarks"]["spy"]
    assert "cagr" in out["benchmarks"]["cash"] and "sharpe" in out["benchmarks"]["cash"]
    assert out["benchmarks"]["cash"]["cagr"] == 0.0
    assert out["etiqueta"][0] in ("VALIDATED", "REJECTED", "INCONCLUSIVE")
    for rango in ("discovery_range", "validation_range", "locked_test_range"):
        assert len(out[rango]) == 2

    # --- recomputo independiente: el ganador debe ser el de mayor Sharpe en validation ---
    df_pred = pd.read_parquet(ruta_predictores).set_index("date")
    df_neto = grid.convertir_a_decimal_neto(df_pred, grid.PREDICTORES_GRID)
    df_variantes = grid.construir_variantes(df_neto)

    validation = df_variantes.loc[
        (df_variantes.index > discovery_fin) & (df_variantes.index <= validation_fin)
    ]
    sharpes = {v: evaluation.sharpe_anualizado(validation[v]) for v in grid.GRID}
    ganadora_esperada = max(sharpes, key=sharpes.get)

    assert out["variante_ganadora"] == ganadora_esperada
    for v, s in sharpes.items():
        assert out["sharpe_validation"][v] == s

    # --- metricas de la ganadora en locked-test recomputadas igual ---
    locked = df_variantes.loc[df_variantes.index > validation_fin]
    ret_ganador = locked[ganadora_esperada]
    assert out["cagr"] == evaluation.cagr(ret_ganador)
    assert out["sharpe"] == evaluation.sharpe_anualizado(ret_ganador)
    assert out["dsr"] == evaluation.dsr_variante(ret_ganador, n_trials=grid.N_TRIALS)
