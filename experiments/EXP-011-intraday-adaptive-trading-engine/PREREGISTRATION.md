# EXP-011 — Intraday Adaptive Trading Engine

**Estado:** `LOCKED` — el usuario confirmó el 2026-12-12 el ID (EXP-011)
y las 4 decisiones de `AUDITORIA.md` (presupuesto de datos, construcción
en paralelo, universo, alcance de TQQQ). Desde este commit, cualquier
cambio a las reglas se registra en el *Registro de cambios* como nueva
versión; lo decidido después de ver resultados es exploratorio y no
mueve ninguna etiqueta final.

## Pregunta de investigación

¿Puede un algoritmo que evalúa el mercado cada 15 minutos —decidiendo
entrar, mantener, salir o quedarse en efectivo, nunca operando por
obligación— lograr mejores rendimientos ajustados por riesgo que una
estrategia tradicional (benchmarks pasivos + las estrategias diarias ya
investigadas en este programa), una vez descontados costos reales y
corregido por el número de variantes probadas?

Esto es territorio nuevo para este laboratorio: los 10 experimentos
anteriores (EXP-001 a EXP-010) trabajan con barras diarias. Este es el
primero con datos y decisiones intradía.

## Hipótesis (cada candidato se evalúa de forma independiente, ninguna se asume cierta)

* **H-A (Momentum intradía)**: aceleraciones de precio y volumen dentro
  del día predicen continuación de corto plazo (siguientes 1-4 barras
  de 15 min).
* **H-B (Mean Reversion intradía)**: desviaciones estadísticamente
  significativas del comportamiento normal intradía de un activo
  predicen un retorno hacia la media en las siguientes barras.
* **H-C (Volatility Breakout)**: una contracción de volatilidad
  intradía (rango/ATR comprimido) anticipa una expansión posterior
  explotable.
* **H-D (Short Pressure intradía)**: señales de presión vendedora
  intradía (volumen, agotamiento de precio, no desequilibrio de
  short interest — ese dato es diario/FINRA, no existe a 15 min)
  predicen continuación bajista de corto plazo.
* **H-E (Adaptive Regime Switching)**: elegir dinámicamente cuál de
  A-D usar, según el régimen de mercado detectado, supera a cualquiera
  de los 4 candidatos operando solo, todo el tiempo, en todos los
  regímenes.
* **H0 (nula, para los 5)**: ninguna de las reglas anteriores, aplicada
  con datos reales y costos reales, genera una ventaja ajustada por
  riesgo distinguible del azar fuera de muestra, tras corregir por el
  número de variantes probadas.

No se asume que 15 minutos es la frecuencia correcta — es una pregunta
exploratoria declarada en la sección de Preguntas secundarias, no un
supuesto del diseño principal.

## Universo (fijado antes de ver ningún resultado — ver `AUDITORIA.md`)

**25 instrumentos, ya congelados** (`data/universo.json`,
`scripts/construir_universo.py` — reproducible, corrido el 2026-12-13
sobre los precios diarios ya existentes, corte real 2026-12-11):

- **5 ETFs** (fijos, sin selección): SPY, QQQ, IWM, TQQQ, GLD.
- **20 acciones individuales** (Top 20 por volumen en dólares promedio
  de las 60 sesiones hábiles previas, dentro del universo de 1,502
  símbolos de EXP-004): NVDA, MU, AMD, AAPL, TSLA, META, MSFT, SNDK,
  AMZN, GOOGL, INTC, AVGO, GOOG, MRVL, ORCL, PLTR, LITE, BE, LLY, DELL.

Nota declarada, no corregida post-hoc (la regla era mecánica y se fijó
antes de correr esto): GOOGL y GOOG son dos clases de acciones de la
misma empresa (Alphabet) y ambas califican — se mantienen las dos
porque excluir una de las dos después de ver el resultado violaría la
misma regla de "no elegir después de ver quién calificó" que motivó
fijar el criterio de antemano.

