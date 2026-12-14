# EXP-012 — Futures Alpha Engine · Diagnóstico (fase 0, sin código)

El usuario pidió explícitamente que la primera entrega sea solo
diagnóstico — sin programar, sin correr backtests, sin descargar
datasets completos de ningún proveedor de futuros. Este documento es
esa entrega. **No existe `PREREGISTRATION.md` todavía** — viene
después de que el usuario decida sobre los bloqueos de la sección 3.

## ID

**EXP-012** — siguiente libre, sin colisión (EXP-006 a EXP-011 ya
existen; esta vez el usuario lo pidió con el número correcto).

## 1. Matriz de investigaciones previas: qué se reutiliza, qué se descarta, qué es nuevo

Ningún experimento anterior de este laboratorio tocó futuros — todos
son acciones, ETFs o índices al contado. Pero varias de las 15
hipótesis que pide el programa **sí** ya se investigaron, en otro
mercado:

| Hipótesis del programa | ¿Ya investigada en este lab? | Dónde | Qué se reutiliza / qué no |
|---|---|---|---|
| Trend Following | Sí, repetidas veces | EXP-002 (rotación de régimen + apalancamiento, `REJECTED`), producción (`largo_plazo`/`mediano_plazo` de `algo_trading_platform`, validados `MIXED` en EXP-003) | Se reutiliza el patrón de validación (walk-forward+DSR+placebo), NO el código (es sobre acciones/ETFs al contado, sin margen ni rollover) |
| Momentum | Sí | EXP-004, EXP-005, EXP-011-candidato-A (intradía) | Mismo: patrón de validación reutilizable, código no |
| Mean Reversion | Sí | Piloto RSI(2) diario (ADR 0044/EXP-008), EXP-011-candidato-B (intradía) | Mismo |
| Breakout Trading / Volatility Expansion | Sí (parcial) | EXP-011-candidato-C (Volatility Breakout intradía, pre-registrado, sin resultado todavía) | Diseño de features reutilizable como referencia, no el código (distinto mercado) |
| Volatility Contraction | No, nuevo | — | — |
| Opening Range Breakout | No, nuevo | — | Relacionado conceptualmente con EXP-011 (decisiones cada 15 min), pero nunca se investigó el rango de apertura específicamente |
| Intraday Reversal | Parcial | EXP-011-candidato-B es mean reversion intradía general, no específicamente "reversal" post-apertura | — |
| Overnight Momentum | No, nuevo | — | Relevante porque futuros cotizan casi 24h — acciones al contado de este lab nunca tuvieron "overnight" como variable de diseño |
| Session-Based Trading | No, nuevo | — | — |
| Calendar Effects | No, nuevo | — | — |
| Intermarket Relationships | No, nuevo | — | EXP-001 (emergency model) usa correlación cruzada entre activos como parte de un índice de estrés, pariente conceptual lejano, no lo mismo |
| Market Regime Detection | Sí, con resultado negativo documentado | EXP-002 (`REJECTED`), ADR 0033 de `algo_trading_platform` (meta-modelo de ML sobreajustado: AUC in-sample 0.93 → OOS 0.25 con solo 51 trades) | **Lección directa, no se repite el error**: no construir un selector de régimen con pocos datos ni con ML sofisticado sin que un modelo simple ya falle en superarlo primero |
| ML para clasificación de regímenes | Mismo caso que arriba | ADR 0033 | Misma lección |
| Estrategias híbridas | Parcial | EXP-011-candidato-E (regime switching combinando A-D) | Mismo principio aplicable aquí: combinar solo si los componentes individuales ya muestran algo real por separado |

**Conclusión de esta sección**: de las 15 hipótesis, ~6 tienen precedente directo de *patrón de validación* en este laboratorio (ya se sabe cómo probarlas con rigor), pero **cero tienen datos o código reutilizable** porque ningún experimento anterior trabajó con margen, rollover, contratos con vencimiento, ni mercados que operan casi 24 horas. El valor real de "reutilización" aquí es metodológico (`prl.stats`, disciplina de pre-registro, DSR+placebo), no de datos ni de señales ya calculadas.

