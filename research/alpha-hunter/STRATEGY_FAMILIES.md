# Project Alpha Hunter — Thread F: Deep-dive de 8 familias de estrategia

Síntesis enfocada (no exhaustiva — la literatura académica amplia la
cubre el Thread A por separado). Para cada familia: citación(es)
fundacional(es) verificada(s) vía búsqueda web real el 2026-12-24,
racional económico real, qué infraestructura/datos requeriría, y una
evaluación honesta de viabilidad para un inversor individual (no un
fondo). No se inventó ningún paper, autor ni resultado. Donde una
cifra proviene de un resumen/snippet y no del PDF completo, se marca.

---

## 01 — Statistical Arbitrage (pairs / cointegración / Kalman / Johansen)

**Citación fundacional — VERIFICADA:**
Gatev, E.; Goetzmann, W.; Rouwenhorst, K. G. — *"Pairs Trading:
Performance of a Relative-Value Arbitrage Rule"*, Review of Financial
Studies, 2006, vol. 19(3), pp. 797–827. Versión NBER anterior (1999):
https://nber.org/papers/w7032

**Método real del paper (confirmado):** emparejar acciones por mínima
distancia entre series de precio normalizadas; abrir la operación
cuando el spread se separa más de 2 desviaciones estándar; reponer
pares cada mes. Retorno anualizado reportado de hasta ~11% (versión
publicada) / ~12% (versión NBER, 1962–1997) en carteras
autofinanciadas, con los autores advirtiendo que **parte de esa
ganancia puede deberse a efectos de microestructura de mercado**, no a
una anomalía de valoración pura — dato importante que los propios
autores señalan, no una crítica externa.

**Racional económico:** sustitutos cercanos (misma industria, factores
de riesgo similares) que se desvían temporalmente de su relación
histórica de precios deberían converger; el spread captura un factor
común distinto de las medidas de riesgo convencionales (según el propio
paper).

**Infraestructura/datos necesarios:** precios diarios (o intradía para
variantes más finas) de un universo amplio para formar pares por
sector/industria; capacidad de *short selling* en ambas patas; costos
de *borrow* para la pata corta (este laboratorio ya documentó, en
EXP-004/EXP-017, que no tiene fuente gratuita de *borrow fee* histórico
point-in-time — la misma limitación aplicaría aquí). Para variantes más
sofisticadas (Kalman filter para el *hedge ratio* dinámico, test de
cointegración de Johansen para más de 2 activos) se necesita además
capacidad de *rolling regression*/filtrado de estado, no solo
correlación estática.

**Viabilidad para inversor individual:** **Moderadamente viable**, con
matices. La versión simple (distancia de precios normalizados, sin
apalancamiento agresivo) es replicable con datos diarios gratuitos
(Yahoo/Stooq) y bróker que permita *short* (eToro, la plataforma de
producción de este laboratorio, tiene *short* limitado — habría que
verificar qué universo de acciones admite venta corta). El riesgo real
es el que el propio paper reconoce: comisiones y *borrow fee* reales
pueden comerse buena parte del margen, y los autores mismos dicen que
el efecto puede ser parcialmente de microestructura — es decir, puede
no sobrevivir fuera de una ejecución institucional rápida y barata.
**Esta familia tiene cero experimentos en el laboratorio actual** —
es la oportunidad más clara de "hueco real" en la agenda.

---

## 02 — Market Microstructure (order book imbalance, auctions, adverse selection)

**Citaciones — VERIFICADAS (parcialmente, ver advertencia):**
- Trabajo sobre dinámica de subastas de apertura/cierre en EE.UU.
  (arXiv 1802.01921) — encuentra que el precio de calce indicativo es
  fuertemente mean-reverting y responde de forma distinta a una sola
  orden según sea subasta de apertura o cierre.
- Bogousslavsky, V.; Muravyev, D. — paper (conferencia AEA 2021,
  preliminar) que distingue flujo de orden informado (el precio no
  revierte del todo) de presión de precio no informada (sí revierte) en
  subastas de cierre — **el snippet obtenido es fragmentario; no se
  pudo confirmar título exacto ni año de publicación final — marcar como
  pendiente de verificación directa**.
