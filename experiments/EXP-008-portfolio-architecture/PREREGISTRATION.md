# EXP-008 — Portfolio Architecture & Risk Efficiency

**Estado:** `LOCKED` — pre-registro bloqueado el 2026-12-06, antes de tocar
ningún dato ni correr ningún backtest. Este documento fija las decisiones
que `PROPUESTA.md` (guardada el 2026-12-02) dejaba pendientes para "antes
de ver resultados" (ver su sección "Para arrancar"). `PROPUESTA.md` no se
modifica — queda como el registro de la idea original; este archivo es la
versión bloqueada y ejecutable. Cualquier cambio posterior a las reglas de
aquí se documenta como nueva versión en el Registro de cambios; nada
decidido después de ver resultados puede mover la etiqueta final.

**Aislamiento total** (heredado de `PROPUESTA.md`, sin cambios): este
experimento NO modifica producción, ni los buckets productivos, ni sus
reglas, ni la configuración de IBKR, ni el dashboard productivo. Vive
completamente aislado en este repositorio (`pulso-research-lab`), leyendo
de `algo_trading_platform` solo como fuente de datos/código de referencia,
nunca escribiendo ahí.

## Pregunta de investigación

¿Puede una asignación entre estrategias cuantitativas complementarias
mejorar el CAGR y/o el Calmar Ratio del portafolio actual de producción,
manteniendo el Max Drawdown igual o inferior al del baseline y sin
apalancamiento adicional?

## Hipótesis

- **H1:** una combinación de estrategias con baja correlación puede mejorar
  la eficiencia riesgo/retorno respecto al portafolio actual.
- **H0:** ninguna combinación de la grilla definida abajo mejora de manera
  robusta al portafolio actual una vez aplicadas las mismas fricciones,
  walk-forward y controles contra sobreajuste ya exigidos por EXP-003.

## 1. Fuente canónica del baseline P0 y de los benchmarks (fijado)

**P0 (baseline de producción) no existe todavía como serie guardada en
ningún repositorio** — ni EXP-003 (que reporta veredictos agregados por
capa, no una curva de equity combinada) ni el motor de paper trading en
vivo (que arrancó apenas el 2026-11-10 y no tiene suficiente historia para
walk-forward con ventanas de 12 meses) sirven tal cual. Por eso P0 se
**construye**, no se inventa ni se copia a mano, combinando exactamente las
piezas ya canónicas de `algo_trading_platform`:

| Bucket | Peso (hoy, producción) | Estrategia | Universo |
|---|---|---|---|
| `largo_plazo` | 13/30 = 43.3% | `time_series_momentum` + filtro cross-sectional momentum (ADR 0034, corregido en EXP-003 Capa 1/4/5/6/7) | `config/universe_largo_plazo.txt` |
| `mediano_plazo` | 10/30 = 33.3% | `trend_following` | `config/universe.txt` |
| `riesgo_alto` | 7/30 = 23.3% | `momentum_breakout` | `config/universe_riesgo_alto.txt` |

Fuente del peso 13/10/7: `src/portfolio/allocation.py::BUCKETS` de
`algo_trading_platform` (proporción vigente desde ADR 0027, restaurada tras
revertir el experimento de Mean Reversion de ADR 0019/0026). Fuente de la
estrategia/universo por bucket: `PREREGISTRATION.md` de EXP-003, sección
"Alcance". Fricción: **0.05% comisión + 0.05% slippage por lado**, idéntica
a EXP-003 — no se re-litiga aquí.

**Primer entregable del contrato de implementación — YA CORRIDO el
2026-12-06, ver `RESULTADOS_P0.md` y `data/`.** Corrección sobre lo que
decía esta sección: no se usó `src/backtesting/walk_forward.py` (no
reproduce el esquema de ventanas de EXP-003), sino
`research/2026-11-filtros-sizing-adr0033/harness.py` — el mismo harness
que EXP-003 Capa 1 usó, sin modificarlo. P0 resultó: **CAGR 21.34%, Max
DD 13.08%, Sharpe 1.37** (periodo 2022-09-23 a 2026-12-04). Detalle
completo, comparación contra los 4 benchmarks en el mismo periodo exacto,
y la comparación contra los umbrales de la sección 3: `RESULTADOS_P0.md`.

**Benchmarks (todos ya definidos en código existente, ninguno inventado):**

| Benchmark | Definición | Fuente |
|---|---|---|
| Portafolio actual de Pulso | = P0 arriba | construido en este experimento |
| SPY Buy & Hold | 100% SPY | — |
| QQQ Buy & Hold | 100% QQQ | — |
| 60/40 | 60% SPY / 40% AGG | definición simple, **distinta** de la variante global de EXP-002 (60% {SPY,EFA,EEM} / 40% {TLT,IEF,LQD}) — se usa la simple porque el universo de EXP-008 es estrategias de acciones US, no multi-activo global; se nombra explícito para no confundirlas |
| `benchmark_diversificado` | 40% SPY / 30% AGG / 20% GLD / 10% VNQ, rebalanceo diario | ADR 0039 de `algo_trading_platform`, `BENCHMARK_DIVERSIFICADO_WEIGHTS` en `src/paper_trading/engine.py` — se reusa la definición, no la serie en vivo (esa arrancó el 2026-11-10; aquí se recalcula histórico completo) |

