import numpy as np
import pandas as pd
import pytest

from prl.portfolio_optimizers import cvar


def test_cvar_escenarios_caso_conocido_20_observaciones():
    # 20 valores, nivel=0.95 -> 1*(1-0.95)*20 = 1 observación en la cola.
    valores = np.array([(-0.10 + 0.01 * i) for i in range(20)])  # -0.10 .. 0.09
    resultado = cvar.cvar_escenarios(valores, nivel=0.95)
    assert resultado == pytest.approx(-0.10, abs=1e-9)


def test_cvar_escenarios_caso_conocido_100_observaciones():
    rng = np.random.default_rng(0)
    valores = rng.normal(0.0, 0.02, 100)
    resultado = cvar.cvar_escenarios(valores, nivel=0.95)
    peor_5 = np.sort(valores)[:5]
    assert resultado == pytest.approx(float(np.mean(peor_5)), abs=1e-9)
    assert resultado < 0


def test_cvar_escenarios_lanza_si_pocas_observaciones():
    valores = np.array([-0.01, 0.0, 0.01, 0.02, 0.03])  # 5 obs, nivel=0.95 necesita >=20
    with pytest.raises(ValueError):
        cvar.cvar_escenarios(valores, nivel=0.95)


def _retornos_dos_activos(n=400, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2015-01-01", periods=n, freq="B")
    # A: estable. B: misma media pero cola izquierda más pesada (t-student).
    a = rng.normal(0.0004, 0.006, n)
    b = 0.0004 + rng.standard_t(df=3, size=n) * 0.004
    return pd.DataFrame({"A": a, "B": b}, index=idx)


def _cvar_de_pesos(retornos: pd.DataFrame, w_a: float, nivel: float) -> float:
    serie_portafolio = (retornos["A"] * w_a + retornos["B"] * (1 - w_a)).to_numpy()
    n_cola = max(1, int(round(len(serie_portafolio) * (1 - nivel))))
    peor = np.sort(serie_portafolio)[:n_cola]
    return float(np.mean(peor))


def test_portafolio_min_cvar_coincide_con_busqueda_en_grilla_sin_restriccion_activa():
    retornos = _retornos_dos_activos(n=400, seed=1)
    media_a, media_b = retornos["A"].mean() * 252, retornos["B"].mean() * 252
    retorno_minimo = min(media_a, media_b) - 0.5  # muy bajo: no debe atar la solución

    mejor_cvar = -np.inf
    mejor_w = None
    for w_a in np.linspace(0.0, 1.0, 1001):
        c = _cvar_de_pesos(retornos, w_a, nivel=0.95)
        if c > mejor_cvar:
            mejor_cvar = c
            mejor_w = w_a

    resultado = cvar.portafolio_min_cvar(retornos, retorno_minimo=retorno_minimo, peso_maximo=1.0, nivel=0.95)
    assert resultado["pesos"]["A"] == pytest.approx(mejor_w, abs=3e-2)
    assert resultado["cvar"] == pytest.approx(mejor_cvar, rel=5e-2)
    assert sum(resultado["pesos"].values()) == pytest.approx(1.0, abs=1e-6)


def test_portafolio_min_cvar_restriccion_de_retorno_activa():
    retornos = _retornos_dos_activos(n=400, seed=2)
    media_a, media_b = retornos["A"].mean() * 252, retornos["B"].mean() * 252
    # Retorno mínimo fijado por ENCIMA de ambas medias individuales no sería
    # alcanzable; lo fijamos en un punto intermedio alto para forzar que la
    # restricción ate (si A y B tienen medias parecidas, usamos un valor
    # cercano al máximo de las dos).
    retorno_minimo = max(media_a, media_b) - 1e-4

    # Grilla restringida a los w factibles (retorno anualizado >= retorno_minimo).
    mejor_cvar = -np.inf
    mejor_w = None
    for w_a in np.linspace(0.0, 1.0, 2001):
        ret_anual = w_a * media_a + (1 - w_a) * media_b
        if ret_anual < retorno_minimo - 1e-6:
            continue
        c = _cvar_de_pesos(retornos, w_a, nivel=0.95)
        if c > mejor_cvar:
            mejor_cvar = c
            mejor_w = w_a

    resultado = cvar.portafolio_min_cvar(retornos, retorno_minimo=retorno_minimo, peso_maximo=1.0, nivel=0.95)
    ret_resultado = resultado["pesos"]["A"] * media_a + resultado["pesos"]["B"] * media_b
    assert ret_resultado >= retorno_minimo - 1e-3
    assert resultado["pesos"]["A"] == pytest.approx(mejor_w, abs=4e-2)


def test_portafolio_min_cvar_retorno_minimo_infactible_lanza():
    retornos = _retornos_dos_activos(n=200, seed=3)
    media_a, media_b = retornos["A"].mean() * 252, retornos["B"].mean() * 252
    retorno_imposible = max(media_a, media_b) + 1.0  # muy por encima de lo alcanzable
    with pytest.raises(ValueError):
        cvar.portafolio_min_cvar(retornos, retorno_minimo=retorno_imposible, peso_maximo=1.0, nivel=0.95)


def test_portafolio_min_cvar_respeta_peso_maximo():
    retornos = _retornos_dos_activos(n=300, seed=4)
    media_a, media_b = retornos["A"].mean() * 252, retornos["B"].mean() * 252
    retorno_minimo = min(media_a, media_b) - 0.5
    resultado = cvar.portafolio_min_cvar(retornos, retorno_minimo=retorno_minimo, peso_maximo=0.6, nivel=0.95)
    assert resultado["pesos"]["A"] <= 0.6 + 1e-6
    assert resultado["pesos"]["B"] <= 0.6 + 1e-6
    assert sum(resultado["pesos"].values()) == pytest.approx(1.0, abs=1e-6)
