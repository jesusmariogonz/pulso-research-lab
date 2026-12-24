# EXP-012 — Contrato de implementación (lo que debe cumplir el código)

Mismo criterio que `EXP-013/IMPLEMENTATION_SPEC.md` y
`EXP-021/IMPLEMENTATION_SPEC.md`: fija el "cómo" concreto que
`PREREGISTRATION.md` deja abierto (fórmulas exactas, convención de
ejecución, selección de ganador, tamaño de grilla) — no modifica
ninguna hipótesis, universo, ni criterio de éxito del pre-registro, ya
`LOCKED`. `rolling(..., min_periods=ventana)` en todo lo que requiera
historia completa: antes de eso, `NaN`, nunca un valor con menos datos
de los que pide el parámetro.

**Regla no negociable de esta sesión** (ver advertencia de
TESTS_PASAN/EXP-011/EXP-017/EXP-021 en las instrucciones del
laboratorio): `prl.futures_alpha.evaluation` debe importar y usar
literalmente `prl.stats.deflated_sharpe_ratio`,
`prl.stats.bootstrap_bloques`, `prl.stats.placebo_aleatorio`,
`prl.stats.percentil_real_vs_placebo` (nunca reimplementar la fórmula).
Un test de ese módulo debe hacer `monkeypatch` de cada una de las 4
funciones y verificar que se invoca la función real con los argumentos
esperados, no solo que el número final "parezca" correcto.

## H3 (Carry): fuera de alcance de este contrato

**No se implementa código para H3.** La verificación de factibilidad
(construcción de la infraestructura de datos, 2026-12-24) encontró que
Yahoo SÍ ofrece símbolos de vencimiento específico (ej. `CLG27.NYM`,
`MESH27.CME`, `6EH27.CME`) para los 17 instrumentos — pero esos
símbolos **desaparecen por completo al expirar** (confirmado:
`CLF24.NYM`, `GCZ20.CMX`, `MESH24.CME` devuelven cero filas), así que
no existe forma de reconstruir, para una fecha histórica cualquiera,
cuáles dos contratos eran el frente/segundo mes en ese momento — solo
se puede observar el par frente/segundo-mes VIGENTE HOY, y para la
mayoría del universo (índices, divisas, tasas) ese par lleva listado
apenas semanas o pocos meses (el rollo más reciente). Usar la historia
completa de un par fijo como `CLG27.NYM`/`CLH27.NYM` (que sí tiene años
de historia) mezclaría años de un punto lejano de la curva con el
tramo final en que de verdad fue frente/segundo mes — exactamente el
"sustituto inventado para el roll yield" que `PREREGISTRATION.md`
prohíbe. H3 queda `INCONCLUSIVE` por esta razón, declarada aquí, no en
silencio — ver `RESULTADOS.md` para el detalle completo.

## Decisiones de diseño fijadas aquí (H1 diario y H2 intradía)

1. **Precio usado**: `close` (`adj_close` es idéntico a `close` en las
   17 series congeladas — verificado, los futuros no tienen splits ni
   dividendos — así que no hace falta `ajustar_ohlc`, a diferencia de
   EXP-004/005/021).
2. **Retorno de precio** (solo para reportar benchmarks, no para el
   P&L de margen): `retorno_precio(precio) = precio.pct_change()`.
3. **Señal de momentum de series de tiempo** (H1 y H2, mismo concepto,
   distinta unidad de `ventana` — días de trading para H1, barras de
   15 min para H2): `retorno_trailing(precio, ventana) = precio /
   precio.shift(ventana) - 1` (`NaN` si no hay `ventana+1` filas
   válidas). `momentum_signal(precio, ventana)`: `+1.0` si
   `retorno_trailing > 0`, `-1.0` si `< 0`, `0.0` si `== 0` o `NaN`
   (empate exacto o historia insuficiente → sin posición, nunca se
   inventa dirección).
4. **Elegibilidad**: mismo criterio que EXP-021 decisión 9 — `elegible
   (precio, min_historia) = (precio.notna().cumsum() >= min_historia) &
   precio.notna()`.
