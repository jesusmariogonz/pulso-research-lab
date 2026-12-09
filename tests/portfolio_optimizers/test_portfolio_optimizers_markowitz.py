import numpy as np
import pandas as pd
import pytest

from prl.portfolio_optimizers import markowitz


def _retornos_dos_activos(n=500, seed=0):
    rng = np.random.default_rng(seed)
    # Diseñados para dar, anualizado (x252): mu_A=0.10, mu_B=0.05,
    # var_A=0.01, var_B=0.0025, covarianza=0 (no correlacionados).
    diario_mu_a = 0.10 / 252
    diario_mu_b = 0.05 / 252
    diario_sd_a = np.sqrt(0.01 / 252)
    diario_sd_b = np.sqrt(0.0025 / 252)
    a = rng.normal(diario_mu_a, diario_sd_a, n)
    b = rng.normal(diario_mu_b, diario_sd_b, n)
    idx = pd.date_range("2015-01-01", periods=n, freq="B")
    return pd.DataFrame({"A": a, "B": b}, index=idx)


def test_retornos_esperados_anualizado():
    rng = np.random.default_rng(1)
    n = 2000
    r = 0.0004
    df = pd.DataFrame(
        {"A": np.full(n, r), "B": np.zeros(n)},
        index=pd.date_range("2010-01-01", periods=n, freq="B"),
    )
    mu = markowitz.retornos_esperados(df)
    assert mu["A"] == pytest.approx(r * 252, abs=1e-9)
    assert mu["B"] == pytest.approx(0.0, abs=1e-9)


def test_matriz_covarianza_anualizada_diagonal_y_no_correlacionados():
    df = _retornos_dos_activos(n=5000, seed=2)
    cov = markowitz.matriz_covarianza(df)
    assert cov.loc["A", "A"] == pytest.approx(0.01, rel=0.15)
    assert cov.loc["B", "B"] == pytest.approx(0.0025, rel=0.15)
    assert cov.loc["A", "B"] == pytest.approx(0.0, abs=5e-3)
    assert cov.loc["A", "B"] == pytest.approx(cov.loc["B", "A"])


def _mu_cov_exactos():
    mu = pd.Series({"A": 0.10, "B": 0.05})
    cov = pd.DataFrame({"A": [0.01, 0.0], "B": [0.0, 0.0025]}, index=["A", "B"])
    return mu, cov


def test_frontera_eficiente_dos_activos_formula_exacta():
    mu, cov = _mu_cov_exactos()
    puntos = markowitz.frontera_eficiente(mu, cov, n_puntos=5, peso_maximo=1.0)
    assert len(puntos) == 5

    objetivos = sorted(p["retorno_objetivo"] for p in puntos)
    assert objetivos[0] == pytest.approx(0.06, abs=1e-3)  # min-var-global
    assert objetivos[-1] == pytest.approx(0.10, abs=1e-3)  # max retorno individual

    for p in puntos:
        r_t = p["retorno_objetivo"]
        w_a_esperado = (r_t - 0.05) / 0.05
        assert p["pesos"]["A"] == pytest.approx(w_a_esperado, abs=5e-3)
        assert p["pesos"]["B"] == pytest.approx(1 - w_a_esperado, abs=5e-3)
        vol_esperada = np.sqrt(w_a_esperado**2 * 0.01 + (1 - w_a_esperado) ** 2 * 0.0025)
        assert p["volatilidad"] == pytest.approx(vol_esperada, abs=5e-3)
        assert p["pesos"]["A"] + p["pesos"]["B"] == pytest.approx(1.0, abs=1e-6)


def test_frontera_eficiente_omite_puntos_infactibles_bajo_peso_maximo():
    mu, cov = _mu_cov_exactos()
    # peso_maximo=0.5 limita el retorno máximo alcanzable a 0.5*0.10+0.5*0.05=0.075,
    # por debajo del retorno individual máximo (0.10) que se usa como límite superior
    # del rango de retornos objetivo -> debe omitir puntos > 0.075 en vez de fallar.
    puntos = markowitz.frontera_eficiente(mu, cov, n_puntos=10, peso_maximo=0.5)
    assert len(puntos) < 10
    assert len(puntos) > 0
    for p in puntos:
        assert p["pesos"]["A"] <= 0.5 + 1e-6
        assert p["pesos"]["B"] <= 0.5 + 1e-6
        assert p["retorno_objetivo"] <= 0.075 + 1e-3


def test_frontera_eficiente_valida_activos_consistentes():
    mu = pd.Series({"A": 0.1, "B": 0.05})
    cov_mal = pd.DataFrame({"A": [0.01, 0.0], "C": [0.0, 0.0025]}, index=["A", "C"])
    with pytest.raises(ValueError):
        markowitz.frontera_eficiente(mu, cov_mal)


def test_frontera_eficiente_valida_cov_cuadrada():
    mu = pd.Series({"A": 0.1, "B": 0.05})
    cov_no_cuadrada = pd.DataFrame({"A": [0.01, 0.0, 0.0]}, index=["A", "B", "C"])
    with pytest.raises(ValueError):
        markowitz.frontera_eficiente(mu, cov_no_cuadrada)


def test_portafolio_tangente_coincide_con_busqueda_en_grilla():
    mu, cov = _mu_cov_exactos()

    mejor_sharpe = -np.inf
    mejor_w = None
    for w_a in np.linspace(0.0, 1.0, 20001):
        w_b = 1 - w_a
        ret = w_a * 0.10 + w_b * 0.05
        vol = np.sqrt(w_a**2 * 0.01 + w_b**2 * 0.0025)
        sharpe = ret / vol if vol > 0 else -np.inf
        if sharpe > mejor_sharpe:
            mejor_sharpe = sharpe
            mejor_w = w_a

    resultado = markowitz.portafolio_tangente(mu, cov, peso_maximo=1.0)
    assert resultado["pesos"]["A"] == pytest.approx(mejor_w, abs=2e-2)
    assert resultado["sharpe"] == pytest.approx(mejor_sharpe, rel=1e-2)
    assert resultado["pesos"]["A"] + resultado["pesos"]["B"] == pytest.approx(1.0, abs=1e-6)
    assert resultado["pesos"]["A"] <= 1.0 + 1e-6
    assert resultado["pesos"]["B"] >= -1e-6


def test_portafolio_tangente_respeta_peso_maximo():
    mu, cov = _mu_cov_exactos()
    resultado = markowitz.portafolio_tangente(mu, cov, peso_maximo=0.6)
    assert resultado["pesos"]["A"] <= 0.6 + 1e-6
    assert resultado["pesos"]["B"] <= 0.6 + 1e-6
    assert resultado["pesos"]["A"] + resultado["pesos"]["B"] == pytest.approx(1.0, abs=1e-6)


def test_portafolio_tangente_valida_activos_consistentes():
    mu = pd.Series({"A": 0.1, "B": 0.05})
    cov_mal = pd.DataFrame({"A": [0.01, 0.0], "C": [0.0, 0.0025]}, index=["A", "C"])
    with pytest.raises(ValueError):
        markowitz.portafolio_tangente(mu, cov_mal)