**TQQQ**: investigado en Fases 1-2 (backtest, validación) igual que el
resto. **Excluido por defecto de Fase 3 (paper trading) y Fase 4
(producción)** salvo autorización explícita del usuario tras ver su
resultado.

## Datos (el hallazgo central de la auditoría)

- **Fuente**: Massive (antes Polygon.io), tier **Stocks Basic**
  ($0/mes, sin tarjeta, verificado en `massive.com/stocks`) — incluye
  *Minute Aggregates*. Se agregan barras de 1 minuto a velas de 15
  minutos (resample, no se descarga directamente a 15m si la API solo
  da 1m — confirmar al construir el módulo).
- **Historia real disponible: ~2 años, dato end-of-day** (no en vivo;
  la actualización del día llega al cierre, no durante la sesión —
  limitación operativa para una Fase 3 en tiempo real, ver más abajo).
  **Limitación declarada**: 2 años cubre pocos regímenes de mercado
  distintos. El resultado final debe reportar explícitamente qué
  regímenes (alcista/bajista/lateral, alta/baja volatilidad) cayeron
  dentro de la ventana real, no asumir cobertura suficiente.
- **Frontera real determinada empíricamente** (bisección directa contra
  la API, 2026-12-13, no solo de la documentación de marketing que dice
  "2 años"): `NOT_AUTHORIZED` en 2024-12-01, `OK` en 2025-02-01. Se usó
  **2025-01-01** como inicio de la descarga real — dentro de la zona
  confirmada, con margen conservador.
- **Descarga real completada y congelada** (`data/raw_intradia/`,
  manifiesto `manifest_intradia.json`, commiteado — los parquet no se
  versionan, mismo patrón que `data/raw/`): los 25 instrumentos cubren
  **2025-01-02 → 2026-12-11** sin ningún corte por plan (`motivo_corte:
  None` en los 25). Única excepción real: **SNDK empieza el
  2025-02-24** (no el 2025-01-02 de los demás) — consistente con su
  spin-off de Western Digital en 2025, no un error de descarga.
- **Hallazgo nuevo, no anticipado en el diseño**: las velas descargadas
  **incluyen pre-market/after-hours** (la primera barra del día
  aparece ~04:00 ET, antes de la apertura regular de 09:30 ET) — Massive
  no separa sesión regular de extendida en el campo crudo. Esto explica
  que el conteo de velas de 15 min (24,000-31,300 según símbolo) sea muy
  superior a las ~26 velas/día que daría solo la sesión regular
  (6.5h × 4). **Decisión resuelta el 2026-12-23 (ver Registro de
  cambios)**: los 5 candidatos (A-E) se construyen **solo con velas de
  sesión regular (9:30-16:00 ET)** — se descartan pre-market y
  after-hours del dataset ya descargado. Motivo: liquidez/spread mucho
  más realistas y comparable al resto del laboratorio (que opera en
  diario); las horas extendidas tienen volumen muy bajo y el modelo de
  costos (0.05%/0.05%) probablemente las subestima.
- **Rate limit**: 5 llamadas/min en el tier gratuito — la descarga
  inicial de 25 símbolos × ~2 años de barras de 1 minuto deberá
  medirse en tiempo real (mismo principio que EXP-009/010: medir antes
  de asumir) y puede requerir varias horas de descarga por el límite de
  throughput, no por costo.
- **Fase 3 (paper trading en tiempo real)**: el tier gratuito de
  Massive es end-of-day, no sirve para alimentar un loop de decisión en
  vivo cada 15 minutos. Queda declarado como **problema abierto de la
  Fase 3, no de este pre-registro** — opciones a evaluar en su momento
  (sin comprometerse ahora): usar `yfinance` para la cotización actual
  en vivo (sin el límite de 60 días, que solo aplica a descargar
  HISTORIA pasada, no al precio más reciente), o reconsiderar el
  presupuesto de datos si para entonces se justifica.
