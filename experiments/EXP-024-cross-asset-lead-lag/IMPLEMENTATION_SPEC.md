# EXP-024 — Contrato de implementación (lo que debe cumplir el código)

Mismo criterio que `EXP-023/IMPLEMENTATION_SPEC.md`: fija el "cómo"
concreto que `PREREGISTRATION.md` deja abierto — no modifica ninguna
hipótesis, split ni umbral de éxito del pre-registro.
`rolling`/`pct_change(periods=...)` ya aplican `NaN` antes de completar
la ventana; nada en este contrato reimplementa esa regla.

**Regla no negociable de esta sesión** (advertencia de
TESTS_PASAN/EXP-011/EXP-017/EXP-023): `prl.lead_lag.evaluation` debe
importar y usar literalmente `prl.stats.deflated_sharpe_ratio` y
`prl.stats.percentil_real_vs_placebo` (nunca reimplementar la fórmula),
y `prl.lead_lag.orchestrator` debe reutilizar literalmente
`prl.growth_max.backtest.ejecutar_backtest`/`metricas` para TODO
backtest (cada ventana candidata, cada benchmark, cada par del pool de
placebo) y `prl.stats.bootstrap_bloques` para las réplicas de placebo —
nunca un motor de backtest ni una fórmula estadística nuevos.
`prl.lead_lag.regression` (ya escrito, no por DeepSeek — ver commit
previo) tampoco se reimplementa: se importa y se usa tal cual.

## Decisiones de diseño fijadas aquí (antes de ver resultados de backtest)

1. **Retorno diario**: `adj_close.pct_change()` por activo, consistente
   con el resto del laboratorio.
2. **Calendario de un par**: intersección de los índices de
   `precio_lider`/`precio_seguidor` (completo, sin recortar — el
   llamador recorta después). Para el par `BTC-USD`-`COIN`, esto ya
   resuelve correctamente la diferencia de calendario (`BTC-USD` cotiza
   7 días/semana): la intersección con el índice de `COIN` (solo días
   hábiles de NYSE) da directamente el calendario de negociación de
   `COIN` — no se necesita un mecanismo especial de alineación.
3. **Ajuste de la regresión de discovery, sin fuga hacia validation**:
   dado el calendario del par y `[discovery_start, discovery_end]`, se
   construye `idx_disc` (fechas del calendario en ese rango) y se
   **descarta la ÚLTIMA fecha de `idx_disc` antes de ajustar** — su
   retorno forward (`retorno_forward(precio_seguidor)` en esa fecha)
   usa el precio del primer día de validation, y esa fecha nunca debe
   entrar al ajuste. Ejemplo: si `idx_disc` tiene `k` fechas, el ajuste
   usa `retorno_trail_lider`/`retorno_trail_seguidor` de `idx_disc[:-1]`
   y `retorno_forward(precio_seguidor)` de esas mismas `k-1` fechas
   (que SÍ quedan enteras dentro de `[discovery_start, discovery_end]`
   porque el retorno forward de `idx_disc[i]` usa el precio de
   `idx_disc[i+1]`, con `i+1 <= k-1`).
4. **Dirección de la regla de posición**: `direccion = 1 if b1 >= 0.0
   else -1` (nunca `0` — con datos continuos `b1==0.0` exacto no ocurre
   en la práctica, pero se fija la convención igual: `>=0` cuenta como
   positivo). Fijada una sola vez por combinación par-ventana, en
   discovery, nunca re-estimada.
5. **Filtro de discovery**: una combinación par-ventana "pasa" si
   `significativo_p05 is True` del resultado de
   `regression.regresion_lead_lag` sobre discovery (punto 3). Si NINGUNA
   de las 3 ventanas de un par pasa, ese par no se backtestea más
   (`"paso_filtro_discovery": False` a nivel de par, sin lanzar
   excepción) — la combinación sigue contando en `n_trials=15` (fijado
   en el pre-registro, nunca recalculado aquí a partir de
   sobrevivientes).
