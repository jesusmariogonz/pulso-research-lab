# EXP-018 — Ideas de la comunidad de AI trading (propuesta cruda, 5 sub-ideas)

**Estado: PROPUESTA — registrada el 2026-12-21, sin auditar.** Este texto
es la propuesta original tal como la trajo el usuario; **no se
reescribe**. El análisis de duplicación al final de este documento es
una nota agregada, no parte de la propuesta original.

**Nombre/número:** la propuesta original nombra 5 sub-experimentos como
"EXP-006" a "EXP-010", pero esos IDs ya están asignados en este repo
(Strategy DNA, eToro Pilot Ejecución, Portfolio Architecture,
Institutional Strategies Lab, Dividend Compounding Engine). Siguiendo
la misma regla fija del laboratorio aplicada antes en
`experiments/EXP-006-strategy-dna/PROPUESTA.md` (no fijar el número de
antemano, usar el siguiente disponible en el repo), esto se guarda como
**EXP-018** — el siguiente libre al momento de registrarlo. Si para
cuando se decida auditar/ejecutar alguna sub-idea ya existe un EXP-018
distinto, renumerar al siguiente libre en ese momento.

Nota de alcance: la propuesta trae **5 ideas distintas** empaquetadas en
un solo documento, no un experimento único. Si se decide avanzar, cada
una necesitaría su propio AUDITORIA.md/PREREGISTRATION.md por separado
— este archivo es el registro de entrada común, no un preregistro.

---

## Texto original de la propuesta

Encontré algo interesante: hay una comunidad bastante activa de
personas que están construyendo sistemas de trading con IA, algunos con
cuentas reales, otros con paper trading y otros publicando sus
algoritmos en GitHub.

Hay una diferencia importante respecto a lo que hemos venido
desarrollando en jgonzalez.app: muchos no están utilizando la IA para
predecir directamente si una acción va a subir o bajar. La utilizan
para descubrir oportunidades, detectar cambios de comportamiento,
clasificar eventos y decidir cuándo entrar o salir.

Creo que vale la pena investigar estas metodologías porque podemos
encontrar hipótesis nuevas sin volver a construir otro motor de
momentum o de Reverse Winners.

### 1. Estrategias reales que encontré

**A. AI para detectar relaciones entre empresas y eventos**

Caso: ScaleAlpha — Quantamental Investing (experiencia publicada en
Reddit).

El desarrollador combina experiencia de trading con un sistema de IA
que:

- Escanea más de 7,000 acciones estadounidenses.
- Lee noticias, reportes financieros, publicaciones y movimientos
  inusuales.
- Identifica eventos que afectan a determinadas empresas.
- Construye relaciones entre empresas y acontecimientos.
- Busca acciones que comienzan a moverse conjuntamente.
- Detecta cuándo una temática está naciendo, ganando fuerza o
  agotándose.

Su señal particular es el incremento de correlación entre empresas
relacionadas con un mismo evento.

Resultados que reporta (cifras declaradas por el autor, sin auditoría
independiente):

| Métrica | Resultado |
| --- | --- |
| Rendimiento desde julio 2025 | +29.1% |
| Drawdown máximo | 7.7% |
| Sharpe | 1.7 |
| Periodo reportado | 15 meses |

Qué podríamos investigar: construir un motor de detección de contagio
de noticias y movimientos entre empresas. Ejemplo: una empresa anuncia
una inversión importante en infraestructura de IA; el sistema
identifica proveedores, fabricantes, competidores y empresas
relacionadas, y busca cuál todavía no ha incorporado completamente esa
información en su precio. Esto sería distinto al momentum tradicional.

**B. Machine Learning que predice distintos horizontes**

Caso: Paper Trader AI (repositorio completo en GitHub). Mantiene tres
portafolios independientes con el mismo universo de acciones del S&P
500. Resultados publicados al 18 de diciembre de 2026, paper trading,
capital inicial de USD 10,000 por estrategia (resultados reportados por
el proyecto, no rendimientos de una cuenta real):

| Motor | Método |
| --- | --- |
| Momentum | Retorno de 12 meses excluyendo el último mes |
| XGBoost | Predicción a 1, 5 y 20 días |
| LSTM | Redes neuronales que procesan secuencias de 60 días |

Lo interesante es que XGBoost utiliza diferentes horizontes de
predicción y clasifica las acciones por deciles.

Hipótesis propuesta: en lugar de preguntarnos si una acción va a subir,
podemos entrenar un modelo para estimar probabilidad de superar al SPY
en 1/5/20 días, y retorno esperado ajustado por volatilidad — para
seleccionar acciones según probabilidad de rendimiento superior, no
solo por comportamiento pasado.

