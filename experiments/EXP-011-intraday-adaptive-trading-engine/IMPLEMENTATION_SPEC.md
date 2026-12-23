# EXP-011 — Contrato de implementación (lo que debe cumplir el código)

Este documento fija, **antes de correr nada**, las decisiones operativas
que `PREREGISTRATION.md` deja a nivel de hipótesis/splits/criterios de
éxito pero no de fórmula exacta (grillas, features, combinación del
universo). Mismo criterio que `EXP-017/IMPLEMENTATION_SPEC.md`: esto no
modifica ninguna hipótesis, split ni umbral de éxito del pre-registro —
solo fija el "cómo" concreto antes de ver cualquier resultado.

Convención general: `rolling(..., min_periods=ventana)` en todo lo que
requiera ventana completa — antes de eso, `NaN`, nunca un valor
calculado con menos datos de los que pide el parámetro. Cada módulo es
autocontenido (no importa de otros paquetes de experimento), salvo
`prl.intraday_adaptive.evaluation`, que SÍ importa literalmente
`prl.stats.deflated_sharpe_ratio`, `prl.stats.placebo_aleatorio` y
`prl.stats.percentil_real_vs_placebo` (nunca los reimplementa — ver la
advertencia de EXP-017/TESTS_PASAN en las instrucciones de esta sesión).

## Decisiones de diseño fijadas aquí (no en PREREGISTRATION.md, pero antes de correr)

1. **Sin arrastre overnight en los candidatos A-D**: toda posición se
   fuerza a `0` en la primera barra de cada día hábil, sin importar la
   tenencia restante. Motivo declarado: (a) el horizonte de las 4
   hipótesis es "siguientes 1-4 barras de 15 min", no overnight; (b) no
   confundir con EXP-021 (Overnight Alpha Engine), que es una hipótesis
   separada y ya registrada; (c) evita modelar el riesgo de gap
   overnight sin datos de quotes extendidos. Esto es una decisión de
   **diseño del motor**, aplica a los 5 candidatos (incluido E).
2. **Ventanas rolling NO se reinician cada día**: usan la serie continua
   de barras de sesión regular del símbolo (pueden mirar barras del día
   hábil anterior si la ventana no cabe completa dentro del día actual).
   Es información históricamente disponible — no es look-ahead.
3. **Combinación del universo**: cada candidato opera cada uno de los 25
   instrumentos de forma independiente (la señal es propia de cada
   activo) y el retorno de la variante es el promedio **igual-ponderado**
   barra a barra de los retornos netos de los símbolos que SÍ tienen esa
   barra (nunca se trata un símbolo ausente como retorno `0`). "Buy &
   Hold del universo" (el benchmark que exige el criterio de éxito) es el
   mismo promedio igual-ponderado aplicado a los 25 Buy & Hold
   individuales, no 25 comparaciones separadas.
4. **Fuente de precios de Buy & Hold**: se deriva del MISMO dataset de
   sesión regular de Massive (`close` de la última barra de 15 min de
   cada día), no de `data/raw/` — evita inconsistencias de ajuste entre
   dos fuentes distintas (además, `TQQQ` no tiene parquet diario en
   `data/raw/`). Dos costos puntuales (entrada + salida), nunca
   prorrateados día a día.
5. **Exits dinámicos (stop ATR, trailing, parciales) quedan fuera de v1**,
   igual que el motor de Risk & Capital Allocation — PREREGISTRATION.md
   ya lo declara "fuera de alcance de v1" salvo que algún candidato
   muestre ventaja real que administrar. v1 usa una tenencia fija de N
   barras (parte de la grilla de cada candidato) como única regla de
   salida por tiempo; la señal contraria nunca extiende ni corta la
   tenencia (simplicidad declarada, no omisión).
6. **Costos**: `costo_por_lado = 0.001` (0.05% comisión + 0.05% slippage,
   `METHODOLOGY.md`), cobrado sobre el turnover de la posición aplicada
   en cada barra (incluida la barra en la que el motor fuerza el cierre
   por fin de día).
7. **Anualización**: `barras_por_anio = 6552.0` (26 barras de 15 min ×
   252 sesiones) para Sharpe/Sortino intradía — declarado porque difiere
   de `sqrt(252)` usado en el resto del laboratorio (datos diarios).
8. **"Supera al benchmark" (criterio de éxito) se define por CAGR** del
   tramo locked-test (ganadora vs. BH-universo y vs. BH-SPY) —
   PREREGISTRATION.md no fija qué métrica usar para "supera"; se fija
   aquí, antes de correr. Sharpe/Sortino/etc. se reportan igual, pero no
   deciden la etiqueta por sí solos.
9. **Operaciones independientes**: dentro de un mismo símbolo, el motor
   garantiza por construcción que nunca hay 2 posiciones simultáneas
   (no es necesario deduplicar). Entre símbolos distintos, operaciones
   cuyo intervalo `[inicio, fin]` se solapa en el tiempo con la de OTRO
   símbolo NO cuentan como independientes entre sí (comovimiento de
   mercado) — se agrupan por solapamiento transitivo en *clusters*;
   `n_operaciones_independientes` = número de clusters.
10. **Régimen de mercado**: clasificación diaria, basada en SPY, de 4
    reglas simples fijas (no modelo entrenado, igual declaración que
    PREREGISTRATION.md): tendencia (precio vs. media móvil de
    `ventana_tendencia` días) × volatilidad realizada (ventana de
    `ventana_vol` días, anualizada, vs. `umbral_vol_anual`). Se calcula
    con el cierre derivado de Massive (regla 4) para autocontención.
    Shift de 1 día antes de usarse como régimen "vigente" (sin
    look-ahead) — responsabilidad del llamador, no de la función pura.