6. **Posición y pesos (una sola pata — el líder NUNCA se opera)**: dado
   `retorno_trail_lider` (misma ventana que pasó el filtro) y
   `direccion` fija:
   `posicion(t) = direccion * signo(retorno_trail_lider(t))`,
   `{-1, 0, +1}`. `signo(x) = 1.0 si x>0`, `-1.0 si x<0`, `0.0 si x==0`
   o `NaN` (sin historia suficiente, o líder con retorno trailing
   exactamente cero: plano ese día, no se abre posición sin señal
   definida). `pesos = DataFrame` de una sola columna
   (`nombre_seguidor`) con los valores de `posicion` — nunca `NaN`
   (el `NaN` de `retorno_trail_lider` se mapea a peso `0.0`, no se
   propaga).
7. **Costos**: `costo_por_lado = 0.001` (0.05% comisión + 0.05%
   slippage) vía `prl.growth_max.backtest.ejecutar_backtest` (una sola
   columna, el turnover de una sola pata). `costo_apalancamiento` =
   `Series` de ceros.
8. **Benchmarks, TODOS vía el mismo motor**: peso constante `1.0` sobre
   `precio.pct_change()` para el seguidor y para `SPY` (mismo mecanismo
   que `EXP-023` punto 9); efectivo vía `DTB3` igual que
   `EXP-013/EXP-023` (mismo mecanismo de alineado `<=` fecha, nunca
   futuro).
9. **Selección de ventana ganadora por par**: entre las ventanas que
   pasaron el filtro de discovery (punto 5), la de mayor
   `metricas(ret.loc[discovery_end:validation_end])["sharpe"]` (`NaN`→
   `-inf`, empate → la primera en el orden de `grid.build_grid()` —
   mismo criterio que `EXP-023` punto 11). Si ninguna pasó el filtro,
   el par devuelve `"paso_filtro_discovery": False` y nada más se
   calcula para ese par (sin excepción).
10. **"Supera un benchmark"**: por `CAGR` del locked-test de CADA par
    (igual criterio que `EXP-013/023`).
11. **Relación sostenida (descriptivo, nunca un segundo filtro)**: con
    la ventana ganadora fija, `regression.regresion_lead_lag` se corre
    DE NUEVO, de forma independiente, sobre el tramo de validation y
    sobre el tramo de locked-test del par (mismo recorte de la última
    fecha del punto 3, aplicado a cada tramo por separado). Si el tramo
    tiene menos de 30 observaciones válidas (`ValueError` de
    `regresion_lead_lag`): `None` ("no evaluable"), nunca se propaga la
    excepción. Si hay suficientes: `relacion_sostenida = pvalue_b1 <
    0.05` de esa regresión descriptiva (NO se re-usa la dirección ni el
    `b1` de discovery para la regla de posición — eso ya está fijo del
    punto 4; esto es solo diagnóstico).
12. **DSR**: `n_trials=15` (fijado en el pre-registro, el mismo valor
    para cada par — nunca recalculado a partir de cuántas ventanas
    pasaron el filtro), sobre el retorno neto de la ventana ganadora en
    `[validation_end, locked_end]`.
13. **Bootstrap de bloques**: `prl.stats.bootstrap_bloques` sobre el
    retorno neto de la ganadora en locked-test, `tamano_bloque=10`,
    `n_replicas=10000`, `seed=0` — comparación pareada contra cada
    benchmark en la misma réplica (mismo método que `EXP-021/023`).
