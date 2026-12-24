# EXP-012 — Futures Alpha Engine

**Estado:** `LOCKED` — el usuario confirmó el 2026-12-14 las decisiones
de `AUDITORIA.md`: datos 100% gratis (Yahoo, sin Norgate/Databento),
alcance ampliado a las 4 categorías (índices + materias primas +
divisas + tasas), no se investiga el permiso real de futuros en IBKR
por ahora, y horizonte **intradía** — aceptando explícitamente que la
historia intradía gratis de Yahoo (~70 días) hace que esa parte sea un
piloto corto, probablemente `INCONCLUSIVE` por tamaño de muestra, no
un defecto de diseño. Desde este commit, cualquier cambio de reglas se
registra como nueva versión en el *Registro de cambios*.

## Pregunta de investigación

¿Existen estrategias sistemáticas sobre futuros (índices micro,
materias primas, divisas, tasas) con ventaja estadística reproducible,
que sobrevivan costos reales y sean suficientemente distintas de las
estrategias ya investigadas sobre acciones/ETFs de este laboratorio
como para justificar su incorporación a Pulso de Mercado?

No se asume que los futuros son una buena inversión — el objetivo es
refutar o confirmar con evidencia, igual que el resto del programa.

## Universo (fijado con datos reales verificados el 2026-12-14, no de memoria)

**17 instrumentos**, todos confirmados existentes en Yahoo Finance
(`yfinance`) con historia diaria e intradía real:

| Categoría | Instrumentos | Cobertura diaria real | Cobertura 15min real |
|---|---|---|---|
| Índices | MES, MNQ, MYM, M2K | 2019-05-03 → hoy (~7.5 años) | ~70 días |
| Materias primas | GC (oro), SI (plata), CL (WTI), NG (gas natural), HG (cobre), ZC (maíz) | 2000-07/08 → hoy (~26 años) | ~45-70 días |
| Divisas | 6E (euro), 6B (libra), 6J (yen), 6C (dólar canadiense), 6M (peso mexicano) | 2000-2001 → hoy (~25 años) | ~70 días |
| Tasas | ZB (30 años), ZN (10 años) | 2000-09-21 → hoy (~26 años) | ~70 días |

**Descartado, verificado y no incluido**: MCL=F (micro WTI) no existe
como ticker válido en Yahoo — no se inventa un sustituto. Micro oro
(MGC) y micro plata (SIL) sí existen (desde 2010 y 2013
respectivamente) y se usan como instrumentos adicionales de contraste
tamaño-completo vs. micro en la fase de análisis de liquidez/costos,
no como posiciones duplicadas en la misma grilla.

**No incluido en v1** (declarado, no en silencio): otros productos
agrícolas más allá de maíz (soya ZS, trigo ZW existen y se verificaron,
pero se deja fuera por alcance — maíz es representativo y el más
líquido de los tres para empezar), ZF/ZT (duración corta de tasas —
ZB/ZN cubren largo e intermedio, suficiente para la hipótesis inicial).

## Metodología de contratos continuos (sección crítica, igual que pide el programa)

- Se usa el **continuo pre-construido de Yahoo** (`<SÍMBOLO>=F`) para
  toda la Fase 1 — **limitación declarada y no resuelta**: la
  metodología exacta de ajuste en rollover (back-adjusted,
  ratio-adjusted, o empalme sin ajustar) no está documentada
  públicamente de forma confiable por Yahoo. Cualquier resultado de
  este experimento hereda esa metodología sin poder auditarla
  independientemente.
- **No se valida contra contratos individuales** en v1 (requeriría
  Norgate/Databento, fuera de alcance por la decisión de no gastar) —
  se declara como limitación transversal, no se finge que se resolvió.
- **No se usa Open Interest** (no disponible gratis) — ninguna señal
  de este experimento puede depender de OI en v1.
- **Rollover**: como se usa el continuo ya construido por Yahoo, este
  experimento no decide fechas de rollover por sí mismo — hereda la
  decisión de Yahoo. Esto es, en sí mismo, una limitación metodológica
  real (el programa pide explícitamente no asumir una metodología de
  continuo sin verificarla) que se declara aquí explícitamente como no
  resuelta en v1, no oculta.

## Hipótesis — alcance de Fase 1 (recomendación de esta auditoría, no una instrucción explícita del usuario sobre hipótesis)

