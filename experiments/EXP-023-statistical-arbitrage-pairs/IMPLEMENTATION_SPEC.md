# EXP-023 — Contrato de implementación (lo que debe cumplir el código)

Mismo criterio que `EXP-013/IMPLEMENTATION_SPEC.md`: fija el "cómo"
concreto que `PREREGISTRATION.md` deja abierto — no modifica ninguna
hipótesis, split ni umbral de éxito del pre-registro.
`rolling(..., min_periods=ventana)` en todo lo que requiera historia
completa: antes de eso, `NaN`, nunca un valor con menos datos de los que
pide el parámetro.

**Regla no negociable de esta sesión** (advertencia de
TESTS_PASAN/EXP-011/EXP-017): `prl.pairs_trading.evaluation` debe
importar y usar literalmente `prl.stats.deflated_sharpe_ratio` y
`prl.stats.percentil_real_vs_placebo` (nunca reimplementar la fórmula), y
`prl.pairs_trading.orchestrator` debe reutilizar literalmente
`prl.growth_max.backtest.ejecutar_backtest`/`prl.growth_max.backtest.metricas`
para TODO backtest (el par real, cada benchmark, el par de control, cada
réplica de placebo) — nunca un motor de backtest nuevo. `prl.pairs_trading.cointegration`
(ya escrito, no por DeepSeek — ver commit previo) tampoco se reimplementa:
se importa y se usa tal cual.

## Decisiones de diseño fijadas aquí (antes de ver resultados de backtest)

1. **Retorno diario**: `adj_close.pct_change()` por activo, consistente
   con el resto del laboratorio.
2. **Calendario de un par**: intersección de los índices de
   `precio_a`/`precio_b`, recortado a `[discovery_start, locked_end]`.
3. **Hedge ratio estático**: `prl.pairs_trading.cointegration.hedge_ratio_ols(precio_a, precio_b)`
   sobre el tramo de discovery ÚNICAMENTE — `alpha`/`beta` resultantes se
   usan sin cambios en validation y locked-test (nunca recalculado fuera
   de discovery; fuera de alcance de v1: Kalman/hedge ratio dinámico).
4. **Spread**: `prl.pairs_trading.cointegration.spread(precio_a, precio_b, alpha, beta)`
   sobre el calendario completo del par.
5. **Z-score móvil**: `(spread - spread.rolling(ventana, min_periods=ventana).mean()) / spread.rolling(ventana, min_periods=ventana).std()`.
   `NaN` antes de completar `ventana`. Si la desviación móvil es `0.0` en
   algún punto (spread constante en esa ventana): `NaN` en ese punto (no
   se propaga una división por cero).
6. **Señal de posición (estado, una sola pata de decisión por día,
   z=0 como única salida — grilla no tiene un segundo modo de salida)**:
   - Estado `0` (plano) inicial. Para cada fecha `t` en orden ascendente,
     con el estado previo `s`:
     - Si `z_t` es `NaN`: el estado NO cambia (se mantiene `s`) — nunca se
       abre ni se cierra una posición sin z-score definido.
     - Si `s == 0`: `s' = +1` si `z_t <= -entrada_z`; `s' = -1` si
       `z_t >= entrada_z`; si no, `s' = 0`.
     - Si `s == +1`: `s' = 0` si `z_t >= 0.0`; si no, `s' = +1` (se
       mantiene la posición).
     - Si `s == -1`: `s' = 0` si `z_t <= 0.0`; si no, `s' = -1`.
   - `+1` = "largo el spread" (largo `activo_a`, corto `beta*activo_b`).
     `-1` = "corto el spread" (corto `activo_a`, largo `beta*activo_b`).
   - La posición decidida en `t` con `z_t` se aplica el día `t+1` — el
     rezago lo aplica `ejecutar_backtest` internamente
     (`pesos.shift(1)`), esta función NO rezaga nada por su cuenta.
