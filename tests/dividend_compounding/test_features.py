import pandas as pd
import pytest

from prl.dividend_compounding import features


def _div(pagos: dict[str, float]) -> pd.DataFrame:
    """pagos: {'YYYY-MM-DD': monto} -> DataFrame ex_date/monto."""
    if not pagos:
        return pd.DataFrame(columns=["ex_date", "monto"])
    return pd.DataFrame(
        {"ex_date": pd.to_datetime(list(pagos.keys())), "monto": list(pagos.values())}
    ).sort_values("ex_date").reset_index(drop=True)


def test_pagos_anuales_ignora_fechas_despues_del_corte():
    df = _div({"2020-03-01": 1.0, "2020-09-01": 1.0, "2021-03-01": 1.0, "2022-01-05": 5.0})
    serie = features.pagos_anuales(df, hasta=pd.Timestamp("2021-12-31"))
    assert serie.get(2020) == pytest.approx(2.0)
    assert serie.get(2021) == pytest.approx(1.0)
    assert 2022 not in serie.index


def test_pagos_anuales_vacio_si_sin_dividendos():
    df = _div({})
    serie = features.pagos_anuales(df, hasta=pd.Timestamp("2021-12-31"))
    assert len(serie) == 0


def test_dividend_growth_rate_caso_conocido():
    # 2018: 1.00, 2019: 1.10, 2020: 1.21, 2021: 1.331, 2022: 1.4641 (10%/año exacto).
    pagos = {f"{y}-06-01": 1.00 * (1.10 ** (y - 2018)) for y in range(2018, 2023)}
    df = _div(pagos)
    tasa = features.dividend_growth_rate(df, fecha_corte=pd.Timestamp("2023-06-01"), anios=4)
    # años completos antes de 2023: 2019..2022 (4 años) vs año base 2018->2022: CAGR de 2018 a 2022.
    assert tasa == pytest.approx(0.10, abs=1e-6)


def test_dividend_growth_rate_nan_si_sin_historia_suficiente():
    df = _div({"2022-06-01": 1.0})
    tasa = features.dividend_growth_rate(df, fecha_corte=pd.Timestamp("2023-01-01"), anios=5)
    assert pd.isna(tasa)


def test_dividend_growth_rate_no_usa_anio_en_curso_incompleto():
    # fecha_corte a mitad de 2023: el año 2023 (incompleto) nunca debe
    # contarse como el extremo final del cálculo.
    pagos = {"2021-06-01": 1.0, "2022-06-01": 1.1, "2023-01-01": 999.0}
    df = _div(pagos)
    tasa = features.dividend_growth_rate(df, fecha_corte=pd.Timestamp("2023-06-15"), anios=1)
    assert tasa == pytest.approx(0.10, abs=1e-6)


def test_anios_consecutivos_incremento_caso_simple():
    pagos = {"2019-06-01": 1.0, "2020-06-01": 1.1, "2021-06-01": 1.2, "2022-06-01": 1.1}
    df = _div(pagos)
    # Antes de 2023: 2022 (1.1) < 2021 (1.2) -> rompe la racha, 0 consecutivos.
    assert features.anios_consecutivos_incremento(df, pd.Timestamp("2023-01-01")) == 0
    # Antes de 2022: 2021(1.2)>2020(1.1)>2019(1.0) -> 2 años consecutivos.
    assert features.anios_consecutivos_incremento(df, pd.Timestamp("2022-01-01")) == 2


def test_anios_consecutivos_incremento_sin_historia():
    df = _div({})
    assert features.anios_consecutivos_incremento(df, pd.Timestamp("2023-01-01")) == 0


def test_recorte_o_suspension_detecta_caida_mayor_20pct():
    pagos = {"2021-06-01": 2.0, "2022-06-01": 1.0}  # cae 50%
    df = _div(pagos)
    assert features.recorte_o_suspension(df, pd.Timestamp("2023-01-01")) is True


def test_recorte_o_suspension_detecta_suspension_total():
    pagos = {"2021-06-01": 2.0}  # nada en 2022
    df = _div(pagos)
    assert features.recorte_o_suspension(df, pd.Timestamp("2023-01-01")) is True


def test_recorte_o_suspension_false_si_estable_o_crece():
    pagos = {"2021-06-01": 1.0, "2022-06-01": 1.05}
    df = _div(pagos)
    assert features.recorte_o_suspension(df, pd.Timestamp("2023-01-01")) is False


def test_recorte_o_suspension_false_sin_historia_suficiente():
    df = _div({"2022-06-01": 1.0})
    assert features.recorte_o_suspension(df, pd.Timestamp("2022-07-01")) is False


def test_dividend_yield_historico_trailing_12m():
    pagos = {"2022-01-01": 0.5, "2022-06-01": 0.5, "2021-01-01": 999.0}
    df = _div(pagos)
    yld = features.dividend_yield_historico(df, precio_en_fecha=20.0, fecha_corte=pd.Timestamp("2022-12-31"))
    assert yld == pytest.approx(1.0 / 20.0, abs=1e-6)


def test_dividend_yield_historico_nan_si_precio_invalido():
    df = _div({"2022-01-01": 0.5})
    assert pd.isna(features.dividend_yield_historico(df, precio_en_fecha=0.0, fecha_corte=pd.Timestamp("2022-12-31")))
    assert pd.isna(features.dividend_yield_historico(df, precio_en_fecha=-5.0, fecha_corte=pd.Timestamp("2022-12-31")))


def test_pagador_elegible_true_con_min_anios_cumplidos():
    pagos = {f"{y}-06-01": 1.0 for y in range(2015, 2023)}
    df = _div(pagos)
    assert features.pagador_elegible(df, pd.Timestamp("2023-01-01"), min_anios=5) is True


def test_pagador_elegible_false_recien_empezo_a_pagar():
    pagos = {f"{y}-06-01": 1.0 for y in range(2021, 2023)}
    df = _div(pagos)
    assert features.pagador_elegible(df, pd.Timestamp("2023-01-01"), min_anios=5) is False


def test_pagador_elegible_no_usa_pagos_futuros():
    # Paga consistentemente pero solo arrancó a verse en el futuro respecto a fecha_corte.
    pagos = {f"{y}-06-01": 1.0 for y in range(2010, 2030)}
    df = _div(pagos)
    assert features.pagador_elegible(df, pd.Timestamp("2012-01-01"), min_anios=5) is False
    assert features.pagador_elegible(df, pd.Timestamp("2016-01-01"), min_anios=5) is True


def test_calcular_features_dividendo_simbolo_devuelve_dict_con_claves_clave():
    pagos = {f"{y}-06-01": 1.0 * (1.05 ** (y - 2015)) for y in range(2015, 2023)}
    df = _div(pagos)
    idx = pd.bdate_range("2015-01-01", periods=400)
    precio_symbol = pd.Series(range(len(idx)), index=idx, dtype=float) + 50.0
    precio_spy = pd.Series(range(len(idx)), index=idx, dtype=float) + 100.0
    fecha_corte = idx[300]
    resultado = features.calcular_features_dividendo_simbolo(df, precio_symbol, fecha_corte, precio_spy=precio_spy)
    for clave in ("dividend_growth_rate_5y", "anios_consecutivos_incremento", "pagador_elegible", "momentum_60", "fuerza_relativa_60"):
        assert clave in resultado
