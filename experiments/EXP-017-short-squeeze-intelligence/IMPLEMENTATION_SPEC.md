# EXP-017 — Contrato de implementación (lo que debe cumplir el código)

Convención general (igual que EXP-004/EXP-005): `rolling(...,
min_periods=ventana)` en todo lo que requiera ventana completa — antes
de eso, `NaN`, nunca un valor calculado con menos datos de los que pide
el parámetro. Percentil cross-sectional siempre `rank(pct=True)`
(método `"average"` de pandas ante empates), calculado dentro del
universo elegible, el mismo día. Cada módulo es autocontenido (no
importa de `prl.short_pressure` ni de ningún otro paquete de
experimento, aunque varias fórmulas — `SHORT_PRESSURE_SCORE`, toda la
sección de evaluación estadística — sean idénticas por diseño: mismo
criterio de autocontención ya usado entre EXP-001/004/005).

## `prl.short_squeeze.features`

Implementa la sección *Features* de `PREREGISTRATION.md`. Tests en
`tests/short_squeeze/test_short_squeeze_features.py`. Solo `pandas`,
`numpy`, `typing`. Funciones puras (sin red, sin archivos).

### Bloques base de precio (mismas fórmulas que `prl.short_pressure.features`, reimplementadas aquí)

* `momentum(precio: pd.Series, dias: int) -> pd.Series`: `precio / precio.shift(dias) - 1`.
* `volumen_relativo(volumen: pd.Series, ventana: int) -> pd.Series`: `volumen / volumen.rolling(ventana, min_periods=ventana).mean()`. `NaN` si el promedio es `0` o antes de completar la ventana.
* `zscore_nivel(serie: pd.Series, ventana: int) -> pd.Series`: `media`/`sd` rolling (`min_periods=ventana`) de `serie`; `(serie - media) / sd`. `NaN` si `sd` es `0`/`NaN` o antes de completar la ventana. Usada para `short_volume_ratio_zscore_20d`.

### SHORT_PRESSURE_SCORE (idéntico a `prl.short_pressure.features.SHORT_PRESSURE_SCORE` — mismas 4 sub-features, misma fórmula de point-in-time de FINRA)

* `short_volume_ratio_serie`, `days_to_cover_serie`, `short_interest_change_pct_serie`: mismo contrato exacto que en EXP-004 (reindexa a `calendario`, point-in-time con `settlement_date + BDay(7) <= fecha`, `NaN` si no hay snapshot publicado todavía).
* `SHORT_PRESSURE_SCORE(tabla_percentil: pd.DataFrame) -> pd.Series`: recibe `short_volume_ratio`, `short_volume_ratio_zscore_20d`, `days_to_cover`, `short_interest_change_pct` ya normalizadas a percentil cross-sectional (esta función no normaliza, solo promedia). Promedio simple, pesos iguales. `NaN` si alguna de las 4 es `NaN`.

### DEMAND_TRIGGER (nuevo — reglas binarias, día T, OHLC ya cerrado + gap premarket real de Massive)

* `gap_premarket_pct(apertura_regular: pd.Series, cierre_premarket_o_previo: pd.Series) -> pd.Series`: recibe dos series YA calculadas por el ensamblador a partir de las velas de 15 min de Massive — `apertura_regular` = primera vela con marca de tiempo `>= 09:30 America/New_York` ese día; `cierre_premarket_o_previo` = cierre regular del día hábil anterior (de los datos diarios ya existentes, NO de Massive — el "premarket" real entra por tener la apertura de Massive, no por inventar un segundo cierre). Resultado: `apertura_regular / cierre_previo - 1`. `NaN` si falta cualquiera de los dos.
* `disparador_a(gap_pct: pd.Series, umbral: float = 0.02) -> pd.Series`: `bool`. `gap_pct >= umbral`. `NaN` → `NaN` (pandas `"boolean"` nullable, nunca excepción).
* `disparador_b(rel_volume: pd.Series, umbral: float = 1.5) -> pd.Series`: `bool`. Recibe `rel_volume` ya calculado (`volumen_relativo(volumen, 20)`). `rel_volume >= umbral`.
* `disparador_c(cierre: pd.Series, alto: pd.Series, bajo: pd.Series) -> pd.Series`: `bool`. `rango = alto - bajo`; `(cierre - bajo) / rango >= 0.75` donde `rango > 0` **y** `cierre > cierre.shift(1)`; si `rango == 0`, `False` (no `NaN` — mismo criterio que `confirmacion_b` de EXP-004).
* `disparador_d(ret_5d: pd.Series) -> pd.Series`: `bool`. Recibe `ret_5d` ya calculado (`momentum(precio, 5)`). `ret_5d > 0`.