7. **Tamaño de posición (dólar-neutral normalizado por el hedge ratio,
   decisión declarada aquí, antes de ver resultados)**: dado el estado
   `s_t` (`{-1,0,1}`) y el hedge ratio `beta` (fijo, de discovery):
   `denom = 1 + abs(beta)`; `peso_a_t = s_t / denom`;
   `peso_b_t = -s_t * beta / denom`. Exposición bruta total `|peso_a| +
   |peso_b| = 1` cuando hay posición abierta, `0` cuando está plano —
   mismo nivel de apalancamiento (1x) para cualquier par,
   independientemente de la magnitud de `beta`. Este es el punto donde
   el costo de las DOS patas se contabiliza correctamente: `turnover` en
   `ejecutar_backtest` es `sum(abs(diff(pesos)))` sobre AMBAS columnas, así
   que abrir/cerrar la posición de un par siempre carga el costo de las
   dos patas simultáneas, nunca solo una.
8. **Costos**: `costo_por_lado = 0.001` (0.05% comisión + 0.05% slippage,
   `METHODOLOGY.md`/`PREREGISTRATION.md`), vía
   `prl.growth_max.backtest.ejecutar_backtest` (el turnover ya lo calcula
   esa función). `costo_apalancamiento` = `Series` de ceros (sin
   apalancamiento declarado más allá del 1x de la posición del par).
9. **Benchmarks, TODOS vía el mismo motor** (nunca una fórmula especial
   para "buy & hold"): peso constante `1.0` en la columna del activo
   correspondiente (o `DTB3` para efectivo — ver punto 10), `0.0` en
   cualquier otra columna presente, sobre el mismo calendario del par —
   un único `turnover` al abrir en el primer día, cero después (sin
   rebalanceo). `SPY` buy & hold usa los mismos días del calendario del
   par (intersección con la serie de `SPY`, que cubre de sobra toda la
   ventana 2010-2026).
10. **Efectivo**: mismo mecanismo que `EXP-013/IMPLEMENTATION_SPEC.md`
    punto 3 — `DTB3` (FRED, `data/raw/DTB3.parquet`, columna `value`,
    % anualizado) alineado al calendario con último valor conocido
    (`<=` la fecha, nunca futuro) y convertido a retorno diario
    `(1 + value/100) ** (1/252) - 1`. Backtesteado con el mismo motor
    (peso constante `1.0` en una columna `"cash"` cuyo "retorno" es esa
    serie diaria).
11. **Selección de variante ganadora por par**: entre las 4 variantes de
    `grid.build_grid()`, la de mayor `metricas(ret.loc[validation])["sharpe"]`
    — `NaN` se trata como `-inf` (mismo criterio que EXP-011/013, nunca
    gana una variante sin Sharpe definido). Empate exacto → la primera en
    el orden de `build_grid()` (determinista).
12. **"Supera un benchmark"**: por `CAGR` del locked-test (mismo criterio
    que `EXP-013/IMPLEMENTATION_SPEC.md` punto 17 — el pre-registro no
    especifica la métrica).
13. **Par de control ("par aleatorio", benchmark específico de esta
    familia)**: `XLP`-`XLK` (Consumer Staples vs. Technology), elegido
    ANTES de correr el filtro de cointegración real por no compartir
    cadena de suministro ni sensibilidad declarada al ciclo económico (a
    diferencia de, p. ej., XLE-XLI por insumos energéticos industriales).
    Se corre con la MISMA función (`correr_par`), sin pasar por el
    filtro de cointegración de discovery (el punto del control es
    precisamente confirmar que la ventaja, si existe, viene de
    cointegración real y no de reversión a la media genérica de
    cualquier spread) — su propio hedge ratio sale de la misma OLS de
    discovery igual, y compite su propia grilla de 4 variantes por
    Sharpe de validation igual que cualquier par real.