11. **H-E, mínimo de observaciones independientes por régimen = 10**,
    fijado aquí antes de ver ningún resultado de A-D (PREREGISTRATION.md
    exige fijarlo de antemano, dada la historia de selectores de
    régimen sobreajustados de este laboratorio). Si ningún candidato
    (A-D) alcanza ese mínimo con retorno medio positivo en un régimen
    durante discovery+validation, ese régimen se asigna a `"cash"`
    (nunca se fuerza una asignación sin soporte).
12. **DSR de H-E**: `n_trials = 625` (= 5⁴: 4 régimen × 5 opciones
    {A,B,C,D,cash} cada uno). Es deliberadamente conservador: la regla
    real es una decisión determinista (máximo por régimen con el piso
    de soporte), no una búsqueda sobre las 625 combinaciones, pero se
    corrige como si lo fuera — mismo espíritu de escepticismo que pide
    PREREGISTRATION.md para selectores de régimen.

## Grillas fijas (cerradas, enumeradas — no hay paso de descubrimiento de parámetros)

* **H-A (momentum)**: `ventana_momentum ∈ {2,4,8}` barras ×
  `umbral_momentum ∈ {0.0015,0.0030,0.0050}` × `umbral_volumen ∈
  {0.0,1.5,2.0}` (`0.0` = sin filtro de volumen) × `barras_de_tenencia ∈
  {1,2,4}` = **81 variantes**. `ventana_volumen` fija en 20 barras.
* **H-B (mean reversion)**: `ventana_zscore ∈ {8,16,26}` ×
  `umbral_zscore ∈ {1.5,2.0,2.5}` × `umbral_volumen ∈ {0.0,1.5}` ×
  `barras_de_tenencia ∈ {1,2,4}` = **54 variantes**.
* **H-C (volatility breakout)**: `ventana_corta ∈ {8,16}` ×
  `ventana_larga ∈ {78,130}` × `umbral_compresion ∈ {0.5,0.7}` ×
  `ventana_ruptura ∈ {8,16}` × `barras_de_tenencia ∈ {1,2,4}` = **48
  variantes**.
* **H-D (short pressure intradía)**: `ventana_agotamiento ∈ {8,16,26}` ×
  `umbral_rechazo ∈ {0.25,0.35}` × `umbral_volumen ∈ {1.5,2.0}` ×
  `barras_de_tenencia ∈ {1,2,4}` = **36 variantes**. Solo dirección
  corta (continuación bajista, consistente con H-D; el caso simétrico
  alcista ya es H-A).

`n_trials` del DSR de cada candidato = tamaño de su propia grilla (81,
54, 48, 36 respectivamente) — nunca un número compartido.

## `prl.intraday_adaptive.features`

Tests en `tests/intraday_adaptive/test_features.py`. Solo `pandas`,
`numpy`, `typing`. Funciones puras (sin red, sin archivos). Reciben
series YA filtradas a sesión regular (responsabilidad del llamador,
`scripts/filtrar_sesion_regular.py`).

### Bloques base

* `retorno_barra(close: pd.Series) -> pd.Series`: `close.pct_change()`.
* `momentum_barras(close: pd.Series, ventana: int) -> pd.Series`:
  `close / close.shift(ventana) - 1`.
* `volumen_relativo(volumen: pd.Series, ventana: int) -> pd.Series`:
  `volumen / volumen.rolling(ventana, min_periods=ventana).mean()`.
  `NaN` si el promedio es `0`/`NaN` o antes de completar ventana.
* `zscore_precio(close: pd.Series, ventana: int) -> pd.Series`:
  `media`/`sd` rolling (`min_periods=ventana`, `ddof=1`);
  `(close-media)/sd`. `NaN` si `sd` es `0`/`NaN` o antes de completar
  ventana.
* `ratio_volatilidad(retorno: pd.Series, ventana_corta: int, ventana_larga: int) -> pd.Series`:
  `std_corta/std_larga`, ambas rolling `ddof=0`,
  `min_periods=ventana` (cada una con la suya). `NaN` si cualquiera de
  las 2 ventanas no está completa o si `std_larga` es `0`/`NaN`.
* `maximo_movil_previo(serie: pd.Series, ventana: int) -> pd.Series`:
  `serie.shift(1).rolling(ventana, min_periods=ventana).max()` — NUNCA
  incluye la barra actual (para detectar rupturas sin look-ahead).
* `minimo_movil_previo(serie: pd.Series, ventana: int) -> pd.Series`:
  análogo con `.min()`.
* `rechazo_vela(cierre: pd.Series, alto: pd.Series, bajo: pd.Series) -> pd.Series`:
  posición del cierre dentro del rango de SU PROPIA barra:
  `(cierre-bajo)/(alto-bajo)`. `NaN` si `alto==bajo`.

### Ensambladores por candidato

* `calcular_features_a(df: pd.DataFrame, ventana_momentum: int, ventana_volumen: int = 20) -> pd.DataFrame`:
  columnas `momentum`, `volumen_relativo`. `df` con columnas
  `open/high/low/close/volume`, índice ascendente.
* `calcular_features_b(df: pd.DataFrame, ventana_zscore: int, ventana_volumen: int = 20) -> pd.DataFrame`:
  columnas `zscore`, `volumen_relativo`.