- **Costos de operación**: 0.05% comisión + 0.05% slippage por lado
  (mismo estándar de `METHODOLOGY.md`), más el spread bid-ask real en
  la vela de 15 min donde se pueda estimar — limitación declarada si no
  se puede modelar con los datos de Massive Basic (que no incluye
  quotes/trades en el tier gratuito, solo aggregates).
- **Cortos (candidato D)**: no se modela disponibilidad ni costo real
  de préstamo intradía (no existe esa información en ningún proveedor
  gratuito revisado) — mismo tipo de limitación ya declarada en EXP-004
  para cortos diarios, heredada aquí sin resolver.

## Metodología (walk-forward, decidido con cobertura real antes de correr nada)

1. Construir y congelar los datos intradía (manifiesto con hashes,
   mismo patrón que el resto del catálogo) — medir la cobertura REAL
   por símbolo antes de fijar fechas de split.
2. **Split discovery → validation → locked-test, fijado el 2026-12-23**
   (cobertura real verificada en `manifest_intradia.json`: todos los 25
   instrumentos cubren 2025-01-02→2026-12-11 excepto SNDK, que empieza
   2025-02-24 por su spin-off — ventana común usada: 2025-02-24→
   2026-12-11, ~21.6 meses):
   - **Discovery**: 2025-02-24 → 2025-10-31 (~8 meses)
   - **Validation**: 2025-11-01 → 2026-05-31 (~7 meses)
   - **Locked-test**: 2026-06-01 → 2026-12-11 (~6.3 meses, se toca una
     sola vez por candidato)
   Con solo ~2 años de datos, los 3 tramos serán necesariamente cortos;
   el resultado final debe declarar el número real de
   observaciones/operaciones independientes por tramo, no asumir que
   alcanza.
3. Cada candidato (A-D) se evalúa como estudio independiente:
   señal → entra/mantiene/sale/efectivo cada 15 minutos → métricas →
   DSR sobre el tamaño real de su propia grilla de variantes → placebo
   con potencia verificada (mismo patrón que EXP-004/005/009/010).
4. **Candidato E (regime switching)**: su grilla es "qué señal de
   régimen activa cuál de A-D" — se prueba DESPUÉS de tener los
   resultados reales de A-D (dependencia de datos, no de preferencia de
   orden, ver `AUDITORIA.md`). Antes de confiar en el selector, fijar
   de antemano cuántas observaciones independientes por régimen se
   exigen como mínimo — este laboratorio ya se quemó dos veces con
   selectores de régimen sobreajustados (EXP-002, ADR 0033 de
   `algo_trading_platform`).
5. Nunca se toca el locked-test más de una vez por candidato.

## Benchmarks

Buy & Hold de cada instrumento del universo, SPY comprado y mantenido
(referencia simple), efectivo (0% costo de oportunidad explícito), y —
una vez que alguno de los 5 candidatos tenga resultado real— las
estrategias diarias ya investigadas en este programa, en el mismo
periodo, mismo universo donde sea comparable, mismos supuestos de
costos (petición explícita del usuario en su propuesta original).

## Métricas de evaluación

CAGR, retorno neto, Sharpe, Sortino, Maximum Drawdown, Profit Factor,
Win Rate, Expectancy por operación, rotación, costos de transacción
totales, exposición al mercado (% del tiempo con posición abierta),
desempeño por régimen (una vez que se tenga una clasificación de
régimen, construida sin look-ahead). DSR y placebo con potencia
verificada son obligatorios para cualquier afirmación de ventaja real
— no opcionales.

## Preguntas secundarias (exploratorias, no cambian la etiqueta final de A-E)

1. ¿15 minutos ofrece una ventaja real frente a 5/30/60 minutos? — se
   responde solo si A-D con 15 min dan evidencia que justifique
   probar otras frecuencias; no se construye la comparación completa
   de antemano.
