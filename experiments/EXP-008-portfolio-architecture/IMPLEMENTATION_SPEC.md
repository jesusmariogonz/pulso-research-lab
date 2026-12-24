# EXP-008 — Contrato de implementación (lo que debe cumplir el código)

Igual convención que EXP-002/004/005: este documento crece un módulo a
la vez, en el mismo orden en que se implementan (`adapters` primero,
porque los demás 5 módulos consumen su salida). Cada sección nueva se
agrega cuando toca escribir ese módulo, no todas de antemano.

Reglas transversales (mismo estándar que el resto del proyecto):

* **Sin look-ahead:** ninguna función usa información posterior a la
  fecha que está calculando.
* Solo `pandas`, `numpy`, `typing`, `dataclasses`. Sin red, sin archivos,
  sin variables de entorno — toda E/S (leer los JSON de `data/`, escribir
  `results.json`) vive exclusivamente en el orquestador `exp008.py`, el
  único módulo que puede importar a los otros 5 y hacer E/S (mismo patrón
  que `prl.reverse_winners.exp005` frente a `features`/`grid`/
  `baselines`/`evaluation`).
* Funciones puras, con tipos y docstring breve.
* **Nunca rellenar en silencio:** si falta un dato, `NaN` o una
  excepción explícita — nunca `0`, `inf` ni el valor más reciente
  disponible.

## `prl.portfolio_architecture.adapters`

Convierte los datos ya congelados en `data/*.json` (leídos por el
orquestador, nunca por este módulo) en series comparables: retornos
diarios por candidata, y la combinación de varias a un peso arbitrario.
Es el único punto del pipeline donde se recombinan series a pesos
distintos de los originales con los que se simularon — todos los módulos
siguientes (`baseline`, `portfolios`, `backtest`, `evaluation`) trabajan
ya sobre retornos/equity, nunca vuelven a tocar el formato crudo del
JSON. Tests en
`tests/portfolio_architecture/test_portfolio_architecture_adapters.py`.

* `serie_a_dataframe(serie: list[dict]) -> pd.DataFrame`: `serie` es una
  lista de `{"date": "YYYY-MM-DD", "equity": float}` (formato exacto de
  la clave `"serie"` de los JSON de `data/`, ej.
  `baseline_p0_full_period.json["p0"]["serie"]`). Devuelve un
  `DataFrame` con columnas `["date", "equity"]`, `date` convertida con
  `pd.to_datetime` (cualquier dtype de fecha que produzca, sin fijar una
  resolución exacta — difiere entre versiones de pandas), ordenado ascendente por fecha,
  índice reseteado (`0..n-1`). Si `serie` está vacía, devuelve un
  `DataFrame` vacío con esas dos columnas (no lanza excepción).

* `retornos_diarios(curva: pd.DataFrame) -> pd.Series`: `curva` tiene
  columnas `["date", "equity"]` como las que produce
  `serie_a_dataframe` (ya ordenada ascendente — esta función NO
  reordena). Devuelve `curva.set_index("date")["equity"].pct_change()`
  tal cual (la primera fila queda `NaN`: no hay día anterior). El
  `Series` resultante tiene `name` igual a `None` y su índice se llama
  `"date"`.

* `combinar_portafolio(retornos: dict[str, pd.Series], pesos: dict[str, float]) -> pd.Series`:
  combina varias series de retorno diario (cada una con índice de
  fechas, formato de `retornos_diarios`) en una sola serie de retorno de
  portafolio con rebalanceo diario implícito —
  `retorno_portafolio(t) = sum(pesos[k] * retornos[k][t] for k in pesos)`
  — igual mecanismo que `benchmark_diversificado` de ADR 0039 y el
  propio `recortar_y_rebasar`/`benchmark_rebalanceado_diario` de
  `research/2026-12-exp008-baseline/build_baseline.py`. Reglas:
  - `ValueError` si alguna clave de `pesos` no está en `retornos`
    (`f"peso para '{clave}' sin serie de retornos correspondiente"`).
  - `ValueError` si `sum(pesos.values())` no está dentro de `1e-6` de
    `1.0` (`f"los pesos deben sumar 1.0 (suman {suma})"`) — los pesos NO
    se normalizan solos, es responsabilidad del llamador pasarlos ya
    normalizados.
  - El resultado se calcula **solo sobre la intersección de fechas**
    presentes en TODAS las series de `retornos` que tengan peso > 0 (un
    `reduce` de `index.intersection`, no unión ni `reindex` con
    relleno) — una fecha donde falte el dato de una sola candidata con
    peso > 0 se excluye por completo del resultado, nunca se asume
    `0%` para ella. Además se excluye cualquier fecha donde al menos
    una de esas series tenga `NaN` en esa fecha (ej. la primera fila de
    `pct_change`) — `dropna()` tras alinear, no antes (alinear primero
    evita descartar de más por desalineación de índices).
  - Si tras ese filtro no queda ninguna fecha en común, devuelve un
    `pd.Series` vacío (`dtype=float64`), no lanza excepción.
  - El índice del resultado se llama `"date"`, igual que las series de
    entrada.

* `equity_desde_retornos(retornos: pd.Series, capital_inicial: float) -> pd.DataFrame`:
  convierte una serie de retornos diarios (índice de fechas, sin `NaN`
  — si trae `NaN` el resultado desde ese punto en adelante es `NaN`,
  propagado por `cumprod`, no se filtra aquí) en una curva de equity:
  `equity = capital_inicial * (1 + retornos).cumprod()`. Devuelve un
  `DataFrame` con columnas `["date", "equity"]` (fecha tomada del índice
  de `retornos`, reseteado), mismo formato que `serie_a_dataframe`. Si
  `retornos` está vacío, devuelve un `DataFrame` vacío con esas
  columnas. `ValueError` si `capital_inicial <= 0`.

