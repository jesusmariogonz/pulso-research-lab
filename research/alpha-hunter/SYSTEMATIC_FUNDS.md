# Project Alpha Hunter — Thread E: Fondos sistemáticos (información pública)

**Alcance y advertencia metodológica.** Todo lo que sigue proviene de
material público (papers, white papers, páginas de "research" de cada
firma, libros publicados por sus fundadores/investigadores). Ningún
elemento de este documento describe el algoritmo propietario real de
ningún fondo — eso no es público y nadie fuera de la firma lo conoce.
Donde el texto dice "reconstrucción" o "hipótesis económica", es una
inferencia nuestra a partir de lo publicado, no una descripción de la
implementación real. Se marca explícitamente cada vez. Todas las URLs
fueron obtenidas vía búsqueda web real el 2026-12-24; no se inventó
ningún enlace, autor ni resultado. Donde la búsqueda solo devolvió
resúmenes/snippets de la fuente primaria (no el PDF completo), se anota.

---

## 1. AQR Capital Management

**Qué publican.** AQR es, de los fondos sistemáticos grandes, el que más
literatura académica revisada por pares produce bajo su propio nombre
(Cliff Asness, Tobias Moskowitz, Lasse Pedersen, entre otros). Desde 2015
AQR amplió el acceso abierto a buena parte de su investigación.

**Publicaciones concretas, reales, verificadas:**
- Asness, C.; Moskowitz, T.; Pedersen, L. H. — *"Value and Momentum
  Everywhere"*, Journal of Finance, 2013, vol. 68(3), pp. 929–985.
  https://www.aqr.com/insights/research/journal-article/value-and-momentum-everywhere
  — versión preliminar NBER (2008):
  https://conference.nber.org/confer/2008/si2008/AP/pedersen.pdf