## 2. Inventario de estrategias A–F (fijado antes de ver ningún resultado)

| # | Estrategia | Disponibilidad | Nota |
|---|---|---|---|
| A | Time-Series Momentum | **Disponible** — `src/strategies/time_series_momentum.py` (61 líneas), validada parcialmente en EXP-003 (bucket `largo_plazo`) | Se usa junto con el filtro cross-sectional ya activo en producción, no la versión sin filtro |
| B | Trend Following | **Disponible** — `src/strategies/trend_following.py` (57 líneas), bucket `mediano_plazo` | — |
| C | Momentum/Breakout | **Disponible** — `src/strategies/momentum_breakout.py` (71 líneas), bucket `riesgo_alto` | — |
| D | Mean Reversion RSI(2) | **Disponible** — `src/strategies/mean_reversion_rsi2.py` (66 líneas) | **Importante para la interpretación:** esta estrategia ya se probó en producción real como 4º bucket al 35% del capital (ADR 0019) y se **revirtió** semanas después (ADR 0026/0027) — el motivo documentado de la reversión no es parte del alcance de EXP-008 y no se vuelve a investigar aquí; se incluye igual como candidata porque la propuesta original la pide y el código existe, pero el resultado de este experimento debe leerse sabiendo que ya hubo un intento real con esta estrategia que no se mantuvo |
| E | EXP-001 (overlay de régimen/riesgo) | **Disponible, solo como overlay** — `src/prl/emergency/` en este mismo repositorio. Su propio resultado fue `INCONCLUSIVE` (cumple 3/4 criterios, pocos episodios independientes — ver `experiments/EXP-001-emergency-model/README.md`) | Se usa únicamente como interruptor binario (con/sin overlay) sobre una combinación ya construida, nunca como estrategia independiente — tal como permite `PROPUESTA.md` explícitamente |
| F | Estrategia(s) de factores | **No disponible** | No hay en Research Lab una implementación de factores cross-sectional suficientemente madura y aislada para producir una serie diaria comparable. EXP-002 (Growth-Max Global, `REJECTED`) es un portafolio de crecimiento geométrico multi-activo, mecánicamente distinto; EXP-005 (Reverse Winners, `INCONCLUSIVE`) es reversión post-ganancia sobre un universo de ganadoras recientes, no un factor clásico. Ninguna se reconstruye artificialmente para llenar este espacio — se reporta "no disponible" tal como exige la propuesta |

**Candidatas que entran a la grilla de pesos: A, B, C, D (4 estrategias).**
E entra como interruptor binario sobre cualquier combinación de A-D. F
queda fuera.

## 3. Parámetros fijados antes de ver resultados

- **Peso máximo por estrategia: 50%.** Ninguna de las 4 candidatas puede
  dominar más de la mitad del portafolio — decisión de este pre-registro,
  no derivada de ningún resultado todavía inexistente.
- **Peso mínimo por estrategia en la grilla: 0%** (una estrategia puede
  quedar fuera de una combinación).
- **Paso de la grilla: 10 puntos porcentuales.**
- **Presupuesto de búsqueda (fijado, para corregir por intentos reales
  más adelante — mismo espíritu que la corrección DSR de EXP-003/EXP-004/
  EXP-005):** con 4 estrategias (A-D), pesos múltiplos de 10% sujetos al
  tope de 50% cada una y que sumen 100%, hay **146 combinaciones**
  (verificado por fuerza bruta, no estimado). Con el overlay E como
  interruptor binario sobre cada una, el total sube a **292**. A esas se
  suman los 8 portafolios con regla fija ya definidos en `PROPUESTA.md`
  (P1 Equal Weight, P2 Volatility Weight, P3 Risk Parity, P4 Calmar Opt,
  P5 Sharpe Opt, P6 Min Drawdown, P7 Baseline+Overlay, P8 mejor combinación
  restringida) — estos pueden o no coincidir exactamente con un punto de la
  grilla de 10%; el conteo final exacto (grilla + nombrados no duplicados)
  se reporta tal cual en el entregable de implementación, sin redondear.
- **Ventanas walk-forward: idénticas a EXP-003 Capa 1** — 5 ventanas,
  12 meses de entrenamiento / 6 meses de prueba, paso de 4 meses, sin
  filtro adicional. Se reutiliza ese esquema exacto (no uno nuevo) para que
  P0 y las combinaciones nuevas sean directamente comparables bajo el mismo
  estándar que ya exige "Trading Algorítmico" (cita literal de
  `PROPUESTA.md`).
- **Fricción: 0.05% comisión + 0.05% slippage por lado**, igual que P0 y
  que EXP-003 — ningún escenario de costo distinto se prueba en este
  experimento (a diferencia de la investigación de factibilidad de eToro,
  que sí varió costos; aquí el costo se mantiene fijo porque la pregunta es
  sobre combinación de estrategias, no sobre broker).
