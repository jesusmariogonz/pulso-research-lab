# EXP-019 — Post-Earnings Announcement Drift Engine (PEAD)

**Estado: PROPUESTA — registrada el 2026-12-22, sin auditar.** Este
texto es la propuesta original tal como la trajo el usuario; **no se
reescribe**.

**Nombre/número:** el usuario lo nombró "EXP-006" al pedirlo, pero
EXP-006 ya está asignado en este repo a Strategy DNA (cerrado el
2026-12-03). Siguiendo la misma regla fija de este laboratorio (no
fijar el número de antemano, usar el siguiente libre en el repo), se
guarda como **EXP-019** — el siguiente disponible al momento de
registrarlo.

**Relación con EXP-018:** esta es, en esencia, la elaboración detallada
de la sub-idea **"Earnings Surprise Drift"** que ya quedó apuntada en
`experiments/EXP-018-ai-trading-community-ideas/PROPUESTA.md` (sección
3, "EXP-009" en la numeración original de esa propuesta, y en la nota
de auditoría preliminar de ese mismo documento). Ahí ya se había
marcado como **mecanismo nuevo, sin choque con experimentos
existentes**, con el mismo riesgo de fuente de datos que se señala
abajo. Se deja aquí como su propio archivo porque esta versión trae
metodología mucho más específica (variables exactas, 5 variantes A-E,
ventanas, métricas, repos de referencia) — si se decide avanzar, se
audita desde este documento, no desde EXP-018.

---

## Texto original de la propuesta

Actúa como investigador cuantitativo senior especializado en
quantitative finance, event-driven trading y statistical arbitrage.

Quiero desarrollar un experimento independiente para Pulso de Mercado
llamado EXP-006: Post-Earnings Announcement Drift Engine.

### 1. Investigación inicial

Estudia en profundidad estos repositorios:

- https://github.com/leeyawnnn/earnings_surprise_analyzer
- https://github.com/gen-li/Replicate_PEAD
- https://github.com/BriekVandenBerg/earnings-event-study

Lee el código fuente, documentación, fórmulas, supuestos y resultados.
No copies directamente sus conclusiones. Identifica qué se puede
reproducir y qué se puede mejorar.

### 2. Hipótesis

Determinar si las acciones que presentan sorpresas positivas en sus
resultados financieros tienen una probabilidad superior de continuar
subiendo después del anuncio.

### 3. Variables

Investiga y construye:

- EPS actual vs. EPS estimado.
- Revenue actual vs. estimado.
- Earnings Surprise Percentage.
- Standardized Unexpected Earnings (SUE).
- Gap de apertura.
- Rendimiento del día del anuncio.
- Volumen relativo.
- Momentum previo.
- Revisiones de estimaciones de analistas, si hay datos disponibles.
- Sector y capitalización bursátil.

Evita utilizar información que no estuviera disponible en el momento de
generar cada señal.

### 4. Ventanas de evaluación

Evalúa retornos posteriores a: 1, 3, 5, 10, 20 y 40 días. Separa el
rendimiento overnight del intradía.

### 5. Experimentos

Compara al menos:

- **A.** Comprar todas las acciones con sorpresa positiva.
- **B.** Comprar solamente el 20% con mayores sorpresas.
- **C.** Combinar sorpresa de EPS, ingresos y volumen.
- **D.** Incorporar un filtro de tendencia de mercado.
- **E.** Comprar después del anuncio, esperando una corrección inicial,
  y comparar contra la entrada inmediata.

### 6. Evaluación

Utiliza: CAGR, Sharpe, Sortino, Maximum Drawdown, Win Rate, Profit
Factor, Average Return per Trade, Alpha contra SPY, distribución de
retornos, costos/spread/slippage. Implementa validación temporal,
walk-forward y pruebas fuera de muestra.

### 7. Entregables

1. Revisión técnica de los repositorios.
2. Documento de hipótesis.
3. Implementación Python independiente.
4. Backtest reproducible.
5. Comparación entre variantes.
6. Registro de experimentos y parámetros.
7. Reporte de limitaciones y posibles sesgos.
8. Recomendación de continuar, modificar o descartar.

No optimices exclusivamente para maximizar CAGR. Busca una ventaja
estadística robusta y reproducible. No ejecutes operaciones reales. El
experimento debe permanecer en investigación o paper trading.

---

## Nota de auditoría preliminar — agregada al registrar, no parte de la propuesta

- **Sin choque con experimentos existentes** (ya verificado al auditar
  EXP-018): ningún experimento de este laboratorio cubre PEAD /
  sorpresa de resultados.
- **Riesgo de datos, el mismo ya señalado en EXP-018**: la metodología
  exige, por diseño, estimaciones de analistas (EPS/revenue estimado,
  revisiones) con **fecha de publicación histórica real** — no un
  snapshot actual. Antes de pre-registrar cualquier variante haría
  falta confirmar una fuente gratis y point-in-time para esto (mismo
  tipo de bloqueo que borrow fee en EXP-017, que terminó sin
  resolverse gratis).
- **Los 3 repos de referencia no se han leído todavía** — eso sería el
  primer paso de una auditoría formal (sección 1 de la propuesta), no
  se hizo al registrar esto.
- Pendiente: el usuario mencionó "los siguientes experimentos" en
  plural — puede haber más propuestas por registrar en la misma tanda.