* `calcular_features_c(df: pd.DataFrame, ventana_corta: int, ventana_larga: int, ventana_ruptura: int) -> pd.DataFrame`:
  columnas `ratio_volatilidad` (sobre `retorno_barra(df['close'])`),
  `maximo_ruptura` (`maximo_movil_previo(df['high'], ventana_ruptura)`),
  `minimo_ruptura` (`minimo_movil_previo(df['low'], ventana_ruptura)`).
* `calcular_features_d(df: pd.DataFrame, ventana_agotamiento: int, ventana_volumen: int = 20) -> pd.DataFrame`:
  columnas `maximo_agotamiento`
  (`maximo_movil_previo(df['high'], ventana_agotamiento)`), `rechazo`
  (`rechazo_vela` de la barra ACTUAL), `volumen_relativo`.

### Casos de prueba obligatorios

1. Cada bloque base: ventana completa (valor a mano) + antes de
   completar (`NaN`) + caso borde (`sd`/rango/promedio `0` → `NaN`,
   nunca excepción ni `inf`).
2. `maximo_movil_previo`/`minimo_movil_previo`: verificar explícitamente
   que la barra actual NO se incluye (fixture donde el valor de la
   barra actual es el máximo de la serie pero el resultado no lo
   refleja).
3. `rechazo_vela`: caso `alto==bajo` → `NaN`; caso cierre en el máximo
   (`1.0`) y en el mínimo (`0.0`) de la barra.
4. Cada ensamblador: fixture de 20-30 barras sintéticas, verificar una
   fila intermedia a mano y las columnas exactas devueltas.

## `prl.intraday_adaptive.engine`

Tests en `tests/intraday_adaptive/test_engine.py`. Solo `pandas`,
`numpy`, `typing`. Motor genérico, candidato-agnóstico.

* `generar_posicion_objetivo(entra_long: pd.Series, entra_short: pd.Series, dia: pd.Series, barras_de_tenencia: int) -> pd.Series`:
  `int` `{-1,0,1}`, mismo índice. `NaN`/`pd.NA` en `entra_long`/
  `entra_short` → tratado como `False`. Recorrido secuencial: sin
  posición activa, `entra_long and not entra_short` → abre long con
  `restante = barras_de_tenencia`; `entra_short and not entra_long` →
  abre short; ambas `True` a la vez → no abre nada esa barra. Con
  posición activa, se mantiene la misma dirección y `restante` decrece
  en 1 cada barra hasta llegar a `0` (vuelve a `0`); mientras haya
  posición activa NO se evalúan nuevas entradas. Si la barra siguiente
  pertenece a un `dia` distinto del de la barra anterior, la posición se
  fuerza a `0` en esa barra (sin arrastre, se pierde la tenencia
  restante) y esa primera barra del día SÍ puede evaluar una entrada
  nueva (reinicio limpio). `barras_de_tenencia <= 0` → `ValueError`.
* `ejecutar_backtest(posicion_decidida: pd.Series, retorno_barra: pd.Series, dia: pd.Series, costo_por_lado: float = 0.001) -> pd.DataFrame`:
  `posicion_aplicada = posicion_decidida.shift(1).fillna(0)`, forzada
  además a `0` en toda barra que sea la primera de un `dia` nuevo
  (incluida la primera fila de la serie). Si hay una barra con
  `posicion_aplicada != 0` y `retorno_barra` `NaN` → `ValueError`
  (mismo criterio que `prl.growth_max.backtest.ejecutar_backtest`).
  `turnover = posicion_aplicada.diff().abs()`, primera fila
  `abs(posicion_aplicada.iloc[0])` (en la práctica siempre `0` por la
  regla anterior, pero se define sin ambigüedad). `costo_transaccion =
  turnover * costo_por_lado`. `ret_neto = posicion_aplicada *
  retorno_barra.fillna(0.0) - costo_transaccion` (el `fillna(0.0)` de
  `retorno_barra` solo puede afectar barras con posición aplicada `0`,
  ya validado arriba). `equity = (1+ret_neto).cumprod()`. Devuelve
  `DataFrame` con columnas `posicion_aplicada, ret_neto, equity,
  turnover, costo_transaccion`.
* `combinar_retornos_equiponderado(retornos_por_simbolo: dict[str, pd.Series]) -> pd.Series`:
  unión de índices; en cada timestamp, promedio (`skipna=True`) de los
  símbolos que tengan valor no-`NaN` ahí; timestamps donde NINGÚN
  símbolo tiene valor se excluyen del resultado (no aparecen, no son
  `NaN`). `dict` vacío → `pd.Series` vacía.
* `extraer_operaciones(posicion_aplicada: pd.Series, ret_neto: pd.Series) -> pd.DataFrame`:
  corridas contiguas máximas de `posicion_aplicada` constante y
  distinta de `0`. Columnas `inicio, fin, direccion, barras,
  retorno_operacion` (`retorno_operacion = prod(1+ret_neto en esas
  barras) - 1`). Sin operaciones → `DataFrame` vacío con esas columnas.
* `metricas_desempeno(ret_neto: pd.Series, barras_por_anio: float = 6552.0) -> dict`:
  mismo patrón que `prl.growth_max.backtest.metricas` (CAGR sobre
  `equity`, días calendario reales del índice; `max_drawdown`; `sharpe`/
  `sortino` anualizados con `sqrt(barras_por_anio)`) más
  `retorno_neto_total` (`equity.iloc[-1]-1`) y `n_barras`. Serie vacía →
  todas `NaN`/`0` para `n_barras`. Nunca excepción ni `inf`.
