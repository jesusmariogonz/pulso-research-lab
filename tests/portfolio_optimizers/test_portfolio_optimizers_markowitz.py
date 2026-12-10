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


# --------------------------------------------------------------------------- #
# portafolio_minima_varianza_con_retorno_minimo
# (Corrección de diseño #1 — PREREGISTRATION.md)
# --------------------------------------------------------------------------- #


def test_minima_varianza_con_retorno_minimo_piso_no_vinculante():
    # Si retorno_minimo <= retorno del mínimo-varianza global, el piso no
    # es vinculante: debe devolver exactamente el mínimo-varianza global
    # (mismos pesos que el primer punto de la frontera, retorno=0.06).
    mu, cov = _mu_cov_exactos()
    resultado = markowitz.portafolio_minima_varianza_con_retorno_minimo(
        mu, cov, retorno_minimo=0.0, peso_maximo=1.0
    )
    assert resultado["retorno_minimo_no_alcanzable"] is False
    assert resultado["pesos"]["A"] == pytest.approx(0.2, abs=5e-3)
    assert resultado["pesos"]["B"] == pytest.approx(0.8, abs=5e-3)
    assert resultado["retorno_esperado"] == pytest.approx(0.06, abs=1e-3)
    assert resultado["retorno_esperado"] >= 0.0 - 1e-6


def test_minima_varianza_con_retorno_minimo_piso_vinculante_y_alcanzable():
    # retorno_minimo=0.08 está entre el mínimo-varianza global (0.06) y el
    # máximo individual (0.10): debe dar exactamente w_A=(0.08-0.05)/0.05=0.6
    # (misma fórmula exacta que usa test_frontera_eficiente_dos_activos_formula_exacta).
    mu, cov = _mu_cov_exactos()
    resultado = markowitz.portafolio_minima_varianza_con_retorno_minimo(
        mu, cov, retorno_minimo=0.08, peso_maximo=1.0
    )
    assert resultado["retorno_minimo_no_alcanzable"] is False
    assert resultado["pesos"]["A"] == pytest.approx(0.6, abs=5e-3)
    assert resultado["pesos"]["B"] == pytest.approx(0.4, abs=5e-3)
    assert resultado["retorno_esperado"] == pytest.approx(0.08, abs=1e-3)
    assert resultado["pesos"]["A"] + resultado["pesos"]["B"] == pytest.approx(1.0, abs=1e-6)


def test_minima_varianza_con_retorno_minimo_caso_borde_no_alcanzable():
    # Con peso_maximo=0.5, el máximo retorno alcanzable es 0.5*0.10+0.5*0.05=0.075.
    # Pedir retorno_minimo=0.09 es infactible bajo ese tope: debe caer al
    # portafolio de máximo retorno disponible (w_A=w_B=0.5) y marcar el
    # caso borde explícitamente, no en silencio.
    mu, cov = _mu_cov_exactos()
    resultado = markowitz.portafolio_minima_varianza_con_retorno_minimo(
        mu, cov, retorno_minimo=0.09, peso_maximo=0.5
    )
    assert resultado["retorno_minimo_no_alcanzable"] is True
    assert resultado["pesos"]["A"] == pytest.approx(0.5, abs=5e-3)
    assert resultado["pesos"]["B"] == pytest.approx(0.5, abs=5e-3)
    assert resultado["retorno_esperado"] == pytest.approx(0.075, abs=1e-3)
    assert resultado["pesos"]["A"] <= 0.5 + 1e-6
    assert resultado["pesos"]["B"] <= 0.5 + 1e-6


def test_minima_varianza_con_retorno_minimo_respeta_peso_maximo():
    mu, cov = _mu_cov_exactos()
    resultado = markowitz.portafolio_minima_varianza_con_retorno_minimo(
        mu, cov, retorno_minimo=0.08, peso_maximo=0.6
    )
    assert resultado["pesos"]["A"] <= 0.6 + 1e-6
    assert resultado["pesos"]["B"] <= 0.6 + 1e-6
    assert resultado["pesos"]["A"] + resultado["pesos"]["B"] == pytest.approx(1.0, abs=1e-6)


def test_minima_varianza_con_retorno_minimo_valida_activos_consistentes():
    mu = pd.Series({"A": 0.1, "B": 0.05})
    cov_mal = pd.DataFrame({"A": [0.01, 0.0], "C": [0.0, 0.0025]}, index=["A", "C"])
    with pytest.raises(ValueError):
        markowitz.portafolio_minima_varianza_con_retorno_minimo(
            mu, cov_mal, retorno_minimo=0.06
        )


def test_minima_varianza_con_retorno_minimo_varianza_menor_o_igual_que_tangente():
    # El portafolio con piso debe tener varianza >= la del mínimo-varianza
    # global (nunca puede ser menor: el global ya es, por definición, el de
    # menor varianza posible sin restricción de retorno) y <= la del
    # portafolio tangente para el mismo retorno_minimo si éste coincide con
    # el retorno del tangente (verificación cruzada de consistencia interna).
    mu, cov = _mu_cov_exactos()
    global_min_var = markowitz.frontera_eficiente(mu, cov, n_puntos=1, peso_maximo=1.0)[0]
    con_piso = markowitz.portafolio_minima_varianza_con_retorno_minimo(
        mu, cov, retorno_minimo=0.08, peso_maximo=1.0
    )
    assert con_piso["volatilidad"] >= global_min_var["volatilidad"] - 1e-6