### Ensamblador

* `calcular_features_simbolo(df: pd.DataFrame, short_volume_simbolo: pd.DataFrame, short_interest_simbolo: pd.DataFrame, apertura_massive: pd.Series) -> pd.DataFrame`: `df` columnas `["open", "high", "low", "close", "volume"]`, índice de fechas ascendente, ya ajustado por splits/dividendos por el llamador. `apertura_massive` es la serie de apertura regular (09:30 ET) reconstruida de las velas de Massive, indexada por fecha (puede tener `NaN`/huecos fuera de la cobertura real de Massive — ver PREREGISTRATION.md). Calcula: `short_volume_ratio`, `short_volume_ratio_zscore_20d`, `days_to_cover`, `short_interest_change_pct` (4 columnas de presión short, crudas); `ret_5d`, `rel_volume`, `gap_premarket_pct` (3 columnas base del disparador de demanda); `disparador_a/b/c/d` (4 columnas booleanas). Devuelve un único `DataFrame`, mismo índice que `df`, con esas 11 columnas.

### Casos de prueba obligatorios

1. Cada bloque base: ventana completa (valor a mano) + antes de completar (`NaN`).
2. `short_volume_ratio_serie`/`days_to_cover_serie`/`short_interest_change_pct_serie`: idéntico a los 2 casos obligatorios de EXP-004 (huecos + point-in-time con snapshot todavía no publicado vs. recién publicado).
3. `SHORT_PRESSURE_SCORE`: tabla sintética de 5-10 símbolos, verificar el promedio a mano, `NaN` si falta una de las 4.
4. `gap_premarket_pct`: caso con los dos insumos presentes (valor a mano) y caso con `apertura_regular` faltante (`NaN`, fuera de cobertura de Massive) → `NaN`, nunca excepción.
5. `disparador_a/b/c/d`: casos sintéticos que cubren `True`/`False`/el límite exacto (`>=` inclusive en A y B; `rango==0` en C; `ret_5d==0` exacto en D → `False`, no `>` estricto cumple).
6. `calcular_features_simbolo`: fixture con `df` + FINRA sintético + `apertura_massive` con huecos, verifica las 11 columnas y una fila intermedia a mano.

Todos los datos de prueba son sintéticos (sin red).

## `prl.short_squeeze.grid`

Implementa la sección *Grilla completa* de `PREREGISTRATION.md`. Tests
en `tests/short_squeeze/test_short_squeeze_grid.py`. Solo `itertools`,
`typing`, `pandas` (solo en `aplicar_bucket`). Grilla fija y enumerada
en el pre-registro — no hay paso de descubrimiento.

* `UMBRALES_SHORT_PRESSURE: list[float] = [0.75, 0.80, 0.85, 0.90, 0.95]`
* `CONFIGURACIONES_DEMAND_TRIGGER: list[tuple[str, ...]] = [(), ("a",), ("a", "b"), ("a", "c"), ("a", "b", "c"), ("a", "b", "c", "d")]` — 6 configuraciones, en ese orden exacto (coincide con "ninguna, A, A+B, A+C, A+B+C, A+B+C+D" del pre-registro).
* `build_grid() -> list[dict]`: `itertools.product(UMBRALES_SHORT_PRESSURE, CONFIGURACIONES_DEMAND_TRIGGER)`. Devuelve exactamente 30 elementos, cada uno `{"variant_id": str, "umbral_short_pressure": float, "demand_trigger": tuple[str, ...]}`. `variant_id = f"sp{int(sp*100)}_dt{''.join(c) if c else 'ninguna'}"`.
* `aplicar_bucket(variant: dict, tabla_percentil: pd.DataFrame) -> pd.Series`: `tabla_percentil` tiene `SHORT_PRESSURE_SCORE` (percentil) y, si aplica, `disparador_a..disparador_d`. Condición: `SHORT_PRESSURE_SCORE >= variant["umbral_short_pressure"]` **y**, para cada letra en `variant["demand_trigger"]`, `tabla_percentil[f"disparador_{letra}"] == True`. `NaN`/`pd.NA` en cualquier columna usada → `False` para esa fila, nunca excepción.

### Casos de prueba obligatorios