* `metricas_operaciones(operaciones: pd.DataFrame) -> dict`:
  `n_operaciones`, `win_rate` (`NaN` si `0` operaciones),
  `profit_factor` (`suma(ganancias)/abs(suma(pérdidas))`; `NaN` si `0`
  operaciones o si no hay pérdidas — nunca `inf`), `expectativa` (media
  de `retorno_operacion`, `NaN` si `0` operaciones).
* `exposicion(posicion_aplicada: pd.Series) -> float`: fracción de
  barras con posición `!= 0`. Serie vacía → `NaN`.

### Casos de prueba obligatorios

1. `generar_posicion_objetivo`: entrada long simple con tenencia
   completa; entrada short; señal contradictoria (ambas `True`) no abre
   nada; no se abren 2 posiciones superpuestas; corte forzado al
   cambiar de día ANTES de agotar la tenencia; reinicio limpio permite
   nueva entrada en la primera barra del día siguiente; `NaN` en
   entradas se trata como `False`; `barras_de_tenencia<=0` lanza.
2. `ejecutar_backtest`: turnover/costo en apertura, mantenimiento (turnover
   `0`), cierre por fin de tenencia y cierre forzado por fin de día;
   posición aplicada `!=0` con retorno `NaN` lanza `ValueError`; equity
   acumulado a mano en un ejemplo de 4-5 barras.
3. `combinar_retornos_equiponderado`: 3 símbolos con calendarios
   parcialmente distintos, verificar el promedio a mano en una barra
   donde falta 1 símbolo; `dict` vacío.
4. `extraer_operaciones`: 2 operaciones separadas por barras en cash,
   signos opuestos, verificar retorno compuesto a mano; sin operaciones.
5. `metricas_desempeno`/`metricas_operaciones`/`exposicion`: casos
   degenerados (serie vacía, desviación `0`, sin pérdidas, sin
   operaciones) → `NaN` sin excepción; un caso con valores a mano.

## `prl.intraday_adaptive.grid`

Tests en `tests/intraday_adaptive/test_grid.py`. Solo `itertools`,
`typing`, `pandas` (solo en `aplicar_variante_*`).

* Constantes `VENTANAS_MOMENTUM_A`, `UMBRALES_MOMENTUM_A`,
  `UMBRALES_VOLUMEN_A`, `BARRAS_TENENCIA_A` (valores de la sección de
  grillas arriba) y análogas para B/C/D (`..._B`, `..._C`, `..._D`).
* `build_grid_a() -> list[dict]`: `itertools.product` de las 4
  constantes de A, **81 elementos**, cada uno
  `{"variant_id": str, "ventana_momentum": int, "umbral_momentum":
  float, "umbral_volumen": float, "barras_de_tenencia": int}`.
  `variant_id = f"a_v{ventana_momentum}_m{umbral_momentum}_vol{umbral_volumen}_h{barras_de_tenencia}"`.
  Análogo `build_grid_b/c/d` con sus propios campos y prefijo
  (`b_/c_/d_`), **54/48/36 elementos** respectivamente. Todos los
  `variant_id` de una misma grilla son únicos.
* `aplicar_variante_a(variant: dict, features: pd.DataFrame) -> tuple[pd.Series, pd.Series]`:
  `(entra_long, entra_short)`. `entra_long = (features["momentum"] >=
  variant["umbral_momentum"]) & (features["volumen_relativo"] >=
  variant["umbral_volumen"])`; `entra_short` análogo con
  `momentum <= -umbral_momentum`. `NaN` en cualquier columna usada →
  `False` para esa fila (nunca excepción, usar `.fillna(False)` al
  final de la expresión booleana).
* `aplicar_variante_b(variant: dict, features: pd.DataFrame) -> tuple[pd.Series, pd.Series]`:
  `entra_long = (features["zscore"] <= -variant["umbral_zscore"]) &
  (features["volumen_relativo"] >= variant["umbral_volumen"])`
  (comprado barato, reversión al alza); `entra_short` análogo con
  `zscore >= umbral_zscore`.
* `aplicar_variante_c(variant: dict, features: pd.DataFrame, df: pd.DataFrame) -> tuple[pd.Series, pd.Series]`:
  `comprimido = features["ratio_volatilidad"].shift(1) <=
  variant["umbral_compresion"]` (compresión de LA BARRA ANTERIOR, para
  no usar la barra de ruptura para decidir si había compresión).
  `entra_long = comprimido & (df["high"] > features["maximo_ruptura"])`;
  `entra_short = comprimido & (df["low"] < features["minimo_ruptura"])`.
* `aplicar_variante_d(variant: dict, features: pd.DataFrame, df: pd.DataFrame) -> tuple[pd.Series, pd.Series]`:
  `entra_short = (df["high"] > features["maximo_agotamiento"]) &
  (features["rechazo"] <= variant["umbral_rechazo"]) &
  (features["volumen_relativo"] >= variant["umbral_volumen"])`;
  `entra_long` = serie de puro `False`, mismo índice (D es direccional
  por diseño de H-D).

### Casos de prueba obligatorios

1. `build_grid_a/b/c/d`: tamaño exacto (81/54/48/36); `variant_id`
   únicos dentro de cada grilla; primer y último elemento verificados a
   mano.