14. **Pool de placebo (10 pares declarados en `PREREGISTRATION.md`,
    nunca elegibles a ser "mejor par", cada uno con SUS PROPIAS fechas
    de discovery/validation/locked — misma lógica de cobertura real por
    par)**: para cada par del pool, con la ventana `N` GANADORA real
    (fija, la del par elegido global, no la propia grilla del par del
    pool): `regression.regresion_lead_lag` sobre SU PROPIO discovery
    (con esa ventana `N`) para obtener SU PROPIA `direccion` (nunca
    reutiliza la dirección del par ganador) — si su discovery no tiene
    las 30 observaciones mínimas, ese par del pool se excluye del pool
    sin lanzar excepción, declarado. Backtest con esa `direccion` y esa
    `N`, recortado a SU PROPIO locked-test → retorno neto. Sobre ese
    retorno neto, `prl.stats.bootstrap_bloques` (`tamano_bloque=10`,
    `n_replicas=100`, `seed=0`) genera `(100, n_obs, 1)` réplicas; el
    Sharpe de cada réplica se calcula con
    `prl.growth_max.backtest.metricas` fila a fila (sobre la columna
    única reconstruida como `Series` con el mismo índice del retorno
    neto del par). Los Sharpes de las 10×100 réplicas (hasta 1000, menos
    si algún par del pool se excluyó) forman `sharpes_placebo`.
    `n_placebos = len(sharpes_placebo)` (declarar explícito si es menor
    a 1000 por exclusiones).
15. **Placebo, `potencia_confirmada`**: `evaluation.placebo_percentil`
    recibe `sharpe_real` (el Sharpe de locked-test de la ventana
    ganadora REAL, bruto neto de costos — el mismo `metr_locked["sharpe"]`)
    y `sharpes_placebo`. `potencia_confirmada = std(sharpes_placebo) >
    1e-8` (mismo criterio que EXP-005/021). `percentil =
    percentil_real_vs_placebo(sharpe_real, np.array(sharpes_placebo))`
    (literal). `placebo_distingue = (percentil >= 0.95) if
    potencia_confirmada else None`. Pool vacío (los 10 excluidos por
    falta de historia — caso extremo, no esperado con los pares
    declarados) → `{"n_placebos": 0, "percentil_real": NaN,
    "potencia_confirmada": False, "placebo_distingue": None}`.
16. **Etiqueta del par ganador global** (ver `evaluation.etiqueta_par`
    abajo): usa el texto literal de `PREREGISTRATION.md` ("Criterios de
    éxito"): `REJECTED` si no supera ALGÚN benchmark (seguidor, SPY,
    efectivo), o `DSR < 0.5` (estricto), o
    `relacion_sostenida_validation is False` o
    `relacion_sostenida_locked is False`. `VALIDATED` si supera TODOS
    los benchmarks, `DSR > 0.95`, `placebo_distingue is True`, y
    `relacion_sostenida_validation is True` y
    `relacion_sostenida_locked is True`. `INCONCLUSIVE` en cualquier
    otro caso (incluye `None` en cualquiera de las 2 relaciones
    sostenidas, `DSR` `NaN`, placebo no aplicable).
17. **Grilla cerrada**: `VENTANA = (1, 5, 10)` — 3 variantes por par,
    exactamente como fija `PREREGISTRATION.md`.

## `prl.lead_lag.grid`

Tests en `tests/lead_lag/test_lead_lag_grid.py`. Solo `itertools`,
`typing`.

* Constante `VENTANA: tuple[int, ...] = (1, 5, 10)`.
* `build_grid() -> list[dict]`: **3 elementos**, cada uno
  `{"variant_id": str, "ventana": int}`. `variant_id = f"n{ventana}"`.
  Orden = el de `VENTANA` (determinismo del criterio de empate del
  punto 9).

### Casos de prueba obligatorios

1. Tamaño exacto (3); `variant_id` únicos; los 3 elementos verificados a
   mano uno por uno (valores y orden).

## `prl.lead_lag.signals`

Tests en `tests/lead_lag/test_lead_lag_signals.py`. Solo `pandas`,
`numpy`, `typing`. Importa `prl.lead_lag.regression.retorno_trailing`
(nunca reimplementada).

* `generar_posicion(retorno_trail_lider: pd.Series, direccion: int) -> pd.Series`:
  punto 6 arriba. `ValueError` si `direccion not in (1, -1)`. `float`
  `{-1.0, 0.0, 1.0}` por fecha, mismo índice que `retorno_trail_lider`.
  `NaN` en `retorno_trail_lider` → `0.0` en la posición (nunca se
  propaga `NaN`).