- Lehalle, C.-A.; Mounjid, O. — paper teórico de control estocástico
  sobre colocación de órdenes límite bajo selección adversa y latencia,
  usando desequilibrio del libro de órdenes como señal (arXiv
  1610.00261).
- Nota técnica (no académica) de NYSE sobre impacto de mercado y *drift*
  de precio en subastas de cierre usando mensajes de *imbalance* reales:
  https://nyse.com/data-insights/closing-auction-immediate-market-impact-price-drift-and-transaction-cost-of-trading

**Racional económico:** el desequilibrio de órdenes visible antes del
calce de una subasta (apertura/cierre) contiene información sobre
presión direccional inminente; operadores con selección adversa menor
(más rápidos, mejor información) pueden anticipar el movimiento de
precio en la fracción de segundo antes del calce.

**Infraestructura/datos necesarios — este es el punto crítico:** datos
de *order book* nivel 2/3 en tiempo real o históricos de alta
granularidad (mensajes de *imbalance* de las subastas, no solo el
precio de cierre), colocación de órdenes con latencia baja, y
usualmente colocation o conexión directa al *exchange* para capturar el
edge antes de que se cierre la subasta. Nada de esto está disponible
de forma gratuita ni es accesible para una cuenta minorista en eToro.

**Viabilidad para inversor individual: NO VIABLE**, y hay que decirlo
sin rodeos. Esta es la familia de HFT/microestructura clásica: el edge
documentado en estos papers existe en la ventana de milisegundos antes
del calce, con información (mensajes de *imbalance* en tiempo real) y
velocidad de ejecución que un inversor individual sin colocation
simplemente no tiene. Incluir esto en el backlog como experimento
ejecutable sería engañoso. Lo único aprovechable para este laboratorio
es la idea conceptual —que el comportamiento de precio *alrededor* del
cierre/apertura puede ser distinto del resto del día—, que de hecho es
precisamente lo que cubre la familia 03 (Overnight Alpha) con datos que
sí son accesibles.

---

## 03 — Overnight Alpha (retorno overnight vs. intradía)

**Citaciones — VERIFICADAS:**
- Lou, D.; Polk, C.; Skouras, S. — *"A Tug of War: Overnight Versus
  Intraday Expected Returns"* — circulado como LSE Financial Markets
  Group Discussion Paper No. 744, marzo 2015.
  https://www.fmg.ac.uk/sites/default/files/publications/DP744.pdf
  Hallazgo central: acciones con retorno overnight relativamente alto en
  el último mes tienden a tener retorno overnight relativamente alto y
  retorno intradía relativamente bajo en el mes siguiente — consistente
  con dos clientelas de inversionistas (los que operan en la apertura
  vs. los que operan en el cierre) empujando en direcciones opuestas.
- Lou, Polk, Skouras — trabajo relacionado sobre la prima de renta
  variable desde una perspectiva de "clientela": encuentran que el
  retorno overnight suavizado del mercado predice negativamente (y con
  fuerza) el retorno close-to-close siguiente, principalmente vía
  reversión intradía — "el día destruye la noche".
- Bogousslavsky, V. — *"The Cross-Section of Intraday and Overnight
  Returns"* (job market paper, 2016) — usando datos intradía de media
  hora, encuentra que las anomalías de *asset pricing* se acumulan
  gradualmente durante el día mientras incurren en retornos negativos
  grandes durante la noche; lo interpreta como *mispricing* en la
  apertura.

**Racional económico:** segmentación de clientelas (institucionales que
tienden a operar más cerca del cierre, minoristas que tienden a operar
más cerca de la apertura) genera patrones predecibles y distintos de
retorno según la ventana horaria exacta.

**Infraestructura/datos necesarios:** precio de cierre y de apertura
diarios por separado (no solo el cierre-a-cierre que usa la mayoría de
backtests de este laboratorio) — esto es **dato gratuito y
estándar** (Yahoo Finance, Stooq, Massive/Polygon ya usados en EXP-011/
012/017 lo traen). No requiere datos intradía de alta frecuencia para
la versión básica del efecto (solo OHLC diario).