2. ¿Combinar momentum + mean reversion + short selling por régimen
   mejora sobre cualquiera aislado? — es literalmente H-E.
3. ¿Se puede reducir el drawdown sin sacrificar demasiado retorno con
   salidas dinámicas y asignación de capital variable? — depende de
   que al menos un candidato muestre ventaja real primero; no se
   construye un motor de "Risk & Capital Allocation" separado si A-E
   no dan nada que administrar.

## Criterios de éxito (fijados antes de correr, uno por candidato)

* **`VALIDATED`** (por candidato): supera a Buy & Hold del universo Y a
  SPY en el locked-test, con DSR sobre el tamaño real de su grilla por
  encima del umbral de validación (0.95, mismo estándar que
  EXP-005/010, salvo que se justifique otro al fijar el tamaño real de
  la grilla), placebo que distingue el resultado del azar, y costos
  reales incluidos.
* **`REJECTED`** (por candidato): no supera los benchmarks, o DSR cae
  bajo el umbral de rechazo (0.5), o el placebo no distingue del azar.
* **`INCONCLUSIVE`** (por candidato): cualquier otro caso — incluido
  "pocas operaciones independientes para concluir algo", dado que con
  solo ~2 años de datos a 15 minutos esto es un riesgo real, no
  hipotético.

## Restricciones (heredadas de `METHODOLOGY.md` y de la retrospectiva)

No modifica ningún motor de producción existente (`algo_trading_platform`)
ni ningún experimento previo. No se aprueba paper trading (Fase 3) para
ningún candidato sin que haya pasado por walk-forward + DSR + placebo
sobre la configuración EXACTA que se usaría — es, literalmente, la
lección de la retrospectiva (ADR 0019→0026) que este pre-registro existe
para no repetir. No se habilita apalancamiento real en ninguna fase para
ningún instrumento salvo TQQQ en Fases 1-2 únicamente, bajo la
restricción ya fijada arriba.

## Fuera de alcance de v1 (declarado, no en silencio)

Los 3 "motores" (Market Intelligence / Trading Engine / Risk & Capital
Allocation) de la propuesta original son una forma de organizar el
código, no un requisito de diseño previo — se estructuran así solo una
vez que al menos un candidato tenga resultado real que administrar. No
se construye un motor de ML/meta-modelo para el selector de régimen en
v1 (riesgo de sobreajuste ya documentado, ADR 0033 #10) — H-E se prueba
primero con reglas simples de clasificación de régimen (ej. volatilidad
realizada, tendencia de corto plazo), no con un modelo entrenado.
Impuestos: fuera de alcance, igual que el resto del laboratorio.

## Research Lab (`jesus-site`) — no se publica todavía

Mismo criterio que EXP-006 a EXP-010: se agrega al Research Lab público
solo cuando haya un hallazgo real que mostrar, no en esta etapa de
pre-registro.

## Revisión semanal (Fase 3 en adelante, no ahora)

El usuario pidió una revisión semanal de resultados "una vez que entre
en paper trading" — no se configura ningún trigger todavía porque no
hay paper trading ni código. Se retoma cuando algún candidato llegue a
Fase 3.

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-12 | Pre-registro inicial, traduciendo la propuesta completa del usuario ("Intraday Adaptive Trading Engine") a la convención del laboratorio, con las 4 decisiones de `AUDITORIA.md` ya incorporadas. LOCK. | (este commit) |
| 2026-12-23 | Resuelve las 2 decisiones pendientes antes de construir: (1) los 5 candidatos usan solo velas de sesión regular 9:30-16:00 ET, descartando pre-market/after-hours (decisión del usuario, confirmada vía pregunta explícita); (2) fechas exactas de discovery/validation/locked-test fijadas a partir de la cobertura real del manifiesto (decisión mecánica, no de juicio). Ninguna vista de resultados de por medio. | (este commit) |