De las 15 hipótesis del programa original, Fase 1 prioriza:

* **H1 (Trend Following / Time-Series Momentum)**: el retorno pasado
  de 1-12 meses de un contrato de futuros predice el signo de su
  retorno futuro — **evidencia académica fuerte y ya confirmada**
  (Moskowitz, Ooi & Pedersen, *Journal of Financial Economics* 2012,
  58 instrumentos de futuros). La contribución de este experimento NO
  es descubrir el efecto — es medir si sobrevive bajo nuestras
  condiciones reales (micro-contratos donde aplique, costos reales,
  universo y periodo exactos de arriba, metodología de continuo de
  Yahoo con sus limitaciones ya declaradas).
* **H2 (Momentum intradía, 15 min)**: mismo concepto que H1 pero en el
  horizonte intradía — pilot corto (~70 días reales), declarado desde
  aquí como de baja potencia estadística, no se espera `VALIDATED` con
  este tamaño de muestra.
* **H3 (Carry) — agregada el 2026-12-24, Project Alpha Hunter**:
  posición larga en el contrato con mayor rendimiento de roll positivo
  (backwardation) y corta en el de mayor contango, dentro del mismo
  universo de 17 instrumentos ya verificado. Mecanismo distinto de H1
  (no depende de la dirección del precio, depende de la forma de la
  curva de futuros) — evidencia académica: Koijen, Moskowitz, Pedersen
  & Vrugt, *Journal of Financial Economics* 2018, "Carry". **Condición
  de factibilidad, no asumida de antemano**: requiere datos de al
  menos 2 vencimientos simultáneos por instrumento (para calcular roll
  yield), no solo el continuo de un solo vencimiento que ya usa H1/H2
  — se verifica al construir la infraestructura de datos si Yahoo
  ofrece contratos de vencimiento específico gratis para este
  universo; si no, H3 queda `INCONCLUSIVE` por falta de datos, no se
  fuerza con un sustituto inventado.

**Diferido explícitamente a una fase posterior** (no se construye en
v1, mismo principio de "no lanzar todo el mismo día" ya documentado en
la retrospectiva): Mean Reversion, Breakout/Volatility
Expansion/Contraction, Opening Range Breakout, Intraday Reversal,
Overnight Momentum, Session-Based Trading, Calendar Effects,
Intermarket Relationships, Market Regime Detection, ML para regímenes,
estrategias híbridas. Quedan registradas como backlog, no descartadas.

## Horizontes

* **Swing/Position (diario)** — horizonte PRIMARIO de validación
  rigurosa: suficiente historia real (7.5-26 años según instrumento)
  para un walk-forward discovery→validation→locked-test con múltiples
  regímenes de mercado.
* **Intradía (15 min)** — horizonte SECUNDARIO, pilot exploratorio:
  ~70 días reales de historia. Se pre-registra con la misma disciplina
  (split, costos, DSR) pero se declara desde antes de correr nada que
  el tamaño de muestra es insuficiente para una conclusión fuerte —
  `INCONCLUSIVE` por esta razón es un resultado esperado y legítimo,
  no un fallo del diseño.
* **No se construye v1 de Position Trading de "varias semanas" como
  categoría separada** — el horizonte diario ya cubre ese rango vía la
  ventana de momentum (1-12 meses); se declara así para no triplicar
  el trabajo sin una pregunta distinta que lo justifique.

## Capital, margen y costos (sección 9 y 11 del programa — no confundir margen con capital invertido)

- **Contabilidad de retorno**: el retorno de cada posición se calcula
  sobre el **margen inicial requerido** (capital realmente comprometido
  por contrato), nunca sobre el valor nocional del contrato — exactamente
  la distinción que el programa exige en su sección 11. El valor
  nocional se reporta por separado, nunca se mezcla con el retorno.
- **Comisiones/márgenes de IBKR: NO confirmados en la fuente oficial**
  (el usuario decidió no revisar el Client Portal todavía). Se usan
  placeholders conservadores de uso público general para micro-futuros
  (~$2-5 por contrato por operación redondo, margen intradía/overnight
  según el instrumento) **marcados explícitamente como no verificados**
  — cualquier resultado de este experimento debe leerse con esa
  salvedad hasta que se confirmen las cifras reales. No se bloquea el
  backtest por esto (el usuario pidió explícitamente seguir sin
  revisar IBKR ahora), pero tampoco se presenta un resultado neto como
  definitivo sin esta advertencia.
