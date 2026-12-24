# Project Alpha Hunter — Thread B: Open Source Asset Pricing (deep dive)

Fuentes consultadas directamente (fetch real, no memoria):
- Portal: https://www.openassetpricing.com/
- Página de datos: https://www.openassetpricing.com/data/
- Repositorio de código: https://github.com/OpenSourceAP/CrossSection

Paper de referencia del proyecto: Chen, Andrew Y., y Tom Zimmermann. "Open Source
Cross-Sectional Asset Pricing." *Critical Finance Review*, 2022 (el propio sitio
pide citar este paper; una página secundaria del repo lo fecha en 2020 — hay una
inconsistencia menor entre "About" del repo y la cita del sitio que no se pudo
resolver sin leer el paper mismo).

---

## 1. Qué es, en una frase

Un dataset y código público que replica ~212 "predictores" (señales
cross-sectionales de retorno esperado) documentados en papers académicos de
asset pricing, junto con los retornos de portafolio que cada señal genera —
pensado explícitamente para que terceros puedan auditar qué tan bien se
replica cada anomalía publicada, no para servir señales de trading listas
para producción.

## 2. Qué contiene exactamente (verificado vía fetch)

- **212 predictores/señales** en el release de octubre 2026 (número confirmado
  en la página de datos; no se confirmó la composición exacta por categoría
  desde esa página — ver sección 4).
- **Portafolios** de retorno construidos a partir de cada señal (conteo exacto
  no confirmado en el fetch de la página de datos).
- **Formato de archivo:** Parquet (releases recientes); releases anteriores
  usaban CSV comprimido en zip.
- **Cobertura temporal:** la mayoría de los datos corre hasta diciembre 2025;
  los predictores basados en volatilidad implícita de OptionMetrics terminan
  en diciembre 2022 (su fuente de datos dejó de actualizarse para el proyecto);
  algunas otras señales terminan antes por la misma razón (fuente discontinuada).
  **No se confirmó la fecha de inicio** de la cobertura histórica desde la
  página de datos.
- **Acceso:** tres canales oficiales — dataset en Hugging Face, paquete Python
  `openassetpricing` (autor: Peng Li), paquete R `OpenSourceAP.DownloadR`.
- **Documentación:** páginas de Data, Code, FAQ, y un "Signal Browser" para
  explorar señal por señal (no se navegó señal por señal en este fetch).

## 3. Estructura temporal de los datos — limitación crítica, confirmada

**Esto es un hallazgo central de esta investigación, no una suposición:**

- El repositorio de GitHub confirma que la base es **mensual** (`CRSP v2 (CIZ)
  monthly data`), con un soporte **opcional de datos diarios** si se activa
  `run$daily = TRUE` (viene activado por defecto según el README leído, pero
  es configurable — `run$daily = FALSE` lo desactiva).
- **Los predictores (características fundamentales/contables/de mercado como
  book-to-market, profitability, investment, etc.) se actualizan a frecuencia
  MENSUAL.** Esto es consistente con cómo se construyen la mayoría de las
  anomalías académicas de la literatura (rebalanceo mensual de portafolios
  por decil/quintil).
- **NO se debe asumir que esto se traduce directamente en una señal diaria de
  trading.** Dos razones concretas, confirmadas por lo que el repo documenta:
  1. Muchos predictores dependen de datos contables (Compustat-like) que se
     publican trimestral o anualmente y se "congelan" con rezago (point-in-time)
     dentro del mes — intentar generar una señal diaria a partir de un dato que
     solo cambia una vez por trimestre produce, en el mejor caso, una señal con
     el mismo valor repetido ~60-90 días seguidos (no hay información nueva
     diaria real), y en el peor caso, filtración de look-ahead si no se
     respeta el rezago de publicación correcto.
  2. Los retornos de portafolio que el propio proyecto calcula para validar
     cada señal son retornos de REBALANCEO MENSUAL — usarlos para calibrar
     o validar una estrategia que opera con frecuencia diaria/intradía
     (como varios experimentos de este lab, ej. EXP-011) sería comparar
     manzanas con peras: el dataset mide el desempeño de una estrategia que
     rota posiciones una vez al mes, no el desempeño de usar la señal como
     input continuo de un modelo intradía.
- Lo único que el repositorio documenta como nativamente diario son los
  **retornos de los portafolios** (para calcular métricas de riesgo con más
  granularidad), no la actualización de la mayoría de los predictores
  subyacentes.