2. Cada `aplicar_variante_*`: tabla sintética de 8-10 barras cubriendo
   long, short, ninguno, el límite exacto (`>=`/`<=` inclusive), y
   `NaN` en alguna columna usada → `False`.
3. `aplicar_variante_c`: verificar explícitamente que usa
   `ratio_volatilidad.shift(1)`, no el valor de la barra actual (caso
   donde el valor sin desplazar daría `True` pero el desplazado da
   `False`, y viceversa).

## `prl.intraday_adaptive.baselines`

Tests en `tests/intraday_adaptive/test_baselines.py`. Solo `pandas`,
`numpy`, `typing`.

* `extraer_cierres_diarios(df_15min_regular: pd.DataFrame) -> pd.Series`:
  agrupa por fecha calendario del índice, toma el `close` de la ÚLTIMA
  barra (orden cronológico) de cada día. Índice = fechas (`date`, sin
  hora), ascendente.
* `metricas_buy_hold(cierres_diarios: pd.Series, fecha_inicio, fecha_fin, costo_por_lado: float = 0.001) -> dict`:
  recorta a `[fecha_inicio, fecha_fin]` inclusive. `<2` filas → dict con
  las mismas claves que `engine.metricas_desempeno` más `n_dias`, todo
  `NaN`/`0`. Si no: `retorno_bruto_total = cierres.iloc[-1]/cierres.iloc[0]-1`;
  `retorno_neto_total = (1+retorno_bruto_total)*(1-costo_por_lado)**2-1`;
  `cagr` sobre `retorno_neto_total` y días calendario reales del tramo;
  `max_drawdown` sobre el equity BRUTO diario acumulado (declarado:
  no se descuentan los 2 costos puntuales del `max_drawdown`); `sharpe`/
  `sortino` BRUTOS (sin los 2 costos puntuales, declarado: su efecto es
  marginal en Sharpe/Sortino de un tramo de meses) calculados sobre
  `cierres.pct_change().dropna()` anualizados con `sqrt(252)` (aquí sí
  252: es una serie DIARIA derivada, no de barras de 15 min).
* `metricas_cash(n_barras: int) -> dict`: mismas claves,
  `retorno_neto_total=0.0`, `cagr=0.0`, `max_drawdown=0.0`,
  `sharpe=0.0`, `sortino=0.0` (convención explícita: una serie
  constante en `0` no tiene Sharpe/Sortino matemáticamente definido;
  se fija en `0.0`, no `NaN`, para que "supera a cash" sea siempre
  comparable), `n_barras`.

### Casos de prueba obligatorios

1. `extraer_cierres_diarios`: fixture con 2-3 días de barras de 15 min,
   verificar que toma el cierre de la ÚLTIMA barra de cada día.
2. `metricas_buy_hold`: ejemplo a mano con 5-6 días; caso `<2` filas
   (ventana vacía o de 1 día) → todo `NaN`.
3. `metricas_cash`: valores fijos, cualquier `n_barras`.

## `prl.intraday_adaptive.regime`

Tests en `tests/intraday_adaptive/test_regime.py`. Solo `pandas`,
`numpy`, `typing`.

* `clasificar_regimen_diario(cierre_diario: pd.Series, ventana_tendencia: int = 50, ventana_vol: int = 20, umbral_vol_anual: float = 0.15) -> pd.Series`:
  serie de fechas → etiqueta `str` en
  `{"alcista_alta_vol","alcista_baja_vol","bajista_alta_vol","bajista_baja_vol"}`
  o `None` (nunca lanza, nunca inventa una 5ª categoría). `tendencia =
  cierre_diario.rolling(ventana_tendencia, min_periods=ventana_tendencia).mean()`;
  `alcista = cierre_diario > tendencia`. `vol_realizada =
  cierre_diario.pct_change().rolling(ventana_vol,
  min_periods=ventana_vol).std(ddof=1) * (252**0.5)`; `alta_vol =
  vol_realizada > umbral_vol_anual`. `None` mientras cualquiera de las
  2 ventanas no esté completa. **No aplica el shift de look-ahead** —
  es responsabilidad explícita del llamador (ver más abajo).
* `regimen_vigente(regimen_calculado: pd.Series) -> pd.Series`:
  `regimen_calculado.shift(1)` — el régimen "vigente" para operar el día
  `t` es el calculado CON el cierre de `t-1`. Función separada y trivial
  a propósito, para que sea imposible olvidar el shift sin que un test
  lo marque.
* `asignar_regimen_a_barras(regimen_vigente_diario: pd.Series, dia_de_cada_barra: pd.Series) -> pd.Series`:
  `dia_de_cada_barra.map(regimen_vigente_diario)`. Fecha ausente en
  `regimen_vigente_diario` → `None` (no excepción).

### Casos de prueba obligatorios

1. `clasificar_regimen_diario`: las 4 combinaciones verificadas a mano
   con una serie sintética de 60-80 días; `None` antes de completar
   ambas ventanas; caso límite `vol_realizada == umbral_vol_anual`
   exacto (no es `>`, así que cuenta como baja_vol).
2. `regimen_vigente`: el primer valor siempre `None` (no hay `t-1`).
3. `asignar_regimen_a_barras`: varias barras del mismo día comparten
   régimen; fecha sin régimen calculado → `None`.

## `prl.intraday_adaptive.evaluation`