- Asness, C. — *"The Interaction of Value and Momentum Strategies"*,
  Financial Analysts Journal, 1997, 53(2), 29–36 (citado en la
  bibliografía oficial de AQR: https://www.aqr.com/Insights/Research/Bibliography/Style-Bibliography).
- Asness, C.; Frazzini, A. — *"The Devil in HML's Details"*, Journal of
  Portfolio Management, 2013, 39(4), 49–68 (misma bibliografía).
- Berger, A.; Israel, R.; Moskowitz, T. — *"The Case for Momentum
  Investing"*, AQR white paper, 2009 (listado en la misma bibliografía).
- *"Factor Momentum Everywhere"* — AQR working paper, cubre 65 factores
  característicos a nivel global; reporta un Sharpe anual de ~0.84 para
  una cartera de "momentum de factores" que combina el *timing* de todos
  los factores. https://www.aqr.com/Insights/Research/Working-Paper/Factor-Momentum-Everywhere
- Koijen, R.; Moskowitz, T.; Pedersen, L. H.; Vrugt, E. — *"Carry"*,
  Journal of Financial Economics, 2018, 127(2), 197–225 — AQR es
  coautor/colaborador vía Moskowitz y Pedersen; detalle completo en la
  sección del Research 05 del documento `STRATEGY_FAMILIES.md`.

**Qué se sabe que investigan (categoría pública):** inversión por
factores/estilo (value, momentum, calidad, carry, defensive/low-beta),
combinados long-only y long-short, en múltiples clases de activos.

**Reconstrucción de hipótesis económica (INFERENCIA nuestra, no
declaración de AQR):** la tesis pública consistente en sus papers es que
value, momentum y carry son primas de riesgo/comportamiento persistentes
y correlacionadas entre clases de activos, y que combinarlas (porque
value y momentum están negativamente correlacionados entre sí) reduce
drawdown sin sacrificar retorno esperado. **Lo que AQR NO publica** es
cómo pondera exactamente estos factores en sus fondos reales, qué
universo exacto usa, ni su ejecución — eso es propietario.

---

## 2. Research Affiliates (Rob Arnott)

**Publicaciones concretas, reales, verificadas:**
- Arnott, R.; Hsu, J.; Moore, P. — artículo original sobre indexación
  fundamental, Financial Analysts Journal, 2005 (fecha y hallazgo
  confirmados vía resumen de Research Affiliates/CFA Institute; no se
  pudo obtener el DOI/enlace directo al FAJ en esta búsqueda — **marcar
  como pendiente de verificación directa en el journal**).
- Arnott, R.; Hsu, J.; West, J. — libro *"The Fundamental Index: A Better
  Way to Invest"*, Wiley, 2008.
- Research Affiliates — *"Trifecta: A Fundamental Revolution in
  Indexing"* (enero 2026, según la búsqueda):
  https://originpreprod.researchaffiliates.com/content/dam/ra/publications/pdf/1106-trifecta-a-fundamental-revolution-in-indexing.pdf
  (nota: esta URL es de un entorno "preprod" de Research Affiliates —
  verificar que exista un espejo en el dominio productivo antes de
  citarla en un entregable externo).
- Dato reportado (no verificado por nosotros de forma independiente, es
  una cifra de la propia RA/resumen de Wikipedia): la indexación
  fundamental superó al Russell 1000 en ~1.5%/año en 1988–2022 con
  volatilidad similar.

**Cambio corporativo reciente (relevante para la trazabilidad, no para
la estrategia):** según un resumen de Wikipedia citado en la búsqueda,
la unidad de índices RAFI se habría vendido a TMX Group por US$490M
(cierre en agosto 2026) y el negocio de inversión restante se habría
relanzado como "Syzygy Asset Management". **No pudimos verificar esto
contra una fuente primaria** (comunicado de prensa de RA o TMX) — se
marca explícitamente como no verificado y no debe tratarse como hecho
confirmado.

**Reconstrucción de hipótesis económica (INFERENCIA):** ponderar por
fundamentales (ventas, dividendos, valor en libros, flujo de caja) en
vez de por capitalización de mercado rompe el sesgo de "comprar caro,
vender barato" que, según Arnott, la ponderación por cap introduce
mecánicamente (las acciones sobrevaloradas pesan más). Es, en esencia,
una forma sistemática y transparente de value tilt — no un algoritmo
oculto.

---

## 3. Man Group / Man AHL

**Publicaciones concretas, reales, verificadas (vía man.com/insights y
AIMA):**
- *"Trend-Following: What's Not to Like?"* (Man AHL, 2023) — analiza
  trend-following sobre acciones mundiales 1987–2023.
- Hamill, C.; Rattray, S.; van Hemert, O. — *"Trend Following: Equity and
  Bond Crisis Alpha"*, septiembre 2016.
- Korgaonkar — *"Trend Following and Drawdowns: Is This Time
  Different?"*, Man Institute, 2025.
- Luk, P.; Abou Zeid, N.; van Hemert, O. — *"A Trend Following Deep Dive:
  AI, Agents and Trend"*, Man Institute, 2025.
- AHL/MSS Academic Advisory Board — *"Is Momentum Behavioural?"*, marzo
  2014.
- Mackic, E. — *"The Need for Speed in Trend-Following Strategies"*, Man
  Institute, 2023.
- Referencia externa citada por Man/AIMA: Greyserman, A.; Kaminski, K. —
  libro *"Trend Following with Managed Futures: The Search for Crisis
  Alpha"*, Wiley, 2014.
- Fuentes: https://www.aima.org/article/trend-following-what-s-not-to-like.html
  y https://thehedgefundjournal.com/man-ahl-marks-30-years/

**Reconstrucción de hipótesis económica (INFERENCIA):** el trend-
following en futuros diversificados (índices, tasas, FX, commodities)
captura persistencia direccional de mediano plazo y, por construcción,
tiende a tener retornos positivos en crisis de renta variable (los
papers lo llaman explícitamente "crisis alpha") porque las tendencias
bajistas en acciones suelen ir acompañadas de tendencias claras en bonos
o commodities. Esto es consistente con el mecanismo que este laboratorio
ya probó en **EXP-012** (momentum en futuros) — Man AHL es la evidencia
pública de que una versión institucional de ese mismo mecanismo
funciona a escala de fondo, no una confirmación de que nuestra
implementación específica funcionaría igual.

---

## 4. Dimensional Fund Advisors (DFA)

**Publicaciones concretas, reales, verificadas (con conflicto de
interés declarado por la propia DFA):**
- Fama, E.; French, K. — *"Common Risk Factors in the Returns on Stocks
  and Bonds"*, Journal of Financial Economics, 1993 (modelo de 3
  factores: mercado, tamaño, valor).
