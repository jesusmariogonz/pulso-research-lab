import numpy as np
import pandas as pd
import pytest

from prl.rate_regime.regime import (
    CELDAS,
    alinear_serie_a_calendario,
    clasificar_celda,
    clasificar_direccion,
    clasificar_nivel,
    episodios_independientes,
)


def _bdias(valores, inicio="2015-01-02"):
    idx = pd.bdate_range(inicio, periods=len(valores))
    return pd.Series(valores, index=idx, dtype=float)


# --------------------------------------------------------------------------- #
# CELDAS
# --------------------------------------------------------------------------- #


def test_celdas_son_9_combinaciones_unicas():
    assert len(CELDAS) == 9
    assert len(set(CELDAS)) == 9
    for nivel in ("bajo", "medio", "alto"):
        for direccion in ("subiendo", "bajando", "estable"):
            assert f"{nivel}_{direccion}" in CELDAS


# --------------------------------------------------------------------------- #
# alinear_serie_a_calendario
# --------------------------------------------------------------------------- #


def test_alinear_serie_a_calendario_fechas_exactas():
    serie = pd.Series([1.0, 2.0, 3.0], index=pd.to_datetime(["2020-01-01", "2020-01-03", "2020-01-06"]))
    calendario = pd.to_datetime(["2020-01-01", "2020-01-03", "2020-01-06"])
    out = alinear_serie_a_calendario(serie, calendario)
    assert list(out.values) == [1.0, 2.0, 3.0]


def test_alinear_serie_a_calendario_toma_valor_anterior():
    serie = pd.Series([1.0, 2.0, 3.0], index=pd.to_datetime(["2020-01-01", "2020-01-03", "2020-01-06"]))
    calendario = pd.to_datetime(["2020-01-02", "2020-01-04", "2020-01-07"])
    out = alinear_serie_a_calendario(serie, calendario)
    # 01-02 -> ultimo valor conocido <= 01-02 es el de 01-01 (1.0)
    # 01-04 -> ultimo valor conocido <= 01-04 es el de 01-03 (2.0)
    # 01-07 -> ultimo valor conocido <= 01-07 es el de 01-06 (3.0)
    assert list(out.values) == [1.0, 2.0, 3.0]


def test_alinear_serie_a_calendario_fecha_anterior_al_primer_dato_es_nan():
    serie = pd.Series([1.0, 2.0], index=pd.to_datetime(["2020-01-05", "2020-01-06"]))
    calendario = pd.to_datetime(["2020-01-01", "2020-01-06"])
    out = alinear_serie_a_calendario(serie, calendario)
    assert pd.isna(out.iloc[0])
    assert out.iloc[1] == 2.0


# --------------------------------------------------------------------------- #
# clasificar_nivel
# --------------------------------------------------------------------------- #


def test_clasificar_nivel_none_antes_de_ventana_minima():
    serie = _bdias(np.linspace(1.0, 5.0, 100))
    out = clasificar_nivel(serie, ventana_minima=50)
    assert out.iloc[10] is None
    assert out.iloc[48] is None


def test_clasificar_nivel_tres_categorias_a_mano():
    # valores[0:6] = [1,2,3,4,5,1]: ventana en idx=5 (min_periods=5) es
    # [1,2,3,4,5,1], ordenada [1,1,2,3,4,5] (n=6) -> q1 (idx=5*1/3=1.667,
    # interpola sorted[1]=1 y sorted[2]=2) = 1.667; valor actual = 1 <= q1
    # -> "bajo".
    # idx=6 agrega 10: ventana [1,2,3,4,5,1,10] ordenada [1,1,2,3,4,5,10]
    # (n=7) -> q2 (idx=6*2/3=4, sorted[4]=4) = 4.0; valor actual = 10 > q2
    # -> "alto".
    # idx=7 agrega 3: ventana [1,2,3,4,5,1,10,3] ordenada
    # [1,1,2,3,3,4,5,10] (n=8) -> q1 (idx=7*1/3=2.333, interpola
    # sorted[2]=2 y sorted[3]=3) = 2.333; q2 (idx=7*2/3=4.667, interpola
    # sorted[4]=3 y sorted[5]=4) = 3.667; valor actual = 3, está entre
    # ambos -> "medio".
    valores = [1.0, 2.0, 3.0, 4.0, 5.0, 1.0, 10.0, 3.0]
    serie = _bdias(valores)
    out = clasificar_nivel(serie, ventana_minima=5)
    assert out.iloc[5] == "bajo"
    assert out.iloc[6] == "alto"
    assert out.iloc[7] == "medio"


