# EXP-013 — Contrato de implementación (lo que debe cumplir el código)

Mismo criterio que `EXP-011/IMPLEMENTATION_SPEC.md`: fija el "cómo"
concreto que `PREREGISTRATION.md` deja abierto (fórmulas exactas,
grilla, convención de fechas) — no modifica ninguna hipótesis, split ni
umbral de éxito del pre-registro. `rolling(..., min_periods=ventana)` /
`expanding(min_periods=...)` en todo lo que requiera historia completa:
antes de eso, `NaN`/`None`, nunca un valor con menos datos de los que
pide el parámetro. Cada módulo es autocontenido salvo donde se declara
explícitamente lo contrario.

**Regla no negociable de esta sesión** (ver advertencia de
TESTS_PASAN/EXP-017/EXP-011 en las instrucciones): `prl.rate_regime.evaluation`
y `prl.rate_regime.orchestrator` deben importar y usar literalmente
`prl.stats.deflated_sharpe_ratio`, `prl.stats.bootstrap_bloques`,
`prl.stats.percentil_real_vs_placebo` (nunca reimplementar la fórmula),
y `prl.growth_max.backtest.ejecutar_backtest`/`prl.growth_max.backtest.metricas`
para el motor de backtest diario (nunca reescribir el motor de
backtest desde cero — ya existe, probado, en EXP-002). Un test de cada
módulo que use estas funciones debe hacer `monkeypatch` y verificar que
se invoca la función real con los argumentos esperados, no solo que el
número final "parezca" correcto.

## Decisiones de diseño fijadas aquí

1. **Calendario de activos**: el backtest usa el índice de fechas en
   que TODOS los activos relevantes tienen dato ese día (`inner join`
   de los índices). Para la corrida principal: `VOO ∩ QQQ ∩ BND ∩ GLD`.
   Para el análisis secundario por activo: ese activo solo, sin unión.
2. **Retorno diario de cada ETF**: `adj_close.pct_change()` (ajustado
   por dividendos/splits, consistente con el resto del laboratorio).
3. **Retorno de efectivo**: `DTB3` (FRED, `data/raw/DTB3.parquet`,
   columna `value`, rendimiento anualizado en %, no vintage) — se
   alinea al calendario de activos con `merge_asof`/`reindex` +
   `ffill` tomando el valor MÁS RECIENTE conocido en o antes de cada
   fecha de trading (nunca un valor futuro). Conversión a retorno
   diario: `(1 + value/100) ** (1/252) - 1`. Fijado en
   `PREREGISTRATION.md` (actualización 2026-12-24): una sola fuente en
   toda la corrida (principal y secundaria), nunca alternar con `BIL`.
4. **Alineación de `DGS10`** al calendario de activos: mismo método que
   el punto 3 (último valor conocido en o antes de la fecha, `ffill`,
   nunca un valor futuro) — `DGS10` tiene su propio calendario de
   publicación (festivos bancarios), distinto del de Yahoo.
5. **Fechas de rebalanceo**: el ÚLTIMO día de trading (del calendario ya
   alineado) de cada mes calendario presente en la ventana pedida.
   Los pesos decididos en la fecha de rebalanceo `t` rigen desde el
   siguiente día de trading hasta el día de trading anterior al
   próximo rebalanceo (inclusive) — igual convención de "pesos decididos
   hoy, aplicados desde mañana" (shift 1) que `prl.growth_max.backtest`.
6. **Costos**: `costo_por_lado = 0.001` (0.05%+0.05%, `METHODOLOGY.md`),
   vía `prl.growth_max.backtest.ejecutar_backtest` (el turnover ya lo
   calcula esa función sobre los pesos aplicados). Sin apalancamiento:
   `costo_apalancamiento` es una `Series` de ceros.
7. **Nivel (tercil expansivo)**: terciles de `DGS10` alineado,
   calculados con `expanding(min_periods=ventana_minima_nivel)`, SOLO
   con datos hasta la fecha de corte (incluida) — `q1 =
   expanding.quantile(1/3)`, `q2 = expanding.quantile(2/3)`;
   `nivel = "bajo"` si `DGS10 <= q1`, `"alto"` si `DGS10 > q2`, si no
   `"medio"`. `ventana_minima_nivel = 756` (≈3 años de trading, fijo,
   no es parámetro de grilla) — antes de eso, `nivel = None`.
8. **Dirección (banda muerta fija)**: `cambio_6m = DGS10 -
   DGS10.shift(ventana_direccion)`, `ventana_direccion = 126` (≈6 meses
   de trading, fijo, no es parámetro de grilla, aproximación en días de
   trading igual criterio que las barras de 15 min de EXP-011).
   `banda_muerta_pp = 0.25` (25 puntos base, fijo, decidido ANTES de
   correr nada — un movimito de 6 meses más chico que esto se considera
   ruido, no dirección real; típico movimiento de 6 meses de `DGS10` en
   la historia reciente es 50-150pb, así que 25pb dentro dentro de la
   banda deja "estable" como una categoría angosta real, no la mayoría
   de las observaciones).
   `direccion = "subiendo"` si `cambio_6m > banda_muerta_pp`,
   `"bajando"` si `cambio_6m < -banda_muerta_pp`, si no `"estable"`.
   `None` antes de completar la ventana.