## 2. El hallazgo central: costos y calidad real de datos de futuros

Verificado con llamadas reales (no de memoria ni de documentación de terceros sin confirmar):

### Contratos continuos — gratis, mejor de lo esperado

Se probó `yfinance` en vivo contra Yahoo Finance el 2026-12-14:

| Instrumento | Ticker Yahoo | ¿Existe? | Primera fecha real | Filas |
|---|---|---|---|---|
| E-mini S&P 500 | `ES=F` | Sí | 2000-09-18 | 6,625 |
| Oro | `GC=F` | Sí | 2000-08-30 | 6,598 |
| Crudo WTI | `CL=F` | Sí | 2000-08-23 | 6,606 |
| **Micro E-mini S&P 500** | `MES=F` | **Sí** | **2019-05-03** | 1,918 |
| **Micro E-mini Nasdaq-100** | `MNQ=F` | **Sí** | 2019-05-03 | 1,918 |
| **Micro E-mini Dow** | `MYM=F` | **Sí** | 2019-05-03 | 1,918 |
| **Micro E-mini Russell 2000** | `M2K=F` | **Sí** | 2019-05-03 | 1,918 |
| Divisas (6E, 6B, 6J, 6C) | `6E=F` etc. | Sí (confirmado, no se midió historia completa) | — | — |
| Bonos del Tesoro | `ZB=F`, `ZN=F` | Sí | — | — |

**Esto es mejor que lo esperado**: a diferencia de EXP-009 (cero
fundamentales gratis) y EXP-011 (velas intradía limitadas a 60 días en
Yahoo), **los 4 contratos micro que pide el programa SÍ existen en
Yahoo con ~7.5 años de historia diaria gratis**, y los contratos de
tamaño completo (ES/GC/CL) llegan a ~26 años. Columnas: solo
OHLCV diario — **sin Open Interest** (confirmado, no está en el
esquema que devuelve `yfinance` para futuros).

**Metodología del "continuo" de Yahoo**: no documentada públicamente de
forma confiable — no se pudo confirmar si es back-adjusted,
ratio-adjusted o un simple empalme del contrato activo. **Limitación
declarada, no resuelta**: cualquier backtest sobre esta serie hereda la
metodología de ajuste de Yahoo sin poder auditarla.

### Contratos individuales, intradía y Open Interest — bloqueo de pago, con opciones reales

| Proveedor | Qué cubre | Precio oficial verificado | Notas |
|---|---|---|---|
| **Norgate Data (Futures Package)** | ~100 mercados de futuros, 11 exchanges, continuo ajustado Y sin ajustar, OI y volumen (de mercado total, no del contrato frontal específico — limitación propia) | **USD 270/año** (o 148.50 por 6 meses) — el más barato con precio público real | **Mismo problema que en EXP-009 con Norgate equities**: acceso Python solo corre en Windows — no es una API en la nube, incompatible con este entorno Linux sin infraestructura adicional |
| **Databento** | Datos tick/intradía de CME directo del exchange (GLBX.MDP3), por uso | Plan Standard ~**$199/mes** (subió de $179 el 22-jun-2026), con **$125 de crédito gratis** (expira a los 6 meses) — facturación por GB, no hay tabla fija por símbolo | Documentación de precio exacto por schema solo visible logueado — no se pudo verificar la cifra exacta sin crear cuenta |
| **CME DataMine** (directo del exchange) | Serie continua oficial de CME, con volumen/OI mapeado | **$19,200 historia completa** (serie "all-asset-class") — fuera de cualquier presupuesto razonable para este laboratorio | Única fuente verdaderamente "oficial" (viene del exchange mismo), pero inviable por precio |

**Recomendación de esta sección** (no una decisión tomada): si se
necesita OI/contratos individuales reales, Norgate es la opción más
barata pero exige resolver el mismo problema de "máquina Windows
dedicada" que ya se investigó (y no se resolvió) en EXP-009 para datos
fundamentales de acciones. Databento es la opción cloud-native más
realista si el presupuesto lo permite, pero su costo real depende del
volumen de datos pedido (facturación por GB), no es un número fijo.

