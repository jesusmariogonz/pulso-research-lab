# STR-007 — Volatility-Adjusted Stop Loss, aislado del resto del motor

Sub-estudio de [EXP-009](../AUDITORIA.md). Pre-registrado antes de correr
nada, tal como exige `METHODOLOGY.md`.

## Por qué este estudio existe

`algo_trading_platform` ya usa un stop por ATR con trailing ("ratchet":
el stop solo sube, nunca baja) en producción, pero **nunca se aisló su
efecto solo**. ADR 0007 midió trailing stop + inversión de cash ocioso
en el benchmark **como un solo cambio combinado** (+0.23% → +17.75% en
22 meses) — no hay forma de saber hoy cuánto de esa mejora viene del
stop y cuánto de invertir el cash. Tampoco existe Chandelier Exit (stop
basado en el máximo histórico desde la entrada, no en el cierre de
hoy), ni una comparación limpia "con stop vs. sin stop".

## Qué NO cambia (fijo en los 3 casos)

- Las 3 estrategias de producción exactamente como están hoy:
  `src/strategies/trend_following.py`, `momentum_breakout.py`,
  `time_series_momentum.py` — mismas condiciones de ENTRADA, sin tocar
  un parámetro.
- Universos de producción sin cambios
  (`config/universe_largo_plazo.txt`, `universe.txt`,
  `universe_riesgo_alto.txt`).
- Riesgo por operación (1%/1%/2%), comisión+slippage (0.05%+0.05% por
  lado), benchmark SPY — igual que EXP-003.
- **Cash ocioso se queda en cash puro en las 6 variantes**, incluida la
  que replica el mecanismo de producción. Esto es deliberado: ADR 0007
  mezcló trailing stop + cash-en-benchmark en un solo número; este
  estudio aísla el stop solo. La pregunta de si invertir el cash ocioso
  ayuda ya tiene respuesta (ADR 0007) y no se repite aquí.

## Hallazgo de diseño que cambia el alcance (documentado antes de correr nada)

Al leer el código para diseñar esto se encontró algo que el programa
original de EXP-009 no anticipaba: en `trend_following.py` y
`momentum_breakout.py`, la salida por stop **es la única señal de
salida que existe** (`signal = -1` solo se dispara cuando
`close < stop_price.shift(1)`, línea 53/67 de cada archivo). No hay
ninguna otra condición de salida independiente del precio. Por eso,
la variante "sin stop" **no puede significar "la posición nunca se
cierra"** (eso no es comparable: dejaría posiciones abiertas para
siempre y distorsionaría cualquier métrica). Para esas dos estrategias,
"sin stop de precio" se define como: salir cuando `entry_condition`
deja de cumplirse (la misma condición de entrada, evaluada cada día;
cuando pasa de verdadera a falsa, se sale) — es una regla de salida
real y preexistente en la lógica de la estrategia, no una invención.

`time_series_momentum.py` sí tiene una salida independiente del precio
(`return_252d <= 0`, línea 57) — ahí "sin stop" usa exactamente esa
regla, ya existente, sin modificarla.

## Las 5 variantes de stop (misma estrategia y universo, solo cambia esto)

Para cada una de las 3 estrategias:

| # | Variante | Fórmula del stop | Ya corrido en producción |
|---|---|---|---|
| 1 | **Sin stop de precio** | Sale solo cuando `entry_condition` se vuelve falsa (o `return_252d<=0` en time_series_momentum) | No |
| 2 | **Stop fijo en la entrada** | `stop = close_entrada - k·ATR14_entrada`, nunca se recalcula | No (es el comportamiento *pre*-ADR 0007) |
| 3 | **ATR recalculado diario, sin ratchet** | `stop = close_hoy - k·ATR14_hoy`, puede subir o bajar día a día | No |
| 4 | **Trailing ATR con ratchet (producción actual)** | `stop = max(stop_ayer, close_hoy - k·ATR14_hoy)` | **Sí — no se re-corre, se cita del histórico ya medido** |
| 5 | **Chandelier Exit** | `stop = max(close) desde la entrada - k·ATR14_hoy` (máximo histórico, no el cierre de hoy) | No |

`k` (el multiplicador de ATR) se mantiene igual al que ya usa cada
estrategia hoy (2.5 trend_following, 1.75 momentum_breakout, 3.0
time_series_momentum) en las variantes 2-5 — este estudio compara
*mecanismos* de stop, no vuelve a buscar el multiplicador óptimo (eso
sería un estudio de sensibilidad de parámetros distinto, fuera de
alcance aquí).

Total: 3 estrategias × 4 variantes nuevas a correr (1, 2, 3, 5) = 12
corridas nuevas, más la variante 4 citada de los datos ya existentes
por estrategia.