* `pesos_seguidor(posicion: pd.Series, nombre_seguidor: str) -> pd.DataFrame`:
  `DataFrame` de una sola columna `[nombre_seguidor]`, índice =
  `posicion.index`, valores = `posicion.astype(float)`.

### Casos de prueba obligatorios

1. `generar_posicion`: `direccion=1` con retorno trailing positivo,
   negativo, cero y `NaN` (los 4 casos, verificados a mano);
   `direccion=-1` invierte el signo de los casos positivo/negativo
   (cero y `NaN` se quedan en `0.0` igual); `direccion=0` o `direccion=2`
   → `ValueError`.
2. `pesos_seguidor`: columna con el nombre exacto, valores idénticos a
   `posicion`, índice preservado.

## `prl.lead_lag.evaluation`

Tests en `tests/lead_lag/test_lead_lag_evaluation.py`. Solo `pandas`,
`numpy`, `typing`, y **literalmente**
`from prl.stats import deflated_sharpe_ratio, percentil_real_vs_placebo`
(un test debe hacer `monkeypatch` de ambas y verificar que se invocan
con los argumentos exactos).

* `dsr_par(ret_neto: pd.Series, n_trials: int) -> float`: `return
  deflated_sharpe_ratio(ret_neto, n_trials)` — passthrough literal.
* `placebo_percentil(sharpe_real: float, sharpes_placebo: list[float]) -> dict`:
  punto 15 arriba. Si `sharpes_placebo` vacío:
  `{"n_placebos": 0, "percentil_real": float("nan"),
  "potencia_confirmada": False, "placebo_distingue": None}`. Si no:
  `potencia_confirmada = bool(np.std(np.array(sharpes_placebo)) > 1e-8)`;
  `percentil = percentil_real_vs_placebo(sharpe_real,
  np.array(sharpes_placebo))` (literal); `placebo_distingue =
  bool(percentil >= 0.95) if potencia_confirmada else None`. Devuelve
  `{"n_placebos": len(sharpes_placebo), "percentil_real": percentil,
  "potencia_confirmada": potencia_confirmada, "placebo_distingue": placebo_distingue}`.
* `supera_benchmarks(cagr_real: float, cagr_benchmarks: dict[str, float]) -> dict[str, bool]`:
  idéntico a `prl.pairs_trading.evaluation.supera_benchmarks` (un
  benchmark con `NaN` nunca cuenta como superado).
* `relacion_sostenida(pvalue: float | None) -> bool | None`: `None` si
  `pvalue is None`; si no, `bool(pvalue < 0.05)`.
* `etiqueta_par(cagr_real: float, cagr_benchmarks: dict[str, float], dsr: float, placebo: dict, relacion_sostenida_validation: bool | None, relacion_sostenida_locked: bool | None) -> dict`:
  punto 16 de arriba. Calcula internamente
  `supera = supera_benchmarks(cagr_real, cagr_benchmarks)`.
  1. `REJECTED` si `not all(supera.values())` **o**
     (`not pd.isna(dsr)` **y** `dsr < 0.5`) **o**
     (`relacion_sostenida_validation is False`) **o**
     (`relacion_sostenida_locked is False`).
  2. `VALIDATED` si no cae en 1 **y** `all(supera.values())` **y**
     (`not pd.isna(dsr)` **y** `dsr > 0.95`) **y**
     `placebo.get("placebo_distingue") is True` **y**
     `relacion_sostenida_validation is True` **y**
     `relacion_sostenida_locked is True`.
  3. `INCONCLUSIVE` en cualquier otro caso.
  Devuelve `{"label": str, "supera_benchmarks": supera}`.

### Casos de prueba obligatorios

1. `dsr_par`: monkeypatch que confirma la llamada exacta.
2. `placebo_percentil`: lista vacía; caso con potencia calculado a mano;
   `percentil` justo en `0.95`; caso de potencia NO confirmada
   (placebos todos iguales) → `placebo_distingue is None` SIN llamar
   `percentil_real_vs_placebo` necesariamente, pero si se llama el
   resultado se descarta igual; monkeypatch de
   `percentil_real_vs_placebo` confirmando la llamada cuando potencia
   SÍ está confirmada.