**Viabilidad para inversor individual: ALTA.** Es, de las 8 familias,
la más barata de probar con la infraestructura que el laboratorio ya
tiene. El propio registro interno (**EXP-021**, en el audit) ya anota
esta propuesta como "registrada, sin bloqueo de datos, lista para
auditar" — es decir, el propio lab ya había identificado esto como
viable antes de este informe; este hallazgo bibliográfico lo confirma
con literatura real y es la recomendación de prioridad #1 para
desbloquear primero.

---

## 04 — Post-Earnings Announcement Drift (PEAD)

**Citación fundacional — VERIFICADA:**
Bernard, V.; Thomas, J. — *"Post-Earnings-Announcement Drift: Delayed
Price Response or Risk Premium?"*, Journal of Accounting Research,
1989, vol. 27, pp. 1–36.

**Hallazgo y mecanismo (según fuentes secundarias que resumen el
paper):** el mercado subreacciona sistemáticamente a sorpresas de
utilidades, medidas vía SUE (*Standardized Unexpected Earnings*);
ordenando acciones en deciles por SUE se observa deriva de precio en la
misma dirección de la sorpresa durante varios trimestres posteriores
al anuncio.

**Contrapeso honesto encontrado en la misma búsqueda:** Katz, J.;
McCubbins, M.; McMullin, J. — argumentan que el análisis a nivel de
cartera puede generar sesgo de agregación y que la deriva no persiste
una vez que los retornos se desagregan. Otra fuente (Chiu, Kobe
University) señala un declive pronunciado de PEAD en años recientes —
consistente con el patrón general de "anomalías publicadas que se
degradan tras publicarse" (*alpha decay*).

**Infraestructura/datos necesarios:** estimaciones de consenso de
analistas point-in-time (para calcular la sorpresa real al momento del
anuncio, no con el beneficio de *look-ahead*) y fecha exacta de
publicación del resultado. **Esta es exactamente la limitación que el
propio audit ya documenta**: EXP-019 (que es la versión de esta misma
idea ya registrada en el lab) está bloqueado por falta de fuente
gratuita de estimaciones de analistas point-in-time.

**Viabilidad para inversor individual: BAJA, no por capital sino por
datos.** El mecanismo es sólido y de los mejor documentados en toda la
literatura de *finance* (más de 35 años de replicaciones), pero sin
datos de consenso de analistas con fecha real de publicación, cualquier
backtest tiene *look-ahead bias* severo. No recomendamos reabrir esto
como experimento nuevo mientras no se resuelva la fuente de datos — es
el mismo bloqueo que ya cerró EXP-019, confirmado por literatura
externa, no una oportunidad nueva.

---

## 05 — Futures Carry (contango/backwardation/roll yield)