1. `build_grid()`: exactamente 30 elementos; `variant_id` únicos; primero `{0.75, ()}`, último `{0.95, ("a","b","c","d")}`.
2. `aplicar_bucket`: tabla sintética de 6-8 símbolos, verificar a mano sin disparador, con una letra, con las 4; `NaN` en `SHORT_PRESSURE_SCORE` → `False`.

## `prl.short_squeeze.baselines`

Implementa la sección *Baselines*. Tests en
`tests/short_squeeze/test_short_squeeze_baselines.py`. Solo
`pandas`/`typing`. Funciones puras, `pd.Series` booleana.

* `baseline_buy_hold(simbolos_elegibles: list[str]) -> pd.Series`: `True` para todos.
* `baseline_solo_short_pressure(tabla_percentil: pd.DataFrame) -> pd.Series`: `tabla_percentil["SHORT_PRESSURE_SCORE"] >= 0.90`. `NaN` → `False`.
* `baseline_solo_demand_trigger(tabla_percentil: pd.DataFrame) -> pd.Series`: `(tabla_percentil["disparador_a"] == True) & (tabla_percentil["disparador_b"] == True) & (tabla_percentil["disparador_c"] == True)`. `NaN` en cualquiera → `False`.
* `baseline_combo_ingenuo(tabla_percentil: pd.DataFrame) -> pd.Series`: `(tabla_percentil["SHORT_PRESSURE_SCORE"] >= 0.90) & (tabla_percentil["disparador_a"] == True) & (tabla_percentil["disparador_b"] == True)`. Umbrales fijos de referencia, nunca elegidos por la grilla — aísla el valor del proceso de búsqueda.

### Casos de prueba obligatorios

1. `baseline_buy_hold`: 3 símbolos → 3 `True`.
2. `baseline_solo_short_pressure`: límite exacto `0.90` inclusive, `NaN` → `False`.
3. `baseline_solo_demand_trigger`: tabla de 5 símbolos cubriendo cumple-las-3 / falla-una / `NaN`-en-una.
4. `baseline_combo_ingenuo`: análogo.

## `prl.short_squeeze.evaluation`

Implementa *Validación* y *Criterios de éxito*. Tests en
`tests/short_squeeze/test_short_squeeze_evaluation.py`. Solo
`pandas`/`numpy`/`scipy.stats`/`typing`/`itertools`/`math`.
**Idéntica a `prl.short_pressure.evaluation`** (mismas fórmulas:
`bootstrap_bloques`, `comparacion_bootstrap`, `deflated_sharpe_ratio`
— Bailey & López de Prado —, `probabilidad_backtest_overfitting`
—CSCV—, `concentracion_maxima`, `leave_one_ticker_out_signo`,
`placebo_aleatorio`, `percentil_real_vs_placebo`), reimplementada aquí
por autocontención. `columna_retorno` por defecto de
`leave_one_ticker_out_signo` sigue siendo `"retorno_10d"` (horizonte
principal, igual que EXP-004).

### `etiqueta(n_horizontes_superados: int, mejor_frac_bootstrap: float, dsr: float, n_senales_locked: int, frac_max_ticker: float, vecino_revierte_signo: bool, vecino_destruye_mas_50pct: bool, placebo_distingue: bool | None) -> str`

Igual estructura que EXP-004, con los umbrales de EXP-017:

1. `REJECTED` si `n_horizontes_superados == 0` **o** `dsr <= 0.5` **o** `frac_max_ticker > 0.20` **o** `placebo_distingue is False`.
2. `VALIDATED` si no cae en 1: `n_horizontes_superados >= 2` **y** `mejor_frac_bootstrap >= 0.80` **y** `dsr > 0.95` **y** `not vecino_revierte_signo` **y** `not vecino_destruye_mas_50pct` **y** `frac_max_ticker <= 0.20` **y** `n_senales_locked >= 20`.
3. `INCONCLUSIVE` en cualquier otro caso — **incluyendo el caso "ninguna variante pasa el filtro de soporte mínimo"**, que el orquestador debe poder producir sin lanzar excepción (ver PREREGISTRATION.md, advertencia honesta: es un resultado esperado con probabilidad no trivial, dado el universo de 200 y la ventana de ~22 meses).

### Casos de prueba obligatorios

Los mismos 8 casos de `prl.short_pressure.evaluation`/`prl.reverse_winners.evaluation` para las funciones compartidas, más los 3 niveles de `etiqueta` probados por separado (igual que EXP-004: `n_horizontes_superados=1` con el resto en regla de `VALIDATED` → `INCONCLUSIVE`; `dsr=NaN` → `INCONCLUSIVE`; `placebo_distingue=None` con el resto en regla no cae en `REJECTED` por esa sola razón).