## Validación: reusar, no reinventar

Mismo walk-forward de 5 ventanas (12m train / 6m test, step 4m) que
`research/exp-003-validacion-motor-produccion/capa1_walkforward_rolling.py`
ya usa — se reusa ese harness generalizándolo para aceptar el mecanismo
de stop como parámetro, en vez de escribir uno nuevo. Mismas ventanas
exactas que EXP-003, para que los resultados sean directamente
comparables con lo ya publicado.

**Corrección de múltiples pruebas**: 12 corridas nuevas (+ el DSR de
cada una) exige Deflated Sharpe Ratio con `n_trials=12` antes de
declarar cualquier variante "mejor" — no se cuenta la variante 4
(producción) porque no es una prueba nueva, ya está medida.

## Criterio de éxito (fijado ANTES de correr nada)

Una variante de stop "mejora" sobre la de producción (variante 4) si,
en el promedio de las 5 ventanas OOS:

1. Calmar Ratio OOS promedio **estrictamente mayor** que el de
   producción para esa misma estrategia, Y
2. Al menos 3 de 5 ventanas con Sharpe OOS > 0 (mismo umbral que usa
   `evaluation.etiqueta_walkforward` en EXP-008), Y
3. DSR (n_trials=12) > 0.80 — mismo umbral de referencia que EXP-008
   usó para "vale la pena seguir investigando" (no 0.95, que es el de
   "confirmado"; aquí basta con señal consistente, dado que es un
   estudio de mecanismo, no de descubrimiento de una estrategia nueva).

Si ninguna variante cumple las 3 condiciones para ninguna estrategia,
el resultado es "el mecanismo de stop actual ya es razonable, no hay
cambio que recomendar" — un resultado negativo válido, no un fracaso
del estudio.

## Comparación de contexto (requisito transversal de EXP-009, "Modelo B")

Además del walk-forward controlado de arriba, se reporta cómo se
compara la variante ganadora (si hay alguna) contra el desempeño ya
en curso del **motor Paper simulado** y el **motor IBKR en vivo**
(ambos corren hoy con la variante 4, trailing ATR) durante el mismo
período de prueba — como contexto de qué tanto se estaría dejando o
no en la mesa con el mecanismo actual, no como una prueba estadística
adicional (esos dos motores no son un experimento controlado, son
producción con un solo camino de precios ya vivido).

## Corrección de diseño #2, encontrada en implementación (antes de correr nada)

Al leer `research/2026-11-filtros-sizing-adr0033/harness.py` para
generalizarlo se encontró algo que afecta directamente cómo deben
implementarse las variantes 2, 3 y 5: `simulate_bucket` cierra una
posición si `stop_hit` (su propio recálculo de `stop_price` con
ratchet) **O** `exit_signal` (`row["signal"]==-1`) — una condición OR.
Para `trend_following` y `momentum_breakout`, la columna `signal` que
trae cada fila **ya es** `signal=-1` exactamente cuando
`close < stop_price.shift(1)` (la fórmula de stop ORIGINAL,
trailing). Es decir, `exit_signal` no es independiente del stop para
estas 2 estrategias — es el mismo mecanismo duplicado en dos columnas.

Esto importa porque si una variante nueva (ej. "stop fijo en la
entrada") solo cambia cómo se recalcula `pos["stop_price"]` pero sigue
honrando `row["signal"]==-1` tal cual viene en los datos, la posición
seguiría cerrándose por la fórmula de stop ORIGINAL (trailing) a
través de la columna `signal`, sin que el código lo haga explícito —
contaminando el experimento con el mecanismo que se quiere aislar.

**Corrección**: para `trend_following` y `momentum_breakout`, en las
variantes 2 (fijo), 3 (ATR sin ratchet), 4 (trailing, control) y 5
(Chandelier), la salida **ignora por completo** la columna
`signal==-1` original — depende solo del cálculo propio de `stop_hit`
de cada variante. En la variante 4 esto da el mismo resultado que
honrar `signal==-1` (porque replica la misma fórmula), pero se hace
explícito en el código en vez de depender de la coincidencia. Solo en
la variante 1 ("sin stop de precio") la salida es distinta: la
reversión de `entry_condition` (de verdadera a falsa), no
`signal==-1`. Para `time_series_momentum`, `signal==-1` SÍ es
independiente del stop (viene de `return_252d<=0`) — ahí se honra
siempre esa señal, además de la que corresponda a la variante de stop.

## Qué NO decide este estudio

No cambia el stop de producción automáticamente aunque una variante
"gane" aquí — cualquier cambio a `engine.py`/`live_engine.py` requiere
una decisión aparte del usuario, igual que cualquier otro cambio a
motores existentes (regla general de EXP-009, sección 2 del programa
original).