14. **Pool de placebo**: los pares candidatos de los 23 declarados que
    NO sobrevivieron el filtro de discovery y que NO son el par de
    control (en la corrida real, 23 - 1 sobreviviente - 1 control = 21
    pares). Para cada uno: hedge ratio de SU PROPIA OLS de discovery,
    backtest de la variante GANADORA real (mismos `entrada_z`/`ventana`
    del mejor par sobreviviente, no su propia grilla) recortado a
    locked-test, `metricas(...)["sharpe"]`. `n_placebos = len(pool)`
    (declarar explícitamente si es chico — no se infla con bootstrap
    adicional, es el tamaño real disponible del universo acotado de
    ETFs). Un pool de tamaño 0 (si todos los 23 pares sobrevivieran o
    fueran el control, caso extremo) → `control_aplicable=False`,
    declarado, no una excepción.
15. **Ruptura estructural (declarado en `PREREGISTRATION.md`, nunca
    oculto)**: para cada par QUE SE CORRE (sobrevivientes + control),
    `cointegration.engle_granger_test` corrido DE NUEVO, descriptivo
    (nunca como un segundo filtro — ya pasó o no pasó discovery, eso no
    cambia), sobre el tramo de validation y sobre el tramo de
    locked-test por separado (cada uno con sus propios precios de esa
    ventana, sin usar el hedge ratio de discovery — es una prueba EG
    nueva e independiente en cada tramo). `cointegra_validation`/
    `cointegra_locked` = `pvalue < 0.05` de cada prueba. Si alguna de las
    2 pruebas tiene menos de 20 observaciones comunes (tramo
    extremadamente corto): `None` en vez de lanzar excepción, declarado
    como "no evaluable" (no cuenta como ruptura ni como sostenida).
16. **Grilla cerrada**: `ENTRADA_Z = (1.5, 2.0)`, `VENTANA = (60, 120)` —
    2×2=4 variantes por par, exactamente como fija `PREREGISTRATION.md`.
17. **DSR**: `n_trials` se pasa explícito desde el orquestador de nivel
    superior = `n_pares_sobrevivientes_discovery * 4` (en la corrida
    real, `1 * 4 = 4`) — nunca calculado dentro de `correr_par` (que no
    sabe cuántos pares sobrevivieron en total).
18. **Etiqueta del par ganador** (ver `evaluation.etiqueta_par` abajo):
    usa el texto literal de los 3 criterios de `PREREGISTRATION.md`
    ("Criterios de éxito"): `REJECTED` si no supera ALGÚN benchmark (de
    la lista completa: cada pata individual, SPY, efectivo, Y el par de
    control), o si `DSR < 0.5` (estricto, texto literal del
    pre-registro — distinto del `<=0.5` de `EXP-013`, que no aplica
    aquí), o si la cointegración se rompe (`cointegra_validation is
    False` o `cointegra_locked is False`). `VALIDATED` si supera TODOS
    los benchmarks, `DSR > 0.95`, el placebo distingue
    (`placebo_distingue is True`), y la cointegración se sostiene en
    discovery (ya es `True` por construcción: pasó el filtro) Y
    validation Y locked-test (las 3, ninguna `None`/`False`).
    `INCONCLUSIVE` en cualquier otro caso (incluye `None` en cualquier
    chequeo de cointegración, `DSR` `NaN`, placebo no aplicable).

## `prl.pairs_trading.signals`

Tests en `tests/pairs_trading/test_signals.py`. Solo `pandas`, `numpy`,
`typing`.

* `zscore_movil(spread: pd.Series, ventana: int) -> pd.Series`: punto 5
  arriba. `ValueError` si `ventana <= 0`.
* `generar_posiciones(z: pd.Series, entrada_z: float) -> pd.Series`:
  punto 6 arriba, `int` `{-1,0,1}` por fecha, mismo índice que `z`.
  `ValueError` si `entrada_z <= 0`.
* `pesos_del_par(posiciones: pd.Series, beta: float, activo_a: str, activo_b: str) -> pd.DataFrame`:
  punto 7 arriba. `DataFrame` índice = `posiciones.index`, columnas
  EXACTAMENTE `[activo_a, activo_b]` en ese orden. `ValueError` si
  `activo_a == activo_b`.

### Casos de prueba obligatorios

1. `zscore_movil`: serie sintética con media/desviación conocida,
   verificar valores a mano; `NaN` antes de `ventana`; ventana con
   desviación cero → `NaN` en ese punto, no `inf`/excepción; `ventana<=0`
   → `ValueError`.