## 3. IBKR + futuros desde México

**No se pidió ni se ejecutó ningún permiso ni operación** — solo
investigación pasiva (páginas públicas de IBKR).

Confirmado:
- IBKR gestiona permisos de trading de futuros vía Client Portal
  (solicitud explícita, revisión típica de 24-48h) — es un permiso
  aparte del de acciones, no automático.
- Comisiones de micro-futuros en IBKR: cifras de terceros sitúan el
  rango en ~$0.25-1.25 por contrato según el instrumento — **no se
  confirmó directo en la tabla oficial de comisiones de IBKR**, queda
  como pendiente de verificar en el Client Portal real.
- Márgenes de MES citados por terceros: ~$2,300-2,400 intradía,
  ~$3,300-3,400 sostenido overnight — **tampoco confirmado en la
  fuente oficial de IBKR**, y es la cifra más importante para la
  sección 9 del programa (margen requerido vs. capital realmente
  invertido — el programa pide explícitamente no confundir ambos).

**No confirmado, pregunta abierta real**: si existe alguna restricción
específica para cuentas abiertas desde México sobre futuros (a
diferencia de la restricción bien documentada para residentes de EE.UU.
sobre futuros no aprobados por la CFTC, que no aplica aquí). Las
páginas oficiales de IBKR mencionan México en su página de permisos de
trading y en su página de márgenes, pero ninguna de las dos confirma
explícitamente sí/no para futuros desde una cuenta mexicana. **Esto
requiere verificarlo directamente en el Client Portal de la cuenta real
del usuario, no se puede confirmar desde documentación pública.**

## 4. Revisión bibliográfica mínima (verificada, no inventada)

- **Moskowitz, Ooi & Pedersen, "Time Series Momentum"**, *Journal of
  Financial Economics* vol. 104 (2012), pp. 228-250 — confirmado
  (PDF disponible en la página de Pedersen en NYU Stern). Hallazgo
  central: momentum de series de tiempo (retorno propio pasado de 1-12
  meses predice el signo del retorno futuro) es significativo y
  consistente en **58 instrumentos de futuros líquidos** across índices,
  divisas, materias primas y bonos — es el paper más citado del campo y
  la base académica directa de la industria CTA/trend-following.
  **Esto confirma que Trend Following/Momentum en futuros NO es un
  descubrimiento potencial de este experimento — es evidencia
  académica ya establecida.** La contribución real de EXP-012, si
  se hace, sería medir si esa ventaja sobrevive BAJO nuestras
  condiciones específicas de ejecución (micro-contratos, costos reales,
  el universo y periodo exactos que usemos) — no "descubrir" el efecto.
- No se investigó más literatura a fondo en esta pasada (diagnóstico,
  no revisión bibliográfica exhaustiva) — calendar effects,
  intermarket relationships y session-based trading en futuros
  **quedan sin revisión bibliográfica todavía**, declarado como
  pendiente real, no resuelto aquí.

## 5. Riesgos metodológicos (heredados + nuevos de este mercado)

- **Sesgo de supervivencia** (ya documentado como problema transversal
  del laboratorio en `research/SINTESIS-RETROSPECTIVA-2026-12.md`): en
  futuros aplica distinto — los contratos no "desaparecen" como una
  acción quebrada, pero la serie "continua" de Yahoo sí puede tener
  saltos o ajustes en el rollover que un backtest ingenuo no modela
  bien. Riesgo nuevo, no el mismo que en acciones.
  
- **Look-ahead en rollover**: decidir CUÁNDO cambiar de contrato (por
  volumen, por Open Interest, por fecha fija antes del vencimiento) con
  información que no estaba disponible en ese momento es un error
  clásico de este tipo de investigación — el programa ya lo señala
  explícitamente en su sección 7, correctamente.