* `recortar_y_rebasar(curva: pd.DataFrame, inicio: pd.Timestamp, fin: pd.Timestamp, capital_inicial: float) -> pd.DataFrame`:
  `curva` formato de `serie_a_dataframe`/`equity_desde_retornos`. Filtra
  a las filas con `inicio <= date <= fin` (ambos extremos inclusive),
  conserva el orden original, resetea el índice, y **rebasa** la
  columna `equity` para que su primer valor sea exactamente
  `capital_inicial` (multiplica toda la columna por
  `capital_inicial / equity.iloc[0]`) — mismo mecanismo que ya usa
  `build_baseline.py` para comparar P0 contra los benchmarks en el
  mismo rango de fechas exacto. `ValueError` si, tras el filtro, el
  resultado queda vacío (`f"sin datos en el rango {inicio}..{fin}"`) —
  este es el único caso de esta familia de funciones donde una entrada
  "razonable" sí lanza excepción en vez de devolver vacío, porque
  silenciosamente rebasar una curva vacía ocultaría un error de rango
  de fechas mal especificado, no una ausencia de datos esperada.

## `prl.portfolio_architecture.baseline`

Librería de métricas puras sobre una curva de equity ya construida
(formato `["date", "equity"]` de `adapters.serie_a_dataframe`/
`equity_desde_retornos`) — **no importa `adapters`** (esa composición,
combinar candidatas → curva → métricas, vive en el orquestador
`exp008.py`, el único módulo con permiso de importar a los demás 5).
Cubre las métricas de retorno/riesgo/ajustadas-por-riesgo de la sección
"Métricas obligatorias" de `PROPUESTA.md` que no dependen de agrupar por
calendario (año/mes) ni de clasificar régimen de mercado — esas
(mejor/peor año, tasa de aciertos mensual, desempeño por régimen) se
dejan para una adenda posterior de este mismo archivo, antes de escribir
`evaluation`, y se documentan ahí como pendientes, no se omiten en
silencio. Tests en
`tests/portfolio_architecture/test_portfolio_architecture_baseline.py`.

Todas las funciones de esta sección, salvo donde se diga lo contrario,
calculan primero `retornos = curva.set_index("date")["equity"].pct_change().dropna()`
— **tienen prohibido importar o llamar a `adapters.retornos_diarios`**
(sin imports entre módulos de bajo nivel): repiten esa única línea
internamente, es intencional, no una duplicación a corregir.

* `cagr(curva: pd.DataFrame) -> float`: `dias = (curva["date"].iloc[-1] - curva["date"].iloc[0]).days`,
  `anios = dias / 365.25`. Si `anios <= 0` (curva de una sola fila o
  fechas no estrictamente crecientes), devuelve `float("nan")` — no
  `0.0` ni una excepción. Si no,
  `(curva["equity"].iloc[-1] / curva["equity"].iloc[0]) ** (1 / anios) - 1`.
  Resultado como fracción (`0.21` = 21%, no `21.0`) — distinto de
  `resumen()` de `build_baseline.py`, que sí multiplica por 100; aquí
  nunca se multiplica por 100, lo hace quien imprime/reporta.

* `max_drawdown(curva: pd.DataFrame) -> float`: `peak =
  curva["equity"].cummax()`, `dd = (peak - curva["equity"]) / peak`,
  devuelve `dd.max()` como fracción positiva (`0.13` = 13% de caída,
  nunca negativo). Si `curva` tiene una sola fila, devuelve `0.0` (no
  hay caída posible con un solo punto — caso válido, no indefinido).

* `volatilidad_anualizada(curva: pd.DataFrame) -> float`: retornos
  diarios (ver regla de arriba); `retornos.std(ddof=1) *
  np.sqrt(252)`. Si hay menos de 2 retornos, `float("nan")`.

* `sharpe(curva: pd.DataFrame, rf_anual: float = 0.0) -> float`: `rf_diario
  = rf_anual / 252` (simple, no compuesto — consistente con el resto del
  proyecto, que tampoco compone la fricción por lado). `exceso =
  retornos - rf_diario`. Si `retornos.std(ddof=1)` es `0` o hay menos de
  2 retornos, devuelve `0.0` (sin volatilidad no hay Sharpe que calcular,
  se declara neutral, no `inf` ni `NaN` — mismo criterio que
  `build_baseline.py`). Si no,
  `exceso.mean() / retornos.std(ddof=1) * np.sqrt(252)`.

* `sortino(curva: pd.DataFrame, rf_anual: float = 0.0) -> float`:
  `rf_diario = rf_anual / 252`, `exceso = retornos - rf_diario`.
  Desviación a la baja: `downside = np.sqrt((exceso.clip(upper=0) ** 2).mean())`
  (el promedio es sobre TODAS las observaciones, no solo las negativas —
  así un periodo sin ninguna caída da `downside = 0`, no indefinido).
  Si `downside == 0` o hay menos de 2 retornos, devuelve `0.0` (mismo
  criterio que `sharpe`: sin riesgo a la baja no hay Sortino que
  calcular). Si no, `exceso.mean() / downside * np.sqrt(252)`.

* `calmar(curva: pd.DataFrame) -> float`: `cagr(curva) /
  max_drawdown(curva)`. Si `max_drawdown(curva) == 0`, devuelve
  `float("nan")` (indefinido de verdad — una curva sin ninguna caída no
  tiene un Calmar finito que calcular, y forzar `0.0` o `inf` sería
  inventar un número).