## `prl.short_squeeze.exp017` (orquestador)

Importa `prl.short_squeeze.{features, grid, baselines, evaluation}`.
Lee `.parquet` de precios diarios (`inputs_dir`), los `.parquet`
consolidados de FINRA (para el universo de EXP-017, ruta separada de
EXP-004), los `.parquet` de Massive (`_15min`, para la apertura
regular), un archivo de texto de universo (200 símbolos), escribe
`run_dir/results.json`. Determinista. Tests en
`tests/short_squeeze/test_short_squeeze_exp017.py`.

### `run(inputs_dir, short_volume_path, short_interest_path, massive_dir, universo_path, run_dir, discovery_start="2025-02-01", discovery_end="2025-09-30", validation_end="2026-03-31", locked_end="2026-11-30", paso_dias=5, min_historia=60, horizontes=(5, 10, 20), horizonte_principal=10, min_senales_discovery=20, max_frac_ticker=0.20, n_particiones_pbo=10, n_boot=10000, n_placebos=1000, seed=0) -> dict`

Diferencias deliberadas frente a EXP-004 (ventana mucho más corta —
~22 meses en vez de ~7.5 años — exige ajustar la granularidad, no el
rigor):

* `paso_dias=5` (no 10): con solo ~22 meses de datos, una fecha de
  corte cada 10 sesiones dejaría muy pocas fechas de corte totales
  (~95 vs. ~190 con paso 5) — se declara aquí el cambio, no se oculta.
* `min_historia=60` (no 252): el universo de 200 son small/micro-caps,
  algunos con historia de precio más corta que un S&P1500 establecido;
  252 días (1 año) descartaría de entrada una fracción no trivial del
  universo. 60 días (~3 meses) es el piso mínimo razonable para que
  `rel_volume`/`zscore` tengan sentido.
* `min_senales_discovery=20` (no 30) — ya fijado así en
  PREREGISTRATION.md, sección *Selección de la variante*.
* Calendario maestro: unión de índices de precio diario de los 200
  símbolos (igual que EXP-004), recortado a fechas donde exista AL
  MENOS una fila de Massive para AL MENOS un símbolo del universo esa
  fecha (si Massive no cubre ningún símbolo ese día, no hay forma de
  evaluar `disparador_a`/`gap_premarket_pct` para nadie — se declara
  como fecha sin señales posibles, no error).

Pasos (igual numeración/espíritu que EXP-004, adaptados):

1. **Universo y precios diarios**: igual que EXP-004 (símbolo sin
   archivo → se omite, se registra en `notes`).
2. **Datos FINRA** (ruta de EXP-017, no la de EXP-004): igual.
3. **Datos Massive**: lee `massive_dir/<símbolo>_15min.parquet`; si no
   existe o está vacío para un símbolo, ese símbolo queda sin
   `gap_premarket_pct`/`disparador_a` en TODAS las fechas (NaN, no se
   excluye del universo — puede seguir contribuyendo a baselines que
   no usan `disparador_a`). Extrae la apertura regular: primera vela
   con hora local (`America/New_York`) `>= 09:30:00` de cada día
   calendario, columna `open`.
4. **Features por símbolo**: `features.calcular_features_simbolo(...)`
   una sola vez sobre toda la historia de cada símbolo, más
   `retorno_forward(close_ajustado, h)` para cada `h` en `horizontes`
   (misma función `retorno_forward` que EXP-004, reimplementada aquí).
5. **Fechas de corte**: una de cada `paso_dias` sesiones del calendario
   maestro desde `discovery_start`, recortadas por `max(horizontes)`
   y por la condición de cobertura Massive del punto anterior. Split
   discovery/validation/locked con los mismos límites inclusivos que
   EXP-004.
6. **Tabla cross-sectional por fecha de corte**: elegible si tiene
   `>= min_historia` filas de precio con índice `<= fecha` y su fila
   de features (con el mismo forward-fill acotado a las 3 columnas de
   FINRA que EXP-004 — `gap_premarket_pct`/`disparador_*` NUNCA se
   forward-fillean, si faltan esa fecha exacta es `NaN`/`False`, no se
   extrapola un gap de un día anterior). Percentil cross-sectional de
   `short_volume_ratio`, `short_volume_ratio_zscore_20d`,
   `days_to_cover`, `short_interest_change_pct` → `SHORT_PRESSURE_SCORE`.
   Copia `disparador_a..d` (booleanas, sin normalizar).
