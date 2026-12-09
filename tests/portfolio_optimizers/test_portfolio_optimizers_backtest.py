import numpy as np
import pandas as pd
import pytest

from prl.portfolio_optimizers import backtest


def _precios_constantes(fecha_ini="2020-01-01", fecha_fin="2020-04-30", precio_a=100.0, precio_b=50.0):
    idx = pd.bdate_range(fecha_ini, fecha_fin)
    return pd.DataFrame({"A": precio_a, "B": precio_b}, index=idx)


def _optimizador_fijo(pesos: dict):
    def fn(ventana_retornos: pd.DataFrame) -> dict:
        return {"pesos": dict(pesos)}
    return fn


def _equity_en(df: pd.DataFrame, fecha) -> float:
    fila = df[df["date"] == pd.Timestamp(fecha)]
    assert len(fila) == 1, f"se esperaba exactamente una fila para {fecha}, hay {len(fila)}"
    return float(fila["equity"].iloc[0])


def test_rebalanceo_mensual_precios_constantes_valores_exactos():
    precios = _precios_constantes()
    optimizador = _optimizador_fijo({"A": 0.6, "B": 0.4})

    curva = backtest.rebalanceo_mensual(
        precios,
        optimizador,
        fecha_inicio=pd.Timestamp("2020-02-03"),
        fecha_fin=pd.Timestamp("2020-03-31"),
        ventana_meses=1,
        capital_inicial=100_000.0,
        friccion_por_lado=0.001,
    )

    assert list(curva.columns)[:2] == ["date", "equity"] or set(["date", "equity"]).issubset(curva.columns)

    # Rebalanceo 1 (entrada desde cash puro, 2020-02-03):
    # target A=60000, B=40000; fricción = 0.001*(60000+40000) = 100.
    equity_1 = _equity_en(curva, "2020-02-03")
    assert equity_1 == pytest.approx(99_900.0, abs=1e-6)

    # Entre rebalanceos, precios constantes -> equity constante.
    equity_entre = _equity_en(curva, "2020-02-10")
    assert equity_entre == pytest.approx(99_900.0, abs=1e-6)

    # Rebalanceo 2 (último día hábil de febrero 2020 = 2020-02-28):
    # equity_pre=99900; target A=59940, B=39960; current A=60000,B=40000;
    # delta A=-60, delta B=-40; fricción=0.001*(60+40)=0.1 -> equity=99899.9
    equity_2 = _equity_en(curva, "2020-02-28")
    assert equity_2 == pytest.approx(99_899.9, abs=1e-4)

    # Rebalanceo 3 (último día hábil de marzo 2020 = 2020-03-31 = fecha_fin):
    # equity_pre=99899.9; target A=59939.94,B=39959.96; current A=59940,B=39960;
    # delta A=-0.06, delta B=-0.04; fricción=0.0001 -> equity=99899.8999
    equity_3 = _equity_en(curva, "2020-03-31")
    assert equity_3 == pytest.approx(99_899.8999, abs=1e-3)


def test_rebalanceo_mensual_sin_friccion_coincide_con_valor_ponderado():
    idx = pd.bdate_range("2020-01-01", "2020-03-31")
    rng = np.random.default_rng(0)
    precios = pd.DataFrame(
        {
            "A": 100.0 * np.cumprod(1 + rng.normal(0.0003, 0.005, len(idx))),
            "B": 50.0 * np.cumprod(1 + rng.normal(0.0001, 0.003, len(idx))),
        },
        index=idx,
    )
    optimizador = _optimizador_fijo({"A": 0.5, "B": 0.5})

    curva = backtest.rebalanceo_mensual(
        precios, optimizador,
        fecha_inicio=pd.Timestamp("2020-02-03"), fecha_fin=pd.Timestamp("2020-02-03"),
        ventana_meses=1, capital_inicial=100_000.0, friccion_por_lado=0.0,
    )
    equity_1 = _equity_en(curva, "2020-02-03")
    # Sin fricción, el primer rebalanceo desde cash puro invierte el 100%.
    assert equity_1 == pytest.approx(100_000.0, abs=1e-6)


def test_rebalanceo_mensual_llama_optimizador_sin_mirar_al_futuro():
    precios = _precios_constantes("2020-01-01", "2020-04-30")
    llamadas = []

    def optimizador_espia(ventana_retornos):
        llamadas.append((ventana_retornos.index.min(), ventana_retornos.index.max()))
        return {"pesos": {"A": 0.5, "B": 0.5}}

    backtest.rebalanceo_mensual(
        precios, optimizador_espia,
        fecha_inicio=pd.Timestamp("2020-02-03"), fecha_fin=pd.Timestamp("2020-03-31"),
        ventana_meses=1, capital_inicial=100_000.0, friccion_por_lado=0.001,
    )

    assert len(llamadas) == 3  # 2020-02-03, 2020-02-28, 2020-03-31
    fechas_rebalanceo = [pd.Timestamp("2020-02-03"), pd.Timestamp("2020-02-28"), pd.Timestamp("2020-03-31")]
    for (min_fecha, max_fecha), fecha_r in zip(llamadas, fechas_rebalanceo):
        assert max_fecha < fecha_r, "la ventana no puede incluir el día del rebalanceo ni posteriores"


def test_rebalanceo_mensual_lanza_si_falta_historia():
    precios = _precios_constantes("2020-01-01", "2020-04-30")
    optimizador = _optimizador_fijo({"A": 0.5, "B": 0.5})
    with pytest.raises(ValueError):
        backtest.rebalanceo_mensual(
            precios, optimizador,
            fecha_inicio=pd.Timestamp("2020-02-03"), fecha_fin=pd.Timestamp("2020-03-31"),
            ventana_meses=36, capital_inicial=100_000.0, friccion_por_lado=0.001,
        )