3. `supera_benchmarks`: mezcla de superados/no superados; `NaN` → `False`.
4. `relacion_sostenida`: `None` → `None`; `0.03` → `True`; `0.5` → `False`.
5. `etiqueta_par`: los 3 niveles; casos borde de cada condición de
   `REJECTED` por separado (benchmark no superado, DSR bajo,
   `relacion_sostenida_validation=False`, `relacion_sostenida_locked=False`
   — cada uno solo, resto en estado "VALIDATED-like"); `relacion_sostenida_*=None`
   nunca produce `REJECTED` por sí solo pero tampoco permite
   `VALIDATED` (queda `INCONCLUSIVE`).

## `prl.lead_lag.orchestrator`

Importa `prl.lead_lag.{regression, signals, grid, evaluation}`,
`prl.growth_max.backtest.{ejecutar_backtest, metricas}`,
`prl.stats.{bootstrap_bloques, percentil_real_vs_placebo}` (el segundo
usado indirectamente vía `evaluation`, pero el test de integración de
monkeypatch debe cubrirlo). Lee `.parquet` de `data/raw/` directamente
(no reimplementa la descarga) — en los TESTS, nunca lee archivos reales,
solo datos sintéticos. Determinista dado un `seed` fijo para el
bootstrap. Tests en `tests/lead_lag/test_lead_lag_orchestrator.py`.

### `backtest_variante(precio_lider, precio_seguidor, nombre_seguidor, discovery_start, discovery_end, ventana, costo_por_lado=0.001) -> dict`

1. `calendario = precio_lider.index.intersection(precio_seguidor.index).sort_values()` (punto 2).
2. `idx_disc = calendario[(calendario>=discovery_start)&(calendario<=discovery_end)]`; si `len(idx_disc) < 2`: `ValueError`. Se descarta la última fecha (punto 3): `idx_fit = idx_disc[:-1]`.
3. `trail_lider_fit = regression.retorno_trailing(precio_lider.reindex(calendario), ventana).reindex(idx_fit)`; análogo `trail_seguidor_fit`; `fwd_fit = regression.retorno_forward(precio_seguidor.reindex(calendario)).reindex(idx_fit)`.
4. `reg = regression.regresion_lead_lag(trail_lider_fit, trail_seguidor_fit, fwd_fit)` — puede lanzar `ValueError` (menos de 30 observaciones válidas o diseño singular); el llamador (`correr_par`) la captura, esta función la propaga tal cual.
5. `direccion = 1 if reg["b1"] >= 0.0 else -1` (punto 4).
6. `trail_lider_completo = regression.retorno_trailing(precio_lider.reindex(calendario), ventana)`.
7. `posicion = signals.generar_posicion(trail_lider_completo, direccion)`.
8. `pesos = signals.pesos_seguidor(posicion, nombre_seguidor)`.
9. `retornos = pd.DataFrame({nombre_seguidor: precio_seguidor.reindex(calendario).pct_change()})`.
10. `costo_apalancamiento = pd.Series(0.0, index=calendario)`.
11. `resultado_bt = ejecutar_backtest(pesos, retornos, costo_apalancamiento, costo_por_lado)`.
12. Devuelve `{"direccion": direccion, "pvalue_discovery": reg["pvalue_b1"], "significativo_discovery": reg["significativo_p05"], "b1_discovery": reg["b1"], "ret": resultado_bt["ret"], "bt": resultado_bt}`.

### `backtest_benchmark(precio, nombre, calendario, costo_por_lado=0.001) -> pd.Series`

Idéntico a `prl.pairs_trading.orchestrator.backtest_benchmark` (peso
constante `1.0`, una columna, vía `ejecutar_backtest`).

### `backtest_cash(dtb3, calendario, costo_por_lado=0.001) -> pd.Series`