**Conclusión práctica para el lab:** OpenAP es una fuente excelente para
testear hipótesis de momentum/quality/value/profitability a frecuencia
MENSUAL (igual que la mayoría de la literatura que las originó), y es la
fuente equivocada si el objetivo es alimentar un motor de decisión diario o
intradía sin reprocesar las señales — usarlo así sin ese trabajo adicional
sería repetir, en otra forma, la sobreoptimización/mala especificación de
frecuencia que ya le costó caro a experimentos como EXP-011 (intraday).

## 4. Categorías de predictores relevantes (momentum/quality/value/profitability/investment/low-vol/residual-momentum/mispricing composites)

**Limitación honesta:** el fetch de la página de datos de openassetpricing.com
y del README de GitHub NO devolvió una lista categorizada de las 212 señales
por familia (momentum, quality, value, etc.) — el repositorio solo nombra
explícitamente, en el README visible desde el fetch, un puñado de ejemplos:

- Construidos directamente de CRSP: `Price`, `Size`, `STreversal` (reversión
  de corto plazo — relevante al tema 12 del encargo académico, ver
  `ACADEMIC_PAPERS.md`).
- Basados en OptionMetrics (7 señales nombradas explícitamente):
  `CPVolSpread`, `dCPVolSpread`, `dVolCall`, `dVolPut`, `skew1`, `SmileSlope`,
  `RIVolSpread` — todas relacionadas con estructura de volatilidad implícita
  de opciones (relevante al tema 9 del encargo, VRP, pero a nivel
  cross-sectional de acciones individuales, no de timing del índice).

Para el resto de las 212 señales (incluyendo las categorías explícitas que
pidió el encargo: momentum, quality, value, profitability, investment,
low-volatility, residual-momentum, mispricing composites) **se necesitaría
abrir `SignalDoc.csv` o navegar el "Signal Browser" del sitio directamente
— no se hizo en esta sesión porque el fetch de texto no ejecuta ese
recurso interactivo.** Esto es una tarea pendiente concreta, no un vacío
de esfuerzo: es la siguiente acción recomendada antes de diseñar cualquier
experimento sobre OpenAP.

**Lo que sí se pudo verificar y cruzar con papers reales de este survey:**
- **Residual momentum:** el mecanismo exacto de Blitz, Huij & Martens (2011)
  — ver AP-21 en `ACADEMIC_PAPERS.md` — es parte de la literatura que
  proyectos como OpenAP buscan replicar; no se confirmó si OpenAP incluye
  una señal con ese nombre exacto, pero la metodología (momentum de
  retornos residuales a un modelo factorial) es reproducible de forma
  independiente con datos de Ken French (gratis) sin depender de OpenAP.
- **Mispricing composites:** el trabajo de Stambaugh & Yuan (2017, AP-22) es
  el origen académico de esta categoría (agregación de 11 anomalías en 2
  factores de mispricing); de nuevo, no se confirmó si OpenAP etiqueta una
  señal específica como "mispricing composite" sin revisar `SignalDoc.csv`.

## 5. Qué requeriría reproducir sus resultados publicados (honesto, basado en el README)

Confirmado directamente desde el fetch del repositorio:

1. **Credenciales de pago/institucionales:** WRDS (Wharton Research Data
   Services) para CRSP y partes de OptionMetrics — **esta es la misma barrera
   de costo que el audit del lab ya documentó para EXP-009 STR-005** (datos
   fundamentales point-in-time: EODHD $99.99/mes, Norgate+Tiingo ~$930/año,
   Sharadar $29/mes, todas declinadas anteriormente). WRDS institucional es
   típicamente más caro y restringido a afiliación universitaria/corporativa
   que esas alternativas ya evaluadas y descartadas por el lab.
2. **FRED API key:** gratis, sin barrera relevante.
3. **Acceso a Google Drive** para 7 señales de OptionMetrics de un release
   2023 específico (login único, no recurrente).
4. **Cómputo:** el README reporta ~3.6 horas en un Mac con 3 workers para
   reconstruir el release 2026.10 completo desde cero — no es prohibitivo,
   pero no es trivial tampoco (requiere orquestar Python + R en secuencia:
   `Signals/pyCode/master.py` primero, luego `Portfolios/Code/master.R`).
5. **Atajo documentado:** existe un script `crsp_only.py` que construye
   solamente `Price`, `Size`, y `STreversal` sin necesitar OptionMetrics ni
   el resto del pipeline — vía CRSP únicamente. **Sigue requiriendo acceso a
   CRSP (WRDS)**, por lo que no resuelve la barrera de costo/acceso
   institucional, solo reduce el cómputo necesario.

