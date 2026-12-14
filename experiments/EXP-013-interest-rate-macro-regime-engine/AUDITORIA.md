# EXP-013 — Interest Rate & Macro Regime Engine · Diagnóstico (fase 0, sin código)

El usuario pidió explícitamente que la primera entrega sea solo
diagnóstico — sin programar, sin backtests, sin construir el motor de
régimen. Este documento es esa entrega. **No existe `PREREGISTRATION.md`
todavía** — viene después de que el usuario decida sobre las preguntas
abiertas de la sección 8.

## ID

**EXP-013** — siguiente libre, sin colisión (EXP-006 a EXP-012 ya
existen; el usuario lo pidió con el número correcto, igual que con
EXP-012).

## 1. Matriz de investigaciones previas: qué se reutiliza, qué se descarta, qué es nuevo

| Pieza del programa | ¿Ya investigada? | Dónde | Reutilizable |
|---|---|---|---|
| Infra de datos macro point-in-time (vintages, sin look-ahead) | **Sí, ya construida** | EXP-002 (`prl.data.macro_vintage`, `DATA_INFRA_MACRO_VINTAGE.md`) | **Código y catálogo reutilizables tal cual** — ver sección 2 |
| Clasificación de régimen macro para adaptar una estrategia | **Sí, con resultado negativo** | EXP-002: `composite_score()` combinando momentum+trend+breakout+reversión+**overlay macro**, sobre 65 instrumentos, grilla de 17,280 variantes → **`REJECTED`** (ganó solo 8.4% del bootstrap vs. 80% exigido, DSR≈0) | Patrón de diseño y de pre-registro reutilizable; el resultado mismo es evidencia directa en contra de que un overlay macro simple mejore resultados en este universo |
| Selector de "qué estrategia usar según contexto" (el corazón de los Modelos B/C de este programa) | **Sí, con resultado negativo severo** | `algo_trading_platform` ADR 0033: meta-modelo de ML para elegir estrategia por régimen — **sobreajuste brutal, AUC in-sample 0.93 → OOS 0.25 (peor que azar) con solo 51 trades históricos** | **Esta es la lección más directamente relevante de todo el programa.** El programa de EXP-013 pide construir exactamente este tipo de sistema (Modelo C: clasificar régimen → favorecer/desfavorecer estrategias) — ya se intentó una vez con pocos datos y falló de forma medible, no hipotética |
| Trend Following / Momentum como estrategia base (Modelo A, baseline) | Sí, repetidas veces | EXP-002, EXP-004, EXP-005, EXP-008, EXP-011, producción (`largo_plazo`/`mediano_plazo`) | Reutilizable como baseline de comparación, no hay que reconstruirlo |
| Filtros de régimen/contexto que SÍ mostraron algo (parcial, no VALIDATED) | Sí | ADR 0033: momentum cross-sectional (#3) y trend efficiency ratio de Kaufman (#5) ayudaron en algunos buckets, empeoraron en otros ("contexto-dependiente, no universal"); apilar los 5 candidatos de ADR 0033 empeora progresivamente (78% de solapamiento entre señales) | Evidencia previa real sobre qué NO hacer (apilar filtros redundantes) |
| `prl.stats` (DSR, bootstrap, placebo) | Ya existe | EXP-009 | Reutilizable sin cambios |
| Patrón de pre-registro → auditoría → implementación de este repo | Ya establecido | EXP-009/010/011/012 (toda esta semana) | Se sigue tal cual, no se inventa uno nuevo |

**Conclusión de esta sección**: la pregunta central de EXP-013 — "¿podemos construir un sistema que identifique el régimen y adapte la estrategia?" — **ya se intentó dos veces en este laboratorio, de dos formas distintas (overlay macro simple en EXP-002, meta-modelo de ML en ADR 0033), y las dos veces el resultado fue negativo**, una por indistinguible del azar tras corregir selección múltiple, la otra por sobreajuste medible y severo. Esto no significa que EXP-013 no valga la pena — significa que el pre-registro debe partir reconociendo estos dos precedentes explícitamente, no como si fuera territorio virgen, y debe ser más estricto que ambos intentos anteriores en el control de sobreajuste.

## 2. Inventario real de datos — mejor de lo esperado

### Ya existe en `catalog.yaml` (confirmado leyendo el archivo completo, no de memoria)

**Point-in-time real (vintages de ALFRED, sin look-ahead, `source: fred_vintage`, módulo `prl.data.macro_vintage` ya construido en EXP-002), YA DESCARGADO en este contenedor** (verificado contra los parquet reales en `data/raw/`, con el rango real de `obs_date`, no de la documentación):

| Serie | Símbolo FRED | Cobertura real ya congelada | Rol |
|---|---|---|---|
| Producción industrial | INDPRO | **1919-01 → 2026-10** (107 años) | Crecimiento |
| Desempleo | UNRATE | **1948-01 → 2026-11** (78 años) | Crecimiento |
| CPI | CPIAUCSL | **1947-01 → 2026-11** (79 años) | Inflación |
| Fed Funds Rate | FEDFUNDS | **1954-07 → 2026-11** (72 años) | Política monetaria |
| M2 | M2SL | **1959-01 → 2026-10** (67 años) | Liquidez |
| Balance de la Fed | WALCL | **2002-12 → 2026-12** (solo ~24 años — serie moderna, no existe antes) | Liquidez |
| Índice líder | USSLIND | 1982-01 → **2020-02** (snapshot local desactualizado, no necesariamente discontinuada — requiere refrescar la descarga, no confirmado si la serie real sigue publicándose) | Crecimiento adelantado |
| PCE deflactor | PCEPI | (no revisado en esta pasada, mismo patrón que CPI) | Inflación |

**Esto es sustancialmente más historia de la que yo mismo asumí al empezar este diagnóstico** — con CPI/UNEMP/INDPRO/FEDFUNDS cubriendo 70-107 años, hay realmente muchos ciclos económicos completos disponibles (más de una docena de recesiones NBER desde 1948, la estanflación de los 70s, varios ciclos completos de subida/bajada de tasas). La limitación real no es "pocos años de historia" en general — es que **la liquidez (M2/balance de la Fed) solo tiene cobertura moderna completa desde 2002** (balance de la Fed no existe antes), así que cualquier régimen que exija las 4 dimensiones a la vez (crecimiento+inflación+política+liquidez) queda acotado por la serie más corta, no por las más largas.

**Yields de mercado (FRED, SIN vintage — y esto es correcto, no un error a corregir)**: `DGS10`, `DGS2`, `T10Y2Y` ya en catálogo. **Verificado hoy, nuevos, confirmados reales vía `fredgraph.csv` público (sin API key)**: `DFII10` (TIPS 10 años, tasa real) y `T10YIE` (breakeven de inflación 10 años), ambos con historia real desde **2003-01-02**. **Distinción metodológica importante que el programa original no hace y este diagnóstico sí deja explícita**: estos son rendimientos observados en el mercado el mismo día — NO se revisan después como sí se revisan CPI/UNEMP/INDPRO. No necesitan el tratamiento `fred_vintage` (point-in-time/vintages) que sí necesitan las series de estadísticas publicadas con rezago. Tratarlos igual sería trabajo innecesario, no rigor adicional.

Crédito (`BAA10Y`, `AAA10Y`), volatilidad (`VIX`, `VIX3M`), dólar (`DXY`) — ya en catálogo, sin cambios.

**Universo de activos del programa — confirmado hoy, en vivo, vía `yfinance`:**

| ETF pedido | ¿Ya en catálogo? | Verificado hoy | Cobertura real |
|---|---|---|---|
| VOO | Sí | — | Desde 2010-09 |
| QQQ | Sí | — | Desde 1999-03 |
| GLD | Sí | — | Desde 2004-11 |
| **VT** (acciones mundo) | No, nuevo | **Confirmado, 4,645 filas** | Desde 2008-06-26 |
| **VWO** (emergentes) | No, nuevo | **Confirmado, 5,475 filas** | Desde 2005-03-10 |
| **BND** (bonos EE.UU. agregado) | No, nuevo — distinto de `BNDX` (bonos globales ex-US) que ya existe | **Confirmado, 4,952 filas** | Desde 2007-04-10 |

Los tres son gratis y de bajo costo de incorporación (misma fuente Yahoo ya usada en todo el catálogo).

### México — el hallazgo más importante de esta sección, verificado en vivo, no de memoria

- **Banxico (Banco de México), API SIE**: **confirmado que el endpoint real existe y responde** (`https://www.banxico.org.mx/SieAPIRest/service/v1/...`, HTTP 200). **Requiere un token** — la petición sin token da un error claro ("Token inválido") en vez de datos. El token se obtiene por registro (nombre + correo) en la página pública de Banxico — **es gratis por diseño público documentado de Banxico** (no es una suscripción de pago), pero no se completó el registro en este diagnóstico (no se pidió autorización para crear cuentas en servicios externos) — **queda como "casi seguro gratis, registro pendiente de completar"**, no como "confirmado y listo para usar". Cubre exactamente lo que pide el programa: tasa objetivo, CETES 28 días, tipo de cambio.
- **INEGI, API de Indicadores**: la documentación pública (`inegi.org.mx/servicios/api_indicadores.html`) describe el mismo patrón (token gratuito por registro). **No se pudo confirmar con una llamada real exitosa en esta pasada** — el intento de prueba usó un ID de indicador adivinado y dio 404; eso es un error de mi intento (ID incorrecto o formato de URL incorrecto), **no evidencia de que la API no funcione**. Declarado como no confirmado, no como funcional ni como roto.
- **Ninguna serie de México existe hoy en ningún catálogo de este laboratorio** — sería infraestructura 100% nueva si se decide incluir México.

### Contexto adicional del programa, no verificado a fondo en esta pasada

`FRED_API_KEY` (necesaria para `fred_vintage`) ya se usó en EXP-002 como secret de GitHub Actions — no se pudo confirmar en este diagnóstico si sigue vigente (requeriría disparar el workflow real), pero no hay razón para asumir que se revocó.

## 3. Revisión bibliográfica mínima (confirmada como referencias reales, no inventadas)

- **Hamilton, J.D. (1989), "A New Approach to the Economic Analysis of Nonstationary Time Series and the Business Cycle"**, *Econometrica* 57(2) — el paper fundacional de los modelos de regime-switching markovianos (Hidden Markov Models aplicados a ciclos económicos). Es la base técnica de cualquier HMM que el programa quiera usar en la sección 9.
- **Ang, A. & Bekaert, G. (2002), "Regime Switches in Interest Rates"**, *Journal of Business & Economic Statistics* 20(2) — aplica regime-switching directamente a tasas de interés (no a acciones), el precedente académico más cercano a lo que pide específicamente la sección 4 del programa.
- **Bridgewater Associates, marco "All Weather" / cuadrantes crecimiento-inflación** — ampliamente documentado públicamente por la propia firma (no es un paper académico revisado por pares, es la fuente más citada en la industria para la matriz de 4 cuadrantes que el programa reproduce en su sección 5, puntos 1-4). Se declara como origen de industria, no como evidencia académica con el mismo estándar que Hamilton o Ang & Bekaert.
- **No se investigó a fondo** literatura específica sobre: expectativas de inflación y rendimiento de activos, estudios de la Fed sobre sorpresas de política monetaria ("Fed surprises", ej. la literatura de "monetary policy shocks" de Nakamura & Steinsson es real y relevante pero no se confirmó en esta pasada) — declarado como pendiente, no resuelto aquí.

## 4. La matriz de 10 regímenes: evaluación honesta de potencia estadística

Con la cobertura real confirmada en la sección 2 (CPI/UNEMP/INDPRO desde 1919-1948, FEDFUNDS desde 1954), **sí hay, en principio, muchos ciclos económicos independientes disponibles** para clasificar por separado crecimiento e inflación — más de una docena de recesiones NBER, la estanflación de los 70s-80s, el ciclo 2008-2009, 2020, y varios ciclos de subida/bajada de tasas.

**El riesgo real no es la falta de historia en general — es la intersección de 4+ dimensiones a la vez** (nivel + dirección + velocidad + sorpresa de política monetaria, cruzado con 10 categorías de crecimiento-inflación): cada dimensión adicional reduce el número de observaciones independientes por celda. Con liquidez acotada a ~24 años (desde 2002, por `WALCL`), cualquier régimen que la incluya como variable obligatoria queda limitado a esa ventana, dentro de la cual hay realmente pocos ciclos completos de "liquidez expandiéndose vs. contrayéndose" (QE 2008-2014, taper 2017-2019, QE 2020-2021, QT 2022-2023 — del orden de 3-4 ciclos, no docenas). **Esto es exactamente el mismo tipo de riesgo que ya se materializó en ADR 0033** (sobreajuste con pocas observaciones) — el pre-registro de EXP-013 debe fijar, antes de ver resultados, un mínimo de observaciones independientes por celda de la matriz de régimen, y debe estar preparado para que varias de las 10 categorías del programa original quedsn sin suficientes observaciones para ser evaluables con rigor — eso sería un resultado honesto (`INCONCLUSIVE` para esas celdas), no un fallo del diagnóstico.

## 5. Riesgos metodológicos

- **Sobreajuste del clasificador de régimen** (el riesgo más importante, ya materializado dos veces en este laboratorio — ver sección 1). Mitigación mínima no negociable: fijar el número de parámetros/umbrales del clasificador y el mínimo de observaciones independientes por régimen ANTES de ver cómo le va a cada uno, igual disciplina que el resto del programa.
- **Look-ahead en vintages**: ya resuelto estructuralmente por la infraestructura existente (`prl.data.macro_vintage`) para las series point-in-time — el riesgo real está en NO reutilizarla por accidente y usar el valor revisado de hoy como si se hubiera conocido en su momento.
- **Confundir reducir exposición al mercado con identificar régimen** (sección 12 del programa, bien señalada por el propio usuario) — un modelo que simplemente "está en efectivo más seguido" puede parecer mejor en Sharpe/drawdown sin haber identificado nada real sobre el régimen. Necesita un control explícito (comparar contra una reducción de exposición aleatoria del mismo tamaño, no solo contra 100% invertido).
- **Comparar motores de distinta naturaleza de capital** (ETFs de acciones/bonos vs. futuros de EXP-012, que operan con margen) — la sección 6 del programa pide usar los resultados de EXP-012, pero EXP-012 mide retorno sobre margen, no sobre capital nocional; cualquier comparación directa sin normalizar por esta diferencia sería metodológicamente inválida.

## 6. Recomendación de alcance para una eventual Fase 1 (recomendación, no decisión)

1. **Empezar por el Modelo B (Rate Adaptive), no el C (Macro Adaptive)** — menos variables, menos grados de libertad, más fácil de no repetir el sobreajuste de ADR 0033. El Modelo C se investiga después, solo si B muestra algo real.
2. **Usar solo las series con mayor cobertura e historia ya congelada** (CPI, UNEMP, INDPRO, FEDFUNDS, DGS10/DGS2/T10Y2Y, DFII10, T10YIE) para la primera pasada — dejar M2/WALCL (liquidez, cobertura corta) y México (infraestructura nueva, token pendiente) para una fase posterior, salvo que el usuario decida lo contrario.
3. **Fijar el número de regímenes ANTES de ver resultados**, probablemente menos de 10 en la primera pasada (ej. 4 cuadrantes crecimiento-inflación, sin cruzar con velocidad/sorpresa todavía) — expandir solo si hay evidencia real que lo justifique.
4. **Universo inicial**: VOO, QQQ, BND, GLD (los 4 con cobertura más larga y ya 3 de 4 en catálogo) antes que VT/VWO (emergentes/mundo, menos historia, más ruido cambiario).

## 7. Qué NO se hizo en este diagnóstico (declarado, no en silencio)

No se escribió código de clasificación de régimen ni de los Modelos A/B/C. No se completó el registro de token de Banxico/INEGI (no se pidió autorización para crear cuentas externas). No se confirmó si `FRED_API_KEY` sigue vigente. No se modificó ningún otro experimento, ADR ni motor de producción. No se hizo revisión bibliográfica exhaustiva (declarado en sección 3). La verificación de ETFs/FRED fue puntual (handful de llamadas reales), no una descarga completa de ningún dataset nuevo.

## 8. Preguntas abiertas para el usuario antes de pre-registrar

1. **¿Empezamos con el Modelo B (solo tasas, recomendado) o directo con el C (macro completo)?**
2. **¿Incluimos México desde la Fase 1** (requiere completar el registro gratuito de token en Banxico/INEGI, no confirmado todavía) **o lo dejamos para una fase posterior**, dado que ninguna serie mexicana existe hoy y el programa original no explica por qué tasas de México influirían en activos denominados en dólares (el propio programa pide no asumir esto y comprobarlo)?
3. **¿Aceptamos que varias de las 10 categorías de régimen probablemente queden `INCONCLUSIVE` por falta de observaciones independientes** (sección 4), o preferimos fijar menos categorías desde el inicio para tener más potencia estadística por celda?
4. **¿Refrescamos `LEADING` (USSLIND)** — el snapshot local termina en 2020-02, no confirmado si la serie real sigue publicándose — **antes de decidir si se usa como variable de "crecimiento adelantado"?**