Idéntico a `prl.pairs_trading.orchestrator.backtest_cash`.

### `relacion_sostenida_en_tramo(precio_lider, precio_seguidor, ventana, inicio, fin) -> float | None`

Calcula `calendario` (punto 2), recorta a `[inicio, fin]`, descarta la
última fecha (mismo criterio del punto 3), corre
`regression.regresion_lead_lag` sobre ese tramo recortado. Si lanza
`ValueError` (menos de 30 observaciones o diseño singular): devuelve
`None`. Si no: devuelve `pvalue_b1` (float) — el llamador aplica
`evaluation.relacion_sostenida(pvalue)` para obtener el booleano.

### `correr_par(precio_lider, precio_seguidor, nombre_lider, nombre_seguidor, dtb3, precio_spy, discovery_start, discovery_end, validation_end, locked_end, n_trials, costo_por_lado=0.001) -> dict`

1. Para cada `ventana` de `grid.build_grid()`: intenta
   `backtest_variante(...)`; si lanza `ValueError` (discovery
   insuficiente o diseño singular), esa ventana NO pasa (se registra
   `significativo_discovery=False`, sin detener el loop); si no lanza
   excepción, usa el `significativo_discovery` devuelto.
2. `pasaron = [v para v con significativo_discovery is True]`. Si
   `len(pasaron) == 0`: devuelve de inmediato
   `{"paso_filtro_discovery": False, "n_trials": n_trials}` (sin lanzar
   excepción — resultado legítimo a nivel de par, punto 5).
3. Entre `pasaron`, la de mayor
   `metricas(ret.loc[discovery_end:validation_end])["sharpe"]`
   (`NaN`→`-inf`, empate → la primera en el orden de `build_grid()`) es
   la ganadora.
4. `metr_validation`/`metr_locked` = `metricas(...)` recortado a cada
   tramo de la serie `ret` completa de la ganadora.
5. Benchmarks en locked-test (seguidor, `SPY`, efectivo) → `CAGR` de
   cada uno, mismo patrón que `EXP-023`.
6. `pvalue_validation = relacion_sostenida_en_tramo(precio_lider, precio_seguidor, ventana_ganadora, discovery_end, validation_end)`;
   `pvalue_locked = relacion_sostenida_en_tramo(precio_lider, precio_seguidor, ventana_ganadora, validation_end, locked_end)`.
   `relacion_sostenida_validation = evaluation.relacion_sostenida(pvalue_validation)`;
   análogo para locked.
7. `dsr = evaluation.dsr_par(ret_ganadora.loc[validation_end:locked_end], n_trials)`.
8. Devuelve `dict` con: `"paso_filtro_discovery": True`,
   `"ventana_ganadora"`, `"direccion"`, `"pvalue_discovery"`,
   `"metr_validation"`, `"metr_locked"`, `"cagr_benchmarks"` (claves
   `nombre_seguidor`, `"SPY"`, `"cash"`), `"dsr"`,
   `"relacion_sostenida_validation"`, `"relacion_sostenida_locked"`,
   `"pvalue_validation"`, `"pvalue_locked"`, `"n_trials": n_trials`,
   `"ret_locked"` (la serie `ret` de la ganadora recortada a locked-test
   — la usa el orquestador superior para el bootstrap de bloques, no se
   recalcula ahí).

### `correr_pool_placebo(precios, par_pool, ventana_ganadora, costo_por_lado=0.001, n_replicas=100, seed=0) -> list[float]`