- Fama, E.; French, K. — modelo de 5 factores (2015; aplicaciones
  internacionales en 2016/2017 según la serie de DFA), añade
  rentabilidad (profitability) e inversión.
- Novy-Marx, R. — trabajo de 2013 sobre rentabilidad (profitability)
  citado en la misma serie conmemorativa de DFA.
- Serie "Celebrating Groundbreaking Research with Giants of Finance":
  https://www.dimensional.com/insights/celebrating-groundbreaking-research-with-giants-of-finance

**Conflicto de interés — dato verificado, no inferencia:** la propia
serie de DFA declara que Eugene Fama y Kenneth French son miembros del
consejo del general partner de Dimensional y le prestan servicios de
consultoría; Robert Merton y Robert Novy-Marx también son consultores
de DFA. Esto significa que estas no son voces académicas totalmente
independientes del fondo que las publica — se señala explícitamente
porque el usuario pidió rigor, no promoción.

**Reconstrucción de hipótesis económica (INFERENCIA):** DFA construye
carteras con sesgos sistemáticos y de bajo costo hacia tamaño, valor y
rentabilidad, fundamentados en el marco ICAPM (riesgo explica
diferencias de retorno esperado). Es la familia de "factor investing
académico puro" más antigua y mejor documentada — pero igual que AQR,
la implementación exacta (screens, rebalanceo, manejo de turnover) no
es pública.

---

## 5. Two Sigma

**Publicaciones concretas, reales, verificadas:** la búsqueda devolvió
mayormente páginas de blog/insights sin fecha de publicación clara ni
catálogo completo navegable. Lo verificable:
- Two Sigma mantiene un "Two Sigma Factor Lens" (marco propio de
  factores, mencionado en una pieza llamada "StreetView") y ha publicado
  al menos una nota aplicando un *Gaussian Mixture Model* (técnica de ML)
  a ese marco de factores para modelar regímenes de mercado:
  https://www.venn.twosigma.com/resources/streetview-a-machine-learning-approach-to-regime-modeling
- Un webinar de Justin Sirignano cubre modelos de ML sobre datos de alta
  frecuencia, incluyendo predicción de movimientos de precio con *deep
  learning* y *reinforcement learning* para estrategias de órdenes.
  https://www.twosigma.com/?p=4049

**Honestidad sobre el límite de esta búsqueda:** a diferencia de AQR,
Research Affiliates o Robeco, Two Sigma **no tiene una bibliografía
académica pública centralizada y fechada** equivalente — su contenido
público es mayormente divulgativo (blog), no papers citables con
journal/año/DOI. No se debe tratar el material de Two Sigma como
evidencia académica al mismo nivel que AQR/Robeco/DFA.

**Reconstrucción de hipótesis económica (INFERENCIA, muy débil dada la
escasez de material primario):** uso de modelos de ML (mixturas
gaussianas, deep learning) para detección de régimen y predicción de
retornos de corto plazo sobre datos de alta frecuencia — categoría
amplia, sin detalle metodológico público suficiente para reconstruir
nada operacionalizable.

---

## 6. Bridgewater Associates (Ray Dalio)

**Publicaciones concretas, reales, verificadas:**
- Dalio, R. — ensayo/video *"How the Economic Machine Works"* (~2007–
  2008; las fuentes de la búsqueda dan fechas ligeramente distintas,
  marcado como discrepancia no resuelta).
  https://economicprinciples.org/how-the-economic-machine-works
- Dalio, R. — libro *"Principles"* (autopublicado 2011; edición comercial
  *"Principles: Life & Work"*, 2017).
- Dalio, R. — *"Principles for Navigating Big Debt Crises"*, 2018.
- Dalio, R. — *"Principles for Dealing with the Changing World Order"*,
  2021.
- Dalio, R. — *"How Countries Go Broke: The Big Cycle"*, 2025.
- Bridgewater — *"A Template for Understanding"* (PDF público):
  https://www.bridgewater.com/Uploads/FileManager/research/how-the-economic-machine-works/a-template-for-understanding--ray-dalio-bridgewater.pdf
- Bridgewater — retrospectiva *"50 Years of the Bridgewater Daily
  Observations"*: https://www.bridgewater.com/50-years-of-the-bridgewater-daily-observations