- **Pérdida máxima diaria/semanal, riesgo de gap, margin call**: se
  simulan con reglas simples y documentadas (ej. stop si el margen
  disponible cae bajo un umbral) — no se asume que el sistema puede
  operar indefinidamente sin capital adicional.

## Validación y robustez

Mismo estándar que el resto del laboratorio (`METHODOLOGY.md`,
`prl.stats`): walk-forward con split fijado por cobertura REAL medida
al construir los datos (no arbitrario), DSR sobre el tamaño real de la
grilla probada, bootstrap por bloques, placebo con potencia verificada.
Costos de comisión + slippage por lado (cifras placeholder declaradas
arriba). Métricas: CAGR, Sharpe, Sortino, Calmar, Max Drawdown, Profit
Factor, Win Rate, Expectancy, Exposure, Ulcer Index, DSR.

## Benchmarks

Buy & Hold de cada instrumento (sobre el continuo de Yahoo), efectivo,
y — donde el periodo se solape — comparación cualitativa contra las
estrategias long/short ya existentes de este laboratorio (sección 11
del programa original), con la salvedad explícita de que el margen
de futuros y el capital de una estrategia de acciones no son
directamente comparables sin normalizar por capital en riesgo.

## Sistema de clasificación (sección 13 del programa, adoptado tal cual)

`REJECTED` / `RESEARCH` / `BACKTEST VALIDATED` / `PAPER TRADING` /
`PRODUCTION CANDIDATE` / `PRODUCTION` (solo con autorización expresa).
Una estrategia no avanza de fase solo por CAGR alto — debe pasar DSR,
placebo, y walk-forward igual que el resto del laboratorio.

## Criterios de éxito (fijados antes de correr, por horizonte)

* **Horizonte diario — `BACKTEST VALIDATED`**: supera Buy & Hold del
  instrumento en el locked-test, DSR sobre el tamaño real de la grilla
  por encima del umbral de validación (0.95, salvo que se justifique
  otro al fijar el tamaño real de la grilla), placebo que distingue el
  resultado del azar, costos (aunque sean placeholder) incluidos.
* **`REJECTED`**: no supera el benchmark, o DSR bajo el umbral de
  rechazo (0.5), o el placebo no distingue del azar.
* **`RESEARCH`/`INCONCLUSIVE`**: cualquier otro caso — para el
  horizonte intradía, se declara de antemano que este es el resultado
  más probable por tamaño de muestra, no un fallo.

## Restricciones (heredadas de `METHODOLOGY.md` y de la retrospectiva)

No modifica ningún motor de producción ni experimento existente. No se
avanza a Paper Trading ni Production sin walk-forward+DSR+placebo sobre
la configuración exacta — la lección más cara ya documentada
(ADR 0019→0026 de `algo_trading_platform`). No se solicita ni se toca
el permiso de futuros de la cuenta IBKR real. No se usa apalancamiento
nominal como si fuera capital invertido.

## Fuera de alcance de v1 (declarado)

Contratos individuales, Open Interest, validación de la metodología de
continuo de Yahoo, comisiones/márgenes reales de IBKR, las 13
hipótesis diferidas de la sección de Hipótesis, Position Trading como
categoría separada del horizonte diario.

## Research Lab (`jesus-site`) — no se publica todavía

Mismo criterio que EXP-006 a EXP-011: se agrega al Research Lab público
solo cuando haya un hallazgo real que mostrar.

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-14 | Pre-registro inicial, traduciendo el programa completo del usuario ("Futures Alpha Engine") a la convención del laboratorio, con las decisiones ya confirmadas (datos gratis, alcance de 4 categorías, sin revisar IBKR, intradía como piloto corto) y el universo de 17 instrumentos verificado con datos reales. LOCK. | (este commit) |
| 2026-12-24 | Agrega H3 (Carry) como segunda hipótesis, parte de Project Alpha Hunter — mecanismo distinto de H1/H2 (momentum), condicionado a verificar que existan datos gratis de al menos 2 vencimientos por instrumento antes de construir. Ninguna vista de resultados de por medio. | (este commit) |