Tests en `tests/intraday_adaptive/test_evaluation.py`. Solo `pandas`,
`numpy`, `typing`, y **literalmente**
`from prl.stats import deflated_sharpe_ratio, placebo_aleatorio,
percentil_real_vs_placebo` (import real, no reimplementación — un test
de este módulo debe hacer monkeypatch/mock de
`prl.stats.deflated_sharpe_ratio` y verificar que
`dsr_variante` lo invoca, no que recalcula la fórmula por su cuenta).

* `dsr_variante(ret_neto_locked: pd.Series, n_trials: int) -> float`:
  `return deflated_sharpe_ratio(ret_neto_locked, n_trials)` — passthrough
  literal.
* `contar_clusters_independientes(operaciones: pd.DataFrame) -> int`:
  `operaciones` con columnas `inicio, fin` (de 1 o más símbolos
  concatenados). Dos operaciones están en el mismo cluster si sus
  intervalos `[inicio,fin]` se solapan (intersección no vacía),
  transitivamente (unión de conjuntos disjuntos / union-find). Devuelve
  el número de clusters resultante. `0` filas → `0`.
* `placebo_operaciones(pool_retornos_operacion: pd.Series, n_operaciones_reales: int, retorno_medio_real: float, n_placebos: int = 1000, seed: int = 0) -> dict`:
  si `len(pool_retornos_operacion.dropna()) < n_operaciones_reales` o
  `n_operaciones_reales <= 0`: devuelve
  `{"n_placebos_generados": 0, "percentil_real": float("nan"),
  "placebo_distingue": None}` (potencia insuficiente declarada, nunca
  excepción). Si no: `placebos = placebo_aleatorio(pool_retornos_operacion,
  n_operaciones_reales, n_placebos, seed)`; `percentil =
  percentil_real_vs_placebo(retorno_medio_real, placebos)`;
  `placebo_distingue = bool(percentil >= 0.95 or percentil <= 0.05)`
  (dos colas — declarado: un resultado sistemáticamente PEOR que el
  placebo también "distingue" la señal del azar, solo que en la
  dirección contraria a la hipótesis). Devuelve `{"n_placebos_generados":
  n_placebos, "percentil_real": percentil, "placebo_distingue":
  placebo_distingue}`.
* `desempeno_por_regimen(operaciones: pd.DataFrame, regimen_por_operacion: pd.Series) -> dict`:
  `regimen_por_operacion` mismo índice que `operaciones`. Agrupa
  `retorno_operacion` por el valor de `regimen_por_operacion` (NaN/None
  → clave `"sin_clasificar"`). Por grupo: `{"n_operaciones": int,
  "retorno_medio": float, "win_rate": float}`. `0` operaciones → `{}`.
* `etiqueta(supera_bh_universo: bool, supera_spy: bool, dsr: float, placebo_distingue: bool | None, n_operaciones_independientes_locked: int, min_operaciones_requeridas: int = 20) -> str`:
  1. `REJECTED` si `not supera_bh_universo` **o** `not supera_spy` **o**
     (`not pd.isna(dsr)` **y** `dsr <= 0.5`) **o**
     `placebo_distingue is False`.
  2. `VALIDATED` si no cae en 1 **y** `supera_bh_universo` **y**
     `supera_spy` **y** (`not pd.isna(dsr)` **y** `dsr > 0.95`) **y**
     `placebo_distingue is True` **y**
     `n_operaciones_independientes_locked >= min_operaciones_requeridas`.
  3. `INCONCLUSIVE` en cualquier otro caso (incluye `dsr` `NaN`,
     `placebo_distingue is None`, pocas operaciones independientes).

### Casos de prueba obligatorios

1. `dsr_variante`: test con monkeypatch que confirma la llamada a
   `prl.stats.deflated_sharpe_ratio` con los argumentos exactos (no solo
   que el resultado numérico "parezca" correcto).
2. `contar_clusters_independientes`: 2 operaciones separadas (2
   clusters); 2 operaciones que se solapan (1 cluster); 3 operaciones en
   cadena (A solapa B, B solapa C, A no solapa C — 1 solo cluster por
   transitividad); `0` filas.
3. `placebo_operaciones`: caso con potencia suficiente (valores a mano
   con `n_placebos` chico y `seed` fija); caso `n_operaciones_reales >
   len(pool)` → `None`/`nan`/`0`.
4. `desempeno_por_regimen`: 2-3 regímenes + `None`, valores a mano.
5. `etiqueta`: los 3 niveles, más los casos borde ya descritos arriba
   (`dsr=NaN`, `placebo_distingue=None`, `n_operaciones_independientes_locked`
   justo en el límite).

## `prl.intraday_adaptive.orchestrator`

Importa `prl.intraday_adaptive.{features, engine, grid, baselines,
regime, evaluation}`. Lee `.parquet` de `data/raw_intradia_sesion_regular/`.
Determinista. Tests en `tests/intraday_adaptive/test_orchestrator.py`.

### `correr_candidato(candidato: str, datos_dir: Path, universo: list[str], simbolo_mercado: str, discovery_start, discovery_end, validation_end, locked_end, run_dir: Path | None, costo_por_lado: float = 0.001, min_senales_discovery: int = 30, n_placebos: int = 1000, seed: int = 0, barras_por_anio: float = 6552.0) -> dict`

`candidato` ∈ `{"A","B","C","D"}` (`ValueError` si no). Pasos:

1. **Carga**: por símbolo en `universo`, lee
   `datos_dir/<símbolo>_15min.parquet`; si no existe, se omite (se
   registra en `notes["simbolos_omitidos"]`). Usa TODA la historia
   disponible del parquet (no solo desde `discovery_start`) como
   calentamiento de ventanas — las señales/métricas se recortan después
   por fecha.