* `var_historico(curva: pd.DataFrame, nivel: float = 0.95) -> float`:
  retornos diarios (ver regla de arriba). `ValueError` si `nivel` no
  está estrictamente entre `0` y `1`. VaR histórico = pérdida (positiva)
  en el percentil `(1 - nivel)` de la distribución de retornos:
  `-retornos.quantile(1 - nivel, interpolation="linear")` (el default de
  pandas; se declara explícito para que el test sea reproducible aunque
  cambie el default en otra versión). Si hay menos de 2 retornos,
  `float("nan")`.

* `cvar_historico(curva: pd.DataFrame, nivel: float = 0.95) -> float`:
  mismas precondiciones que `var_historico` (mismo `ValueError`, mismo
  caso `NaN` con <2 retornos). `umbral = retornos.quantile(1 - nivel,
  interpolation="linear")`; `cola = retornos[retornos <= umbral]`;
  devuelve `-cola.mean()` (positivo, igual convención que VaR). Si
  `cola` queda vacía (no debería pasar con `nivel` válido y ≥2
  retornos, pero se declara el caso): `float("nan")`.

* `correlacion(retornos_a: pd.Series, retornos_b: pd.Series) -> float`:
  ambas series ya en formato `retornos_diarios` (índice de fechas,
  pueden traer `NaN` en la primera fila). Alinea por la intersección de
  índices (`retornos_a.index.intersection(retornos_b.index)`), descarta
  filas con `NaN` en cualquiera de las dos tras alinear (mismo patrón
  que `adapters.combinar_portafolio`), y devuelve la correlación de
  Pearson (`np.corrcoef` o `.corr()`, cualquiera es aceptable: deben
  coincidir numéricamente). Si tras alinear y filtrar quedan menos de 2
  pares, o si alguna de las dos series filtradas tiene desviación
  estándar `0`, devuelve `float("nan")` (correlación indefinida, no
  `0.0`).

## Adenda (2026-12-24): overlay E, Risk Parity real y vecinos de grilla