**Citación fundacional — VERIFICADA:**
Koijen, R.; Moskowitz, T.; Pedersen, L. H.; Vrugt, E. — *"Carry"*,
Journal of Financial Economics, 2018, 127(2), 197–225 (working paper
NBER desde 2013: https://www.nber.org/papers/w19325).

**Hallazgos (según abstract/resúmenes de versiones del paper —
advertencia: la cifra de Sharpe varía entre versiones del documento):**
el *carry* (retorno de una posición en futuros si el precio no cambia)
predice retornos tanto en corte transversal como en serie de tiempo, en
acciones globales, bonos de gobierno, commodities, bonos del Tesoro de
EE.UU., crédito y opciones. Una cartera de *carry* diversificada entre
clases de activos reporta un Sharpe de 1.1 en una versión del paper (una
versión anterior reportó 1.4 — **discrepancia entre versiones, no
resuelta, anotarla al citar**). El *carry* del *currency trade* clásico
tiene riesgo de *crash*; la cartera diversificada entre clases de
activos no, según los autores (sesgo cercano a cero, colas más
pequeñas que una exposición pasiva diversificada).

**Racional económico:** el *carry* es observable *ex ante* sin modelo de
pricing (es la diferencia entre el precio spot/sintético y el precio
futuro, o el rendimiento de mantener la posición si nada cambia);
funciona como proxy de la prima de riesgo esperada en la mayoría de
clases de activos.

**Infraestructura/datos necesarios:** curvas de futuros con múltiples
vencimientos (para calcular *roll yield*) en cada clase de activo —
exactamente la misma infraestructura que **EXP-012** (Futures Alpha)
del laboratorio ya identificó como bloqueada ("LOCKED — infraestructura
de datos sin construir"). El audit es explícito: EXP-012 solo cubre
*momentum* en futuros, no *carry* — son mecanismos distintos sobre la
misma clase de activo, y *carry* sigue sin ningún experimento.

**Viabilidad para inversor individual:** **Condicionalmente viable** —
el mecanismo en sí (comprar lo que tiene *roll yield* positivo, vender
lo que lo tiene negativo) no requiere capital institucional ni
velocidad, pero sí requiere acceso a futuros reales con múltiples
vencimientos simultáneos, lo cual eToro (la plataforma de producción de
este lab) probablemente no ofrece de forma nativa para la mayoría de
estas clases de activos — habría que verificar instrumento por
instrumento. Es la misma barrera de infraestructura que ya frenó
EXP-012; no se resuelve con este hallazgo bibliográfico, solo se
confirma que el mecanismo tiene respaldo académico real si algún día se
desbloquea el dato.

---

## 06 — Volatility Risk Premium (implícita vs. realizada)

**Citación fundacional — VERIFICADA:**
Carr, P.; Wu, L. — *"Variance Risk Premiums"*, Review of Financial
Studies, 2009, vol. 22(3), pp. 1311–1341 (versión de trabajo anterior,
2004: https://econwpa.ub.uni-muenchen.de/econ-wp/fin/papers/0409/0409015.pdf).

**Método y hallazgo (según abstract):** construyen tasas de *variance
swap* sintéticas a partir de precios de opciones sobre índices y 35
acciones individuales durante 7 años, y comparan esa tasa con la
varianza realizada; la diferencia es la prima de riesgo de varianza. Los
autores interpretan el signo negativo promedio como el costo que pagan
los compradores de varianza para cubrirse contra subidas de volatilidad
del mercado. Encuentran que la mayor parte de la prima de varianza de
mercado proviene de un factor de riesgo de varianza independiente, no
explicado por otros factores de riesgo conocidos.

**Racional económico:** la volatilidad implícita (derivada de precios de
opciones) sistemáticamente excede la volatilidad realizada subsecuente,
en promedio — compensación por el riesgo de que la volatilidad suba
justo cuando más duele (correlación negativa con el mercado).

**Infraestructura/datos necesarios:** cadenas de opciones (para derivar
IV y construir el *variance swap* sintético) con suficiente
profundidad/liquidez, o en su defecto un índice de volatilidad ya
calculado (VIX y su futuro, VIX9D, etc.) como proxy más simple. La
versión simplificada (vender volatilidad vía ETPs ligados a VIX, p.ej.
estructuras tipo *short VIX futures*) es accesible con datos y bróker
estándar, sin necesitar opciones exóticas.

**Viabilidad para inversor individual:** **Viable en su versión
simplificada, de alto riesgo de cola.** Vender volatilidad sistemática
(ya sea con opciones vendidas cubiertas o productos ligados a VIX) es
replicable por un inversor individual con cuentas de opciones
estándar o ETPs — pero es precisamente la estrategia con el perfil de
riesgo más asimétrico de las 8 familias: ganancias pequeñas y
frecuentes, pérdidas raras y grandes (el "roba céntimos frente a una
apisonadora" clásico de *short vol*). Cualquier experimento aquí
necesitaría, como mínimo, un límite de posición estricto y pruebas de
estrés con los episodios históricos de *volatility spike* (2018 "Volmageddon",
marzo 2020) antes de considerar siquiera un *paper trade*.

---

## 07 — Cross-Asset Momentum (acciones/bonos/commodities/FX/oro/vol)

**Citación fundacional — VERIFICADA (la misma que en el Thread E, AQR):**
Asness, C.; Moskowitz, T.; Pedersen, L. H. — *"Value and Momentum
Everywhere"*, Journal of Finance, 2013, 68(3), 929–985. Cubre acciones
individuales en EE.UU., Reino Unido, Europa continental y Japón,
futuros de índices de acciones, bonos de gobierno, divisas y futuros de
commodities. Hallazgo clave: los retornos de value y momentum
correlacionan más fuerte *entre* clases de activos que las exposiciones
pasivas a esas mismas clases de activos; value y momentum están
negativamente correlacionados entre sí, tanto dentro como entre clases
de activos. Los autores señalan que la fuente de esa estructura de
correlación sigue siendo, en sus propias palabras, una pregunta
abierta ("puzzle") — apuntan a riesgo de liquidez de financiamiento
global como explicación parcial, no completa.

**Solapamiento explícito con el laboratorio (señalado por instrucción
del encargo):** EXP-012 (Futures Alpha) ya cubre momentum en futuros,
pero **solo el mecanismo de momentum**, no el *carry* (familia 05) ni la
combinación cross-asset value+momentum de este paper. No es duplicado,
pero comparte la clase de activo y parte del mecanismo — cualquier
experimento nuevo aquí debe dejar explícito que no repite EXP-012, sino
que lo extiende con la pata de *value* cruzado entre clases de activos.

**Racional económico:** la persistencia de tendencia (momentum) parece
ser un fenómeno robusto a través de clases de activos muy distintas en
su naturaleza económica, lo cual es más consistente con una explicación
de comportamiento/flujos (subreacción, *herding*, restricciones de
financiamiento) que con un único factor de riesgo fundamental
específico de una clase de activo.

**Infraestructura/datos necesarios:** series de retorno de futuros (o
ETFs líquidos como proxy) en las mismas clases de activos: acciones
(vía índices), bonos de gobierno, divisas, commodities. Para la versión
con ETFs esto es accesible con datos gratuitos estándar; para la versión
con futuros reales, la misma barrera de EXP-012.

**Viabilidad para inversor individual:** **Alta en su versión "ETF
proxy"** (momentum cruzado usando ETFs líquidos de cada clase de activo
en vez de futuros) — reutiliza infraestructura y datos que el
laboratorio ya tiene de EXP-002/EXP-009. **Baja en su versión con
futuros reales** por la misma razón que la familia 05.

---

## 08 — ML Anomaly Discovery (gradient boosting / LSTM / transformers / autoencoders / HMM)

**Citación de referencia (ancla del campo, no exhaustiva) —
VERIFICADA:**
Gu, S.; Kelly, B.; Xiu, D. — *"Empirical Asset Pricing via Machine
Learning"* (NBER Working Paper 25398, también publicado en Review of
Financial Studies). https://www.nber.org/papers/w25398.pdf — aplica
métodos de ML (incluyendo *gradient boosting* y redes neuronales) a un
panel amplio de características de acciones, reportando mejoras
sustanciales de R² fuera de muestra y ganancias económicas en
estrategias de cartera construidas sobre esos pronósticos, frente a
métodos lineales tradicionales.

**Trabajo relacionado encontrado (no se pudo verificar con el mismo
nivel de detalle):**
- Feng, G.; Giglio, S.; Xiu, D. — trabajo sobre selección de factores
  (citado por fuentes secundarias como enfocado en "elegir factores");
  **no se accedió al paper original en esta búsqueda — pendiente de
  verificación directa**.
- Wong, J.; Barahona, J. — arXiv 2301.00790, estudia *Gradient Boosting
  Decision Trees* sobre datos tabulares temporales con cambios de
  régimen, usando el dataset de la competencia Numerai (no datos de
  factores de acciones estándar) — reportan mejora de robustez
  (reducción de *drawdown*) en cambios de régimen.
- RSAP-DFM (IJCAI 2024) — propone un método de reconocimiento de
  régimen para un modelo de factores dinámico (enfoque neuronal, no
  *gradient boosting*).

**Honestidad sobre el límite de esta búsqueda:** no se encontró un único
paper que combine selección de factores + detección de régimen +
*gradient boosting* en el mismo marco de Gu-Kelly-Xiu — es una
combinación que, hasta donde esta búsqueda pudo verificar, requeriría
combinar piezas de varios papers distintos, no citar una sola fuente
unificada.

**Racional económico:** los métodos de ML no-lineales pueden capturar
interacciones entre características (p.ej. "momentum funciona distinto
según el nivel de volatilidad") que los modelos lineales clásicos
(regresiones de corte transversal estándar) omiten por construcción.

**Infraestructura/datos necesarios:** panel amplio de características
por acción/activo con suficiente historia para entrenar/validar
(usualmente cientos de características y décadas de datos en los papers
académicos), capacidad de validación *walk-forward* rigurosa para
evitar sobreajuste, y poder de cómputo para *grid search*/entrenamiento
—no trivial pero tampoco exclusivo de un fondo institucional.

**Viabilidad para inversor individual:** **Condicionalmente viable, con
una advertencia explícita del propio laboratorio que hay que respetar.**
El audit (`EXISTING_EXPERIMENT_AUDIT.md`) registra que el uso de ML más
allá de reglas simples fue "explícitamente fuera de alcance v1" en
EXP-011/EXP-013 **por el antecedente de sobreajuste de ADR 0033** — es
decir, este propio laboratorio ya tiene una decisión de arquitectura
documentada en contra de introducir ML sin controles adicionales. Antes
de proponer un EXP-ML nuevo, cualquier diseño tendría que explicar
específicamente qué controles de sobreajuste nuevos resuelven la
preocupación que motivó esa decisión previa (walk-forward anidado,
*purged cross-validation*, DSR con n_trials correctamente contado dado
que ML multiplica el espacio de hiperparámetros) — no basta con repetir
la metodología de DSR/bootstrap ya usada para modelos simples, porque
el espacio de búsqueda de un modelo de ML es órdenes de magnitud mayor
y el propio lab ya sufrió falsos positivos de multiplicidad en
EXP-011-D con reglas mucho más simples que un *gradient boosting*.

---

## Resumen de viabilidad (para la Fase 5/6, no es ranking de rentabilidad)

| # | Familia | Evidencia académica | Infraestructura ya disponible en el lab | Viabilidad individuo |
|---|---|---|---|---|
| 03 | Overnight Alpha | Sólida (Lou-Polk-Skouras, Bogousslavsky) | Sí (OHLC diario, ya usado) | **Alta** |
| 01 | Statistical Arbitrage | Sólida (Gatev-Goetzmann-Rouwenhorst), con advertencia de los propios autores sobre microestructura | Parcial (falta borrow fee histórico) | Moderada |
| 07 | Cross-Asset Momentum (ETF proxy) | Sólida (Asness-Moskowitz-Pedersen) | Sí, vía ETFs (parcial para futuros) | Alta (ETF) / Baja (futuros) |
| 05 | Futures Carry | Sólida (Koijen-Moskowitz-Pedersen-Vrugt) | No (misma barrera que EXP-012) | Condicional a datos de futuros |
| 06 | Volatility Risk Premium | Sólida (Carr-Wu) | Parcial (requiere opciones o VIX ETPs) | Viable pero riesgo de cola alto |
| 08 | ML Anomaly Discovery | Sólida como campo (Gu-Kelly-Xiu), pero combinación específica no verificada como un solo paper | Sí en cómputo, no en control de sobreajuste ya decidido en contra | Condicional, requiere nuevos controles |
| 04 | PEAD | Sólida pero con contrapeso de *alpha decay* documentado | No (mismo bloqueo que EXP-019: sin estimaciones point-in-time) | Baja por datos, no por mecanismo |
| 02 | Market Microstructure | Sólida pero específica de HFT | No, y estructuralmente inalcanzable para un individuo | **No viable** |
