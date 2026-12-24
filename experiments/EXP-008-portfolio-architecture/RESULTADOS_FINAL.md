# EXP-008 — Resultado final: 300 configuraciones, overlay E, P3-P8

**Corrida real el 2026-12-24.** Este documento **supera y reconcilia**
`RESULTADOS_P0.md` y `RESULTADOS_GRILLA.md`: completa el presupuesto de
búsqueda que `PREREGISTRATION.md` fijó desde el inicio (292 de grilla con
overlay + 8 nombrados) y recalcula el Deflated Sharpe Ratio de **todas**
las configuraciones — las 148 ya publicadas y las 152 nuevas — bajo un
único `n_trials` final. No se vuelve a correr P0 (eso sigue en
`RESULTADOS_P0.md`, sin cambios).

Resultado completo: `runs/exp008_estudio_completo_20261224/results.json`
(300 configuraciones). El run anterior
(`runs/exp008_grilla_20261206/results.json`, 148 configuraciones) se
conserva como registro histórico, no se borra ni se sobrescribe.

## 0. Verificación de reproducibilidad antes de confiar en nada nuevo

Antes de leer un solo número nuevo: las 148 configuraciones ya
publicadas (grilla sin overlay + P1 + P2) se recalcularon con el mismo
pipeline y dieron **exactamente los mismos** `pesos`, `metricas_periodo_completo`,
`ventanas_oos` y `etiqueta_walkforward` que `RESULTADOS_GRILLA.md` —
comparación campo a campo, 0 discrepancias. Lo único que cambia para
esas 148 es el campo `dsr` (correlación matemática directa de que
`n_trials` subió de 148 a 300 — ver sección 1). Esto se verificó
programáticamente, no de memoria.

## 1. Conteo final de `n_trials` (sin redondear)

| Bloque | Configuraciones | Estado |
|---|---|---|
| Grilla A-D sin overlay (paso 10%, tope 50%) | 146 | ya corrida 2026-12-06 |
| Grilla A-D **con** overlay E | 146 | **nueva** |
| P1 Equal Weight | 1 | ya corrida 2026-12-06 |
| P2 Volatility Weight | 1 | ya corrida 2026-12-06 |
| P3 Risk Parity | 1 | **nueva** |
| P4 Calmar Optimization | 1 | **nueva** |
| P5 Sharpe Optimization | 1 | **nueva** |
| P6 Minimum Drawdown | 1 | **nueva** |
| P7 Baseline + Regime Overlay | 1 | **nueva** |
| P8 Mejor combinación restringida por robustez | 1 | **nueva** |
| **Total (`n_trials`)** | **300** | — |

Exactamente lo que `PREREGISTRATION.md` sección 3 anticipó ("292" de
grilla con overlay + "8 portafolios con regla fija"), verificado por
conteo real de `len(configuraciones)`, no estimado.

**Por qué el DSR de las 148 configuraciones viejas cambia aquí:** el
Deflated Sharpe Ratio corrige por el número de intentos reales del
estudio completo, no del lote que se corrió primero. Con `n_trials=148`
el mejor DSR de la grilla era 0.875 (`grilla_011`, ver
`RESULTADOS_GRILLA.md`); con el `n_trials=300` real y final, el **mismo**
`grilla_011` (mismos pesos, mismo Sharpe bruto) da **0.822** — más
exigente, como corresponde a haber probado más. Los números de
`RESULTADOS_GRILLA.md` no estaban "mal" cuando se publicaron (eran
correctos para el lote que existía en ese momento, y se documentaron
como "no concluyente, falta la mitad del presupuesto") — simplemente
quedan superados por este documento, que es ahora la referencia.

## 2. Overlay E (régimen/riesgo de EXP-001) — resultado claro: **no ayuda**