**C. Trading de opciones aprovechando el bid-ask spread**

Caso: Colossian (experiencia en r/ai_trading). Bot que opera opciones
individuales intentando capturar pequeñas diferencias entre precios de
compra y venta, analizando qué acciones/contratos presentan mejores
condiciones de ejecución:

| Selección de opciones | Operaciones | Ganancia media por operación |
| --- | --- | --- |
| ITM | 1,188 | USD 1.05 |
| 0–5% OTM | 1,276 | USD 1.39 |
| Más de 5% OTM | 2,908 | USD 2.35 |

Reporta más de USD 14,800 de ganancias realizadas en ocho cuentas
durante aproximadamente un mes. Advertencias importantes: solo nueve
días de datos detallados, exposición a selección adversa, riesgos de
liquidez, resultados todavía experimentales.

La parte rescatable no es replicar las opciones directamente, sino su
metodología: el algoritmo descubre qué características de los
instrumentos generan mejores resultados y hace pruebas A/B antes de
cambiar la estrategia. Podría aplicarse a acciones convencionales.

**D. IA como analista y gestor de decisiones**

Caso: trader que utiliza agentes de IA (metodología de ScaleAlpha). El
autor usa IA para procesar información, identificar oportunidades,
preparar planes de trading y proponer posiciones, conservando límites
de riesgo y autorización humana. Observación importante: un LLM no debe
conectarse directamente a una cuenta de inversión y tomar decisiones
sin validaciones; también advierte que los modelos pueden memorizar
información histórica y producir backtests engañosos.

### 2. Otras recetas encontradas en comunidades de traders

| Proyecto | Qué hace |
| --- | --- |
| AI Crypto Bot | Combina EMA 20/50, ADX, VWAP, RSI y ATR en múltiples temporalidades |
| Momentum Scanner | Escanea 12,000 acciones, combina fundamentales, sentimiento, analistas y señales técnicas |
| AI Swing Trading Agent | Busca episodic pivots, momentum, reversión y recuperación |
| Public Portfolio Challenge | Cuatro agentes compiten con un portafolio real documentado |
| Latent Conviction | Trader que explica el uso de más de 30 agentes para administrar estrategias automatizadas |

Nota del usuario: los resultados publicados por particulares son
afirmaciones de sus autores, no necesariamente rendimientos auditados;
los proyectos de paper trading tampoco equivalen a operar dinero real.

### 3. Las cinco sub-ideas propuestas (numeración original del usuario — ver nota de renumeración arriba)

**"EXP-006" · Event Intelligence** (prioridad alta según el usuario) —
IA que detecta eventos corporativos, construye grafos de relaciones y
encuentra empresas relacionadas que todavía no reflejan el impacto del
evento. Hipótesis: existe una ventana de oportunidad entre el primer
movimiento de una empresa y la reacción de sus compañías relacionadas.

**"EXP-007" · Alpha Decay Predictor** (prioridad alta según el usuario)
— modelo ML que estime cuándo una acción está perdiendo su capacidad de
seguir subiendo. Variables: velocidad de crecimiento del precio,
desaceleración del momentum, distancia respecto a VWAP, volumen
comprador/vendedor, ATR y volatilidad, extensión respecto a medias
móviles. Hipótesis: el mejor momento para vender no es un porcentaje
fijo de ganancia, sino cuando aumenta la probabilidad de reversión.

**"EXP-008" · Cross-Asset Lead-Lag** (prioridad alta según el usuario)
— identificar qué activos anticipan movimientos de otros: semis→
fabricantes relacionados, bonos/tasas→rotaciones sectoriales, Bitcoin→
acciones cripto-relacionadas, ETFs sectoriales→acciones individuales.
Hipótesis: ciertos activos incorporan información antes que otros.

**"EXP-009" · Earnings Surprise Drift** — detectar acciones con
resultados superiores a expectativas cuyo precio sigue reaccionando
días/semanas después. IA para comparar resultados reales vs.
estimaciones, guidance vs. expectativas, cambios en estimaciones de
analistas, reacción inicial del precio, volumen posterior al anuncio.
Hipótesis: el mercado no incorpora inmediatamente toda la información
de los resultados financieros.

**"EXP-010" · Adaptive Strategy Selector** — en lugar de una estrategia
única, un modelo que determine qué estrategia tiene mejores condiciones
para funcionar en el mercado actual (momentum en alcista, mean
reversion en lateral, volatilidad controlada en mercado volátil,
recuperación de castigadas en mercado en recuperación). Hipótesis: el
rendimiento puede mejorar seleccionando dinámicamente el motor adecuado
según el régimen de mercado.

