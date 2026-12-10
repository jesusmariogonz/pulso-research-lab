import numpy as np
import pandas as pd
import pytest

from prl.growth_max.evaluation import bootstrap_bloques_retornos
from prl.portfolio_optimizers import monte_carlo


def _retornos_aleatorios(n=400, cols=("A", "B", "C"), seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2015-01-01", periods=n, freq="B")
    return pd.DataFrame({c: rng.normal(0.0003, 0.01, n) for c in cols}, index=idx)


def test_generar_escenarios_forma_y_coincide_con_bootstrap_bloques_retornos():
    retornos = _retornos_aleatorios(n=400)
    escenarios = monte_carlo.generar_escenarios(
        retornos, n_escenarios=20, horizonte_dias=60, tamano_bloque=15, seed=5
    )
    assert escenarios.shape == (20, 60, 3)

    esperado_completo = bootstrap_bloques_retornos(retornos, tamano_bloque=15, n_replicas=20, seed=5)
    assert np.allclose(escenarios, esperado_completo[:, :60, :])


def test_generar_escenarios_determinista_con_misma_semilla():
    retornos = _retornos_aleatorios(n=300)
    a = monte_carlo.generar_escenarios(retornos, n_escenarios=10, horizonte_dias=50, tamano_bloque=10, seed=1)
    b = monte_carlo.generar_escenarios(retornos, n_escenarios=10, horizonte_dias=50, tamano_bloque=10, seed=1)
    assert np.array_equal(a, b)


def test_generar_escenarios_horizonte_mayor_que_datos_lanza():
    retornos = _retornos_aleatorios(n=100)
    with pytest.raises(ValueError):
        monte_carlo.generar_escenarios(retornos, n_escenarios=5, horizonte_dias=200, tamano_bloque=10, seed=0)


def _escenarios_dos_activos_no_correlacionados(n_escenarios, n_dias, var_a, var_b, seed):
    rng = np.random.default_rng(seed)
    sd_a, sd_b = np.sqrt(var_a / 252), np.sqrt(var_b / 252)
    a = rng.normal(0.0, sd_a, (n_escenarios, n_dias))
    b = rng.normal(0.0, sd_b, (n_escenarios, n_dias))
    return np.stack([a, b], axis=-1)


def test_pesos_minima_varianza_por_escenario_caso_conocido():
    # var_A=0.01, var_B=0.0025, sin correlación -> min-var-global w_A = var_B/(var_A+var_B) = 0.2
    escenarios = _escenarios_dos_activos_no_correlacionados(
        n_escenarios=8, n_dias=3000, var_a=0.01, var_b=0.0025, seed=3
    )
    pesos = monte_carlo.pesos_minima_varianza_por_escenario(escenarios, ["A", "B"], peso_maximo=1.0)
    assert pesos.shape == (8, 2)
    for fila in pesos:
        assert fila.sum() == pytest.approx(1.0, abs=1e-3)
        assert fila[0] == pytest.approx(0.2, abs=0.05)
        assert fila[1] == pytest.approx(0.8, abs=0.05)


def test_pesos_minima_varianza_por_escenario_respeta_peso_maximo():
    # Con 2 activos, peso_maximo debe ser >= 0.5 para que sumar 1.0 sea
    # factible (cada peso acotado). 0.6 es factible y además ata la
    # solución sin restricción (0.2/0.8): el tope de 0.6 en B obliga a
    # repartir distinto.
    escenarios = _escenarios_dos_activos_no_correlacionados(
        n_escenarios=5, n_dias=2000, var_a=0.01, var_b=0.0025, seed=4
    )
    pesos = monte_carlo.pesos_minima_varianza_por_escenario(escenarios, ["A", "B"], peso_maximo=0.6)
    assert np.all(pesos <= 0.6 + 1e-6)
    assert np.all(pesos >= -1e-6)
    for fila in pesos:
        assert fila.sum() == pytest.approx(1.0, abs=1e-3)


def test_pesos_monte_carlo_sin_variabilidad_da_desviacion_cero():
    base = _escenarios_dos_activos_no_correlacionados(
        n_escenarios=1, n_dias=3000, var_a=0.01, var_b=0.0025, seed=6
    )
    escenarios = np.repeat(base, 30, axis=0)  # 30 escenarios IDÉNTICOS
    resultado = monte_carlo.pesos_monte_carlo(escenarios, ["A", "B"], peso_maximo=1.0)

    assert resultado["desviacion_por_activo"]["A"] == pytest.approx(0.0, abs=1e-6)
    assert resultado["desviacion_por_activo"]["B"] == pytest.approx(0.0, abs=1e-6)
    assert resultado["pesos"]["A"] == pytest.approx(0.2, abs=0.05)
    assert sum(resultado["pesos"].values()) == pytest.approx(1.0, abs=1e-6)
    assert resultado["n_escenarios_equal_weight_fallback"] >= 0


def test_pesos_minima_varianza_por_escenario_sin_piso_comportamiento_identico():
    # Sin mu_anual/retorno_minimo, el comportamiento debe ser exactamente
    # el mismo caso conocido que antes de la corrección (mínima varianza
    # sin restricción de retorno): w_A=var_B/(var_A+var_B)=0.2.
    escenarios = _escenarios_dos_activos_no_correlacionados(
        n_escenarios=8, n_dias=3000, var_a=0.01, var_b=0.0025, seed=3
    )
    pesos = monte_carlo.pesos_minima_varianza_por_escenario(escenarios, ["A", "B"], peso_maximo=1.0)
    assert pesos.shape == (8, 2)
    for fila in pesos:
        assert fila.sum() == pytest.approx(1.0, abs=1e-3)
        assert fila[0] == pytest.approx(0.2, abs=0.05)
        assert fila[1] == pytest.approx(0.8, abs=0.05)


def test_pesos_minima_varianza_por_escenario_con_piso_no_vinculante_igual_que_sin_piso():
    # Si retorno_minimo es menor o igual al retorno de mínima varianza
    # global, el piso no debe cambiar el resultado frente a no pasar nada.
    escenarios = _escenarios_dos_activos_no_correlacionados(
        n_escenarios=8, n_dias=3000, var_a=0.01, var_b=0.0025, seed=3
    )
    mu_anual = np.array([0.0, 0.0])  # ambos activos con retorno nulo
    sin_piso = monte_carlo.pesos_minima_varianza_por_escenario(escenarios, ["A", "B"], peso_maximo=1.0)
    con_piso = monte_carlo.pesos_minima_varianza_por_escenario(
        escenarios, ["A", "B"], peso_maximo=1.0, mu_anual=mu_anual, retorno_minimo=-1.0
    )
    np.testing.assert_allclose(sin_piso, con_piso, atol=0.05)


def test_pesos_minima_varianza_por_escenario_con_piso_vinculante_cambia_pesos_y_respeta_mu_anual():
    # mu_anual real de la ventana (no del escenario): A con retorno alto,
    # B con retorno bajo. retorno_minimo vinculante debe inclinar los
    # pesos hacia A frente al caso sin piso (que favorece casi todo a B
    # por su menor varianza), y el retorno logrado (con mu_anual, no con
    # la media del propio escenario) debe cumplir el piso.
    escenarios = _escenarios_dos_activos_no_correlacionados(
        n_escenarios=10, n_dias=3000, var_a=0.01, var_b=0.0025, seed=3
    )
    mu_anual = np.array([0.20, 0.0])
    retorno_minimo = 0.10  # entre 0.0 (min-var global ~0.2*0+0.8*0=0) y 0.20

    pesos = monte_carlo.pesos_minima_varianza_por_escenario(
        escenarios, ["A", "B"], peso_maximo=1.0, mu_anual=mu_anual, retorno_minimo=retorno_minimo
    )
    assert pesos.shape == (10, 2)
    for fila in pesos:
        assert fila.sum() == pytest.approx(1.0, abs=1e-3)
        retorno_logrado = float(np.dot(mu_anual, fila))
        assert retorno_logrado >= retorno_minimo - 1e-3
        # Mucho más A que en el caso sin piso (que da ~0.2 de A).
        assert fila[0] > 0.3


def test_pesos_minima_varianza_por_escenario_piso_respeta_peso_maximo():
    escenarios = _escenarios_dos_activos_no_correlacionados(
        n_escenarios=6, n_dias=3000, var_a=0.01, var_b=0.0025, seed=4
    )
    mu_anual = np.array([0.20, 0.0])
    pesos = monte_carlo.pesos_minima_varianza_por_escenario(
        escenarios, ["A", "B"], peso_maximo=0.6, mu_anual=mu_anual, retorno_minimo=0.10
    )
    assert np.all(pesos <= 0.6 + 1e-6)
    assert np.all(pesos >= -1e-6)
    for fila in pesos:
        assert fila.sum() == pytest.approx(1.0, abs=1e-3)


def test_pesos_minima_varianza_por_escenario_piso_infactible_lanza():
    escenarios = _escenarios_dos_activos_no_correlacionados(
        n_escenarios=4, n_dias=500, var_a=0.01, var_b=0.0025, seed=4
    )
    mu_anual = np.array([0.20, 0.0])
    # peso_maximo=0.5 limita el retorno máximo a 0.5*0.20+0.5*0.0=0.10;
    # pedir 0.15 es infactible.
    with pytest.raises(ValueError):
        monte_carlo.pesos_minima_varianza_por_escenario(
            escenarios, ["A", "B"], peso_maximo=0.5, mu_anual=mu_anual, retorno_minimo=0.15
        )


def test_pesos_minima_varianza_por_escenario_mu_anual_y_retorno_minimo_deben_ir_juntos():
    escenarios = _escenarios_dos_activos_no_correlacionados(
        n_escenarios=4, n_dias=500, var_a=0.01, var_b=0.0025, seed=4
    )
    with pytest.raises(ValueError):
        monte_carlo.pesos_minima_varianza_por_escenario(
            escenarios, ["A", "B"], peso_maximo=1.0, mu_anual=np.array([0.1, 0.0])
        )
    with pytest.raises(ValueError):
        monte_carlo.pesos_minima_varianza_por_escenario(
            escenarios, ["A", "B"], peso_maximo=1.0, retorno_minimo=0.05
        )


def test_pesos_monte_carlo_con_piso_promedia_y_respeta_mu_anual():
    rng = np.random.default_rng(7)
    n_dias = 4000
    sd_a1, sd_b1 = np.sqrt(0.0001 / 252), np.sqrt(1.0 / 252)
    regimen1 = np.stack([
        rng.normal(0, sd_a1, (15, n_dias)),
        rng.normal(0, sd_b1, (15, n_dias)),
    ], axis=-1)
    sd_a2, sd_b2 = np.sqrt(1.0 / 252), np.sqrt(0.0001 / 252)
    regimen2 = np.stack([
        rng.normal(0, sd_a2, (15, n_dias)),
        rng.normal(0, sd_b2, (15, n_dias)),
    ], axis=-1)
    escenarios = np.concatenate([regimen1, regimen2], axis=0)

    mu_anual = np.array([0.0, 0.20])  # B tiene el retorno alto esta vez
    retorno_minimo = 0.10

    resultado = monte_carlo.pesos_monte_carlo(
        escenarios, ["A", "B"], peso_maximo=1.0, mu_anual=mu_anual, retorno_minimo=retorno_minimo
    )
    assert sum(resultado["pesos"].values()) == pytest.approx(1.0, abs=1e-6)
    retorno_logrado = (
        mu_anual[0] * resultado["pesos"]["A"] + mu_anual[1] * resultado["pesos"]["B"]
    )
    assert retorno_logrado >= retorno_minimo - 1e-3
    assert "n_escenarios_equal_weight_fallback" in resultado


def test_pesos_monte_carlo_promedia_entre_regimenes_distintos():
    rng = np.random.default_rng(7)
    n_dias = 4000
    # Mitad de escenarios: A casi sin varianza, B muy volátil -> min-var favorece casi todo a A.
    sd_a1, sd_b1 = np.sqrt(0.0001 / 252), np.sqrt(1.0 / 252)
    regimen1 = np.stack([
        rng.normal(0, sd_a1, (15, n_dias)),
        rng.normal(0, sd_b1, (15, n_dias)),
    ], axis=-1)
    # Otra mitad: al revés.
    sd_a2, sd_b2 = np.sqrt(1.0 / 252), np.sqrt(0.0001 / 252)
    regimen2 = np.stack([
        rng.normal(0, sd_a2, (15, n_dias)),
        rng.normal(0, sd_b2, (15, n_dias)),
    ], axis=-1)
    escenarios = np.concatenate([regimen1, regimen2], axis=0)

    resultado = monte_carlo.pesos_monte_carlo(escenarios, ["A", "B"], peso_maximo=1.0)
    assert resultado["pesos"]["A"] == pytest.approx(0.5, abs=0.08)
    assert resultado["desviacion_por_activo"]["A"] > 0.1  # alta dispersión entre regímenes
    assert sum(resultado["pesos"].values()) == pytest.approx(1.0, abs=1e-6)