def test_clasificar_nivel_limite_exacto_q1_es_bajo():
    # Serie constante: con sd/rango 0, quantile(1/3) == quantile(2/3) == valor,
    # por lo que valor <= q1 siempre -> "bajo" (nunca "medio" ni "alto") para
    # TODOS los puntos desde que se completa la ventana minima.
    serie = _bdias([5.0] * 60)
    out = clasificar_nivel(serie, ventana_minima=30)
    assert out.iloc[40] == "bajo"
    assert out.iloc[-1] == "bajo"


# --------------------------------------------------------------------------- #
# clasificar_direccion
# --------------------------------------------------------------------------- #


def test_clasificar_direccion_none_antes_de_ventana():
    serie = _bdias(np.linspace(1.0, 2.0, 50))
    out = clasificar_direccion(serie, ventana=30, banda_muerta_pp=0.25)
    assert out.iloc[10] is None
    assert out.iloc[29] is None


def test_clasificar_direccion_subiendo_claro():
    valores = [1.0] * 10 + [1.0 + i * 0.1 for i in range(1, 40)]
    serie = _bdias(valores)
    out = clasificar_direccion(serie, ventana=10, banda_muerta_pp=0.25)
    assert out.iloc[-1] == "subiendo"


def test_clasificar_direccion_bajando_claro():
    valores = [5.0] * 10 + [5.0 - i * 0.1 for i in range(1, 40)]
    serie = _bdias(valores)
    out = clasificar_direccion(serie, ventana=10, banda_muerta_pp=0.25)
    assert out.iloc[-1] == "bajando"


def test_clasificar_direccion_estable_dentro_de_banda_muerta():
    valores = [3.0] * 10 + [3.0 + (0.01 if i % 2 == 0 else -0.01) for i in range(1, 40)]
    serie = _bdias(valores)
    out = clasificar_direccion(serie, ventana=10, banda_muerta_pp=0.25)
    assert out.iloc[-1] == "estable"


def test_clasificar_direccion_limite_exacto_banda_muerta_es_estable():
    serie = pd.Series(
        [0.0] * 5 + [0.25] * 5,
        index=pd.bdate_range("2015-01-02", periods=10),
    )
    out = clasificar_direccion(serie, ventana=5, banda_muerta_pp=0.25)
    # en la posicion 5, cambio = 0.25 - 0.0 = 0.25 == banda_muerta_pp -> "estable"
    assert out.iloc[5] == "estable"


# --------------------------------------------------------------------------- #
# clasificar_celda
# --------------------------------------------------------------------------- #


def test_clasificar_celda_las_9_combinaciones():
    niveles = []
    direcciones = []
    esperado = []
    for nivel in ("bajo", "medio", "alto"):
        for direccion in ("subiendo", "bajando", "estable"):
            niveles.append(nivel)
            direcciones.append(direccion)
            esperado.append(f"{nivel}_{direccion}")
    n = pd.Series(niveles)
    d = pd.Series(direcciones)
    out = clasificar_celda(n, d)
    assert list(out) == esperado


def test_clasificar_celda_none_si_cualquiera_es_none():
    n = pd.Series(["bajo", None, "alto"])
    d = pd.Series(["subiendo", "subiendo", None])
    out = clasificar_celda(n, d)
    assert out.iloc[0] == "bajo_subiendo"
    assert out.iloc[1] is None
    assert out.iloc[2] is None


# --------------------------------------------------------------------------- #
# episodios_independientes
# --------------------------------------------------------------------------- #


def test_episodios_independientes_dos_rachas_separadas():
    celdas = pd.Series(
        ["bajo_estable", "bajo_estable", "alto_subiendo", "bajo_estable", "bajo_estable"],
        index=pd.bdate_range("2020-01-01", periods=5),
    )
    out = episodios_independientes(celdas)
    assert out["bajo_estable"] == 2
    assert out["alto_subiendo"] == 1


def test_episodios_independientes_celda_ausente_devuelve_cero_con_get():
    celdas = pd.Series(["bajo_estable"], index=pd.bdate_range("2020-01-01", periods=1))
    out = episodios_independientes(celdas)
    assert out.get("alto_bajando", 0) == 0


def test_episodios_independientes_serie_vacia():
    celdas = pd.Series([], dtype=object)
    out = episodios_independientes(celdas)
    assert out == {}


def test_episodios_independientes_ignora_none():
    celdas = pd.Series(
        ["bajo_estable", None, "bajo_estable"],
        index=pd.bdate_range("2020-01-01", periods=3),
    )
    out = episodios_independientes(celdas)
    # el None rompe la racha: 2 episodios de "bajo_estable"
    assert out["bajo_estable"] == 2