### 4. Cómo comprobar que realmente se encontró algo (protocolo propuesto por el usuario)

No confiar en un backtest que muestre 100% de rendimiento anual.
Protocolo común para todos los experimentos: definir hipótesis antes de
probar; separar datos de entrenamiento y validación; incorporar
comisiones, spread y slippage; aplicar walk-forward testing; registrar
señales diariamente sin modificar retroactivamente las reglas; comparar
contra SPY y buy-and-hold; medir CAGR, Sharpe, Sortino, drawdown y
expectancy; mantener paper trading hasta demostrar consistencia fuera
de muestra; pruebas A/B de variantes; controlar el problema de probar
cientos de estrategias hasta encontrar una ganadora por casualidad.

### 5. Conclusión del usuario

Cambiar la pregunta de investigación: no solo "¿qué acciones tienen
mayor probabilidad de subir?" / "¿qué acciones castigadas pueden
recuperarse?" / "¿cuándo debemos salir para conservar ganancias?", sino
agregar: ¿qué información todavía no ha sido incorporada al precio?
¿qué activo anticipa el movimiento de otro? ¿cómo sabemos que una
estrategia está perdiendo su ventaja antes de que acumule pérdidas?

Apuesta del usuario: primero "EXP-006" (Event Intelligence), luego
"EXP-007" (Alpha Decay Predictor). Aclaración explícita del usuario: no
está diciendo que sean rentables todavía — son hipótesis diferentes,
con mecanismos económicos por investigar y validar; no son
recomendaciones para operar capital real.

---

## Nota de auditoría preliminar (duplicación) — agregada al registrar, no parte de la propuesta

Antes de auditar cualquiera de las 5 sub-ideas en serio, se revisó
contra los experimentos ya existentes en este repo:

1. **Event Intelligence** — no hay experimento existente sobre grafos
   de relaciones empresa-evento. **Mecanismo nuevo.** Comparte, eso sí,
   el mismo bloqueo de datos que EXP-016 ya documentó sin resolver:
   requiere una fuente de noticias históricas *point-in-time* gratis,
   que no se ha encontrado en este laboratorio.
2. **Alpha Decay Predictor** — **se solapa fuertemente con
   EXP-015-dynamic-profit-taking-engine**, que ya corrió 15 variantes
   de salida (incluida una explícita de "agotamiento de momentum") y
   terminó `REJECTED` (DSR máximo 0.467, umbral 0.80, ninguna variante
   lo superó en ningún bucket). Antes de construir esto como
   experimento nuevo habría que decidir explícitamente si es
   genuinamente distinto de lo ya rechazado o si es la misma pregunta
   con otro nombre.
3. **Cross-Asset Lead-Lag** — no lo cubre EXP-013 (régimen macro/tasas
   → exposición) ni EXP-012 (momentum en futuros). **Mecanismo
   nuevo.**
4. **Earnings Surprise Drift (PEAD)** — ningún experimento existente lo
   cubre. **Mecanismo nuevo**, con el mismo riesgo de fuente de datos
   que (1): requiere estimaciones de analistas + resultados reales +
   fecha de publicación histórica, gratis.
5. **Adaptive Strategy Selector** — **se solapa directamente con la
   pregunta central ya registrada de EXP-013**
   (interest-rate-macro-regime-engine: "si los regímenes de tasas/macro
   permiten adaptar dinámicamente la exposición de las estrategias
   existentes"), que sigue `LOCKED` y aún no se ha corrido. La
   propuesta nueva habla de un régimen más amplio (alcista/lateral/
   volátil/recuperación, técnico) en vez de solo macro/tasas — hay
   margen para una variante distinta, pero sería una decisión explícita
   sobre EXP-013, no un experimento nuevo por separado sin más.

**Candidatas sin solapamiento conocido para una auditoría real, si el
usuario decide avanzar:** Event Intelligence, Cross-Asset Lead-Lag,
Earnings Surprise Drift — las tres comparten el mismo riesgo de
viabilidad de datos (point-in-time, gratis) que habría que resolver
primero, igual que se hizo con borrow fee en EXP-017.

**No se recomienda auditar como experimentos nuevos sin una decisión
explícita del usuario:** Alpha Decay Predictor (ya rechazado en
esencia vía EXP-015) y Adaptive Strategy Selector (ya es la pregunta
central de EXP-013, todavía sin correr).