- **Selección de pesos ocurre exclusivamente en TRAIN; el OOS permanece
  bloqueado** — regla heredada sin cambios de `PROPUESTA.md`: ningún
  resultado OOS de una ventana retroalimenta la selección de pesos de otra.
- **Comparación de umbrales de Max DD contra el baseline real:** se hace en
  cuanto P0 esté construido (primer entregable), antes de evaluar ninguna
  combinación nueva — si el Max DD histórico real de P0 ya está por encima
  de los niveles "bueno/excelente/excepcional" de `PROPUESTA.md`, se
  documenta ahí mismo y esos niveles se tratan como referencia aspiracional,
  no como umbral de rechazo.

## 4. Qué NO cambia de `PROPUESTA.md`

Todo lo demás de la propuesta original queda vigente sin modificación:
los 8 portafolios P1-P8 a comparar, las métricas obligatorias (retorno,
riesgo, ajustadas por riesgo, robustez), las 8 pruebas de robustez
posteriores al backtest principal, el criterio de rechazo, los 15
entregables, y la regla de que **ningún resultado positivo promueve
automáticamente una estrategia a producción** — solo deja una propuesta
documentada para revisión humana futura.

## 5. Contrato de implementación (módulos a construir)

Seis módulos, mismo patrón contrato+tests → DeepSeek-TDD → revisión que
EXP-002/EXP-004/EXP-005, dentro de `src/prl/portfolio_architecture/`:

1. **`adapters`** — convierte la salida de cada estrategia de
   `algo_trading_platform` (A-D) y el overlay (E) en una serie diaria
   comparable: equity, retorno diario, posición, exposición, drawdown.
   Entrada: resultados de `src/backtesting/walk_forward.py` por estrategia.
   Salida: un `DataFrame`/esquema común, documentado en el contrato.
2. **`baseline`** — construye y congela P0 (combinación 13/10/7 de A/B/C
   con fricción 0.05%+0.05%) y los 4 benchmarks de la sección 1. Calcula el
   Max DD real de P0 para la comparación de la sección 3.
3. **`portfolios`** — genera las 146 (o 292 con overlay) combinaciones de
   la grilla más los 8 portafolios con nombre (P1-P8), cada uno como una
   serie diaria agregada a partir de los adaptadores.
4. **`backtest`** — aplica el esquema walk-forward fijado (5 ventanas,
   12m/6m, paso 4m) a cada portafolio candidato, separando TRAIN (donde se
   permite elegir pesos) de OOS (bloqueado).
5. **`evaluation`** — calcula las métricas obligatorias de `PROPUESTA.md`
   (CAGR, Max DD, Sharpe, Sortino, Calmar, VaR/CVaR, correlaciones,
   desempeño por régimen) y las 8 pruebas de robustez, y aplica el criterio
   de rechazo.
6. **`exp008`** (orquestador) — corre el pipeline completo end-to-end y
   produce los 15 entregables de `PROPUESTA.md` (tabla comparativa,
   equity curves, drawdowns, frontera CAGR vs. Max DD, heatmap de
   correlaciones, evolución de pesos, resultado por ventana).

Cada módulo sigue el mismo patrón ya usado en este repositorio: contrato +
tests primero, implementación vía DeepSeek después, revisión humana antes
de integrar.

## Registro de cambios

| Fecha | Cambio |
|---|---|
| 2026-12-02 | `PROPUESTA.md` guardada como idea, sin pre-registro formal. |
| 2026-12-06 | Pre-registro bloqueado (este documento): fuente canónica de P0 y benchmarks, inventario A-F, peso máximo (50%), presupuesto de búsqueda (146/292 combinaciones + 8 nombrados), ventanas walk-forward (idénticas a EXP-003 Capa 1) y fricción (idéntica a EXP-003), todos fijados antes de tocar datos. |
| 2026-12-06 (mismo día, después) | Primer entregable corrido: P0 y los 4 benchmarks construidos y congelados con el harness real de EXP-003 (corrección: no `walk_forward.py` como decía la sección 1 original). Ver `RESULTADOS_P0.md`. |
| 2026-12-24 | Completado el presupuesto de búsqueda completo que esta sección ya anticipaba: grilla con overlay E (146 más, 292 en total) + P3-P8 (6 más) = 300 configuraciones, `n_trials=300` recalculado y aplicado también a las 148 configuraciones viejas (su `dsr` cambia; sus `pesos`/`metricas_periodo_completo`/`ventanas_oos` no). Aclaración de ambigüedad genuina en "P8 mejor combinación restringida por robustez" (esta sección y `PROPUESTA.md` no definían "robustez" operacionalmente): se adoptó la definición "Calmar de TRAIN no colapsa a menos de la mitad del peor vecino inmediato en la grilla" — una lectura conservadora y defendible, no una reinterpretación de ninguna regla ya fijada arriba. Ver `RESULTADOS_FINAL.md` para el detalle, metodología de P3-P8 por ventana (requerido por la regla de TRAIN/OOS de esta misma sección, dado que las 5 ventanas se solapan) y el veredicto final. |