`par_pool: dict` con claves `lider`, `seguidor`, `discovery_start`,
`discovery_end`, `validation_end`, `locked_end`. Intenta
`backtest_variante(precios[lider], precios[seguidor], seguidor, discovery_start, discovery_end, ventana_ganadora, costo_por_lado)`;
si lanza `ValueError` (menos de 30 observaciones en SU propio discovery
con esa ventana): devuelve `[]` (par del pool excluido, sin excepción).
Si no: recorta `ret` a `[validation_end, locked_end]`; si tiene menos de
`10` observaciones (tamaño de bloque), devuelve `[]` igual (declarado,
no excepción). Si no:
`replicas = prl.stats.bootstrap_bloques(pd.DataFrame({seguidor: ret_recortado}), tamano_bloque=10, n_replicas=n_replicas, seed=seed)`
(forma `(n_replicas, n_obs, 1)`); para cada réplica,
`metricas(pd.Series(replica[:, 0], index=ret_recortado.index))["sharpe"]`;
devuelve la lista de los `n_replicas` Sharpes (puede incluir `NaN`, el
llamador los filtra antes de pasarlos a `evaluation.placebo_percentil`
— un placebo `NaN` no debe contar como "distingue" ni "no distingue",
simplemente se descarta de la lista).

### `correr_exp024(precios: dict[str, pd.Series], dtb3: pd.Series, precio_spy: pd.Series, pares_candidatos: list[dict], pool_placebo: list[dict], n_trials: int = 15, costo_por_lado: float = 0.001, run_dir=None) -> dict`

`pares_candidatos`/`pool_placebo`: cada elemento es un `dict` con
`lider`, `seguidor`, `discovery_start`, `discovery_end`,
`validation_end`, `locked_end` (fechas propias por par — ver
`PREREGISTRATION.md`, "Riesgo conocido" punto 1).

1. Para cada candidato: `correr_par(precios[lider], precios[seguidor], lider, seguidor, dtb3, precio_spy, discovery_start, discovery_end, validation_end, locked_end, n_trials=n_trials, costo_por_lado=costo_por_lado)`.
2. `pasaron = [candidatos con resultado["paso_filtro_discovery"] is True]`.
   Si `len(pasaron) == 0`: devuelve de inmediato
   `{"label_global": "INCONCLUSIVE", "motivo_global": "ninguna_combinacion_paso_filtro_discovery", "resultados_por_par": {...todos, incluidos los que no pasaron...}}`
   (si `run_dir` no es `None`, igual escribe `results.json`).
3. `mejor_par` = el de `pasaron` con mayor
   `metr_validation["sharpe"]` (`NaN`→`-inf`, empate → el primero en el
   orden de `pares_candidatos`). `"pasaron"` en el resultado final es la
   lista de `par_id = f"{lider}-{seguidor}"` de los candidatos con
   `paso_filtro_discovery is True`, mismo formato para
   `"mejor_par_id"` y para las claves de `"resultados_por_par"`.
4. `ventana_ganadora` = la del `mejor_par`.
5. Para cada elemento de `pool_placebo`:
   `correr_pool_placebo(precios, elemento, ventana_ganadora, costo_por_lado)`
   → se concatenan todas las listas en `sharpes_placebo_crudo`; se
   filtran los `NaN` → `sharpes_placebo`.
6. `sharpe_real = mejor_resultado["metr_locked"]["sharpe"]`.
7. `placebo = evaluation.placebo_percentil(sharpe_real, sharpes_placebo)`.
8. `etiqueta = evaluation.etiqueta_par(mejor_resultado["metr_locked"]["cagr"], mejor_resultado["cagr_benchmarks"], mejor_resultado["dsr"], placebo, mejor_resultado["relacion_sostenida_validation"], mejor_resultado["relacion_sostenida_locked"])`.
9. Devuelve `dict` con: `"resultados_por_par"` (dict `par_id`→resultado
   completo de `correr_par`, para TODOS los candidatos, hayan pasado o
   no), `"pasaron"` (lista de `par_id`), `"mejor_par_id"`,
   `"ventana_ganadora"`, `"n_trials"`, `"placebo"` (incluye
   `n_placebos` real), `"label_global"`, `"supera_benchmarks"`,
   `"notes"` (lista de strings: cuántos pares del pool se excluyeron y
   por qué, si aplica). Si `run_dir` no es `None`, escribe
   `run_dir/results.json`.

### Casos de prueba obligatorios (integración, datos sintéticos)