2. `generar_posiciones`: cruce hacia abajo de `-entrada_z` desde plano
   (abre largo); cruce hacia arriba de `+entrada_z` desde plano (abre
   corto); posición larga que se mantiene mientras `z<0` y cierra
   exactamente en `z==0` (`>=0.0` cuenta como cierre); posición corta
   análoga (`<=0.0` cierra); `NaN` en medio de una posición abierta no la
   cierra (se mantiene); `NaN` mientras está plano no abre nada;
   `entrada_z<=0` → `ValueError`.
3. `pesos_del_par`: `beta` positivo y negativo verificados a mano
   (`denom=1+abs(beta)`); posición `0` → pesos `(0.0, 0.0)`; columnas en
   el orden exacto `[activo_a, activo_b]`; `activo_a==activo_b` →
   `ValueError`.

## `prl.pairs_trading.grid`

Tests en `tests/pairs_trading/test_grid.py`. Solo `itertools`, `typing`.

* Constantes `ENTRADA_Z: tuple[float, ...] = (1.5, 2.0)`,
  `VENTANA: tuple[int, ...] = (60, 120)`.
* `build_grid() -> list[dict]`: `itertools.product(ENTRADA_Z, VENTANA)`,
  **4 elementos**, cada uno `{"variant_id": str, "entrada_z": float,
  "ventana": int}`. `variant_id = f"z{entrada_z}_w{ventana}"`. Todos los
  `variant_id` únicos, en el orden del producto cartesiano (primero
  `entrada_z`, luego `ventana` — determinismo del criterio de empate del
  punto 11).

### Casos de prueba obligatorios

1. Tamaño exacto (4); `variant_id` únicos; los 4 elementos verificados a
   mano uno por uno (valores y orden).

## `prl.pairs_trading.evaluation`

Tests en `tests/pairs_trading/test_evaluation.py`. Solo `pandas`,
`numpy`, `typing`, y **literalmente**
`from prl.stats import deflated_sharpe_ratio, percentil_real_vs_placebo`
(un test debe hacer `monkeypatch` de ambas y verificar que se invocan con
los argumentos exactos, no que se recalcula la fórmula).

* `dsr_par(ret_neto: pd.Series, n_trials: int) -> float`: `return
  deflated_sharpe_ratio(ret_neto, n_trials)` — passthrough literal.
* `placebo_percentil(sharpe_real: float, sharpes_placebo: list[float]) -> dict`:
  si `sharpes_placebo` está vacío: `{"n_placebos": 0, "percentil_real":
  float("nan"), "control_aplicable": False, "placebo_distingue": None}`.
  Si no: `percentil = percentil_real_vs_placebo(sharpe_real,
  np.array(sharpes_placebo))` (literal); `placebo_distingue = bool(percentil >= 0.95)`.
  Devuelve `{"n_placebos": len(sharpes_placebo), "percentil_real":
  percentil, "control_aplicable": True, "placebo_distingue": placebo_distingue}`.
* `supera_benchmarks(cagr_real: float, cagr_benchmarks: dict[str, float]) -> dict[str, bool]`:
  para cada clave de `cagr_benchmarks`, `bool(cagr_real > valor)` si
  `valor` no es `NaN`, si no `False` (un benchmark sin CAGR definido
  nunca cuenta como superado silenciosamente). Devuelve un `dict` con las
  MISMAS claves que `cagr_benchmarks`.
* `etiqueta_par(cagr_real: float, cagr_benchmarks: dict[str, float], dsr: float, placebo: dict, cointegra_validation: bool | None, cointegra_locked: bool | None) -> dict`:
  punto 18 de arriba. Calcula internamente `supera = supera_benchmarks(cagr_real, cagr_benchmarks)`.
  1. `REJECTED` si `not all(supera.values())` **o** (`not pd.isna(dsr)` **y** `dsr < 0.5`)
     **o** (`cointegra_validation is False`) **o** (`cointegra_locked is False`).
  2. `VALIDATED` si no cae en 1 **y** `all(supera.values())` **y**
     (`not pd.isna(dsr)` **y** `dsr > 0.95`) **y**
     `placebo.get("placebo_distingue") is True` **y**
     `cointegra_validation is True` **y** `cointegra_locked is True`.
  3. `INCONCLUSIVE` en cualquier otro caso.
  Devuelve `{"label": str, "supera_benchmarks": supera}` (el `motivo`
  detallado de por qué no se validó se arma en `orchestrator`/el script
  de corrida, no aquí — esta función solo decide la etiqueta).