9. **Celda de régimen**: `f"{nivel}_{direccion}"` (`None` si cualquiera
   de los 2 es `None`) — el cruce real es 3×3 = **9 celdas** (ver nota
   de la errata aritmética en `PREREGISTRATION.md`), no 6. Las 9
   celdas posibles se enumeran en una constante fija (`CELDAS`, lista
   de 9 strings) para que ningún cálculo de "para cada celda" dependa
   de qué celdas aparecieron realmente en los datos.
10. **Horizonte de retorno adelantado para derivar la regla**: 1 mes
    (el mismo periodo de rebalanceo, fijo, no es parámetro de grilla)
    — `retorno_adelantado(activo, t) = precio[t_rebalanceo_siguiente] /
    precio[t_rebalanceo_actual] - 1` sobre el calendario YA alineado
    (bruto, sin costos — los costos se aplican una sola vez al correr
    el backtest completo, no aquí).
11. **Episodios independientes de una celda** (para contar
    observaciones NO autocorrelacionadas): número de rachas máximas de
    fechas de rebalanceo CONSECUTIVAS con la misma celda — mismo
    principio de "cluster por contigüidad" que
    `prl.intraday_adaptive.evaluation.contar_clusters_independientes`,
    aplicado aquí a fechas de rebalanceo en vez de operaciones.
12. **Modelo A (baseline)**: pesos constantes
    `{VOO:0.25, QQQ:0.25, BND:0.25, GLD:0.25}` en cada fecha de
    rebalanceo, `cash:0.0` siempre — nunca usa información de tasas.
13. **Regla del Modelo B** (derivada de discovery, nunca fijada a mano):
    para cada celda `c` con `n_episodios_discovery[c] >=
    min_obs_cell` (parámetro de grilla), se calcula en DISCOVERY el
    retorno adelantado medio de cada uno de los 4 activos condicionado
    a esa celda; `activo_ganador[c] = argmax` de esa media;
    `mejor_retorno[c] = max` de esa media.
    - Si `n_episodios_discovery[c] < min_obs_cell`: `regla[c] =
      {"tipo": "sin_regla"}` (pesos = Modelo A para esa celda — sin
      evidencia suficiente en discovery, no se inventa un ajuste).
    - Si no, y `mejor_retorno[c] < cash_trigger_umbral` (parámetro de
      grilla): `regla[c] = {"tipo": "cash", "cash_fraction":
      cash_fraction}` (parámetro de grilla) — incluso el mejor activo
      se ve mal en esta celda durante discovery, se reduce exposición.
    - Si no: `regla[c] = {"tipo": "tilt", "activo": activo_ganador[c],
      "tilt_amount": tilt_amount}` (parámetro de grilla).
    La regla completa (`dict` de 9 celdas → una de las 3 formas de
    arriba) se calcula UNA SOLA VEZ por variante, solo con datos de
    discovery, y se aplica sin cambios en validation y locked-test
    (nunca se recalcula fuera de discovery).
14. **Pesos de Modelo B dado `regla[c]` para la celda vigente en la
    fecha de rebalanceo**:
    - `"sin_regla"`: igual que Modelo A (25/25/25/25, cash 0).
    - `"cash"`: cada uno de los 4 activos pesa
      `0.25 * (1 - cash_fraction)`; `cash = cash_fraction`.
    - `"tilt"`: el activo ganador pesa `0.25 + tilt_amount`; los otros
      3 pesan `(1 - (0.25+tilt_amount)) / 3` cada uno (se achican por
      igual); `cash = 0.0`.
    Si la celda vigente es `None` (historia insuficiente para
    clasificar): pesos = Modelo A (igual que `"sin_regla"`).
15. **Grilla cerrada de hiperparámetros** (enumerada, fija, 24
    variantes — nunca se prueba nada fuera de esta tabla):
    `tilt_amount ∈ {0.05, 0.10, 0.15}` (3) ×
    `cash_fraction ∈ {0.15, 0.30}` (2) ×
    `cash_trigger_umbral ∈ {0.0, -0.01}` (2) ×
    `min_obs_cell ∈ {2, 3}` (2) = **24 variantes**.
16. **Selección de variante ganadora**: entre las 24, la de mayor
    `sharpe` (de `prl.growth_max.backtest.metricas`) de su retorno neto
    en el tramo VALIDATION — `NaN` se trata como `-inf` (nunca gana una
    variante sin Sharpe definido), mismo criterio que EXP-011.
17. **"Supera al Modelo A"** (criterio de éxito de
    `PREREGISTRATION.md`) se define por CAGR del tramo correspondiente
    (locked-test para el veredicto global; el tramo de cada celda para
    el veredicto por celda) — fijado aquí porque el pre-registro no
    especifica qué métrica usar.
