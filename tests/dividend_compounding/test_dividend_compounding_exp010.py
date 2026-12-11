import json

import numpy as np
import pandas as pd
import pytest

from prl.dividend_compounding import exp010


def _dividendos_consistentes(symbols, inicio_anio=2010, fin_anio=2026):
    out = {}
    for i, s in enumerate(symbols):
        pagos = {f"{y}-06-01": 1.0 * (1.03 ** (y - inicio_anio)) for y in range(inicio_anio, fin_anio)}
        out[s] = pd.DataFrame(
            {"ex_date": pd.to_datetime(list(pagos.keys())), "monto": list(pagos.values())}
        ).sort_values("ex_date").reset_index(drop=True)
    return out


def test_cobertura_real_dividendos_devuelve_fraccion_por_anio():
    symbols = [f"S{i}" for i in range(10)]
    dividendos = _dividendos_consistentes(symbols, 2010, 2020)
    cobertura = exp010.cobertura_real_dividendos(dividendos, symbols)
    assert isinstance(cobertura, dict)
    assert all(0.0 <= v <= 1.0 for v in cobertura.values())
    # Para 2010 (sin 5 años previos) la cobertura elegible debe ser 0.
    assert cobertura.get(2010, 0.0) == pytest.approx(0.0)
    # Para 2016+ (ya hay 5 años de historia) debe ser 1.0 (todos pagan igual).
    assert cobertura.get(2016, 0.0) == pytest.approx(1.0)


def test_run_smoke_end_to_end_sobre_universo_pequeno_sintetico(tmp_path, monkeypatch):
    symbols = [f"S{i}" for i in range(15)]
    idx = pd.bdate_range("2010-01-01", periods=4500)  # ~17.9 años, cubre hasta ~2027
    rng = np.random.default_rng(0)
    precios = pd.DataFrame(
        {s: 50.0 + np.cumsum(rng.normal(0.0002, 0.01, len(idx))) for s in symbols}, index=idx
    )
    dividendos = _dividendos_consistentes(symbols, 2010, 2028)
    benchmarks_adj_close = {
        bm: pd.Series(50.0 + np.cumsum(rng.normal(0.0002, 0.008, len(idx))), index=idx)
        for bm in ("SPY", "VOO", "VIG", "SCHD", "DGRO")
    }

    resultado = exp010.run(
        universo=symbols,
        precios=precios,
        dividendos=dividendos,
        benchmarks_adj_close=benchmarks_adj_close,
        fecha_inicio=idx[0],
        fecha_discovery_fin=pd.Timestamp("2016-12-31"),
        fecha_validation_fin=pd.Timestamp("2020-12-31"),
        fecha_fin=idx[-1],
        n_holdings=5,
        run_dir=tmp_path,
    )

    assert resultado["etiqueta"] in ("VALIDATED", "REJECTED", "INCONCLUSIVE")
    assert "variante_ganadora" in resultado
    assert "metricas_locked_test" in resultado
    assert len(resultado["variantes_discovery"]) <= 48

    archivos = list(tmp_path.rglob("results.json"))
    assert len(archivos) == 1
    with open(archivos[0]) as f:
        guardado = json.load(f)
    assert guardado["etiqueta"] == resultado["etiqueta"]