**Conclusión:** reproducir el dataset COMPLETO desde cero requiere acceso de
pago/institucional (WRDS) que el lab ya decidió no comprar para un problema
análogo (EXP-009 STR-005). La alternativa más realista para este lab NO es
reconstruir el pipeline, sino **consumir el dataset ya construido** vía
Hugging Face / `openassetpricing` (Python) / `OpenSourceAP.DownloadR` (R) —
eso evita la necesidad de WRDS, a cambio de quedar atado a la frecuencia,
cobertura y fecha de corte (diciembre 2025 para la mayoría de series) que el
proyecto ya publicó, sin poder extender la serie más allá de esa fecha sin
WRDS propio.

## 6. ¿Sigue vigente lo que hay en OpenAP hoy? — Decaimiento post-publicación

Esta pregunta es inseparable del hallazgo del tema 18 del encargo (ver
`ACADEMIC_PAPERS.md`, AP-18/AP-19/AP-20):

- **McLean & Pontiff (2016, Journal of Finance)** — AP-18 — estudiaron 97
  variables de predictibilidad y encontraron que los retornos de
  predictibilidad caen ~26% out-of-sample y ~58% post-publicación, con un
  límite inferior del efecto de publicación puro de ~32%. **No desaparecen
  del todo, pero se reducen sustancialmente.**
- **Chen & Velikov (FEDS 2018/2020)** — AP-20 — con un enfoque distinto
  (corrección por sesgo de publicación más que comparación in/out-of-sample),
  reportan un "haircut" más moderado (~12% en la versión 2018) y, más
  importante para este survey, encuentran que **gran parte de la dispersión
  de retornos ENTRE anomalías publicadas es simplemente suerte (ruido
  estadístico)**, no diferencia real de calidad.
- **Jensen, Kelly & Pedersen (2021/2023, Journal of Finance)** — AP-19 — con
  un dataset de 153 factores en 93 países y un modelo bayesiano, argumentan
  que la mayoría de los factores SÍ se replican y funcionan fuera de EE.UU.
  — una visión menos pesimista que McLean-Pontiff, pero con desacuerdo
  metodológico activo documentado (crítica de Andrew Gelman sobre si 82-85%
  de tasa de réplica es creíble para un campo observacional).

**Síntesis para este lab:** la literatura de decaimiento post-publicación NO
dice "las anomalías de OpenAP ya no sirven" ni "siguen funcionando igual que
en el paper original" — dice que hay que esperar una reducción sustancial
(orden de magnitud 30-60% según el estudio) sobre las cifras originales, y
que comparar 212 señales entre sí para elegir "la mejor" corre el riesgo
real, documentado por Chen & Velikov, de estar seleccionando ruido
post-publicación en vez de señal genuina. Cualquier experimento que nazca de
OpenAP debe fijar el umbral de validación (DSR, placebo, bootstrap) ANTES
de mirar qué señal "ganó" en el backtest — exactamente la disciplina que
este lab ya aplica en EXP-003 a EXP-022.

## 7. Recurso complementario descubierto durante la investigación: dataset JKP

El paper de Jensen, Kelly & Pedersen (AP-19) tiene su propio dataset público
— mencionado como "jkpfactors.com" y el repositorio GitHub
`bkelly-lab/ReplicationCrisis` (según lo reportado en la búsqueda; **no se
hizo fetch directo de esas dos URLs en esta sesión, por lo que su contenido
exacto no está verificado al mismo nivel que openassetpricing.com** — queda
como pista para la siguiente sesión de investigación, no como hallazgo
cerrado). Si se confirma, sería una fuente alternativa/complementaria a
OpenAP con cobertura internacional (93 países) que OpenAP, centrado en
EE.UU./CRSP, no ofrece.

## 8. Recomendación concreta de próximo paso (sin implementar nada)

1. Abrir `SignalDoc.csv` del repositorio (o el Signal Browser del sitio) en
   una sesión dedicada para construir la lista real de las 212 señales por
   categoría — esto es prerequisito antes de poder decir con autoridad
   cuáles de momentum/quality/value/profitability/investment/low-vol/
   residual-momentum/mispricing composite están disponibles.
2. Evaluar el dataset ya construido (Hugging Face / paquete `openassetpricing`
   en Python) en frecuencia MENSUAL — no intentar forzarlo a una señal diaria
   sin trabajo adicional explícito de point-in-time.
3. Verificar directamente jkpfactors.com y el repo `bkelly-lab/ReplicationCrisis`
   como fuente complementaria de 93 países antes de comprometerse solo a
   OpenAP (EE.UU.).
4. Cualquier experimento candidato que nazca de esto debe fijar su umbral
   de DSR/placebo/bootstrap ANTES de mirar qué predictor "gana" en backtest,
   dado el riesgo de selección de ruido documentado en AP-20.