18. **Control de reducción de exposición aleatoria** (sección 12 del
    programa, control explícito exigido): se aplica sobre la variante
    GANADORA, en el tramo que se esté evaluando (locked-test para el
    veredicto global). Sea `n_meses_cash` = número de fechas de
    rebalanceo en ese tramo donde `regla[celda_vigente]["tipo"] ==
    "cash"`. Si `n_meses_cash == 0`: no hay control aplicable (se
    declara explícitamente, no es un fallo). Si no: `n_placebos=1000`
    réplicas, cada una elige `n_meses_cash` fechas de rebalanceo AL
    AZAR (sin reemplazo, de entre TODAS las fechas de rebalanceo del
    tramo, `seed` fija) para aplicar `cash_fraction` en vez de las
    fechas reales marcadas por régimen (el resto de las fechas usa la
    regla de tilt/sin_regla normal, SIN el paso de cash — aísla el
    efecto de "estar menos invertido en esos meses" del de "elegir bien
    el activo ganador"); corre el backtest de esa réplica, registra
    `sharpe`. `percentil_real_vs_placebo(sharpe_real_con_cash_regimen,
    placebos)` (literal de `prl.stats`, nunca reimplementado) — un
    percentil alto (`>=0.95`) sugiere que el momento de reducir
    exposición (no solo reducirla) aporta algo real; sin eso, el
    resultado es indistinguible de reducir exposición al azar (mismo
    riesgo que `AUDITORIA.md` sección 5 señala).
19. **DSR**: `n_trials = 24` (tamaño real de la grilla) para el
    veredicto global del Modelo B. Para el veredicto POR CELDA (9
    celdas), `n_trials = 24 * 9 = 216` (conservador: trata cada
    combinación variante×celda como un intento separado, mismo
    espíritu de escepticismo que EXP-011 H-E con `n_trials=625`).
20. **Mínimo de episodios independientes por celda para ser evaluable**
    (`VALIDATED`/`REJECTED`, nunca `INCONCLUSIVE` solo por esto):
    `min_episodios_veredicto = 5`, fijado aquí antes de ver ningún
    resultado real (distinto de `min_obs_cell` de la grilla, que
    decide si la REGLA se deriva; este decide si el VEREDICTO de esa
    celda es confiable). Menos que eso → `INCONCLUSIVE`, motivo
    `"observaciones_independientes_insuficientes"`, sin importar el
    DSR o el placebo de esa celda.
21. **Análisis secundario por activo** (declarado en
    `PREREGISTRATION.md` como secundario, no la corrida principal): para
    cada uno de `{QQQ, GLD, BND}` (VOO ya es la corrida principal, su
    historia propia es la misma ventana), se repite TODO el proceso
    (discovery/validation/locked-test, misma proporción relativa de la
    ventana real de ESE activo — ver `orchestrator` abajo) con un
    universo de 1 solo activo (pesos binarios activo/cash, sin los
    otros 3 ETFs) — el `activo_ganador[c]` de la regla de tilt, con 1
    solo activo, colapsa a "invertido" vs. `cash_trigger`.

## `prl.rate_regime.regime`

Tests en `tests/rate_regime/test_regime.py`. Solo `pandas`, `numpy`,
`typing`. Funciones puras (sin red, sin archivos).

* `CELDAS: list[str]` — constante, las 9 combinaciones
  `f"{nivel}_{direccion}"` para `nivel in ("bajo","medio","alto")` ×
  `direccion in ("subiendo","bajando","estable")`, en ese orden
  (nivel más externo).
* `alinear_serie_a_calendario(serie: pd.Series, calendario: pd.DatetimeIndex) -> pd.Series`:
  reindexa `serie` a `calendario` tomando, para cada fecha de
  `calendario`, el ÚLTIMO valor de `serie` con índice `<=` esa fecha
  (equivalente a `pd.merge_asof` con dirección `"backward"`). Fechas de
  `calendario` anteriores al primer dato de `serie` → `NaN`.
* `clasificar_nivel(dgs10_alineado: pd.Series, ventana_minima: int = 756) -> pd.Series`:
  `str` en `{"bajo","medio","alto"}` o `None`. `q1 =
  dgs10_alineado.expanding(min_periods=ventana_minima).quantile(1/3)`;
  `q2` análogo con `2/3`. `None` donde `q1`/`q2` son `NaN`. Si no:
  `"bajo"` si `valor <= q1`, `"alto"` si `valor > q2`, si no `"medio"`.
* `clasificar_direccion(dgs10_alineado: pd.Series, ventana: int = 126, banda_muerta_pp: float = 0.25) -> pd.Series`:
  `str` en `{"subiendo","bajando","estable"}` o `None` (`None` antes de
  completar `ventana`). `cambio = dgs10_alineado -
  dgs10_alineado.shift(ventana)`. `"subiendo"` si `cambio >
  banda_muerta_pp`; `"bajando"` si `cambio < -banda_muerta_pp`; si no
  `"estable"` (incluye el límite exacto `cambio == banda_muerta_pp`,
  que cuenta como `"estable"`, no `"subiendo"` — comparación estricta).
* `clasificar_celda(nivel: pd.Series, direccion: pd.Series) -> pd.Series`:
  `f"{n}_{d}"` fila a fila; `None` si `n` o `d` son `None`/`NaN`.
* `episodios_independientes(celdas: pd.Series) -> dict[str, int]`:
  cuenta, por cada valor único no-`None` de `celdas` (ordenada por
  índice ascendente, se asume ya filtrada a las fechas de rebalanceo de
  un tramo), el número de rachas máximas de valores CONSECUTIVOS
  iguales (dos apariciones de la misma celda separadas por una fecha
  de otra celda cuentan como 2 episodios). Claves ausentes del
  resultado = `0` episodios (el llamador debe usar `.get(celda, 0)`,
  no asumir que la clave existe).

### Casos de prueba obligatorios

1. `alinear_serie_a_calendario`: calendario con fechas exactas de la
   serie, fechas entre 2 puntos de la serie (toma el anterior), fecha
   anterior al primer dato (`NaN`).
2. `clasificar_nivel`: serie sintética con tendencia conocida,
   verificar los 3 niveles a mano en puntos concretos; `None` antes de
   `ventana_minima`; el límite exacto `valor == q1` (cuenta como
   `"bajo"`, no `"medio"` — `<=`).
3. `clasificar_direccion`: subida clara, bajada clara, cambio dentro de
   la banda muerta (`"estable"`); el límite exacto `cambio ==
   banda_muerta_pp` (`"estable"`, no `"subiendo"`); `None` antes de
   `ventana`.
4. `clasificar_celda`: las 9 combinaciones a mano; `None` si cualquiera
   de las 2 entradas es `None`.
5. `episodios_independientes`: 2 rachas separadas de la misma celda (2
   episodios); rachas de 2+ celdas distintas intercaladas; celda que no
   aparece nunca (`.get` da `0`); serie vacía (`{}`).

## `prl.rate_regime.rules`

Tests en `tests/rate_regime/test_rules.py`. Solo `pandas`, `numpy`,
`typing`. Importa `prl.rate_regime.regime.CELDAS` y
`episodios_independientes` (no reimplementa el conteo de episodios).

* `retorno_adelantado_por_rebalanceo(precios: pd.Series, fechas_rebalanceo: pd.DatetimeIndex) -> pd.Series`:
  para cada fecha `t` en `fechas_rebalanceo` (ordenadas ascendente,
  salvo la última), `precios.loc[siguiente_fecha] /
  precios.loc[t] - 1`, con índice = `fechas_rebalanceo[:-1]`. La última
  fecha de `fechas_rebalanceo` no tiene retorno adelantado (no aparece
  en el resultado — no hay "mes siguiente" que mirar). `ValueError` si
  alguna fecha de `fechas_rebalanceo` no está en el índice de
  `precios`.
* `derivar_regla(celda_en_rebalanceo: pd.Series, retornos_adelantados_por_activo: dict[str, pd.Series], min_obs_cell: int, cash_trigger_umbral: float, cash_fraction: float, tilt_amount: float) -> dict[str, dict]`:
  `celda_en_rebalanceo` y cada serie de
  `retornos_adelantados_por_activo` comparten el mismo índice de
  fechas de rebalanceo (ya recortado al tramo de discovery, sin la
  última fecha — ver función anterior). Para cada celda de `CELDAS`:
  1. `episodios = episodios_independientes(celda_en_rebalanceo).get(celda, 0)`.
  2. Si `episodios < min_obs_cell`: `{"tipo": "sin_regla"}`.
  3. Si no: para cada activo, `media[activo] =
     retornos_adelantados_por_activo[activo][celda_en_rebalanceo ==
     celda].mean()` (`NaN` si no hay filas — no debería pasar si
     `episodios >= 1`, pero se maneja sin excepción, tratando `NaN`
     como `-inf` al comparar). `ganador = argmax` de `media` (empate
     exacto → el primer activo en orden alfabético de su nombre, para
     que el resultado sea determinista).
  4. Si `media[ganador] < cash_trigger_umbral`: `{"tipo": "cash",
     "cash_fraction": cash_fraction}`.
  5. Si no: `{"tipo": "tilt", "activo": ganador, "tilt_amount":
     tilt_amount}`.
  Devuelve `dict` con las 9 claves de `CELDAS` SIEMPRE (nunca omite
  una, aunque no haya aparecido ningún episodio).

### Casos de prueba obligatorios

1. `retorno_adelantado_por_rebalanceo`: 4-5 fechas de rebalanceo con
   precios sintéticos, verificar a mano; la última fecha no aparece en
   el resultado; fecha fuera del índice de `precios` → `ValueError`.
2. `derivar_regla`: celda con pocos episodios (`"sin_regla"`); celda
   con episodios suficientes y un ganador claro con media positiva alta
   (`"tilt"`); celda con episodios suficientes pero todos los activos
   con media baja (`"cash"`); empate exacto entre 2 activos (gana el
   primero alfabéticamente); verificar que las 9 claves de `CELDAS`
   están siempre presentes aunque 2-3 celdas nunca aparezcan en los
   datos de prueba.

## `prl.rate_regime.portfolio`

Tests en `tests/rate_regime/test_portfolio.py`. Solo `pandas`, `numpy`,
`typing`.

* `fechas_de_rebalanceo(calendario: pd.DatetimeIndex) -> pd.DatetimeIndex`:
  el último elemento de `calendario` (ordenado ascendente) de cada
  mes calendario (`año`,`mes`) distinto presente en `calendario`,
  ordenado ascendente, sin duplicados.
* `pesos_modelo_a(fechas_rebalanceo: pd.DatetimeIndex, activos: list[str]) -> pd.DataFrame`:
  `DataFrame` índice `fechas_rebalanceo`, columnas `activos`, cada celda
  `1/len(activos)` (4 activos → `0.25` cada uno). `ValueError` si
  `activos` está vacío.
* `pesos_modelo_b(celda_en_rebalanceo: pd.Series, regla: dict[str, dict], activos: list[str]) -> pd.DataFrame`:
  mismo índice que `celda_en_rebalanceo`, columnas `activos + ["cash"]`.
  Para cada fecha: si la celda es `None`/no está en `regla`, o
  `regla[celda]["tipo"] == "sin_regla"` → pesos = `1/len(activos)` en
  cada activo, `0.0` en `cash`. Si `"cash"` → `(1/len(activos)) *
  (1 - cash_fraction)` en cada activo, `cash_fraction` en `cash`. Si
  `"tilt"` → el activo de `regla[celda]["activo"]` pesa
  `1/len(activos) + tilt_amount`, los demás
  `(1 - su_peso) / (len(activos)-1)` cada uno, `0.0` en `cash`.
  `ValueError` si `regla[celda]["tipo"] == "tilt"` y
  `regla[celda]["activo"]` no está en `activos`.
* `aplicar_pesos_diarios(pesos_rebalanceo: pd.DataFrame, calendario: pd.DatetimeIndex) -> pd.DataFrame`:
  expande `pesos_rebalanceo` (índice = fechas de rebalanceo, puede ser
  un subconjunto de `calendario`) a TODAS las fechas de `calendario`
  vía forward-fill (el peso decidido en la fecha de rebalanceo rige
  hasta el día antes del siguiente rebalanceo, inclusive); fechas de
  `calendario` ANTERIORES a la primera fecha de rebalanceo → `0.0` en
  todas las columnas (sin posición hasta el primer rebalanceo real,
  nunca `NaN`).
* `control_exposicion_aleatoria(celda_en_rebalanceo: pd.Series, regla: dict[str, dict], seed: int) -> pd.Series`:
  identifica las fechas donde `regla[celda]["tipo"] == "cash"` (mismo
  criterio que `pesos_modelo_b`); si son `0` fechas, devuelve una
  `Series` booleana toda `False` (mismo índice). Si no, con
  `np.random.default_rng(seed)`, elige esa MISMA CANTIDAD de fechas al
  azar SIN reemplazo de entre TODO `celda_en_rebalanceo.index`
  (pueden coincidir o no con las reales) y devuelve una `Series`
  booleana (`True` = esa fecha usa `cash_fraction` en vez de la regla
  de tilt/sin_regla normal), mismo índice que `celda_en_rebalanceo`.
* `pesos_con_mascara_cash(celda_en_rebalanceo: pd.Series, regla: dict[str, dict], mascara_cash: pd.Series, cash_fraction: float, activos: list[str]) -> pd.DataFrame`:
  igual que `pesos_modelo_b`, salvo por el tratamiento del paso
  `"cash"` — el conjunto de fechas que aplican `cash_fraction` (el
  mismo valor para todas, pasado explícito como parámetro, NO tomado
  de `regla[celda]["cash_fraction"]`) es exactamente donde
  `mascara_cash` es `True`, sin importar qué tipo tenga la celda vigente
  en esa fecha (incluso si esa celda es `"tilt"` o `"sin_regla"` —
  la máscara manda sobre el paso de cash). Para fechas donde
  `mascara_cash` es `False`: si la celda vigente es `"tilt"`, se aplica
  el tilt normal (la máscara nunca toca celdas de tilt); si la celda
  vigente es `"cash"` pero la máscara dice `False` (esta fecha real de
  cash no fue elegida por el control), se trata como `"sin_regla"`
  (pesos de Modelo A) — nunca se inventa un activo ganador que la regla
  no calculó. Esta función es la que arma el control de la sección 18;
  el llamador le pasa el `cash_fraction` de la variante que está
  evaluando.

### Casos de prueba obligatorios

1. `fechas_de_rebalanceo`: calendario de 3 meses con varios días cada
   uno, verificar que toma el último día de trading de cada mes;
   calendario con huecos (mes sin ningún día) simplemente no aparece.
2. `pesos_modelo_a`: 4 activos → `0.25` cada uno; lista vacía →
   `ValueError`.
3. `pesos_modelo_b`: los 3 tipos de regla (`sin_regla`, `cash`, `tilt`)
   en fechas distintas de una misma serie; celda `None`; activo ganador
   fuera de `activos` → `ValueError`.
4. `aplicar_pesos_diarios`: forward-fill verificado a mano entre 2
   fechas de rebalanceo; fechas antes del primer rebalanceo → `0.0`.
5. `control_exposicion_aleatoria`: regla sin ninguna celda `"cash"` →
   todo `False`; regla con 2 fechas `"cash"` → exactamente 2 `True` en
   el resultado (aunque no necesariamente las mismas 2 fechas); misma
   `seed` → mismo resultado determinista.
6. `pesos_con_mascara_cash`: fecha con régimen `"cash"` pero máscara
   `False` → pesos de Modelo A (no de tilt, no de cash); fecha sin
   régimen `"cash"` pero máscara `True` → pesos de `"cash"` igual.

## `prl.rate_regime.grid`

Tests en `tests/rate_regime/test_grid.py`. Solo `itertools`, `typing`.

* Constantes `TILT_AMOUNT`, `CASH_FRACTION`, `CASH_TRIGGER_UMBRAL`,
  `MIN_OBS_CELL` (los 4 valores de la sección de grillas arriba).
* `build_grid() -> list[dict]`: `itertools.product` de las 4
  constantes, **24 elementos**, cada uno `{"variant_id": str,
  "tilt_amount": float, "cash_fraction": float,
  "cash_trigger_umbral": float, "min_obs_cell": int}`.
  `variant_id = f"t{tilt_amount}_c{cash_fraction}_u{cash_trigger_umbral}_m{min_obs_cell}"`.
  Todos los `variant_id` únicos.

### Casos de prueba obligatorios

1. Tamaño exacto (24); `variant_id` únicos; primer y último elemento
   verificados a mano.

## `prl.rate_regime.evaluation`

Tests en `tests/rate_regime/test_evaluation.py`. Solo `pandas`,
`numpy`, `typing`, y **literalmente**
`from prl.stats import deflated_sharpe_ratio, percentil_real_vs_placebo`
(import real — un test debe hacer `monkeypatch` de
`prl.stats.deflated_sharpe_ratio` y verificar que `dsr_modelo_b` lo
invoca con los argumentos exactos, no que recalcula la fórmula).

* `dsr_modelo_b(ret_neto: pd.Series, n_trials: int) -> float`:
  `return deflated_sharpe_ratio(ret_neto, n_trials)` — passthrough
  literal.
* `control_placebo(sharpe_real: float, sharpes_placebo: list[float]) -> dict`:
  si `sharpes_placebo` está vacío: `{"n_placebos": 0, "percentil_real":
  float("nan"), "control_aplicable": False, "regimen_distingue": None}`
  (control no aplicable, declarado explícitamente — ver sección 18,
  caso `n_meses_cash==0`). Si no: `percentil =
  percentil_real_vs_placebo(sharpe_real, np.array(sharpes_placebo))`
  (literal de `prl.stats`); `regimen_distingue = bool(percentil >=
  0.95)` (una cola: solo importa si el regimen-timing fue MEJOR que el
  azar, no simétrico como el placebo de señales de EXP-011 — aquí la
  pregunta es "¿el momento elegido por régimen es mejor que un momento
  aleatorio?", no "¿es distinto?"). Devuelve `{"n_placebos":
  len(sharpes_placebo), "percentil_real": percentil,
  "control_aplicable": True, "regimen_distingue": regimen_distingue}`.
* `etiqueta_global(cagr_modelo_b: float, cagr_modelo_a: float, dsr: float, control: dict) -> str`:
  1. `REJECTED` si `not (cagr_modelo_b > cagr_modelo_a)` **o**
     (`not pd.isna(dsr)` **y** `dsr <= 0.5`).
  2. `VALIDATED` si no cae en 1 **y** `cagr_modelo_b > cagr_modelo_a`
     **y** (`not pd.isna(dsr)` **y** `dsr > 0.95`) **y**
     `control["control_aplicable"] is True` **y**
     `control["regimen_distingue"] is True`.
  3. `INCONCLUSIVE` en cualquier otro caso (incluye `dsr` `NaN`,
     control no aplicable, `regimen_distingue` `False`/`None`).
* `etiqueta_celda(cagr_celda_b: float, cagr_celda_a: float, dsr_celda: float, placebo_distingue_celda: bool | None, n_episodios_celda: int, min_episodios_veredicto: int = 5) -> str`:
  1. Si `n_episodios_celda < min_episodios_veredicto`: `INCONCLUSIVE`,
     motivo `"observaciones_independientes_insuficientes"` — se
     comprueba ANTES que cualquier otra condición, nunca se etiqueta
     `VALIDATED`/`REJECTED` una celda sin soporte, sin importar el DSR.
  2. Si no: `REJECTED` si `not (cagr_celda_b > cagr_celda_a)` **o**
     (`not pd.isna(dsr_celda)` **y** `dsr_celda <= 0.5`).
  3. `VALIDATED` si no cae en 2 **y** `cagr_celda_b > cagr_celda_a`
     **y** (`not pd.isna(dsr_celda)` **y** `dsr_celda > 0.95`) **y**
     `placebo_distingue_celda is True`.
  4. `INCONCLUSIVE` en cualquier otro caso.

### Casos de prueba obligatorios

1. `dsr_modelo_b`: monkeypatch que confirma la llamada exacta.
2. `control_placebo`: lista vacía (`control_aplicable=False`); caso con
   potencia (`percentil` a mano con valores fijos); `percentil` justo
   en `0.95` (cuenta como distingue — `>=`).
3. `etiqueta_global`: los 3 niveles, más los casos borde (`dsr=NaN`,
   `control_aplicable=False`, `regimen_distingue=None`).
4. `etiqueta_celda`: `n_episodios_celda` por debajo del mínimo (siempre
   `INCONCLUSIVE` sin importar que el resto de condiciones darían
   `VALIDATED`); los 3 niveles con soporte suficiente; casos borde de
   `dsr`/`placebo_distingue`.

## `prl.rate_regime.orchestrator`

Importa `prl.rate_regime.{regime, rules, portfolio, grid, evaluation}`,
`prl.growth_max.backtest.{ejecutar_backtest, metricas}`,
`prl.stats.percentil_real_vs_placebo`. Lee `.parquet` de
`data/raw/` directamente (no reimplementa la descarga). Determinista.
Tests en `tests/rate_regime/test_orchestrator.py` (datos sintéticos,
nunca lee `data/raw/` real en los tests).

### `correr_modelo_b(precios: dict[str, pd.Series], dgs10: pd.Series, dtb3: pd.Series, discovery_start, discovery_end, validation_end, locked_end, activos: list[str], run_dir: Path | None, costo_por_lado: float = 0.001, n_placebos: int = 1000, seed: int = 0) -> dict`

`precios` = `{activo: serie_adj_close}` para cada uno de `activos`
(para la corrida principal, `["VOO","QQQ","BND","GLD"]`; para el
análisis secundario por activo, una lista de 1 solo elemento). Pasos:

1. **Calendario**: intersección de los índices de todas las series de
   `precios` (y de `dgs10`/`dtb3` alineadas con
   `regime.alinear_serie_a_calendario`), recortada a
   `[discovery_start, locked_end]`.
2. **Retornos diarios**: `precio.pct_change()` por activo;
   `dtb3` alineado → retorno diario de efectivo (fórmula de la sección
   de decisiones). `DataFrame` de retornos con columnas
   `activos + ["cash"]`.
3. **Régimen**: `regime.clasificar_nivel`/`clasificar_direccion`/
   `clasificar_celda` sobre `dgs10` alineado al calendario completo
   (se calcula UNA SOLA VEZ sobre toda la ventana — es expansivo/
   point-in-time por construcción, no hay riesgo de look-ahead al
   reusar el mismo cálculo en discovery/validation/locked).
4. **Fechas de rebalanceo**: `portfolio.fechas_de_rebalanceo` sobre el
   calendario completo.
5. **Grilla (discovery)**: para cada una de las 24 variantes de
   `grid.build_grid()`:
   - `rules.retorno_adelantado_por_rebalanceo` de cada activo, sobre
     las fechas de rebalanceo DENTRO de `[discovery_start,
     discovery_end]`.
   - `rules.derivar_regla(...)` con los 4 hiperparámetros de la
     variante → `regla` (fija, nunca se recalcula fuera de discovery).
   - `portfolio.pesos_modelo_b` sobre TODAS las fechas de rebalanceo
     (discovery+validation+locked) con esa `regla` →
     `portfolio.aplicar_pesos_diarios` → pesos diarios completos.
   - `prl.growth_max.backtest.ejecutar_backtest(pesos[activos+cash],
     retornos[activos+cash], costo_apalancamiento=0, costo_por_lado)`
     (una sola corrida sobre toda la ventana; se recorta el resultado
     por fecha después, nunca se corre el backtest 3 veces por separado
     — evita inconsistencias de equity acumulado entre tramos).
   - `metricas(ret.loc[validation_slice])["sharpe"]` (recorte de la
     columna `ret` del backtest al tramo validation) — `NaN` → `-inf`
     para la comparación.
6. **Variante ganadora**: la de mayor Sharpe de validation (paso 5).
7. **Modelo A**: `portfolio.pesos_modelo_a` sobre las mismas fechas de
   rebalanceo (sin `cash`, columnas `activos`) →
   `aplicar_pesos_diarios` → `ejecutar_backtest` (retornos recortados a
   solo `activos`, sin columna `cash` — `pesos`/`retornos` deben
   compartir columnas exactas según el contrato de `ejecutar_backtest`).
8. **Locked-test**: recorta el `ret` de la variante ganadora y de
   Modelo A a `[validation_end+1, locked_end]`; `metricas(...)` de
   cada uno.
9. `cagr_modelo_b > cagr_modelo_a` (criterio de éxito, sección de
   decisiones).
10. **DSR**: `evaluation.dsr_modelo_b(ret_ganadora_locked, n_trials=24)`.
11. **Control de exposición aleatoria** (sección 18): sobre el tramo
    locked-test, `celda_en_rebalanceo` recortada a esas fechas,
    `regla` de la variante ganadora. Si `0` fechas `"cash"` en ese
    tramo: `control = {"control_aplicable": False, ...}` (vía
    `evaluation.control_placebo([])`). Si no: para cada uno de
    `n_placebos` (con `seed+i` para determinismo y variedad),
    `portfolio.control_exposicion_aleatoria` +
    `pesos_con_mascara_cash(..., cash_fraction=parametros_ganador["cash_fraction"], ...)`
    → pesos diarios → `ejecutar_backtest` recortado a locked-test →
    `metricas(...)["sharpe"]` → lista de sharpes placebo →
    `evaluation.control_placebo(sharpe_real, sharpes_placebo)`.
12. **Por celda** (9 celdas, locked-test): para cada celda de
    `regime.CELDAS`, filtra las fechas de rebalanceo de locked-test con
    esa celda vigente; `n_episodios` =
    `regime.episodios_independientes` restringido a esas fechas;
    `cagr_celda_b`/`cagr_celda_a` = `metricas` del `ret` de cada modelo
    restringido a los DÍAS entre esas fechas de rebalanceo (unión de
    los tramos mensuales con esa celda); DSR de esa celda con
    `n_trials=216`; placebo de esa celda reutiliza el MISMO mecanismo
    del paso 11 pero restringido a los días de esa celda únicamente
    (mismo criterio de "aislar el efecto", `n_placebos` más chico, p.
    ej. 200, declarado en `notes` por qué es menor que el global:
    costo computacional de 9 celdas × 24 variantes). Si `0` episodios
    o `0` días en esa celda durante locked-test: todas las métricas
    `NaN`/`0`, `n_episodios=0`, va directo a `INCONCLUSIVE` vía
    `evaluation.etiqueta_celda` (el mínimo de 5 ya lo cubre).
    `evaluation.etiqueta_celda(...)`.
13. Si `run_dir` no es `None`, escribe `run_dir/results.json` con:
    `activos, n_trials_dsr, variant_id_ganador, parametros_ganador,
    regla_ganadora, metricas_locked_modelo_a, metricas_locked_modelo_b,
    dsr, control_exposicion_aleatoria, celdas (dict de 9 → {n_episodios,
    cagr_modelo_a, cagr_modelo_b, dsr, placebo, label, motivo}),
    label_global, motivo_global, fechas (discovery_start/end,
    validation_end, locked_end), notes`.

### Casos de prueba obligatorios (integración, datos sintéticos)

1. `correr_modelo_b` con 4 activos sintéticos + `dgs10`/`dtb3`
   sintéticos con suficiente historia para clasificar régimen: verifica
   que `results.json` tiene todas las claves, `label_global` ∈
   `{VALIDATED,REJECTED,INCONCLUSIVE}`, las 9 celdas presentes en
   `celdas` con sus propios `label`.
2. Determinismo: 2 corridas, mismo resultado byte a byte (misma
   `seed`).
3. Caso con 1 solo activo (`activos=["X"]`, análisis secundario):
   corre sin error, `pesos_modelo_a`/`pesos_modelo_b` con 1 sola
   columna de activo + `cash`.
4. Monkeypatch de `prl.growth_max.backtest.ejecutar_backtest` y de
   `prl.stats.deflated_sharpe_ratio`/`percentil_real_vs_placebo`:
   confirmar que `orchestrator` los invoca en vez de reimplementar
   backtest/estadística (la verificación "no negociable" de esta
   sesión, aplicada aquí con un test real, no solo revisión manual).
5. Celda sin ningún episodio en locked-test → esa celda queda
   `INCONCLUSIVE` con `n_episodios=0`, sin lanzar excepción.

Todos los datos de prueba son sintéticos (sin red). `n_placebos` de
prueba chico (decenas).

## Limitación de diseño declarada antes de correr (encontrada al revisar el código generado, antes de ver cualquier resultado real)

El control de exposición aleatoria (sección 18) solo se calcula para
celdas cuya regla ganadora es `"cash"` — es, por construcción, un
control sobre "¿el MOMENTO de reducir exposición importa?", y una
celda `"tilt"` nunca reduce exposición (reasigna entre los 4 activos,
siempre 100% invertido). Consecuencia: bajo `evaluation.etiqueta_celda`
(que exige `placebo_distingue_celda is True` para `VALIDATED`), **una
celda de tipo `"tilt"` nunca puede alcanzar `VALIDATED`** — su techo es
`REJECTED`/`INCONCLUSIVE`. Se decide NO cambiar esto (ni el código ni
el criterio) después de encontrarlo: es, si acaso, la lectura MÁS
escéptica, no la más permisiva — exigir evidencia contra el azar
también para una celda de tilt sin un control dedicado habría sido
inventar un criterio más laxo (ej. exigir solo DSR, sin ningún control
de azar) para esa celda, exactamente el tipo de relajamiento ad-hoc que
este laboratorio evita tras el sobreajuste de ADR 0033. Se declara aquí
ANTES de correr el backtest real sobre datos congelados — no es una
reacción a un resultado ya visto.

## Registro de cambios

| Fecha | Cambio |
|---|---|
| 2026-12-24 | Contrato inicial (v1), tras fijar las fechas de split en `PREREGISTRATION.md`. Fija terciles expansivos + banda muerta de dirección, la regla de Modelo B derivada mecánicamente de discovery (nunca a mano), la grilla cerrada de 24 variantes, el control de reducción de exposición aleatoria (sección 12 del programa original) y el veredicto por celda con mínimo de episodios independientes — todo antes de correr cualquier backtest real. Reutiliza literalmente `prl.growth_max.backtest` y `prl.stats` en vez de reescribir motor de backtest o fórmulas estadísticas. |