El overlay se construyó recalculando el indicador de EXP-001
(`prl.emergency.daily.compute_indicator`, parámetros de producción
`theta=1.0, k=3, m=10, weights="equal"`) directamente desde
`data/raw/*.parquet` de **este** repositorio (SPY, VIX, RSP, BAA10Y, 9
sectores SPDR — sin red, el raw ya cubre hasta 2026-12-11), no desde
`public/emergency/history.json` (que solo llega a 2026-11-17 y se generó
con otro snapshot — ver nota de frescura de datos ya documentada en
`RESULTADOS_P0.md` para el mismo tipo de problema). Resultado guardado
en `experiments/EXP-008-portfolio-architecture/data/overlay_exposure_e.json`
(1054 días, 2022-09-23 a 2026-12-04, exactamente el rango de P0).

**Dato clave: en todo el periodo de EXP-008, el overlay solo se activa
22 de 1054 días (2.1%)** — nivel 1 (exposición 75%) en dos episodios
breves: 2022-09-27 a 2022-10-10 (10 días, parte del mínimo de 2022) y
2025-04-08 a 2025-04-24 (12 días, shock arancelario de abril 2025).
Nunca llega a nivel 2+ en este periodo. Con una señal que casi nunca se
activa, el resultado es comprobable: aplicarlo como interruptor binario
sobre las 146 combinaciones de la grilla **empeora el DSR en las 146 de
146** (0 mejoran, 0 empatan) — promedio -0.0134, rango -0.0064 a
-0.0212. La etiqueta walk-forward VALIDATED baja de 40/146 (sin
overlay) a 36/146 (con overlay). El mejor DSR de la grilla sigue siendo
`grilla_011` **sin** overlay (0.8217 vs 0.8148 con overlay, mismos
pesos). P7 (Baseline + Overlay, pesos de producción 13/10/7) también
queda peor que P0 de referencia por el mismo motivo (Sharpe 1.48 vs el
~1.37-1.50 de P0 según la tubería).

**Lectura correcta:** esto NO es evidencia de que el modelo de régimen
de EXP-001 sea malo en general — EXP-001 ya se documentó como
`INCONCLUSIVE` por derecho propio (`experiments/EXP-001-emergency-model/README.md`).
Es evidencia de que, EN ESTE PERIODO ESPECÍFICO Y CON ESTA COMBINACIÓN
ESPECÍFICA de candidatas A-D, reducir exposición al 75% durante esos 22
días costó más retorno del que evitó en caída — los dos episodios
fueron breves y las candidatas ya tienen Max DD moderado (8%-13%) sin
ayuda del overlay. No se puede descartar que en una crisis más
profunda (nivel 3-4, que nunca ocurrió en este periodo) el overlay sí
ayudara — simplemente no hay datos en este periodo para probarlo.

## 3. P3-P8: metodología (por qué cada ventana selecciona sus propios pesos)

A diferencia de la grilla/P1/P2/P7 (pesos FIJOS, sin ninguna
dependencia de datos), P3-P6 y P8 sí seleccionan pesos a partir de
datos — y `PREREGISTRATION.md` exige que esa selección "ocurra
exclusivamente en TRAIN" y que "ningún resultado OOS de una ventana
retroalimente la selección de pesos de otra".

**Por qué esto obliga a seleccionar por ventana y no con un único peso
global:** las 5 ventanas walk-forward se solapan (paso de 4 meses,
TRAIN de 12 meses, test de 6 meses) — el TRAIN de la ventana 4
(2025-02-04 a 2026-02-04) empieza exactamente donde empieza el OOS de
la ventana 1 (2025-02-04 a 2025-08-04). Agrupar las 5 TRAIN en una sola
selección "global" habría filtrado información que es OOS para una
ventana hacia la selección de pesos de otra — exactamente lo que la
regla prohíbe. Por eso cada una de las 5 ventanas selecciona sus
propios pesos usando **solo** su propio TRAIN de 12 meses:

- **P3 Risk Parity:** Equal Risk Contribution real
  (`portfolios.pesos_risk_parity`, iterativo, sin librería de
  optimización externa) sobre la covarianza de los retornos diarios de
  TRAIN de las 4 candidatas, con el mismo tope de 50% del resto del
  experimento.