1. `backtest_variante` con series sintéticas construidas con una
   relación lead-lag conocida (líder predice al seguidor por
   construcción, ver test de `regression`): corre sin error,
   `significativo_discovery is True`, `direccion` coincide con el signo
   usado al construir los datos.
2. Determinismo: 2 corridas de `correr_par`, mismo resultado byte a
   byte (el bootstrap vive fuera, en `correr_exp024`, con `seed` fijo —
   también determinista en 2 corridas).
3. Monkeypatch de `prl.growth_max.backtest.ejecutar_backtest`,
   `prl.lead_lag.evaluation.dsr_par`, y `prl.stats.bootstrap_bloques`:
   confirmar que `orchestrator` los invoca en vez de reimplementar
   backtest/estadística — la verificación "no negociable" de esta
   sesión, con un test real que cuenta llamadas.
4. `correr_exp024` con un universo sintético donde NINGÚN par pasa el
   filtro de discovery (construir series independientes a propósito,
   sin relación lead-lag) → `label_global=="INCONCLUSIVE"`,
   `motivo_global=="ninguna_combinacion_paso_filtro_discovery"`, sin
   lanzar excepción.
5. `correr_exp024` con exactamente 1 par que pasa el filtro + un pool de
   placebo de al menos 2 pares (algunos con relación, otros sin ella):
   verificar que el resultado tiene todas las claves esperadas, que
   `n_placebos` es coherente con `n_replicas` × pares del pool no
   excluidos, y que `mejor_par_id` es el único que pasó.
6. `correr_pool_placebo`: par con discovery insuficiente (menos de 30
   observaciones con la ventana dada) → `[]` sin excepción; par válido
   → lista de longitud `n_replicas`.
7. `backtest_cash`: mismo caso de prueba que `EXP-023` (nunca mira un
   valor futuro).

Todos los datos de prueba son sintéticos (sin red).

## `prl.lead_lag.evaluation.comparacion_bootstrap_benchmarks` (agregado tras el contrato inicial — ver registro de cambios)

`comparacion_bootstrap_benchmarks(ret_ganadora: pd.Series, ret_benchmarks: dict[str, pd.Series], tamano_bloque=10, n_replicas=10000, seed=0) -> dict[str, float]`:
implementa el punto 13 del pre-registro ("Bootstrap de bloques", comparación
pareada contra cada benchmark). Para cada benchmark: recorta al índice común
con `ret_ganadora`; si tiene menos de `tamano_bloque` observaciones, se omite
(declarado, no error); si no, `prl.stats.bootstrap_bloques` (literal) sobre
el `DataFrame` de 2 columnas `[ganadora, benchmark]` — la fracción de
réplicas donde la media de `ganadora` supera a la media del benchmark EN LA
MISMA réplica. Es evidencia suplementaria reportada en `RESULTADOS.md`,
nunca parte de los criterios de `etiqueta_par`. Tests en
`test_lead_lag_evaluation.py`: monkeypatch de `bootstrap_bloques`
confirmando la llamada exacta (`tamano_bloque`/`n_replicas`/`seed`); caso
con benchmark de pocas observaciones → se omite del resultado.

## Registro de cambios

| Fecha | Cambio |
|---|---|
| 2026-12-24 | Contrato inicial (v1), tras fijar los splits por cobertura real por par en `PREREGISTRATION.md`. Reutiliza literalmente `prl.lead_lag.regression`, `prl.growth_max.backtest` y `prl.stats` en vez de reescribir motor de backtest, regresión o fórmulas estadísticas. |
| 2026-12-24 | Se detectó, al escribir el script de corrida real, que el contrato inicial nunca asignó una función concreta al punto 13 ("bootstrap de bloques pareado contra benchmarks") de las decisiones de diseño — se agregó `prl.lead_lag.evaluation.comparacion_bootstrap_benchmarks`, escrita directamente por esta sesión (no por DeepSeek: es una reutilización mecánica de `prl.stats.bootstrap_bloques`, sin lógica de estrategia nueva), con sus tests. No cambia ningún criterio de éxito del pre-registro — es evidencia suplementaria, igual que en EXP-021/023. |