### Casos de prueba obligatorios

1. `dsr_par`: monkeypatch que confirma la llamada exacta
   (`argumentos==(ret_neto, n_trials)`).
2. `placebo_percentil`: lista vacía (`control_aplicable=False`,
   `placebo_distingue=None`); caso con potencia calculado a mano;
   `percentil` justo en `0.95` (cuenta como distingue, `>=`); monkeypatch
   de `percentil_real_vs_placebo` confirmando la llamada.
3. `supera_benchmarks`: mezcla de benchmarks superados/no superados;
   benchmark con `NaN` → `False`.
4. `etiqueta_par`: los 3 niveles; casos borde de cada condición de
   `REJECTED` por separado (benchmark no superado, DSR bajo,
   `cointegra_validation=False`, `cointegra_locked=False` — cada uno
   solo, con el resto en estado "VALIDATED-like", para confirmar que
   CUALQUIERA de los 4 basta para `REJECTED`); `cointegra_*=None` nunca
   produce `REJECTED` por sí solo pero tampoco permite `VALIDATED`
   (queda `INCONCLUSIVE`).

## `prl.pairs_trading.orchestrator`

Importa `prl.pairs_trading.{cointegration, signals, grid, evaluation}`,
`prl.growth_max.backtest.{ejecutar_backtest, metricas}`,
`prl.stats.percentil_real_vs_placebo` (usado indirectamente vía
`evaluation`, pero el test de integración de monkeypatch debe cubrirlo).
Lee `.parquet` de `data/raw/` directamente (no reimplementa la
descarga). Determinista. Tests en
`tests/pairs_trading/test_orchestrator.py` (datos sintéticos, nunca lee
`data/raw/` real en los tests).

### `backtest_variante(precio_a, precio_b, nombre_a, nombre_b, discovery_start, discovery_end, entrada_z, ventana, costo_por_lado=0.001) -> dict`

1. Calendario = intersección de índices de `precio_a`/`precio_b`
   (completo, sin recortar a ningún tramo — el llamador recorta el
   resultado después).
2. `alpha, beta = cointegration.hedge_ratio_ols(precio_a.loc[discovery_start:discovery_end], precio_b.loc[discovery_start:discovery_end])` (tupla desempaquetada del dict de retorno).
3. `spread = cointegration.spread(precio_a, precio_b, alpha, beta)` sobre el calendario completo.
4. `z = signals.zscore_movil(spread, ventana)`.
5. `posiciones = signals.generar_posiciones(z, entrada_z)`.
6. `pesos = signals.pesos_del_par(posiciones, beta, nombre_a, nombre_b)`.
7. `retornos = DataFrame({nombre_a: precio_a.pct_change(), nombre_b: precio_b.pct_change()})` recortado al calendario (columnas en el mismo orden que `pesos`).
8. `costo_apalancamiento = pd.Series(0.0, index=retornos.index)`.
9. `resultado_bt = ejecutar_backtest(pesos, retornos, costo_apalancamiento, costo_por_lado)`.
10. Devuelve `{"alpha": alpha, "beta": beta, "ret": resultado_bt["ret"], "bt": resultado_bt}`.

### `backtest_benchmark(precio: pd.Series, nombre: str, calendario: pd.DatetimeIndex, costo_por_lado=0.001) -> pd.Series`

Peso constante `1.0` sobre `precio.pct_change()` recortado a
`calendario`, vía `ejecutar_backtest` (1 sola columna, punto 9 de
decisiones). Devuelve la columna `ret`.