2. **Features**: según `candidato`, llama al ensamblador correspondiente
   de `features` para cada combinación única de ventanas presente en la
   grilla del candidato (`grid.build_grid_a/b/c/d()`), una vez por
   símbolo y combinación (optimización: varias variantes comparten
   ventanas, solo cambian umbrales — no cambia el resultado).
3. **Por variante de la grilla**: para cada símbolo,
   `grid.aplicar_variante_X` → `(entra_long, entra_short)` →
   `engine.generar_posicion_objetivo(..., dia, barras_de_tenencia)` →
   `engine.ejecutar_backtest(..., costo_por_lado)`. Combina los
   `ret_neto` de los símbolos con `engine.combinar_retornos_equiponderado`.
4. **Filtro de soporte (discovery)**: `engine.extraer_operaciones` sobre
   el tramo discovery (unión de operaciones de todos los símbolos cuyo
   `inicio` cae ahí) — variante sobrevive si
   `len(operaciones) >= min_senales_discovery`. Si ninguna sobrevive:
   `results.json` con `"label": "INCONCLUSIVE"`, `"motivo":
   "ninguna_variante_pasa_el_filtro_de_soporte"`, locked-test nunca se
   toca.
5. **Selección (validation)**: entre las sobrevivientes, la de mayor
   `engine.metricas_desempeno(...)["sharpe"]` sobre el tramo validation
   de su retorno combinado — variante ganadora única. `NaN` en sharpe se
   trata como `-inf` para efectos de la comparación (nunca gana una
   variante sin Sharpe definido).
6. **Locked-test** (una sola vez): recorta el retorno combinado y las
   operaciones de la ganadora a `[validation_end+1, locked_end]`.
   `engine.metricas_desempeno`, `engine.metricas_operaciones`,
   `engine.exposicion`.
7. **Benchmarks** (locked-test, mismo tramo): por cada símbolo del
   universo, `baselines.extraer_cierres_diarios` +
   `baselines.metricas_buy_hold` → promedio igual-ponderado de
   `retorno_neto_total`/`cagr` entre símbolos disponibles = "BH
   universo"; `baselines.metricas_buy_hold` de `simbolo_mercado` (SPY)
   sola = "BH SPY"; `baselines.metricas_cash` = cash.
8. `supera_bh_universo = cagr_ganadora > cagr_bh_universo`;
   `supera_spy = cagr_ganadora > cagr_bh_spy` (regla 8 de la sección de
   decisiones).
9. **DSR**: `n_trials = len(grid.build_grid_X())`;
   `evaluation.dsr_variante(ret_neto_locked_ganadora, n_trials)`.
10. **Placebo**: pool = `retorno_operacion` de TODAS las operaciones que
    CUALQUIER variante de la grilla generó en locked-test (unión sobre
    variantes × símbolos × dirección); `n_operaciones_reales` = las de
    la ganadora en locked; `evaluation.placebo_operaciones(...)`.
11. **Régimen**: `regime.clasificar_regimen_diario` sobre
    `baselines.extraer_cierres_diarios` de `simbolo_mercado` →
    `regime.regimen_vigente` → asigna por fecha de ENTRADA a cada
    operación de la ganadora (locked, y por separado discovery+validation
    combinados) → `evaluation.desempeno_por_regimen`.
12. `n_operaciones_independientes_locked =
    evaluation.contar_clusters_independientes(operaciones_ganadora_locked)`.
13. `evaluation.etiqueta(supera_bh_universo, supera_spy, dsr,
    placebo["placebo_distingue"], n_operaciones_independientes_locked)`.
14. Si `run_dir` no es `None`, escribe `run_dir/results.json` con TODAS
    las claves anteriores (`candidato, variant_id_ganador,
    parametros_ganador, n_variantes_grid_total, n_trials_dsr,
    metricas_locked_ganadora, metricas_bh_universo, metricas_bh_spy,
    metricas_cash, dsr, placebo, desempeno_por_regimen_locked,
    desempeno_por_regimen_discovery_validation, n_operaciones_locked,
    n_operaciones_independientes_locked, exposicion_locked, label,
    motivo, notes`).
15. También devuelve (SOLO en el valor de retorno Python, no en el
    JSON — no serializable de forma compacta): `notes["_posiciones_por_simbolo"]`
    no se expone; en su lugar, expone una función reutilizable separada
    (ver abajo) para que `exp011_e` no tenga que reimplementar los pasos
    1-3.

### `posiciones_variante(candidato: str, datos_dir: Path, universo: list[str], parametros: dict) -> dict[str, pd.DataFrame]`

Reutiliza los pasos 1-3 de arriba para UNA variante ya elegida (los
`parametros` de la ganadora de un candidato) y devuelve, por símbolo,
el `DataFrame` completo de `engine.ejecutar_backtest` (con columnas
`posicion_aplicada`, `ret_neto`, etc.) sobre TODA la historia disponible
(no recortada) — es la pieza que `exp011_e` necesita para no rehacer el
cálculo de features/señales de A-D.

### Casos de prueba obligatorios (integración, datos sintéticos)

1. `correr_candidato` para cada uno de los 4 candidatos: fixture de
   4-6 símbolos sintéticos (incluido el símbolo de mercado), suficientes
   barras para que al menos 1 variante sobreviva el filtro de soporte;
   verifica que `results.json` tiene todas las claves y `label` ∈
   `{VALIDATED,REJECTED,INCONCLUSIVE}`.