Segunda iteración, declarada en `IMPLEMENTATION_SPEC.md` original como
pendiente ("el overlay E, P3 (Risk Parity)... quedan para una iteración
posterior de este mismo módulo"). Cubre las piezas de bajo nivel que
necesita el orquestador para el overlay y P3/P4/P5/P6/P8 — el mecanismo
completo de selección por ventana y el ensamblado de los 300 resultados
vive en la adenda de `exp008` al final de este archivo, no aquí.

### `prl.portfolio_architecture.adapters` — `aplicar_overlay`

* `aplicar_overlay(retornos: pd.Series, exposure: pd.Series) -> pd.Series`:
  aplica una exposición objetivo (fracción en `[0, 1]`) como interruptor
  binario sobre una serie de retornos YA COMBINADA (salida de
  `combinar_portafolio`), nunca sobre el retorno de una sola candidata.
  `exposure` es una serie con índice de fechas (mismo formato que
  `retornos_diarios`/`combinar_portafolio`) con valores en `[0, 1]`: la
  fracción de exposición al portafolio combinado; el resto
  (`1 - exposure`) se trata como efectivo con retorno **exactamente
  `0.0`** — no se asume ningún rendimiento de refugio alternativo
  (bonos, cash sintético con tasa), porque `PREREGISTRATION.md` no fija
  ese supuesto y no se inventa aquí.

  Mismo mecanismo sin look-ahead que `prl.emergency.backtest.run_backtest`:
  la exposición decidida al cierre de `t-1` se aplica al retorno de `t`.
  Algoritmo exacto:
  1. `aplicado = exposure.reindex(retornos.index)`. `ValueError` si el
     resultado tiene algún `NaN` (`"exposure no cubre todas las fechas de
     retornos"`) — nunca se rellena en silencio (ni con `1.0` ni con el
     último valor disponible).
  2. `ValueError` si algún valor de `aplicado` (ya reindexado) es `< 0`
     o `> 1` (`"exposure debe estar en [0, 1]"`).
  3. `aplicado = aplicado.shift(1)`; `aplicado.iloc[0] = exposure.reindex(retornos.index).iloc[0]`
     (único día sin día anterior: se usa su propia exposición del día 0,
     mismo criterio de inicialización que `run_backtest`).
  4. Devuelve `aplicado * retornos`, mismo índice que `retornos`,
     `name=None`, índice llamado `"date"`.

### `prl.portfolio_architecture.portfolios` — `pesos_risk_parity` y `vecinos_grilla`

* `pesos_risk_parity(covarianza: pd.DataFrame, peso_maximo: float = 0.5, tol: float = 1e-10, max_iter: int = 500) -> dict[str, float]`:
  pesos de contribución de riesgo igualitaria (Equal Risk Contribution).
  `covarianza` es una matriz cuadrada (varianzas/covarianzas de retornos
  diarios) con el mismo conjunto y ORDEN de nombres en índice y columnas
  (`ValueError` si no son cuadradas, si índice != columnas en el mismo
  orden, o si hay menos de 2 candidatas — nombrando cuál de las tres
  condiciones falló). No importa `adapters` ni `baseline`: recibe la
  matriz ya calculada, igual criterio que `pesos_volatility_weight`.

  Algoritmo (iterativo, solo `numpy`, sin `scipy.optimize`):
  1. `w = np.ones(n) / n` (pesos iniciales iguales).
  2. Repetir hasta `max_iter` veces o hasta que el cambio máximo entre
     una iteración y la siguiente sea `< tol`:
     - `marginal = covarianza.to_numpy() @ w` (contribución marginal de
       riesgo de cada candidata).
     - `contribucion = w * marginal` (contribución total de cada una a
       la varianza del portafolio `w @ covarianza @ w`).
     - `objetivo = (w @ covarianza.to_numpy() @ w) / n` (contribución
       igualitaria objetivo).
     - Para cada `i` con `contribucion[i] > 0`:
       `w_nuevo[i] = w[i] * sqrt(objetivo / contribucion[i])`; si
       `contribucion[i] <= 0` (puede pasar solo si `w[i] == 0` ya que la
       covarianza de una sola candidata siempre es `> 0` en una matriz
       válida), `w_nuevo[i] = w[i]` sin cambio.
     - `w = w_nuevo / w_nuevo.sum()` (renormaliza a suma 1 tras cada
       paso).
  3. **Recorte al tope `peso_maximo`** (después de converger o agotar
     `max_iter` — en ambos casos se sigue este paso, no es un caso de
     error): mientras exista algún `w[i] > peso_maximo + 1e-9` y se
     hayan dado menos de `n` pasadas de recorte:
     - `excedente = sum(max(0, w[i] - peso_maximo) para todo i)`.
     - cada `w[i] > peso_maximo` se fija exactamente en `peso_maximo`.
     - el `excedente` se reparte PROPORCIONAL al peso actual entre las
       candidatas con `w[i] < peso_maximo` (si ninguna queda estrictamente
       bajo el tope — solo posible si `peso_maximo * n <= 1.0` — se
       reparte en partes iguales entre todas).
  4. Devuelve `{candidata: float(w[i]) for i, candidata in enumerate(covarianza.index)}`,
     normalizado para que `sum(pesos.values())` esté a `1e-9` de `1.0`.

* `vecinos_grilla(pesos: dict[str, float], candidatas: list[str], paso: float = 0.1, peso_maximo: float = 0.5) -> list[dict[str, float]]`:
  devuelve los vecinos inmediatos de `pesos` dentro de la grilla de
  `grilla_pesos(candidatas, paso, peso_maximo)`: todas las combinaciones
  que resultan de mover exactamente `+paso` en una candidata y `-paso`
  en otra (manteniendo la suma en `1.0` y cada peso dentro de
  `[0, peso_maximo]`), para cada par ORDENADO de candidatas distintas
  (`i != j`, moviendo `+paso` en `i` y `-paso` en `j`) — con 4
  candidatas hay hasta 12 pares ordenados, pero varios se descartan por
  violar el tope o quedar negativos. `ValueError` si `pesos` no es
  exactamente un punto válido de esa grilla (alguna unidad
  `pesos[c] / paso` no es entera dentro de `1e-9`, o no suma `1.0`, o
  excede `peso_maximo`) — mismo criterio de "entero dentro de 1e-9" que
  `grilla_pesos`. El orden del resultado sigue el orden de
  `itertools.product(candidatas, candidatas)` filtrado a `i != j` (es
  decir, fijo `i` recorriendo `candidatas` en orden, para cada `i`
  recorrer `j` en `candidatas` en orden, `i != j`), sin duplicados
  (si dos pares `(i,j)` distintos producen el mismo diccionario de
  pesos — no debería pasar con pesos únicos por candidata, pero se
  declara: se deduplica conservando la primera aparición). Puede
  devolver una lista vacía (ej. un vértice donde ningún vecino es
  válido) — no es un error.

## `prl.portfolio_architecture.portfolios`

Genera combinaciones de pesos sobre las 4 candidatas A-D — no construye
curvas ni calcula métricas (no importa `adapters` ni `baseline`). Recibe
números ya calculados (volatilidades) como argumentos simples, nunca
curvas. Tests en
`tests/portfolio_architecture/test_portfolio_architecture_portfolios.py`.

**Alcance de esta versión — qué SÍ cubre:**

* `grilla_pesos`: la grilla completa de combinaciones (146 para A-D,
  paso 10%, tope 50%).
* `pesos_equal_weight` (P1).
* `pesos_volatility_weight` (P2).

**Qué NO cubre, documentado como pendiente, no omitido en silencio:**

* **P3 (Risk Parity)** requiere una optimización real (igualar
  contribución al riesgo de cada candidata, no una fórmula cerrada) —
  queda para una adenda posterior de este archivo.
* **P7 (Baseline + Regime Overlay)** depende del overlay E (modelo de
  régimen de EXP-001), que no vive en este módulo — adenda posterior.
* **P4 (Calmar Optimization), P5 (Sharpe Optimization), P6 (Minimum
  Drawdown) y P8 (mejor combinación restringida por robustez)**: estos
  NO son métodos de construcción de pesos independientes — son
  **selecciones post-hoc** del mejor punto de `grilla_pesos()` según esa
  métrica, calculada **solo con datos de TRAIN** (regla de OOS bloqueado
  de `PREREGISTRATION.md`). Viven en `evaluation`/`exp008`, no aquí.

* `grilla_pesos(candidatas: list[str], paso: float = 0.1, peso_maximo: float = 0.5) -> list[dict[str, float]]`:
  `candidatas` es una lista de nombres (ej. `["A_time_series_momentum",
  "B_trend_following", "C_momentum_breakout", "D_mean_reversion_rsi2"]`)
  — el orden de esta lista determina el orden de iteración (ver abajo),
  no se reordena. `ValueError` si `candidatas` tiene menos de 2
  elementos, o si `1 / paso` o `peso_maximo / paso` no son enteros
  dentro de `1e-9` (ej. `paso=0.1, peso_maximo=0.5` → ambos exactos:
  `10` y `5`). Algoritmo determinista (debe producir exactamente este
  orden, no uno equivalente distinto):
  1. `unidades_totales = round(1 / paso)`, `unidades_max =
     round(peso_maximo / paso)`.
  2. `itertools.product(range(0, unidades_max + 1), repeat=len(candidatas) - 1)`
     — una tupla de unidades para las primeras `len(candidatas) - 1`
     candidatas (en el orden de `candidatas`), recorridas en el orden
     que da `itertools.product`.
  3. Para cada tupla, la unidad de la ÚLTIMA candidata =
     `unidades_totales - sum(tupla)`. Si ese valor es negativo o mayor
     que `unidades_max`, se descarta la combinación (no se agrega al
     resultado).
  4. Las combinaciones que sí pasan se agregan al resultado, en el
     mismo orden en que las produjo el `itertools.product` del paso 2,
     cada una como `{candidata: unidades[candidata] * paso for candidata in candidatas}`
     (pesos ya en fracción, no en unidades — `0.3`, no `3`).
  Con `candidatas` de 4 elementos, `paso=0.1`, `peso_maximo=0.5`, este
  algoritmo produce **exactamente 146 combinaciones** (verificado por
  fuerza bruta en `PREREGISTRATION.md` sección 3 — el test de este
  módulo debe reproducir ese número exacto).

* `pesos_equal_weight(candidatas: list[str]) -> dict[str, float]`:
  `ValueError` si `candidatas` está vacía. Devuelve `{c: 1 / len(candidatas)
  for c in candidatas}`.

* `pesos_volatility_weight(volatilidades: dict[str, float]) -> dict[str, float]`:
  ponderación por inversa de volatilidad (menor volatilidad → mayor
  peso): `ValueError` si `volatilidades` está vacío, o si algún valor es
  `<= 0`, `NaN` o `inf` (`f"volatilidad no positiva o indefinida para
  '{clave}'"` — nombrando la clave problemática). Si no,
  `inversas = {c: 1 / v for c, v in volatilidades.items()}`, devuelve
  `{c: inversas[c] / sum(inversas.values()) for c in inversas}` (los
  pesos resultantes suman `1.0` dentro de error de punto flotante).

## `prl.portfolio_architecture.backtest`

Divide una serie de retornos diarios ya combinada (salida de
`adapters.combinar_portafolio`, nunca llamada desde aquí) en TRAIN/OOS
por ventana, y calcula las métricas de cada ventana OOS con las mismas
fórmulas que `research/2026-11-filtros-sizing-adr0033/harness.py` de
`algo_trading_platform` (`window_metrics`/`aporte_maximo_de_una_ventana`
de EXP-003 Capa 1) — replicadas aquí, no importadas (ese código vive en
otro repositorio y fuera del sandbox de este paquete). No importa
`adapters`, `baseline` ni `portfolios`. Tests en
`tests/portfolio_architecture/test_portfolio_architecture_backtest.py`.

**Qué NO cubre todavía:** la etiqueta VALIDATED/INCONCLUSIVE/REJECTED
(eso aplica el criterio exacto de EXP-003 sobre los números que produce
este módulo) y la corrección DSR por presupuesto de búsqueda viven en
`evaluation`, no aquí.

* `dividir_train_oos(retornos: pd.Series, train_start: pd.Timestamp, test_start: pd.Timestamp, test_end: pd.Timestamp) -> tuple[pd.Series, pd.Series]`:
  `ValueError` si `test_start <= train_start` o `test_end < test_start`.
  `train = retornos[(index >= train_start) & (index < test_start)]`
  (el final de TRAIN es estrictamente anterior al inicio de OOS — nunca
  se comparte un día entre ambos tramos). `oos = retornos[(index >=
  test_start) & (index <= test_end)]` (ambos extremos inclusive, mismo
  criterio que `window_metrics` de `harness.py`). Ninguno de los dos
  tramos lanza error si queda vacío (fechas fuera de rango de
  `retornos`) — devuelve `pd.Series` vacía en ese caso, es
  responsabilidad del llamador decidir qué hacer con una ventana sin
  datos.

* `metricas_ventana(retornos: pd.Series) -> dict`: métricas de un solo
  tramo (TRAIN u OOS) de retornos diarios. Si `retornos` tiene menos de
  2 observaciones, devuelve
  `{"retorno_pct": None, "sharpe": None, "max_dd_pct": None, "n_observaciones": len(retornos)}`
  (`None`, no `NaN` — para que sea serializable a JSON tal cual, mismo
  criterio que `harness.window_metrics`). Si no:
  - `equity_relativo = (1 + retornos).cumprod()` (arranca en el primer
    `1 + retornos.iloc[0]`, no en `1.0` — es un crecimiento relativo
    dentro del tramo, no una curva de equity con capital inicial).
  - `retorno_pct = (equity_relativo.iloc[-1] / 1.0 - 1) * 100` —
    **cuidado**: esto NO es `(equity_relativo.iloc[-1] /
    equity_relativo.iloc[0] - 1) * 100`, porque `equity_relativo` ya
    arranca aplicando el primer retorno, no en 1.0 — el retorno total
    correcto del tramo completo es
    `equity_relativo.iloc[-1] - 1`, multiplicado por 100.
  - `sharpe`: `retornos.std(ddof=1)`; si es `0`, `sharpe = 0.0`; si no,
    `retornos.mean() / retornos.std(ddof=1) * np.sqrt(252)` (mismo
    criterio "neutral, no indefinido" que `baseline.sharpe`, replicado
    aquí sin `rf` — las ventanas de EXP-003 nunca restaron tasa libre
    de riesgo).
  - `max_dd_pct`: `peak = equity_relativo.cummax()`,
    `dd = (peak - equity_relativo) / peak`, `max_dd_pct = dd.max() * 100`.
  - `n_observaciones = len(retornos)`.
  - Todos los valores numéricos del dict redondeados a 4 decimales
    (`round(x, 4)`) — mismo nivel de precisión que el resto del
    pipeline (`build_baseline.py` usa 2-4 decimales en sus JSON).

* `ventanas_positivas(metricas_por_ventana: list[dict]) -> int`: cuenta
  cuántos elementos de `metricas_por_ventana` (cada uno formato de
  `metricas_ventana`) tienen `sharpe` no `None` y `> 0`.

* `aporte_maximo_pct(metricas_por_ventana: list[dict]) -> float | None`:
  replica exacta de `aporte_maximo_de_una_ventana` de
  `harness.py`/`capa1_walkforward.py`: convierte cada `retorno_pct` (si
  es `None`, se trata como `0.0` para el factor de crecimiento, nunca se
  excluye la ventana del cálculo) a un factor de crecimiento `1 +
  retorno_pct / 100`; `log_total = sum(log(f) for f in factores if f >
  0)`; si `log_total <= 0`, devuelve `None` (no tiene sentido repartir
  "% del retorno" cuando el producto compuesto total no fue positivo);
  si no, devuelve
  `round(max(log(f) if f > 0 else 0.0 for f in factores) / log_total * 100, 2)`.

## `prl.portfolio_architecture.evaluation`

Dos piezas independientes: la etiqueta walk-forward (adaptación
explícita del criterio de EXP-003 Capa 1) y el Deflated Sharpe Ratio
(misma fórmula exacta ya usada en `prl.reverse_winners.evaluation` y
`prl.short_pressure.evaluation` — se replica aquí, no se importa de
esos paquetes de otro experimento: mismo patrón de duplicación
declarada que ya usa el proyecto entre experimentos distintos). Importa
`scipy.stats.norm` además de `pandas`/`numpy`/`math` — es la única
excepción a "solo pandas/numpy/typing/dataclasses" de los módulos
anteriores, igual que en esos dos experimentos previos. No importa
`adapters`, `baseline`, `portfolios` ni `backtest`. Tests en
`tests/portfolio_architecture/test_portfolio_architecture_evaluation.py`.

* `etiqueta_walkforward(ventanas_positivas: int, total_ventanas: int, aporte_maximo_pct: float | None, alguna_ventana_insuficiente: bool) -> str`:

  **Adaptación explícita y declarada del criterio de EXP-003 Capa 1**:
  el original descartaba una ventana por "<10 operaciones" (cuenta de
  trades discretos de una sola estrategia); aquí los portafolios son
  mezclas de retornos diarios con rebalanceo implícito, sin trades
  discretos que contar — por eso el gate de datos insuficientes lo pasa
  ya calculado el llamador (`alguna_ventana_insuficiente`, `True` si
  cualquier ventana de `backtest.metricas_ventana` devolvió `sharpe:
  None`), no se recalcula aquí.

  `ValueError` si `total_ventanas != 5` (este criterio está calibrado
  específicamente para el esquema de 5 ventanas de `PREREGISTRATION.md`
  — no es un parámetro libre). `ValueError` si `ventanas_positivas < 0`
  o `ventanas_positivas > total_ventanas`.

  1. Si `alguna_ventana_insuficiente`: `"INCONCLUSIVE (ventana con datos insuficientes)"`.
  2. Si no, y `ventanas_positivas == 3`: `"INCONCLUSIVE (exactamente 3/5 ventanas positivas)"`.
  3. Si no, y `ventanas_positivas >= 4`:
     - si `aporte_maximo_pct is not None and aporte_maximo_pct > 60`:
       `"INCONCLUSIVE (>=4/5 positivas pero una ventana aporta más del 60% del retorno compuesto)"`.
     - si no: `"VALIDATED"`.
  4. Si no (`ventanas_positivas <= 2`): `"REJECTED"`.

* `deflated_sharpe_ratio(retornos: pd.Series, n_trials: int) -> float`:
  réplica exacta de Bailey & López de Prado, mismas fórmulas ya en
  producción en este repositorio (`prl.reverse_winners.evaluation`):
  - `n = len(retornos)`, `sr = retornos.mean() / retornos.std(ddof=1)`,
    `g3 = retornos.skew()`, `g4 = retornos.kurt() + 3.0`.
  - `sr_std = sqrt((1 - g3*sr + (g4-1)/4*sr**2) / (n - 1))`.
  - Si `n_trials <= 1`: `sr0 = 0.0`. Si no (`gamma = 0.5772156649015329`,
    la constante de Euler-Mascheroni):
    `sr0 = sr_std * ((1-gamma)*Φ⁻¹(1 - 1/n_trials) + gamma*Φ⁻¹(1 - 1/(n_trials*e)))`
    (`Φ⁻¹ = scipy.stats.norm.ppf`, `e = math.e`).
  - Resultado: `Φ((sr - sr0) / sr_std)` (`scipy.stats.norm.cdf`).
  No se agrega ningún manejo especial de `NaN`/`ValueError` más allá de
  lo que esta fórmula ya produce naturalmente (mismo comportamiento que
  las dos copias existentes — no se endurece el contrato aquí).

## `prl.portfolio_architecture.exp008` (orquestador)

A diferencia de los 5 módulos anteriores, **este sí importa** a
`prl.portfolio_architecture.{adapters, baseline, portfolios, backtest, evaluation}`
— su trabajo es conectarlos con los datos reales ya congelados en
`data/` (mismo patrón que `prl.growth_max.exp002`/
`prl.reverse_winners.exp005`). Hace E/S (lee los 2 JSON de `data_dir`,
escribe `run_dir/results.json`) y usa `json`/`pathlib` además de
`pandas`/`numpy`. Debe ser **determinista**: mismas entradas → mismo
`results.json` byte a byte. Tests en
`tests/portfolio_architecture/test_portfolio_architecture_exp008.py`
con fixtures JSON sintéticas pequeñas (nunca los datos reales de
`data/` — eso se corre aparte, a mano, sobre el resultado ya
mergeado).

**Alcance de esta primera versión — declarado explícito, no un
recorte en silencio:** evalúa la grilla de 146 combinaciones (A-D) +
P1 (Equal Weight) + P2 (Volatility Weight) = hasta 148 configuraciones
(menos si alguna de P1/P2 coincide exactamente con un punto de la
grilla — ver recuento de `n_trials` abajo). El overlay E, P3 (Risk
Parity), P7 (Baseline+Overlay) y las selecciones post-hoc P4/P5/P6/P8
quedan para una iteración posterior de este mismo módulo.

### `run(data_dir: Path, run_dir: Path) -> dict`

Escribe `run_dir/results.json` (`NaN`/`NaT` → `null`) y lo devuelve.
Pasos:

1. **Cargar candidatas**: lee `data_dir/baseline_p0_full_period.json`.
   Para cada una de las 4 claves de `candidatas_a_d_capital_pleno`
   (`A_time_series_momentum`, `B_trend_following`,
   `C_momentum_breakout`, `D_mean_reversion_rsi2`), convierte su
   `["serie"]` con `adapters.serie_a_dataframe` → `curvas_candidatas:
   dict[str, pd.DataFrame]` (se conserva, no solo los retornos: la
   volatilidad individual del paso 2 se calcula sobre esta curva
   directamente, **nunca** reconstruyendo una curva con
   `adapters.equity_desde_retornos` a partir de los retornos — esos
   retornos, al venir de `adapters.retornos_diarios`, traen `NaN` en la
   primera fila por diseño, y `equity_desde_retornos` propaga ese `NaN`
   para siempre vía `cumprod`; sería un `NaN` silencioso, no un error,
   muy fácil de pasar por alto). Aparte, cada curva también se convierte
   con `adapters.retornos_diarios` → `retornos_candidatas: dict[str,
   pd.Series]`, que sí se usa para combinar (en `adapters.combinar_portafolio`
   el `NaN` de la primera fila se descarta correctamente por el
   `dropna()` tras alinear).
2. **Grilla + nombrados**:
   - `candidatas = ["A_time_series_momentum", "B_trend_following", "C_momentum_breakout", "D_mean_reversion_rsi2"]` (este orden exacto, no otro — determina el orden de `portfolios.grilla_pesos`).
   - `grilla = portfolios.grilla_pesos(candidatas, paso=0.1, peso_maximo=0.5)` (146 elementos).
   - `vol = {c: baseline.volatilidad_anualizada(curvas_candidatas[c]) for c in candidatas}` (sobre la curva original del paso 1, no un round-trip retornos→equity).
   - `nombrados = [("P1_equal_weight", portfolios.pesos_equal_weight(candidatas)), ("P2_volatility_weight", portfolios.pesos_volatility_weight(vol))]`.
   - `configuraciones`: la lista `[(f"grilla_{i:03d}", pesos) for i, pesos in enumerate(grilla)] + nombrados` — en ese orden exacto (grilla primero, en su propio orden, luego P1, luego P2).
   - `n_trials = len(configuraciones)` (no se deduplica aunque P1/P2
     coincidan por valor con un punto de la grilla — cada entrada de
     `configuraciones` es un intento real, se cuenta tal cual).
3. **Por cada configuración** (`nombre`, `pesos`):
   - **Periodo completo**: `retornos_combinados =
     adapters.combinar_portafolio(retornos_candidatas, pesos)`;
     `curva = adapters.equity_desde_retornos(retornos_combinados, 100.0)`.
     Métricas: `cagr`, `max_drawdown`, `volatilidad_anualizada`,
     `sharpe`, `sortino`, `calmar`, `var_historico(nivel=0.95)`,
     `cvar_historico(nivel=0.95)` — todas de `baseline`, sobre `curva`.
   - **DSR**: `evaluation.deflated_sharpe_ratio(retornos_combinados, n_trials)`.
   - **Walk-forward**: lee `data_dir/rolling_windows_por_candidata.json`.
     Para cada una de las 5 ventanas (mismo índice de ventana en las 4
     candidatas — ya verificado que comparten `train_start`/
     `test_start`/`test_end` exactos, no se reconcilian si no
     coincidieran: `ValueError` explícito si algún `test_start`/
     `test_end` difiere entre candidatas para el mismo número de
     ventana):
     1. Para cada candidata, `adapters.serie_a_dataframe` +
        `adapters.retornos_diarios` de su `curva_train_a_test`.
     2. `adapters.combinar_portafolio(..., pesos)` → retornos
        combinados de la ventana completa (train+test).
     3. `backtest.dividir_train_oos(retornos_ventana, train_start, test_start, test_end)`
        → `(train, oos)` (`train` no se usa en esta versión — está
        disponible para una iteración futura que seleccione pesos
        óptimos en TRAIN; aquí los pesos ya vienen fijos de la grilla).
     4. `backtest.metricas_ventana(oos)`.
   - `ventanas_positivas = backtest.ventanas_positivas(metricas_5_ventanas)`.
   - `alguna_insuficiente = any(m["sharpe"] is None for m in metricas_5_ventanas)`.
   - `aporte_max = backtest.aporte_maximo_pct(metricas_5_ventanas)`.
   - `etiqueta = evaluation.etiqueta_walkforward(ventanas_positivas, 5, aporte_max, alguna_insuficiente)`.
4. **Salida**: `{"n_trials": n_trials, "candidatas": candidatas, "configuraciones": [{"nombre": ..., "pesos": ..., "metricas_periodo_completo": {...}, "dsr": ..., "ventanas_oos": [...5 dicts...], "ventanas_positivas": ..., "aporte_maximo_ventana_pct": ..., "etiqueta_walkforward": ...} for cada configuración]}`.
   Las configuraciones se escriben **en el mismo orden** en que se
   procesaron (grilla, luego P1, luego P2) — nunca reordenadas por
   ningún criterio de desempeño.

### Adenda (2026-12-24): `run_estudio_completo` — overlay E, P3-P8, 300 configuraciones

`run()` NO se modifica (sigue intacta, sus tests siguen pasando sin
cambios). Se agrega `run_estudio_completo(data_dir, run_dir) -> dict`,
que lee un tercer archivo de entrada además de los dos de `run()`:
`data_dir/overlay_exposure_e.json` (`{"serie": [{"date", "score",
"level", "exposure"}, ...]}`, exposición en `[0, 1]`, mismas fechas que
`baseline_p0_full_period.json`). Produce 300 configuraciones:

- `grilla_{i:03d}` (146, sin overlay) y `grilla_overlay_{i:03d}` (146,
  con `adapters.aplicar_overlay` sobre el retorno ya combinado) — mismo
  orden 0..145 en ambos bloques, grilla sin overlay primero.
- `P1_equal_weight`, `P2_volatility_weight` (idénticos a `run()`).
- `P3_risk_parity`, `P4_calmar_optimization`, `P5_sharpe_optimization`,
  `P6_minimum_drawdown`, `P7_baseline_overlay`,
  `P8_mejor_restringido_por_robustez`.

`n_trials = 300` (`len(configuraciones)`, sin deduplicar, mismo
criterio que `run()`). Las 148 configuraciones heredadas de `run()`
(grilla sin overlay + P1 + P2) deben reproducir **exactamente** los
mismos `pesos`/`metricas_periodo_completo`/`ventanas_oos`/
`etiqueta_walkforward` que `run()` — solo `dsr` cambia (nuevo
`n_trials`). Verificado en
`tests/portfolio_architecture/test_portfolio_architecture_exp008.py`
comparando ambas funciones sobre el mismo fixture.

**P0/grilla/P1/P2 (y P7, pesos fijos de producción + overlay) son
"fijas":** un único peso, sin ninguna dependencia de datos — igual
mecanismo que `run()`.

**P3-P6 y P8 seleccionan pesos POR VENTANA, no con un único peso
global**, porque las 5 ventanas de TRAIN se solapan entre sí y el TRAIN
de una ventana posterior se solapa con el OOS de una ventana anterior
— agrupar las 5 TRAIN en una sola selección filtraría información de
OOS hacia la selección de pesos, violando la regla de
`PREREGISTRATION.md` ("ningún resultado OOS de una ventana retroalimenta
la selección de pesos de otra"). Cada ventana usa EXCLUSIVAMENTE su
propio TRAIN de 12 meses:

- **P3:** `portfolios.pesos_risk_parity` sobre la covarianza de los
  retornos diarios de TRAIN de las 4 candidatas (alineados por
  intersección + `dropna`, igual criterio que `adapters.combinar_portafolio`).
- **P4/P5/P6:** argmax Calmar / argmax Sharpe / argmin Max Drawdown de
  TRAIN sobre las 146 combinaciones de `portfolios.grilla_pesos`,
  ignorando combinaciones con métrica `NaN` en TRAIN; si todas dan
  `NaN`, respaldo documentado a `pesos_equal_weight` (campo
  `"respaldo_equal_weight": true` en el resultado, nunca en silencio).
- **P8:** igual que P4, restringido al subconjunto "robusto" de la
  grilla: una combinación es robusta si su Calmar de TRAIN no es más
  del doble del peor de sus vecinos inmediatos
  (`portfolios.vecinos_grilla`, ±10pp en una candidata/∓10pp en otra,
  ambos con Calmar de TRAIN definido y positivo). Si ninguna es
  robusta, mismo respaldo documentado a equal weight.

Cada configuración "por ventana" reporta `pesos_por_ventana` (5
dicts, uno por ventana, con su propio `respaldo_equal_weight` y
metadatos de la selección), `pesos_descriptivos_full_period` (los de
la ventana 5, los más recientes), `metricas_periodo_completo` calculada
con esos pesos de la ventana 5 aplicados a TODO el periodo —
marcada explícitamente `"metricas_periodo_completo_es_descriptivo": true`,
nunca presentada como walk-forward-válida—, y `oos_realizado`: una
curva de retornos OOS SIN solape, construida tomando de cada ventana
solo el tramo `[test_start(ventana), test_start(ventana siguiente))`
(la última ventana aporta hasta su propio `test_end`), cambiando de
pesos exactamente en cada punto de reoptimización — simula un
despliegue walk-forward real. El `dsr` de estas 5 configuraciones se
calcula sobre `oos_realizado`, no sobre el periodo completo
descriptivo (para no mezclar varianza de TRAIN en el Sharpe que
alimenta el DSR). `ventanas_oos`/`ventanas_positivas`/
`aporte_maximo_ventana_pct`/`etiqueta_walkforward` siguen calculándose
igual que siempre, sobre las 5 ventanas completas de 6 meses cada una
(no sobre los tramos de 4 meses de `oos_realizado`), para no perder
comparabilidad con el resto del estudio.

Esta función (y sus helpers privados) se escribió a mano, no vía el
ciclo DeepSeek-TDD que sí se usó para `adapters.aplicar_overlay` y
`portfolios.pesos_risk_parity`/`vecinos_grilla` — dada la importancia
crítica de no filtrar información OOS entre ventanas que se solapan,
se priorizó verificación manual exhaustiva (tests + comparación
numérica directa contra `runs/exp008_grilla_20261206/results.json`)
sobre el ciclo automático. Declarado explícito en el código
(docstring de la sección) y aquí, no en silencio.
