# Project Alpha Hunter — Thread D: Competencias cuantitativas

Verificado 2026-12-24 vía búsqueda web y fetch directo donde fue
posible. **Regla central de este documento:** maximizar una métrica de
competencia (log-loss, correlación rankeada, MAE ponderado) **no es lo
mismo** que generar ganancia real de trading — las métricas de
competencia casi siempre ignoran costos de transacción, restricciones
de capacidad/liquidez e impacto de mercado. Se marca explícitamente
cuándo no se pudo verificar un detalle técnico porque la información
no es pública.

---

## D1 — Jane Street (competencias Kaggle)

Dos competencias identificadas y confirmadas como reales:

1. **Jane Street Market Prediction (2021)**
2. **Jane Street Real-Time Market Data Forecasting (2024)** — mencionada
   por fuentes secundarias, **no se verificó directamente en Kaggle en
   esta sesión** (no se hizo fetch de la página de la competencia
   misma, solo de notas de terceros que la describen).

### Qué se pudo verificar del ganador de 2021

- Se intentó verificar directamente el post de 1er lugar
  (`kaggle.com/.../discussion/224348`, "Yirun's Solution (1st place):
  Training Supervised Autoencoder with MLP"). El fetch solo devolvió
  el **título de la página**, no el contenido completo del post — por
  lo tanto se confirma que el título y el ranking (1er lugar) existen
  tal como lo reportan fuentes secundarias, pero **no se pudo leer el
  detalle técnico completo directamente de la fuente primaria** en
  esta sesión.
- Según fuentes secundarias (blogs que resumen la competencia, no
  verificadas por fetch del original): la solución combinó un
  autoencoder supervisado alimentando un MLP, y un modelo XGBoost;
  se reporta que el modelo de red neuronal solo también habría
  mantenido el primer lugar.
- **Dataset:** features anónimas (no se sabe qué representan — igual
  que Numerai), con una métrica de "utility score" propia de la
  competencia (no es retorno real, ni Sharpe, ni CAGR).
- **Lo que esto NO prueba:** una métrica de utilidad de competencia
  optimizada sobre datos anónimos de Jane Street no es evidencia de
  que la técnica (autoencoder supervisado + MLP) funcione en acciones
  líquidas US con datos de precio/volumen observables — el feature
  engineering ganador es inherentemente específico a las features
  anónimas de Jane Street, que no son reproducibles por este lab.

### Relevancia para este lab

- Jane Street nunca publica su propio desempeño real ni sus
  estrategias de producción — la competencia es un ejercicio de
  reclutamiento/marca, no una ventana a su operación real.
- La técnica genérica (autoencoder supervisado para reducir ruido en
  features tabulares antes de un MLP/GBM) es trasladable como *idea
  metodológica* a cualquier pipeline de ML cross-sectional, pero no es
  una "estrategia" que se pueda copiar — sería, en el mejor caso, un
  insumo para un futuro experimento de ML sobre features propias del
  lab (ninguno corrido aún, confirmado en la auditoría).

## D2 — Optiver (competencias Kaggle)

- **Competencias confirmadas como reales:** "Optiver Realized
  Volatility Prediction" (2021) y "Optiver - Trading at the Close"
  (2023/2024). Ambas existen (hay múltiples repos de estudiantes y
  posts de terceros referenciándolas con el nombre exacto de la
  competencia).
- **Ganador de "Realized Volatility Prediction":** una fuente
  secundaria nombra a un usuario identificado como "nyanp" como top-1,
  pero **esto no se verificó por fetch directo del post ganador** —
  queda como no confirmado por fuente primaria en esta sesión.
- **Ganador de "Trading at the Close":** **no se pudo encontrar el
  post de 1er lugar** pese a varios intentos de búsqueda. Solo se
  encontraron soluciones de rangos medios/bajos (ej. una de 7mo lugar
  mencionada de pasada, una de 91vo lugar, una de 186vo lugar) y la
  página de discusión general de la competencia. **Esto se reporta
  explícitamente como no verificado, no como inexistente** — es
  posible que el post exista y la búsqueda simplemente no lo haya
  indexado bien.
- **Qué describe el dataset (confirmado por una fuente académica
  independiente — un poster de Columbia):** datos de volumen de ~200
  acciones anónimas del NASDAQ en intervalos de 10 segundos durante
  el período de subasta de cierre.
- **Relevancia:** Esta es la competencia más cercana a microstructure
  real (subasta de cierre, libro de órdenes) de las dos de Optiver.
  Es la misma familia (microstructure) que R-C07 (`hftbacktest`) en
  `GITHUB_DISCOVERIES.md` — confirma que hay interés y datos públicos
  de calidad para esta familia, pero el dataset de la competencia es
  propiedad de Optiver/Kaggle y no es necesariamente reutilizable
  fuera de la competencia (licencia de la competencia no verificada
  en esta sesión).

## D3 — Numerai (torneo)

**Verificado directamente en la documentación oficial** (`docs.numer.ai`):

- **Formato:** Numerai da un dataset obfuscado gratis (~1,000 features
  anónimas sobre ~2 millones de filas, según una fuente secundaria no
  oficial — no se confirmó la cifra exacta en la documentación oficial
  misma). La obfuscación es la decisión de diseño central: permite dar
  el dataset gratis sin que nadie pueda mapear una predicción de vuelta
  a una acción específica. **Esto significa que las predicciones del
  torneo no son operables fuera de la plataforma de Numerai** — no hay
  forma de que este lab "replique" una estrategia ganadora de Numerai
  en su propio universo de S&P1500/ETFs, porque nunca se sabe qué
  activo es cada fila.
- **Scoring oficial (confirmado, vigente desde la ronda 1393):**
  `8 × NCORR + 32 × NMMC` sobre 60 días de scoring. NCORR = correlación
  de las predicciones neutralizadas contra el target. NMMC = cuánto
  aporta el modelo al "Meta Model" colectivo de Numerai. Cambio
  planeado para la ronda 1433 (1-ene-2027): `16 × NBMC + 32 × NMMC`.
  Hay métricas informativas adicionales que no afectan el pago (FNC,
  CWMM, CWBM, BMC).
- **Staking:** opcional; es "skin in the game" para que Numerai confíe
  en la calidad de las predicciones; paga/quema NMR según el
  desempeño, sujeto a topes asimétricos. Desde la ronda 1399 hay una
  penalización por "neutral churn" (cuánto cambian las predicciones
  neutralizadas entre envíos) que reduce pagos positivos sin afectar
  el score en sí.
- **Lo que SÍ es útil para este lab:** la arquitectura de "Meta Model"
  + neutralización de features + recompensa por contribución marginal
  (MMC) es un patrón de ensamblado de modelos independientes que
  podría inspirar cómo combinar las múltiples sub-estrategias ya
  existentes del lab (EXP-008, EXP-009) de forma menos ad-hoc — pero
  es una idea de *arquitectura de combinación*, no una fuente de alfa
  nueva en sí misma.
- **Lo que NO es útil:** por el obfuscado total de los datos, ningún
  "qué funciona en Numerai" es transferible a un universo de activos
  conocidos sin re-descubrirlo desde cero.

## D4 — WorldQuant BRAIN

- **Verificado como plataforma real:** BRAIN es la plataforma
  gratuita de investigación de WorldQuant; los "alphas" son fórmulas
  sobre campos de datos (precios, volumen, fundamentales) escritas en
  un lenguaje propio ("Fast Expression"), que la plataforma simula
  para producir pesos diarios por acción.
- **Métricas de evaluación mencionadas en fuentes públicas (no
  oficiales, no verificadas por fetch directo de documentación
  oficial):** Sharpe in-sample, retorno, turnover, "decay" y
  "truncation" como conceptos de evaluación. Un ejemplo de
  terceros mostró un Sharpe in-sample de 2.37 y turnover de 6.97% —
  **esto es un ejemplo ilustrativo de un blog, no una cifra oficial
  verificada de WorldQuant**.
- **Restricción explícita de este encargo respetada:** no se intentó
  acceder a ninguna documentación propietaria/restringida de BRAIN;
  este resumen usa solo lo que apareció en resultados de búsqueda
  pública (sitio de WorldQuant, blogs de terceros).
- **Lo que no se pudo verificar:** los criterios oficiales exactos de
  aprobación/rechazo de un alpha (umbrales específicos de Sharpe,
  turnover, fitness) — una fuente indica que la documentación oficial
  bloquea el acceso automatizado, consistente con no haber podido
  confirmarlo aquí.
- **Relevancia para un inversor individual:** BRAIN está diseñado para
  "consultores" que envían alphas a cambio de potencial compensación
  de WorldQuant — no es una plataforma de trading personal ni un lugar
  para operar capital propio. Su valor para este lab sería puramente
  como *fuente de ideas de expresión de factores* (operadores sobre
  campos de datos), no como fuente de resultados replicables.

## D5 — Kaggle (competencias financieras en general)

- No se hizo un inventario exhaustivo (fuera de alcance razonable para
  esta sesión) — se confirmaron directamente Jane Street (D1) y
  Optiver (D2) como las dos familias de competencias financieras más
  relevantes y documentadas.
- **Patrón general observado y confirmado en ambos casos:** las
  métricas de estas competencias (utility score de Jane Street,
  MAE ponderado de Optiver) **no incorporan costos de transacción,
  impacto de mercado ni restricciones de capacidad** — ganar la
  competencia optimiza una función de pérdida sobre datos anónimos
  o de muy corto plazo (10 segundos en el caso de Optiver), lo cual es
  estructuralmente distinto de "generar CAGR neto superior a SPY
  comprando y manteniendo", que es el problema real de este lab.

## Conclusión honesta del Hilo D

1. **Numerai es la única de las cuatro con documentación oficial
   verificada directamente** (scoring, staking) — y es, al mismo
   tiempo, la menos transferible a este lab por el obfuscado total de
   los datos.
2. **Jane Street y Optiver** tienen competencias reales y confirmadas,
   pero esta sesión **no pudo verificar el detalle técnico completo
   de ninguna solución ganadora por fuente primaria** — solo títulos y
   resúmenes de terceros. Cualquier cifra de "qué técnica ganó" en
   este documento debe tratarse como no confirmada hasta leer el post
   original completo en Kaggle.
3. **WorldQuant BRAIN** se describió solo con información pública,
   respetando la restricción del encargo de no acceder a nada
   propietario — como consecuencia, los detalles de evaluación
   exactos quedan sin verificar.
4. **Ninguna de las cuatro plataformas da evidencia transferible
   directamente** a "superar a SPY comprando y manteniendo" en el
   universo de activos líquidos US de este lab — su valor es, en el
   mejor caso, de inspiración metodológica (ensamblado tipo Meta Model
   de Numerai, autoencoders supervisados de Jane Street, lenguaje de
   expresión de factores de WorldQuant), no de estrategias
   copiables.