5. **P&L en margen, NUNCA en nocional** (sección "Capital, margen y
   costos" de `PREREGISTRATION.md`): `pnl_dolares_bruto(precio,
   multiplicador) = multiplicador * precio.diff()` (el P&L de 1
   contrato mantenido todo el periodo, independiente de dirección).
   `retorno_margen_bruto = pnl_dolares_bruto / margen_placeholder_usd`
   (ver `prl.futures_alpha.contratos.ESPECIFICACIONES`, multiplicador
   objetivo/verificable, margen/comisión placeholders NO verificados
   contra IBKR, declarado explícitamente en esa misma tabla).
6. **Costo de transacción en términos de margen**: se paga
   `comision_redondo_usd / margen_placeholder_usd` una vez, cada vez
   que la posición de un instrumento (`-1/0/+1`) CAMBIA respecto al
   día/barra anterior (abrir, cerrar o invertir cuentan cada uno como
   UN cambio — invertir de `-1` a `+1` es un cambio, no dos; se paga el
   costo una sola vez ese evento, no proporcional a la magnitud del
   cambio de posición. Declarado así porque el contrato es indivisible
   — 1 contrato por instrumento, nunca una fracción).
7. **Ejecución (rezago, sin look-ahead)**: la señal calculada con datos
   hasta el cierre/barra `t` decide la posición que se sostiene durante
   `t+1` (recibe el retorno de margen de `t+1`) — mismo patrón de
   `pesos.shift(1)` que `prl.growth_max.backtest.ejecutar_backtest` en
   el resto del laboratorio, aplicado aquí manualmente porque el P&L es
   en dólares de margen, no en pesos de cartera normalizados a 1.0.
8. **Portafolio igual-ponderado entre instrumentos con señal activa**
   (declarado aquí — el pre-registro no fija el tamaño de posición):
   cada día/barra, de los instrumentos con `elegible==True` Y señal
   `!= 0.0` el periodo anterior, el retorno neto del portafolio es la
   MEDIA simple de `signo(t-1) * retorno_margen_bruto(t) -
   costo_si_cambio(t)` sobre esos instrumentos. Si NINGÚN instrumento
   tiene señal activa ese periodo → retorno `0.0` exacto (día/barra en
   efectivo, nunca `NaN`). Un instrumento no elegible o sin señal ese
   periodo simplemente no entra al promedio (no se imputa `0`).
9. **Grilla H1 (diario)**: `VENTANAS_DIARIO = (21, 63, 126, 189, 252)`
   sesiones (~1, 3, 6, 9, 12 meses de ~21 sesiones/mes) — el rango
   1-12 meses exacto que pide H1 en `PREREGISTRATION.md`. 5 variantes,
   `variant_id = f"w{ventana}"`.
10. **Grilla H2 (intradía, 15 min)**: `VENTANAS_INTRADIA = (8, 32, 96,
    192)` barras (~2h, ~8h, ~1 día, ~2 días de ~96 barras/día — la
    cobertura casi 24h confirmada en `data/raw_intradia_futures_
    exp012/`). 4 variantes.
11. **Selección de la variante ganadora** (igual criterio que
    EXP-011/013/021): entre las variantes de la grilla correspondiente,
    corre cada una en discovery+validation (nunca locked-test) y elige
    la de mayor Sharpe anualizado del retorno neto de portafolio en el
    tramo VALIDATION únicamente (`discovery` solo calienta las
    ventanas rolling más largas). Empate exacto → primer `variant_id`
    en orden alfabético.
12. **Calendario maestro H1**: unión de las fechas de las 17 series
    diarias congeladas (`data/raw_futures_exp012/`), de la fecha más
    temprana (`2000-07-17`, ZC) a la más reciente común. Cada
    instrumento se reindexa a este calendario (`NaN` antes de su propio
    inicio — ej. los 4 micro-índices no tienen datos antes de
    `2019-05-03`, period correcto, no se inventa un precio).
13. **Split H1** (fijado por cobertura real del calendario maestro, NO
    arbitrario, mismo principio que el resto del laboratorio):
    `discovery = 2000-07-17 → 2015-12-31`, `validation = 2016-01-01 →
    2021-12-31`, `locked-test = 2022-01-01 → 2026-12-24` — locked-test
    cubre el ciclo de alzas de tasas 2022, el mercado alcista
    2023-2025 y el tramo más reciente de 2026, varios regímenes reales.
14. **Calendario maestro H2**: unión de los timestamps de las 17 series
    de 15 min congeladas (`data/raw_intradia_futures_exp012/`, ~60 días
    reales, confirmado).
15. **Split H2** (proporcional sobre la ventana real, mismo principio
    que `scripts/exp013_run.py::_split_proporcional`, fijado antes de
    ver resultados): `discovery` = primer 40% de las fechas únicas del
    calendario maestro, `validation` = siguiente 30%, `locked-test` =
    último 30%.
16. **Benchmarks**: `benchmark_buy_hold(precio, multiplicador, margen,
    comision_redondo_usd)` — igual que la variante ganadora pero con
    posición SIEMPRE `+1.0` (comprado) desde que el instrumento es
    elegible, sin señal — 1 solo costo de entrada (el primer día
    elegible), nunca de salida/reversión. Portafolio de benchmark:
    misma media igual-ponderada entre instrumentos elegibles ese
    periodo. `benchmark_cash = 0.0` en cada fecha/barra del tramo.
17. **DSR**: `n_trials = 5` (H1) o `4` (H2) — tamaño real de cada
    grilla — sobre el retorno neto de portafolio de la variante
    ganadora en locked-test.
18. **Bootstrap de bloques**: `prl.stats.bootstrap_bloques` sobre
    `DataFrame({"ganador": neto_ganador_locked, "benchmark":
    neto_buy_hold_locked})`, `tamano_bloque = 10` (H1, ≈2 semanas) o
    `tamano_bloque = 20` (H2, ≈2-3 días de barras de 15 min),
    `n_replicas = 10000`, `seed = 0`. "Supera al benchmark" = fracción
    de réplicas donde la media de la columna `ganador` > la media de
    `benchmark` en la MISMA réplica.
19. **Placebo**: pool = `retorno_margen_bruto` (SIN costos, señal pura)
    de TODOS los instrumentos elegibles en CUALQUIER fecha/barra de
    locked-test, aplanado. `n_senales` = suma, sobre todo locked-test,
    de instrumentos con señal activa de la variante ganadora.
    `prl.stats.placebo_aleatorio(pool, n_senales, n_placebos=1000,
    seed=0)`. `potencia_confirmada = std(placebos) > 1e-8`.
    `percentil = prl.stats.percentil_real_vs_placebo(media_real_bruta
    de los retornos realmente seleccionados por el ganador, placebos)`.
    `placebo_distingue = (percentil >= 0.95) if potencia_confirmada
    else None`.
20. **Criterios de éxito** (del pre-registro, aplicados aquí sobre
    locked-test, mismo orden de evaluación que EXP-021 decisión 23):
    `REJECTED` si `dsr` es `NaN` o `< 0.5`; si no, `REJECTED` si
    `cagr_ganador <= cagr_buy_hold`; si no, `REJECTED` si
    `placebo_distingue is False`; si no, `VALIDATED` (`BACKTEST
    VALIDATED` en la nomenclatura del pre-registro) si `dsr > 0.95` y
    `placebo_distingue is True`; si no, `INCONCLUSIVE`.

## `prl.futures_alpha.features`

Tests en `tests/futures_alpha/test_futures_alpha_features.py`. Solo
`pandas`, `numpy`, `typing`. Funciones puras (sin red, sin archivos).

* `retorno_precio(precio: pd.Series) -> pd.Series` — decisión 2.
* `retorno_trailing(precio: pd.Series, ventana: int) -> pd.Series` — decisión 3.
* `momentum_signal(precio: pd.Series, ventana: int) -> pd.Series` — decisión 3.
* `elegible(precio: pd.Series, min_historia: int) -> pd.Series` (`bool`) — decisión 4.

### Casos de prueba obligatorios

1. `retorno_precio`: igual a `pct_change()` estándar, primera fila `NaN`.
2. `retorno_trailing`: serie sintética de precios conocidos, ventana 3 y
   5, verificar a mano; `NaN` antes de completar `ventana+1` filas.
3. `momentum_signal`: retorno trailing positivo → `1.0`; negativo →
   `-1.0`; exactamente `0.0` → `0.0`; `NaN` (historia insuficiente) →
   `0.0`.
4. `elegible`: igual estructura de prueba que EXP-021 decisión 9
   (símbolo con exactamente `min_historia` filas, hueco de NO cotización
   en medio de la historia, `min_historia=1` trivial).

## `prl.futures_alpha.grid`

Tests en `tests/futures_alpha/test_futures_alpha_grid.py`. Solo
`itertools`, `typing`.

* Constantes `VENTANAS_DIARIO = (21, 63, 126, 189, 252)`,
  `VENTANAS_INTRADIA = (8, 32, 96, 192)`.
* `build_grid(ventanas: tuple[int, ...]) -> list[dict]` — cada
  elemento `{"variant_id": f"w{ventana}", "ventana": int}`, en el
  mismo orden que `ventanas`. `variant_id` únicos.

### Casos de prueba obligatorios

1. `build_grid(VENTANAS_DIARIO)` → 5 elementos, `variant_id`s
   `["w21","w63","w126","w189","w252"]` en ese orden exacto.
2. `build_grid(VENTANAS_INTRADIA)` → 4 elementos, ídem.
3. Tupla vacía → lista vacía.

## `prl.futures_alpha.portfolio`

Tests en `tests/futures_alpha/test_futures_alpha_portfolio.py`. Solo
`pandas`, `numpy`, `typing`. Importa
`prl.futures_alpha.contratos.ESPECIFICACIONES` (no reimplementa la
tabla).

* `pnl_dolares_bruto(precio: pd.Series, multiplicador: float) -> pd.Series` — decisión 5.
* `retorno_margen_bruto(precio: pd.Series, multiplicador: float, margen: float) -> pd.Series` — decisión 5 (`pnl_dolares_bruto(precio, multiplicador) / margen`, passthrough que compone la función anterior, no reimplementa `diff()`).
* `costo_si_cambio(posicion: pd.Series, comision_redondo_usd: float, margen: float) -> pd.Series` — decisión 6: `1.0` donde `posicion != posicion.shift(1).fillna(0.0)` (incluida la primera fila si `posicion.iloc[0] != 0.0`, comparado contra `0.0` previo), multiplicado por `comision_redondo_usd/margen`; `0.0` donde no cambia.
* `retorno_neto_instrumento(signo_rezagado: pd.Series, retorno_margen_bruto_fwd: pd.Series, costo: pd.Series) -> pd.Series` — decisión 7: `signo_rezagado * retorno_margen_bruto_fwd - costo`. `signo_rezagado` y `costo` ya vienen alineados/rezagados por el llamador (esta función no hace `shift`).
* `retorno_portafolio(retornos_netos: pd.DataFrame, activo: pd.DataFrame) -> pd.Series` — decisión 8: `activo` (`bool`, misma forma que `retornos_netos`) marca qué instrumentos cuentan ese periodo (elegible Y con señal `!= 0` el periodo anterior); media simple por fila de `retornos_netos` donde `activo` es `True`, `0.0` donde ninguna columna está activa esa fila (nunca `NaN`).

### Casos de prueba obligatorios

1. `pnl_dolares_bruto`/`retorno_margen_bruto`: serie sintética de 4-5
   precios, multiplicador y margen conocidos, verificar a mano.
2. `costo_si_cambio`: posición `[0, 1, 1, -1, 0]` → costos
   `[comision/margen, 0, comision/margen, comision/margen,
   comision/margen]` (primera fila cuenta como cambio desde `0`
   implícito).
3. `retorno_neto_instrumento`: valores sintéticos, verificar la resta a mano.
4. `retorno_portafolio`: 3 instrumentos sintéticos, 4 filas, con
   patrón de `activo` variable fila a fila (incluida una fila con
   ningún activo → `0.0` exacto); verificar la media a mano.

## `prl.futures_alpha.evaluation`

Tests en `tests/futures_alpha/test_futures_alpha_evaluation.py`. Solo
`pandas`, `numpy`, `typing`, y **literalmente**
`from prl.stats import deflated_sharpe_ratio, bootstrap_bloques, placebo_aleatorio, percentil_real_vs_placebo`.

* `sharpe_anualizado(ret_neto: pd.Series, periodos_por_anio: float) -> float`: `media/std(ddof=1) * sqrt(periodos_por_anio)`; `float("-inf")` si `std` es `0`/`NaN`/no finita o `< 2` observaciones válidas.
* `dsr_variante(ret_neto: pd.Series, n_trials: int) -> float`: passthrough literal a `deflated_sharpe_ratio`.
* `bootstrap_comparacion(ret_neto_ganador: pd.Series, ret_neto_benchmark: pd.Series, tamano_bloque: int, n_replicas: int, seed: int) -> dict`: igual que EXP-021 decisión 21 (`ValueError` si índices difieren; `frac_supera_bootstrap` + `n_replicas`).
* `control_placebo(pool_retornos: pd.Series, n_senales: int, media_real_bruta: float, n_placebos: int = 1000, seed: int = 0) -> dict`: igual que EXP-021 decisión 22 (mismas 4 claves, mismo caso "no aplicable" si `n_senales<=0` o pool insuficiente).
* `cagr(ret_neto: pd.Series, periodos_por_anio: float) -> float`: `(1+ret_neto.fillna(0.0)).prod() ** (periodos_por_anio/len(ret_neto)) - 1` si `len>0`, si no `NaN`.
* `etiqueta(cagr_ganador: float, cagr_buy_hold: float, dsr: float, placebo_distingue: bool | None) -> tuple[str, str]` — decisión 20, mismo orden de evaluación que EXP-021 decisión 23 (adaptado: un solo benchmark de comparación de CAGR, `buy_hold`, no dos).

### Casos de prueba obligatorios

Mismos 6 casos que EXP-021 decisión correspondiente (serie conocida a
mano para `sharpe_anualizado`/`cagr`; `monkeypatch` con verificación de
argumentos exactos para `dsr_variante`/`bootstrap_comparacion`/
`control_placebo`; los 4 casos de `etiqueta` con valores concretos).

## `prl.futures_alpha.orchestrator`

Mismo criterio que `prl.overnight_alpha.orchestrator`: recibe los datos
YA CARGADOS en memoria (`dict` de `pd.Series` de precio `close` por
instrumento), nunca lee archivos ni red — la carga de los `.parquet`
reales de `data/raw_futures_exp012/`/`data/raw_intradia_futures_
exp012/` vive en `scripts/exp012_run.py` (escrito directamente por la
sesión, no por el ciclo DeepSeek-TDD).

Tests en `tests/futures_alpha/test_futures_alpha_orchestrator.py`
(integración, datos sintéticos — 5-8 instrumentos sintéticos con
`multiplicador`/`margen`/`comision_redondo_usd` de prueba inyectados
vía un `dict` de especificaciones, NO necesariamente los reales de
`contratos.ESPECIFICACIONES`, para que el test no dependa de esa tabla
cambiando). Importa `features`, `grid`, `portfolio`, `evaluation` (no
reimplementa nada de eso).

### `run(precios: dict[str, pd.Series], especificaciones: dict[str, dict], ventanas: tuple[int, ...], discovery_start, discovery_end, validation_end, locked_end, periodos_por_anio: float, min_historia: int, n_trials_dsr: int, tamano_bloque_bootstrap: int, n_replicas_bootstrap: int = 10000, n_placebos: int = 1000, seed: int = 0, run_dir: str | Path | None = None) -> dict`

`especificaciones[nombre] = {"multiplicador": float, "margen_placeholder_usd": float, "comision_redondo_usd": float}`
(el llamador convierte `contratos.ESPECIFICACIONES`, un
`EspecContrato`, a este `dict` antes de llamar — `orchestrator` no
importa `contratos`, para que los tests de integración no dependan de
la tabla real).

Pasos:

1. **Calendario maestro**: unión ordenada de los índices de todos los
   `precios`, recortado a `[discovery_start, locked_end]`.
2. **Paneles por instrumento**: cada `precios[nombre]` reindexado al
   calendario (`NaN` fuera de su propia historia). `elegible` vía
   `features.elegible(..., min_historia)`.
3. **Señales**: para cada `ventana` de `grid.build_grid(ventanas)`,
   `momentum_signal[ventana]` por instrumento vía `features.
   momentum_signal`.
4. **Tramos**: `discovery = fecha <= discovery_end`; `validation =
   discovery_end < fecha <= validation_end`; `locked = validation_end <
   fecha <= locked_end` (igual convención de límites que EXP-021
   decisión 5).
5. **Retorno de margen bruto y costo, por instrumento, para cada
   variante**: `retorno_margen_bruto` vía `portfolio.
   retorno_margen_bruto` (usando `especificaciones[nombre]`);
   `signo_rezagado = momentum_signal[ventana].shift(1).fillna(0.0)`;
   `costo = portfolio.costo_si_cambio(momentum_signal[ventana].shift(1).fillna(0.0), ...)`
   (el costo se paga cuando CAMBIA la posición rezagada, es decir, en
   la fecha en que se ejecuta el cambio); `retorno_neto_instrumento =
   portfolio.retorno_neto_instrumento(signo_rezagado, retorno_margen_bruto, costo)`.
   `activo = elegible & (signo_rezagado != 0.0)`. `retorno_portafolio =
   portfolio.retorno_portafolio(DataFrame de retorno_neto_instrumento
   por instrumento, DataFrame de activo)`.
6. **Elección del ganador**: Sharpe anualizado (`evaluation.
   sharpe_anualizado`, `periodos_por_anio` recibido) del retorno de
   portafolio de cada variante, SOLO en el sub-tramo `validation`. Gana
   la de mayor Sharpe (empate → `variant_id` alfabético menor).
7. **Locked-test**: repite el paso 5 para la variante ganadora, en
   `locked`. `benchmark_buy_hold`: posición `+1.0` constante desde que
   el instrumento es elegible (`signo_rezagado_bh = elegible.shift(1).fillna(False).astype(float)`,
   wait — declarado explícito: en realidad la posición de
   buy & hold es simplemente `elegible.astype(float)` SIN rezago
   adicional de señal (siempre comprado desde el primer día elegible,
   no decide nada con datos futuros); el costo se paga solo la
   PRIMERA vez que `elegible` pasa de `False`/inexistente a `True`
   (vía `portfolio.costo_si_cambio` sobre esa serie de posición
   binaria). `retorno_portafolio` del benchmark con la misma función
   de agregación igual-ponderada (`activo = elegible`).
   `benchmark_cash = pd.Series(0.0, index=calendario_locked)`.
8. **DSR**: `evaluation.dsr_variante(neto_ganador_locked, n_trials_dsr)`.
9. **Bootstrap**: `evaluation.bootstrap_comparacion(neto_ganador_locked,
   neto_buy_hold_locked, tamano_bloque_bootstrap, n_replicas_bootstrap, seed)`.
10. **Placebo**: pool = `retorno_margen_bruto` (de la variante
    ganadora, SIN costos) de TODOS los instrumentos elegibles en
    cualquier fecha de `locked`, aplanado, `dropna()`. `n_senales` =
    conteo total de celdas `activo=True` del ganador en `locked`.
    `media_real_bruta` = media de los `retorno_margen_bruto`
    REALMENTE seleccionados (`activo=True`) del ganador en `locked`
    (ponderados por signo: `signo_rezagado * retorno_margen_bruto`
    donde `activo`, señal pura con dirección, sin costos).
    `evaluation.control_placebo(pool, n_senales, media_real_bruta,
    n_placebos, seed)`.
11. **CAGR y etiqueta**: `evaluation.cagr(neto_ganador_locked,
    periodos_por_anio)` y lo mismo para `buy_hold`; `evaluation.
    etiqueta(cagr_ganador, cagr_buy_hold, dsr, placebo["placebo_distingue"])`.
12. **`results.json`**: `experiment` (`"EXP-012"`), `horizonte`
    (`"diario"`/`"intradia"`, el llamador decide cuál corre),
    `n_instrumentos`, `calendario` (fechas min/max y conteo por
    tramo), `n_variantes_grid_total`, `sharpe_validation_por_variante`,
    `variant_id_ganador`, `metricas_locked` (ganador + buy_hold + cash,
    cada uno `cagr`/`sharpe_anualizado`/`media_por_periodo`/
    `frac_periodos_con_posicion`), `dsr`, `n_trials_dsr`,
    `bootstrap_vs_buy_hold`, `placebo`, `label`, `motivo`, `notes`
    (lista propia del llamador: limitaciones heredadas del continuo de
    Yahoo, sin OI, margen/comisión placeholder).

### Casos de prueba obligatorios (integración, datos sintéticos)

1. Universo sintético de 5-8 instrumentos con patrones de momentum
   conocidos (algunos con tendencia persistente, otros ruido), ~80-120
   días/barras sintéticas, split arbitrario pero proporcional.
   Verificar que `run()` no lanza excepción y que `results.json` tiene
   tantas entradas en `sharpe_validation_por_variante` como variantes
   de `ventanas`.
2. Instrumento sintético cuya historia entera es `NaN` desde cierta
   fecha → nunca elegible después, no rompe la corrida.
3. Caso con `ventanas` que produce 0 señales activas en todo un tramo
   (todas las ventanas más largas que el tramo) → retorno de
   portafolio `0.0` exacto esas fechas, sin excepción.
4. `monkeypatch` de `evaluation.dsr_variante`, `bootstrap_comparacion`,
   `control_placebo` — verificar que se llaman, no que el orquestador
   reimplementa sus fórmulas.
5. Caso sintético diseñado para `VALIDATED` (momentum con ventaja real
   persistente) y caso para `REJECTED` (todo ruido) — verificar
   `label` resultante.