### `backtest_cash(dtb3: pd.Series, calendario: pd.DatetimeIndex, costo_por_lado=0.001) -> pd.Series`

Alinea `dtb3` a `calendario` (último valor conocido `<=` fecha, nunca
futuro — mismo mecanismo que `EXP-013/rate_regime` para `DTB3`, pero sin
depender de ese módulo: implementación propia aquí, 3-4 líneas con
`reindex(method="ffill")` tras unir índices), convierte a retorno diario
(`(1+value/100)**(1/252)-1`), corre vía `ejecutar_backtest` con peso
constante `1.0` en una columna `"cash"`.

### `correr_par(precio_a, precio_b, nombre_a, nombre_b, dtb3, precio_spy, discovery_start, discovery_end, validation_end, locked_end, n_trials, costo_por_lado=0.001, run_dir=None) -> dict`

1. Para cada variante de `grid.build_grid()`: `backtest_variante(...)` →
   `metricas(ret.loc[validation_end_slice])["sharpe"]` (`NaN`→`-inf`).
   Variante ganadora = mayor Sharpe (punto 11).
2. `ret_ganadora` = la serie `ret` completa de la variante ganadora.
   `metr_validation`/`metr_locked` = `metricas(...)` recortado a cada
   tramo.
3. Benchmarks en locked-test: `backtest_benchmark(precio_a, ...)`,
   `backtest_benchmark(precio_b, ...)`, `backtest_benchmark(precio_spy, ...)`,
   `backtest_cash(dtb3, ...)` — los 4 recortados al calendario de
   locked-test del par, `metricas(...)["cagr"]` de cada uno.
4. Ruptura estructural (punto 15): `cointegration.engle_granger_test` en
   el tramo de validation y en el de locked-test de `precio_a`/`precio_b`
   por separado; `None` si `ValueError` (menos de 20 observaciones) en
   vez de propagar la excepción.
5. `dsr = evaluation.dsr_par(ret_ganadora.loc[locked_slice], n_trials)`.
6. Si `run_dir` no es `None`, escribe `run_dir/results.json` parcial (el
   placebo y la etiqueta final se agregan en el orquestador de nivel
   superior, que sí conoce el pool completo de pares).
7. Devuelve un `dict` con TODO lo anterior: `variant_id_ganador`,
   `parametros_ganador` (`entrada_z`,`ventana`), `alpha`, `beta`,
   `metr_validation`, `metr_locked`, `cagr_benchmarks` (dict con claves
   `nombre_a`, `nombre_b`, `"SPY"`, `"cash"`), `dsr`,
   `cointegra_validation`, `cointegra_locked`, `pvalue_validation`,
   `pvalue_locked`.

### `correr_exp023(precios: dict[str, pd.Series], dtb3: pd.Series, precio_spy: pd.Series, pares_candidatos: list[tuple[str, str]], par_control: tuple[str, str], discovery_start, discovery_end, validation_end, locked_end, costo_por_lado=0.001, run_dir=None) -> dict`

1. Para cada par de `pares_candidatos`: `cointegration.engle_granger_test`
   sobre el tramo de discovery de ese par → `pvalue`, `cointegrado_p05`.
2. `sobrevivientes` = pares con `cointegrado_p05 is True`.
3. Si `len(sobrevivientes) == 0`: devuelve de inmediato
   `{"label_global": "INCONCLUSIVE", "motivo_global": "ningun_par_paso_filtro_discovery", "discovery": {...resultados de los 23...}}`
   (punto de `PREREGISTRATION.md`: resultado legítimo, no se fuerza nada
   más). Si `run_dir` no es `None`, igual escribe `results.json` con esto.
4. `n_trials = len(sobrevivientes) * 4`.
5. Para cada par sobreviviente: `correr_par(..., n_trials=n_trials)`.
6. `mejor_par` = el sobreviviente de mayor
   `metr_validation["sharpe"]` de su variante ganadora (`NaN`→`-inf`,
   empate → el primero en el orden de `pares_candidatos`).
7. `resultado_control = correr_par(*par_control, ..., n_trials=n_trials)`
   (se corre SIEMPRE, sin pasar por el filtro — punto 13).
