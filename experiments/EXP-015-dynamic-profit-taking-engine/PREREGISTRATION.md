# EXP-015 — Dynamic Profit Taking Engine

**Estado:** `LOCKED` — sin bloqueo de datos ni de costo (toda la
infraestructura ya existe), así que este documento fija un diseño
completo listo para construir, no solo un diagnóstico. A pedido
explícito del usuario, los umbrales de cada variante se basan en
convenciones documentadas de gestión de riesgo (R-multiples 1R/2R/3R,
RSI 70 + divergencia, ver sección de Referencias abajo), no en
porcentajes fijos arbitrarios — si el usuario prefiere otros valores,
se corrige aquí ANTES de construir nada, nunca después de ver
resultados.

Sub-estudio hermano de [STR-007](../EXP-009-institutional-strategies-lab/STR-007-stop-loss/PREREGISTRATION.md)
(EXP-009): STR-007 aisló el mecanismo de **stop-loss**; este aísla el
mecanismo de **take-profit**. Pre-registrado antes de correr nada, tal
como exige `METHODOLOGY.md`.

## Pregunta

¿Agregar un mecanismo de captura de ganancias (total o parcial) a las 3
estrategias de producción mejora el Calmar/consistencia OOS frente a no
tener ninguno (el comportamiento actual, donde solo existe el stop-loss
a la baja)?

No se asume que una acción que sube 9% está lista para revertir — eso
es exactamente lo que este estudio mide, no lo que asume.

## Qué NO cambia (fijo en todas las variantes)

- Las 3 estrategias de producción exactamente como están hoy, MISMA
  condición de entrada, mismo stop-loss (trailing ATR con ratchet, sin
  tocar) — el take-profit se agrega ENCIMA, nunca reemplaza al stop.
- Universos, costos (0.05%+0.05% por lado), riesgo por operación
  (1%/1%/2%), benchmark SPY — iguales a STR-007/EXP-003.
- Walk-forward de 5 ventanas (12m train/6m test, step 4m), mismas
  ventanas exactas que EXP-003/STR-007 — comparable directo.

## Umbrales: basados en el riesgo de cada operación (R-multiple), no en un % fijo arbitrario

Investigación previa a fijar los números (no de memoria): la práctica
documentada en gestión de riesgo sistemática (ver referencias al final)
no usa un porcentaje de ganancia fijo e igual para todas las acciones —
usa **R-multiples**: `R` = el riesgo que ya se asumió en la entrada
(distancia entre el precio de entrada y el stop-loss inicial), y los
objetivos de ganancia se expresan como múltiplos de ese mismo riesgo
(1R, 2R, 3R). Esto tiene una ventaja real sobre un % fijo: las 3
estrategias de producción YA calculan este riesgo en cada entrada
(`stop_price = close - k·ATR14`, con `k` distinto por estrategia: 2.5
trend_following, 1.75 momentum_breakout, 3.0 time_series_momentum) — un
9% fijo trata igual a una acción de baja volatilidad (`k·ATR14` chico,
9% es un salto enorme en unidades de riesgo) y una de alta volatilidad
(9% es casi ruido) — un R-multiple no comete ese error, porque escala
con el riesgo real de cada entrada. Se reemplazan los umbrales en % por
R-multiples en las 4 variantes:

| # | Variante | Definición exacta (en R-multiples, R = riesgo inicial de la entrada) | ¿Nueva o reutilizada? |
|---|---|---|---|
| 0 | **Control — sin take-profit** | Comportamiento actual: solo sale por stop-loss o reversión de entrada | **Reutilizada — es `trailing_ratchet` de STR-007, no se re-corre** |
| 1 | **Take-profit fijo total** | Vende 100% la primera vez que la ganancia no realizada ≥ el umbral (se prueban **2R y 3R** como dos sub-variantes — convención documentada: 2:1 empata en tasa de acierto ~33%, 3:1 en ~25%, ambos razonables para estrategias con win rate moderado) | Nueva |
| 2 | **Take-profit escalonado parcial** | Vende 33% al **+1R**, Y EN ESE MOMENTO mueve el stop a breakeven (precio de entrada) para el resto — convención documentada ("parcial a 1R, mover a breakeven, dejar correr el resto"), vende otro 33% al **+2R**, el tercio restante sigue solo con el stop (ya en breakeven, nunca con el stop-loss original) | Nueva |
| 3 | **Salida por agotamiento de momentum** | Vende 100% cuando se cumple la secuencia completa (no solo un cruce puntual — varias fuentes coinciden en que un solo cruce de RSI>70 no es señal de salida confiable por sí sola): (a) RSI14 marca un máximo por encima de 70, Y (b) ese máximo de RSI es MENOR que el máximo de RSI anterior mientras el precio marca un máximo MAYOR (divergencia bajista real, no solo "RSI cayendo"), Y (c) RSI14 cruza de vuelta por debajo de 70, Y (d) volumen del día < 80% del promedio de 20 días en la vela de la divergencia | Nueva |
| 4 | **Híbrido: parcial + breakeven + trailing** | Vende 33% al **+1R** (mismo primer corte que la variante 2), mueve el stop del resto a breakeven, y desde ahí el resto usa un trailing ATR con el mismo multiplicador `k` de cada estrategia (no un multiplicador reducido arbitrario — ya es el mecanismo validado en STR-007, solo se activa después del breakeven) | Nueva |
| — | *(Trailing ATR dinámico, mecanismo #2 del programa original)* | Es, en la práctica, el mismo mecanismo que ya usa la producción hoy (`trailing_ratchet`) — **no se construye como variante separada**, se cita el control (fila 0) | No aplica — ya existe |

**Grilla cerrada exacta**: fila 1 cuenta como 2 sub-variantes (2R y 3R),
así que son **5 configuraciones nuevas × 3 estrategias = 15 corridas
nuevas**. Se fija este número ahora porque el DSR depende de él.

### Referencias de la convención usada (no inventadas, verificadas antes de fijar el diseño)

- **R-multiples y objetivos 2R/3R**: convención estándar de gestión de
  riesgo en trading sistemático (popularizada por Van Tharp,
  *Trade Your Way to Financial Freedom*) — un objetivo de 2:1 empata
  en ~33% de aciertos, 3:1 en ~25%, ignorando comisiones. Fuentes de
  la industria coinciden en la estructura "parcial a 1R → mover a
  breakeven → dejar correr el resto hacia 2R/3R" como la más citada,
  aunque varias son material de marketing de brokers/prop firms sin
  metodología propia — se adopta la ESTRUCTURA (bien documentada,
  independiente de quién la cite), no cifras específicas de
  "probabilidad de reversión" de ninguna fuente sin metodología.
- **RSI 70 como umbral de sobrecompra**: estándar desde Wilder (el
  creador del indicador); múltiples fuentes coinciden en que un cruce
  puntual de RSI>70 NO es una señal de salida confiable por sí sola en
  tendencias fuertes — se recomienda esperar divergencia bajista
  (máximo de RSI menor con máximo de precio mayor) y el cruce de
  regreso por debajo de 70 como confirmación — por eso la variante 3
  exige la secuencia completa, no un solo umbral cruzado.

## Respuesta a la pregunta de diseño del programa original ("¿vender todo o una parte?")

No se elige una respuesta de antemano — es exactamente lo que la grilla
compara: la variante 1 vende todo, las variantes 2 y 4 venden una
parte. El resultado decide cuál (si alguna) funciona mejor, no un
supuesto previo.

## Extensión necesaria del harness (declarada, no silenciosa)

El harness de walk-forward de STR-007 siempre cierra el 100% de la
posición de una vez (su stop nunca fue parcial). Las variantes 2 y 4
de este estudio requieren que el harness trackee **tamaño de posición
fraccional** a lo largo del tiempo (ej. 100% → 67% → 34% → 0%), no solo
un estado binario abierto/cerrado. Esto es una extensión real del
harness compartido, documentada aquí antes de construirla — no un
parámetro más.

## Validación

Mismo estándar: DSR (`prl.stats.deflated_sharpe_ratio`, `n_trials=15`)
sobre los retornos diarios OOS concatenados de las 5 ventanas, por
estrategia y variante.

## Criterio de éxito (idéntico en estructura al de STR-007, fijado antes de correr)

Una variante "mejora" sobre el control (fila 0, ya medido) si, en el
promedio de las 5 ventanas OOS, para esa misma estrategia:

1. Calmar Ratio OOS promedio **estrictamente mayor** que el del control, Y
2. Al menos 3 de 5 ventanas con Sharpe OOS > 0, Y
3. DSR (n_trials=15) > 0.80.

`REJECTED` si ninguna variante nueva cumple las 3 condiciones para
ninguna estrategia (mismo resultado que obtuvo STR-007 para stop-loss
— sería la segunda vez que el mecanismo actual de producción resulta
difícil de superar con un cambio aislado). `VALIDATED` por
estrategia+variante si las 3 se cumplen. `INCONCLUSIVE` en cualquier
otro caso (ej. supera 2 de 3 condiciones).

## Métricas adicionales que pide el programa original (se calculan, no cambian el criterio de éxito)

Ganancia promedio por operación, MFE vs. MAE, Profit Factor, Win Rate,
rendimiento neto después de comisiones — se reportan en `RESULTADOS.md`
junto a las 3 condiciones del criterio de éxito, para que el usuario
vea el cuadro completo, pero no sustituyen el criterio ya fijado (el
programa mismo pide explícitamente no optimizar solo por Win Rate).

## Fuera de alcance de v1

Búsqueda del umbral óptimo de cada variante (9% vs 12% ya es la única
variación de parámetro permitida, declarada arriba, no una búsqueda
abierta). Aplicar esto a EXP-005 (Reverse Winners) o a EXP-014 (eToro)
— este estudio es sobre las 3 estrategias de `algo_trading_platform`
únicamente, igual alcance que STR-007; extender a otras estrategias
sería una fase posterior si esto da evidencia real.

## Research Lab (`jesus-site`) — no se publica todavía

Mismo criterio que el resto del laboratorio.

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-19 | Pre-registro inicial, traduciendo la propuesta del usuario ("Dynamic Profit Taking Engine") al mismo molde que STR-007, reutilizando su control ya medido. LOCK. | (este commit) |
| 2026-12-19 | Corridas completadas, ver `RESULTADOS.md`. Veredicto: `REJECTED` — ninguna de las 15 variantes nuevas cumple las 3 condiciones en ningún bucket (DSR máximo 0.467, muy por debajo del umbral de 0.80). | (commit de resultados) |