- **Margen vs. capital invertido** (la lección más cara de todo el
  programa de `algo_trading_platform`, ya citada en la retrospectiva):
  el apalancamiento nominal de un contrato de futuros NO es el capital
  realmente comprometido — confundir ambos infla artificialmente
  cualquier métrica de retorno sobre capital. Este riesgo es
  EXACTAMENTE el que el programa del usuario ya identifica en su
  sección 11 ("no utilices el apalancamiento nominal como si fuera
  capital invertido") — correcto, y debe fijarse como regla de cálculo
  antes de correr cualquier backtest, no después.

- **Pocas observaciones independientes por régimen** (mismo patrón que
  causó el sobreajuste de ADR 0033): con ~7.5 años de historia en los
  micro-contratos, los regímenes de mercado distintos cubiertos son
  pocos — mismo tipo de limitación que ya se declaró en EXP-011 con
  los ~2 años de datos intradía, pero aquí con más profundidad
  histórica disponible (7.5 años vs. 2).

## 6. Recomendación de alcance para una eventual Fase 1 (recomendación, no decisión)

Dado lo anterior:
1. **Empezar por los 4 micro-contratos de índices** (MES/MNQ/MYM/M2K) —
   son los únicos con historia real y gratis ya confirmada, liquidez
   alta, y evidencia académica fuerte (Moskowitz et al.) que justifica
   probarlos primero.
2. **Horizonte**: position/swing trading (días a semanas) antes que
   intraday — reutiliza directamente la disciplina de walk-forward
   diario ya madura en este laboratorio, y evita depender de datos
   intradía de futuros (que si existen gratis, no se verificó en este
   diagnóstico — sería la siguiente pregunta a resolver si se decide
   ir a intraday).
3. **Hipótesis a priorizar**: Trend Following/Momentum (evidencia
   académica más fuerte, Moskowitz et al. 2012) antes que Calendar
   Effects/Intermarket Relationships/ML para regímenes (sin evidencia
   previa en este lab ni revisión bibliográfica todavía).
4. **No tocar Open Interest ni contratos individuales en v1** — depende
   de resolver el bloqueo de pago (sección 2), y los micro-índices
   pueden investigarse razonablemente bien solo con el continuo de
   Yahoo + los costos/márgenes reales de IBKR.

## 7. Preguntas abiertas para el usuario antes de pre-registrar

1. **¿Aceptamos el continuo de Yahoo (gratis, metodología de ajuste no
   auditable) para la Fase 1, o se justifica pagar Norgate
   (~$270/año, pero requiere resolver el problema de máquina Windows
   ya conocido) o Databento (~$199/mes, cloud-native, costo real
   depende del volumen) para tener Open Interest y contratos
   individuales desde el principio?**
2. **¿Alcance inicial: solo los 4 micro-índices, o incluir también
   materias primas/divisas/tasas desde la Fase 1?** (recomendación:
   solo índices primero, dado el precedente de "no lanzar todo el
   mismo día" de la retrospectiva).
3. **¿Investigar el permiso real de futuros en la cuenta IBKR actual
   ahora** (solo consultar el Client Portal, sin solicitar el permiso
   todavía) **o esperar a tener un resultado de backtest antes de
   averiguarlo?**
4. **¿Horizonte inicial: position/swing (recomendado) o intraday?**
   Intraday heredaría todo el trabajo de EXP-011 pero añadiría la
   pregunta sin resolver de datos intradía de futuros gratis/de pago.

## Qué NO se hizo en este diagnóstico (declarado, no en silencio)

No se escribió código. No se descargó ningún dataset completo de
futuros (solo se verificó, con media docena de llamadas puntuales a
`yfinance`, qué tickers existen y desde cuándo — equivalente a
"consultar una página de precios", no a construir una base de datos).
No se solicitó ni se tocó ningún permiso de la cuenta IBKR real. No se
hizo revisión bibliográfica exhaustiva (sección 4 queda parcial,
declarado). No se tocó ningún otro experimento ni archivo existente de
este repositorio.