8. `cagr_benchmarks` del `mejor_par` += `{"par_aleatorio":
   resultado_control["metr_locked"]["cagr"]}` (se agrega al dict de
   benchmarks ya calculado en el paso 5 para ese par).
9. Pool de placebo (punto 14) = `pares_candidatos` menos
   `sobrevivientes` menos `par_control`. Para cada uno:
   `backtest_variante(..., entrada_z=parametros_ganador_mejor_par["entrada_z"], ventana=parametros_ganador_mejor_par["ventana"])`
   recortado a locked-test → `metricas(...)["sharpe"]`.
10. `placebo = evaluation.placebo_percentil(mejor_par["metr_locked"]["sharpe"], sharpes_del_pool)`.
11. `etiqueta = evaluation.etiqueta_par(mejor_par["metr_locked"]["cagr"], mejor_par["cagr_benchmarks"], mejor_par["dsr"], placebo, mejor_par["cointegra_validation"], mejor_par["cointegra_locked"])`.
12. Si `run_dir` no es `None`, escribe `run_dir/results.json` con:
    `discovery` (pvalue/cointegrado_p05 de los 23 pares),
    `sobrevivientes`, `n_trials`, `par_control`, `resultados_por_par`
    (dict par→resultado completo de `correr_par`, para TODOS los
    sobrevivientes), `resultado_control`, `mejor_par_id`, `placebo`
    (incluye `n_placebos` y de qué pares salió el pool), `label_global`,
    `supera_benchmarks`, `fechas`, `notes`.

### Casos de prueba obligatorios (integración, datos sintéticos)

1. `backtest_variante`/`correr_par` con 2 series sintéticas
   cointegradas por construcción (mismo patrón que
   `test_cointegration.py`): corre sin error, variante ganadora definida,
   métricas de validation/locked presentes.
2. Determinismo: 2 corridas, mismo resultado byte a byte.
3. Monkeypatch de `prl.growth_max.backtest.ejecutar_backtest` y de
   `prl.pairs_trading.evaluation.dsr_par`/`percentil_real_vs_placebo`:
   confirmar que `orchestrator` los invoca en vez de reimplementar
   backtest/estadística — la verificación "no negociable" de esta
   sesión, con un test real.
4. `correr_exp023` con un universo sintético donde NINGÚN par cointegra
   en discovery (construir series independientes a propósito) →
   `label_global=="INCONCLUSIVE"`, `motivo_global=="ningun_par_paso_filtro_discovery"`,
   sin lanzar excepción.
5. `correr_exp023` con exactamente 1 par sintético cointegrado + un par
   de control + un pool de placebo de al menos 2 pares más: verificar
   que `results.json` (simulado como dict de retorno, sin pasar
   `run_dir` en el test) tiene todas las claves esperadas y que el pool
   de placebo excluye correctamente al sobreviviente y al control.
6. `backtest_cash`: serie `DTB3` sintética con huecos de calendario,
   verificar que el alineado nunca mira un valor futuro (mismo caso de
   prueba que `regime.alinear_serie_a_calendario` en `EXP-013`, adaptado).

Todos los datos de prueba son sintéticos (sin red).

## Registro de cambios

| Fecha | Cambio |
|---|---|
| 2026-12-24 | Contrato inicial (v1), tras fijar el split y correr el filtro de cointegración real en `PREREGISTRATION.md`. Fija el tamaño de posición dólar-neutral normalizado por hedge ratio (para que el costo de las 2 patas se cuente correctamente vía turnover), el par de control (`XLP`-`XLK`, elegido antes de ver resultados), el mecanismo de placebo (pool de los 21 pares candidatos no sobrevivientes/no-control, variante fija del ganador real) y la etiqueta de par (`REJECTED` con `DSR<0.5` estricto, texto literal del pre-registro) — todo antes de correr el backtest real sobre datos congelados. Reutiliza literalmente `prl.pairs_trading.cointegration`, `prl.growth_max.backtest` y `prl.stats` en vez de reescribir motor de backtest o fórmulas estadísticas. |