2. Determinismo: 2 corridas, mismo resultado byte a byte.
3. Caso "ninguna variante pasa el filtro de soporte" (fixture con muy
   pocas barras) → `INCONCLUSIVE`, locked-test nunca tocado (verificar
   que no aparecen métricas de locked más allá de `NaN`/vacío).
4. Símbolo sin `.parquet` no lanza excepción, queda en
   `notes["simbolos_omitidos"]`.
5. `candidato` inválido → `ValueError`.
6. `posiciones_variante`: devuelve un `DataFrame` por símbolo con las
   columnas esperadas, sobre toda la historia (más filas que cualquiera
   de los 3 tramos por separado).

Todos los datos de prueba son sintéticos (sin red). `n_placebos` de
prueba chico (decenas).

## `prl.intraday_adaptive.exp011_e` (orquestador de H-E — se corre DESPUÉS de tener resultados reales de A-D)

Importa `prl.intraday_adaptive.{orchestrator, engine, baselines, regime,
evaluation}`. Tests en `tests/intraday_adaptive/test_exp011_e.py`.

* `decidir_mapa_regimen(desempeno_por_regimen_dv: dict[str, dict], min_operaciones_independientes: int = 10) -> dict[str, str]`:
  `desempeno_por_regimen_dv` = `{"A": {...salida de evaluation.desempeno_por_regimen...}, "B": {...}, "C": {...}, "D": {...}}` sobre
  discovery+validation de cada candidato, MÁS una clave `"n_clusters"` por
  régimen en cada candidato (el llamador debe agregarla, calculada con
  `evaluation.contar_clusters_independientes` restringido a las
  operaciones de ESE régimen). Para cada uno de los 4 regímenes fijos:
  entre los candidatos con `n_clusters >= min_operaciones_independientes`
  Y `retorno_medio > 0` en ese régimen, elige el de mayor `retorno_medio`;
  si ninguno califica, `"cash"`. Devuelve `{régimen: candidato_o_cash}`
  para los 4 regímenes (siempre las 4 claves, nunca omite una).
* `seleccionar_posicion_por_regimen(posiciones_por_candidato: dict[str, pd.Series], regimen_vigente_por_barra: pd.Series, mapa_regimen: dict[str, str]) -> pd.Series`:
  para cada barra, si `regimen_vigente_por_barra` en esa barra es `None`
  o no está en `mapa_regimen` → posición `0`; si `mapa_regimen[...]` es
  `"cash"` → `0`; si no, toma el valor de
  `posiciones_por_candidato[mapa_regimen[...]]` en esa barra (`0` si esa
  serie no tiene esa barra). Mismo índice que `regimen_vigente_por_barra`.
* `run(datos_dir: Path, universo: list[str], simbolo_mercado: str, parametros_ganadores: dict[str, dict], discovery_start, discovery_end, validation_end, locked_end, run_dir: Path | None, costo_por_lado: float = 0.001, n_trials_conservador: int = 625, n_placebos: int = 1000, seed: int = 0, min_operaciones_independientes_regimen: int = 10) -> dict`:
  `parametros_ganadores = {"A": {...}, "B": {...}, "C": {...}, "D": {...}}`
  (los `parametros_ganador` reales que escribió cada `correr_candidato`).
  Para cada candidato, `orchestrator.posiciones_variante(candidato,
  datos_dir, universo, parametros_ganadores[candidato])` → posición
  decidida por símbolo sobre toda la historia. Régimen diario de
  `simbolo_mercado` (igual método que `correr_candidato`, paso 11).
  `decidir_mapa_regimen` sobre discovery+validation. Para CADA símbolo,
  `seleccionar_posicion_por_regimen` → `engine.ejecutar_backtest` (con
  la posición ya seleccionada, tratada como `posicion_decidida`) →
  combina igual-ponderado. Resto de los pasos (benchmarks, DSR con
  `n_trials_conservador`, placebo, régimen, clusters, etiqueta,
  `results.json`) idéntico a `correr_candidato` pero sin paso de
  discovery/selección de grilla (ya está fija por el mapa de régimen) —
  el `results.json` incluye además `"mapa_regimen"` y
  `"candidatos_insumo"` (los 4 `variant_id_ganador` usados).

### Casos de prueba obligatorios

1. `decidir_mapa_regimen`: casos con 1 candidato claro ganador por
   régimen; caso donde ninguno alcanza el mínimo → `"cash"`; siempre
   devuelve las 4 claves.
2. `seleccionar_posicion_por_regimen`: régimen `None` → `0`; régimen
   mapeado a `"cash"` → `0`; régimen mapeado a un candidato → copia su
   posición; barra ausente en la serie del candidato elegido → `0`.
3. `run`: fixture sintética con los 4 "candidatos ganadores" ya armados
   a mano (parámetros simples), verifica `results.json` completo,
   `label` válido, `mapa_regimen` con las 4 claves.

## Registro de cambios

| Fecha | Cambio |
|---|---|
| 2026-12-23 | Contrato inicial (v1), tras resolver las 2 decisiones pendientes de PREREGISTRATION.md (horario de sesión, fechas de split). Fija grillas, motor sin arrastre overnight, combinación igual-ponderada del universo, fuente de Buy&Hold derivada de Massive, anualización de barras de 15 min, y el mínimo de observaciones independientes por régimen para H-E (10) — todo antes de correr cualquier backtest real. |