7. **Grilla**: `grid.build_grid()` (30 variantes fijas).
8. **Filtro de soporte (discovery) y selección (validation, horizonte
   principal)**: igual mecánica que EXP-004 con `min_senales_discovery=20`.
   Si ninguna sobrevive: `results.json` con `"label": "INCONCLUSIVE"`,
   `"motivo": "ninguna_variante_pasa_el_filtro_de_soporte"` — el caso
   que PREREGISTRATION.md ya declaró como esperado con probabilidad no
   trivial, el locked test nunca se toca.
9. **Señales del ganador y los 3 baselines distintos** (buy&hold no
   cuenta como "distinto" para `n_horizontes_superados`, igual
   tratamiento que EXP-004 con su baseline duplicado) en locked test,
   por horizonte.
10. **Métricas descriptivas**: media/mediana/frac_positivo por
    horizonte. MFE/MAE/drawdown/tiempo-a-objetivo fuera de alcance v1
    (igual declaración que EXP-004), documentado en `notes`.
11. **`n_horizontes_superados`**: el ganador debe superar a TODOS los
    baselines (buy&hold + solo_short_pressure + solo_demand_trigger +
    combo_ingenuo, 4 en total) en ese horizonte para contar.
12. **Bootstrap vs. mejor baseline** (horizonte principal, 10d): igual
    mecánica que EXP-004.
13. **DSR**: `n_trials=30` (grilla de EXP-017, no 140).
14. **PBO**: igual mecánica, sobre discovery+validation.
15. **Concentración y leave-one-ticker-out**: igual.
16. **Sensibilidad a vecinos**: solo sobre `UMBRALES_SHORT_PRESSURE`
    (la dimensión ordinal); `demand_trigger` del ganador queda fija —
    es categórica, no ordenada, misma declaración que EXP-004 sobre
    `confirmaciones`.
17. **Placebo**: igual mecánica.
18. **Etiqueta**: `evaluation.etiqueta(...)`, misma anulación por
    `revierte_con_algun_ticker` que EXP-004.
19. **`results.json`**: mismas claves que EXP-004 (adaptando conteos:
    `n_variantes_grid_total`=30, `n_trials_dsr`=30, 4 baselines en vez
    de 5 — sin duplicado, aquí no hay baseline repetido), más
    `n_simbolos_con_massive` (cuántos de los 200 tuvieron al menos una
    fila de Massive en el rango) en `notes`.

### Casos de prueba obligatorios (integración, datos sintéticos)

Mismo patrón que `test_short_pressure_exp004.py`: fixture con 8-12
símbolos sintéticos, series sintéticas de FINRA (con huecos de
publicación reales) y de Massive (`_15min`, con algunos símbolos SIN
archivo — para probar el punto 3), ventanas de prueba más chicas.

1. Equivalencia histórica (igual razonamiento que EXP-004).
2. `run` escribe `results.json` con todas las claves; `label` ∈
   `{VALIDATED, REJECTED, INCONCLUSIVE}`.
3. `run` determinista (dos corridas, mismo resultado byte a byte).
4. Si `variant_id_ganador` no es `null`, `metricas_locked` tiene
   exactamente 4 claves (ganador + 3 baselines distintos).
5. Caso "ninguna variante pasa el filtro de soporte" → `INCONCLUSIVE`,
   locked test nunca tocado.
6. Símbolo sin `.parquet` de precio no lanza excepción, queda en
   `notes`.
7. **Símbolo sin archivo de Massive**: no lanza excepción, sus filas
   quedan con `gap_premarket_pct`/`disparador_a` en `NaN`/`False` en
   TODAS las fechas, pero sigue siendo elegible para baselines que no
   dependen de `disparador_a` (ej. `baseline_solo_short_pressure`).

Todos los datos de prueba son sintéticos (sin red). `n_boot`/
`n_placebos` de prueba chicos (decenas).

## Registro de cambios

| Fecha | Cambio |
|---|---|
| 2026-12-20 | Contrato inicial (v1), tras bloquear PREREGISTRATION.md. Adapta `prl.short_pressure` (features de presión short, estructura de evaluación) y añade `DEMAND_TRIGGER` nuevo (gap premarket real de Massive + 3 reglas más). Ajusta `paso_dias`/`min_historia` por la ventana mucho más corta (~22 meses vs. ~7.5 años de EXP-004) — declarado explícitamente, no es un cambio de rigor. |