- **P4/P5/P6:** por ventana, se recorren las 146 combinaciones de la
  grilla evaluadas con el TRAIN de esa ventana (Calmar para P4, Sharpe
  para P5, Max Drawdown — minimizando — para P6) y se elige el mejor
  punto de la grilla según esa métrica, calculada exclusivamente con
  TRAIN.
- **P8:** igual que P4 (Calmar), pero restringido a un subconjunto
  "robusto" de la grilla — un punto es robusto si su Calmar de TRAIN no
  colapsa a menos de la mitad del peor de sus vecinos inmediatos en la
  grilla (±10pp en una candidata, ∓10pp en otra). Resultado real: la
  restricción **nunca excluyó al ganador de P4** en ninguna de las 5
  ventanas (135-146 de 146 combinaciones pasaron el filtro de
  robustez en cada ventana) — P8 terminó siendo **idéntico a P4** en
  esta corrida. Esto es consistente con lo que ya documentó
  `RESULTADOS_GRILLA.md` ("el patrón es monótono y consistente, no es
  un artefacto de una sola combinación"): si casi toda la grilla es
  razonablemente buena, un filtro de robustez razonable no tiene nada
  que excluir. No se trata de un error ni de un filtro inútil por
  diseño — es el resultado correcto dado que esta grilla en particular
  no tiene outliers aislados que filtrar.

**Dos vistas de resultado para cada una de P3/P4/P5/P6/P8** (nunca se
mezclan ni se presentan como si fueran lo mismo):

1. **`metricas_periodo_completo` (descriptivo, NO walk-forward-válido):**
   usa los pesos seleccionados en el TRAIN de la ÚLTIMA ventana
   (2025-06-04 a 2026-06-04 — los que se desplegarían hoy) aplicados
   retroactivamente a todo el periodo 2022-09-23/2026-12-04, solo para
   poder comparar en la misma tabla que P0/grilla/P1/P2/P7. Igual que
   ya advirtió `RESULTADOS_P0.md` sobre P0 vs benchmarks: "esto es
   descriptivo, no una validación estadística".
2. **`oos_realizado` (walk-forward real, el que sí cuenta):** se
   construye encadenando los 5 tramos OOS SIN solape — cada ventana
   aporta desde su propio `test_start` hasta el `test_start` de la
   ventana siguiente (la última aporta hasta su propio `test_end`
   completo), cambiando de pesos exactamente en cada punto de
   reoptimización. Esto simula un despliegue walk-forward real
   (reoptimizar cada 4 meses), cubre 462 días (2025-02-04 a
   2026-12-04) y es la base real del DSR reportado para estas 5
   configuraciones (nunca el `metricas_periodo_completo` descriptivo,
   para no mezclar varianza de TRAIN en el Sharpe que alimenta el DSR).

## 4. Resultado de P3-P8: la selección "inteligente" rinde PEOR fuera de muestra que la grilla fija

| Portafolio | Calmar descriptivo (pesos de ventana 5, todo el periodo) | Calmar OOS realizado (walk-forward real) | Sharpe OOS realizado | DSR (sobre OOS realizado) | Etiqueta walk-forward |
|---|---|---|---|---|---|
| P3 Risk Parity | 2.32 | **1.13** | 0.96 | 0.063 | VALIDATED |
| P4 Calmar Optimization | 2.35 | **1.18** | 0.67 | 0.029 | INCONCLUSIVE (3/5) |
| P5 Sharpe Optimization | 1.76 | **0.67** | 0.49 | 0.016 | INCONCLUSIVE (3/5) |
| P6 Minimum Drawdown | 2.36 | **0.49** | 0.37 | 0.010 | INCONCLUSIVE (3/5) |
| P8 restringido por robustez | 2.35 | **1.18** | 0.67 | 0.029 | INCONCLUSIVE (3/5) = P4 |

**Esto es el hallazgo más importante de esta adenda.** La columna
"descriptivo" —que es la que se parece a lo que ya reportó
`RESULTADOS_GRILLA.md` para la grilla fija (Calmar 2.3-3.0)— se ve tan
bien como el resto de la grilla. Pero en cuanto se obliga a la regla
real del pre-registro (seleccionar en TRAIN, evaluar en OOS, sin
mirar hacia adelante ni hacia atrás entre ventanas), el Calmar OOS cae
a la mitad o menos, el Sharpe OOS queda entre 0.37 y 0.96 (vs. 1.5-1.9
de la grilla fija evaluada sobre el periodo completo), y el DSR —ya
bajo por tener solo 462 observaciones OOS— queda entre 0.01 y 0.06,
muy por debajo de cualquier punto de la grilla fija (0.5-0.82). **La
optimización por ventana no generaliza mejor que simplemente fijar los
pesos de antemano (grilla/P1/P2) y dejar que el walk-forward los
evalúe sin tocarlos** — de hecho generaliza peor. Esto es consistente
con, y refuerza, la preocupación central que motiva la corrección DSR
en todo este proyecto: buscar el mejor punto dentro de una ventana
(aunque sea solo en TRAIN) es una forma de sobreajuste con un costo
real medible.

P3 (Risk Parity) es la menos mala de las cinco — pesos razonablemente
estables entre ventanas (A≈27-33%, B≈19-22%, C≈11-17%, D≈34-39%, sin
depender de ningún tope) y la única con etiqueta VALIDATED del
walk-forward — pero su DSR (0.063) sigue muy lejos de cualquier umbral
de significancia.

## 5. Veredicto final: ¿alguna de las 300 cruza DSR > 0.95?

**No. Ninguna de las 300 configuraciones cruza el umbral DSR > 0.95**
que este proyecto exige para hablar de ventaja distinguible del azar.

| Umbral DSR | Configuraciones que lo cruzan (de 300) |
|---|---|
| > 0.95 | **0** |
| > 0.90 | 0 |
| > 0.85 | 0 |
| > 0.80 | 8 (todas de la grilla sin overlay, encabezadas por `grilla_011`) |
| > 0.75 | 43 |

**El mejor resultado de todo el estudio sigue siendo `grilla_011`** (A=0%,
B=40%, C=20%, D=40%, SIN overlay): Calmar 2.86, CAGR 25.92%, Max DD
9.08%, DSR **0.822** (bajó de 0.875 bajo el `n_trials` anterior de 148).
No es un resultado aislado: 8 configuraciones de la grilla (todas sin
overlay, todas con D entre 30%-50%) superan DSR 0.80, y el patrón
"más peso a D → mejor Calmar" documentado en `RESULTADOS_GRILLA.md`
sigue siendo monótono y consistente con el overlay incluido en el
estudio — no es un artefacto de una combinación aislada.

**El overlay E y los portafolios "inteligentes" (P3-P8) no cambian la
conclusión — si acaso la refuerzan en sentido negativo:** el overlay
empeora todo lo que toca en este periodo, y P4-P6/P8 muestran
explícitamente, con números, cuánto se pierde cuando la selección de
pesos se fuerza a respetar TRAIN/OOS de verdad en vez de mirar el
periodo completo. Es la misma conclusión que `RESULTADOS_GRILLA.md` ya
había adelantado ("prometedor, no concluyente"), ahora confirmada sobre
el presupuesto de búsqueda completo que exigía `PREREGISTRATION.md`,
no solo la mitad.

## 6. Respuestas a las 10 preguntas de `PROPUESTA.md`

1. **¿El portafolio actual (P0) sigue siendo la mejor combinación?**
   No en términos descriptivos de Calmar/CAGR (la grilla con peso a D
   lo supera consistentemente), pero sí en el único sentido que importa
   para una decisión operativa: P0 es la única combinación de todo el
   estudio con ventaja **estadísticamente confirmada** — que es
   ninguna, igual que ninguna combinación nueva. No hay evidencia
   suficiente para reemplazarlo.
2. **¿Existe una combinación con mejor Calmar?** Sí, descriptivamente
   (hasta 3.0 vs 1.63 de P0 por el harness original de `RESULTADOS_P0.md`,
   o 1.78 por la misma tubería que evalúa la grilla — ver
   `RESULTADOS_GRILLA.md`), pero sin confirmación estadística (DSR
   máximo 0.822 < 0.95).
3. **¿Existe una combinación con mayor CAGR sin aumentar el Max DD?**
   Sí, varias de la grilla (ej. `grilla_011`: CAGR 25.92% vs P0 21-23%,
   con Max DD MENOR, 9.08% vs 12.7-13.1%) — mismo matiz de "no
   confirmado estadísticamente".
4. **¿Qué estrategia aporta realmente diversificación?** D (Mean
   Reversion RSI2): es la que más sube el Calmar al aumentar su peso,
   de forma monótona y consistente (ver `RESULTADOS_GRILLA.md` sección
   del promedio por peso de D).
5. **¿Qué estrategia parece redundante?** A (Time-Series Momentum): las
   10 mejores configuraciones de toda la grilla (con o sin overlay)
   llevan A en 0% o 10% — es la que menos aporta una vez que D, B y C
   están presentes.
6. **¿Qué estrategia empeora el portafolio aunque individualmente gane
   dinero?** No se encontró ninguna con ese patrón en este estudio — A
   gana dinero individualmente (CAGR ~9.7%-9.8%) pero simplemente
   aporta menos Calmar marginal que las otras tres, no lo empeora.
7. **¿La mejora sobrevive OOS?** Parcialmente y de forma débil. La
   grilla fija (pesos decididos ANTES de ver ningún dato, sin
   optimización) sí muestra 40/146 (sin overlay) con etiqueta walk-forward
   VALIDATED, un patrón consistente ventana a ventana. Pero en cuanto se
   permite optimizar pesos (P4-P6, P8) respetando TRAIN/OOS de verdad,
   el resultado OOS cae a la mitad o menos del descriptivo — la
   "mejora" sobrevive mucho peor de lo que parecía en `RESULTADOS_GRILLA.md`.
8. **¿Los pesos son estables?** Entre configuraciones de la grilla, sí
   (sección "patrón monótono" de `RESULTADOS_GRILLA.md`). Entre
   ventanas walk-forward de los portafolios que seleccionan pesos
   (P3-P8), moderadamente estables para P3 (Risk Parity) y P8/P4
   (C/D dominan siempre), inestables para P5/P6 (A salta de 0% a 50%
   entre ventanas consecutivas) — otra señal de que P5/P6 están más
   sobreajustados a su TRAIN específico.
9. **¿Hay evidencia suficiente para considerar una nueva arquitectura?**
   No todavía. El patrón es real y se mantiene con el presupuesto de
   búsqueda completo, pero ninguna configuración cruza el umbral
   estadístico que este proyecto exige, y el intento de "elegir
   mejor" (P3-P8) empeora, no mejora, la evidencia OOS.
10. **¿`REJECTED`, `INCONCLUSIVE` o `VALIDATED`?** **`INCONCLUSIVE`** —
    mismo veredicto que `RESULTADOS_GRILLA.md`, ahora sobre el
    presupuesto de búsqueda completo (300 configuraciones, no 148).
    No se rechaza (el patrón es real, monótono, y sobrevive el
    walk-forward de la grilla fija) ni se valida (DSR máximo 0.822,
    por debajo de 0.95; la selección de pesos por ventana empeora en
    vez de mejorar la evidencia OOS). Igual que EXP-004 y EXP-005
    antes, "prometedor pero no concluyente" es una respuesta final
    legítima, no una evasión.

## 7. Limitaciones (heredadas de `RESULTADOS_GRILLA.md`, sin cambios, más las nuevas de esta adenda)

- El modelo de combinación sigue asumiendo rebalanceo diario gratuito
  entre las 4 candidatas (no modela el costo de mover capital ENTRE
  estrategias, solo la fricción por operación de cada una).
- D (Mean Reversion RSI2) ya se probó en producción y se revirtió (ADR
  0019/0026/0027) — el motivo no se investiga aquí.
- El `oos_realizado` de P3-P8 tiene solo 462 días (2025-02 a 2026-12) —
  mucho menos que los 1054 días de la grilla fija, lo que por sí solo
  ya deprime el DSR (menos observaciones = más incertidumbre) además
  del efecto de peor Sharpe real. No se puede separar completamente
  cuánto del DSR bajo de P3-P8 es "peor estrategia" vs "menos datos" —
  se reporta el número tal cual, sin intentar corregirlo más.
- El overlay E se evaluó solo con 22 días de activación real en todo
  el periodo — no hay datos suficientes en esta muestra para juzgar su
  valor en una crisis de verdad (nivel 3-4), que nunca ocurrió aquí.
- La definición operacional de "robustez" de P8 (Calmar de TRAIN no
  menor a la mitad del peor vecino inmediato) es una decisión de este
  documento, no una fórmula del pre-registro original (que dejaba
  "restringido por robustez" sin definir exactamente) — se documentó
  explícita y conservadoramente, consistente con la prueba de
  robustez #2 de `PROPUESTA.md` ("sensibilidad de pesos") y con el
  criterio de rechazo ("depende de una zona extremadamente estrecha de
  pesos"). Con esta grilla en particular, el filtro no tuvo nada que
  excluir (ver sección 3) — con una grilla más espigada podría dar un
  resultado distinto de P4.
- Sigue siendo, igual que P0 y la grilla original, un resultado
  DESCRIPTIVO/walk-forward sobre un periodo histórico específico
  (2022-09 a 2026-12) — no una garantía hacia adelante.

## 8. Qué sigue

Sin cambios respecto a `RESULTADOS_GRILLA.md`: "ningún resultado
positivo promueve automáticamente una estrategia a producción"
(`PROPUESTA.md`). Con el presupuesto de búsqueda completo agotado y la
conclusión reforzada en el mismo sentido (prometedor, no concluyente,
y la optimización por ventana no ayuda), no hay una iteración adicional
obvia dentro del alcance ya pre-registrado — cualquier extensión
futura (ej. una grilla más fina, otro periodo, otro esquema de
ventanas) requeriría un nuevo pre-registro, no una adenda de este.

## Reproducibilidad

- Código: `src/prl/portfolio_architecture/{adapters,baseline,portfolios,backtest,evaluation,exp008}.py`
  (`adapters.aplicar_overlay`, `portfolios.pesos_risk_parity`,
  `portfolios.vecinos_grilla` nuevos, vía DeepSeek-TDD;
  `exp008.run_estudio_completo` y sus helpers, nuevos, escritos y
  verificados a mano — ver docstring de esa sección en el código y en
  `IMPLEMENTATION_SPEC.md`).
- Datos: `experiments/EXP-008-portfolio-architecture/data/` (sin
  cambios en `baseline_p0_full_period.json`/`rolling_windows_por_candidata.json`;
  nuevo `overlay_exposure_e.json`, generado el 2026-12-24 desde
  `data/raw/*.parquet` de este repositorio, sin red).
- Resultado: `runs/exp008_estudio_completo_20261224/results.json` (300
  configuraciones). El run de 148 (`runs/exp008_grilla_20261206/`) se
  conserva sin cambios como registro histórico.
- Tests: `tests/portfolio_architecture/` (extendidos, no
  reemplazados) — incluye verificación de que las 148 configuraciones
  viejas reproducen exactamente los mismos números con el pipeline
  nuevo (salvo `dsr`).