**Límite honesto:** Bridgewater es, de los siete fondos revisados, el
que **menos literatura cuantitativa operacionalizable** publica. Su
output público es macro-conceptual (ciclos de deuda, ciclos de poder
mundial, "machine" económica como metáfora), no papers con fórmulas,
backtests o especificación de señales. No hay forma honesta de
reconstruir una hipótesis de trading ejecutable a partir de este
material — solo un marco conceptual de análisis macro (ciclo de deuda
corto/largo, productividad, posición competitiva de países). Cualquier
intento de convertir esto en EXP-XXX concreto sería, con la evidencia
disponible, especulación nuestra y no reconstrucción de nada publicado
por Bridgewater.

---

## 7. Robeco

**Publicaciones concretas, reales, verificadas (Robeco es, junto con
AQR, el fondo con la bibliografía académica pública más citable y mejor
fechada):**
- Baltussen, G.; Swinkels, L.; van Vliet, P. — *"Global Factor
  Premiums"*, 2019 — 24 primas de factores globales en las principales
  clases de activos, con datos de más de 200 años; encuentran que las
  primas no se explican por riesgo de mercado, downside ni riesgo
  macroeconómico.
- Blitz, D.; van Vliet, P. — *"The Volatility Effect: Lower Risk Without
  Lower Return"*, 2007 — acciones de baja volatilidad global con spread
  low-minus-high de ~12%/año en 1986–2006, no explicado por value ni
  tamaño.
- Blitz, D.; Huij, J.; Martens, M. — *"Residual Momentum"*, 2009 —
  momentum construido sobre retornos residuales (tras remover
  exposición a factores), con rentabilidad ajustada por riesgo ~2x la
  del momentum de retorno total.
- Blitz, D.; van Vliet, P. — *"Global Tactical Cross-Asset Allocation"*,
  2008 — value y momentum combinados entre clases de activos, señal
  combinada >9%/año en 1986–2007.
- Houweling, P.; van Zundert, J. — *"Factor Investing in the Corporate
  Bond Market"*, 2014 (revisado 2017) — extiende value a bonos
  corporativos; nota explícitamente que la industria no tiene aún una
  definición consensuada de "value" para bonos.
- Robeco — estudio sobre la efectividad de value/momentum/earnings-
  revision en mercados emergentes (sin riesgo de mercado global/local
  que explique el exceso de retorno).
- Página fuente: https://www.robeco.com/en-uk/about-us/key-strengths/quant/our-groundbreaking-papers

**Reconstrucción de hipótesis económica (INFERENCIA):** Robeco es la
fuente pública más citable para dos mecanismos que este laboratorio
**no ha probado**: (a) el *low-volatility effect* (acciones de baja
volatilidad con retorno ajustado por riesgo superior, posible anomalía
de comportamiento + restricciones de apalancamiento de inversores
institucionales) y (b) *residual momentum* (momentum limpiado de
exposición a factores conocidos, documentado como más potente que el
momentum de retorno total). Ambos son candidatos concretos para el
backlog (ver Fase 6 / catálogo de oportunidades).

---

## Resumen comparativo (solo para orientar prioridad de lectura, no un
ranking de rentabilidad)

| Fondo | Calidad de output público citable | Lo más reconstruible |
|---|---|---|
| AQR | Alta — papers revisados por pares, datos descargables | Factor momentum, value+momentum combinados, carry |
| Robeco | Alta — múltiples papers con journal/año | Low-volatility effect, residual momentum |
| DFA | Alta pero con conflicto de interés declarado | Factor investing académico puro (3F/5F) |
| Man AHL | Media-alta — white papers propios, bien fechados | Trend-following diversificado como "crisis alpha" |
| Research Affiliates | Media — un hecho corporativo reciente no verificado | Indexación fundamental (value tilt sistemático) |
| Two Sigma | Baja — sin bibliografía académica centralizada | Nada operacionalizable con esta evidencia |
| Bridgewater | Baja (para trading sistemático) — output es macro-conceptual | Nada operacionalizable con esta evidencia |

**Ningún elemento de esta tabla es una predicción de rentabilidad
futura ni una afirmación sobre cómo opera realmente alguno de estos
fondos hoy.**
