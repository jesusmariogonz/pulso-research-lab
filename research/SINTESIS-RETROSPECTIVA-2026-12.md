# Síntesis retrospectiva — todo el programa de investigación (2026-12)

Consolida los 10 experimentos de `pulso-research-lab` (EXP-001 a
EXP-010), el exploratorio de cortos, y el motor de producción en vivo
de `algo_trading_platform` (IBKR). Objetivo: extraer qué funcionó, qué
no, por qué, y qué debería informar el diseño de una estrategia nueva
que combine lo aprendido. No se ejecutó nada nuevo — es síntesis de
resultados ya publicados.

## 1. Tabla consolidada

| Experimento | Hipótesis (una frase) | Resultado | Causa raíz (no la etiqueta) |
|---|---|---|---|
| **EXP-001** Emergency model | Un índice multifactor de estrés reduce el peor drawdown de una cartera sin sacrificar retorno | `INCONCLUSIVE` | Cumple 3/4 criterios, pero solo 3 episodios de crisis independientes desde 2000 — no hay forma de distinguir la ventaja de la casualidad con tan pocos eventos |
| **EXP-002** Growth-Max Global | Rotación de régimen macro + apalancamiento hace crecer el capital más rápido que 60/40 | `REJECTED` | Ganó en solo 8.4% del bootstrap (umbral 80%) y DSR≈0 tras corregir por 17,280 variantes probadas — la variante "ganadora" de la grilla era indistinguible de ruido |
| **EXP-003** Validación motor de producción | La configuración exacta de producción (3 buckets) tiene ventaja real sobre el azar | `MIXED` (ninguno VALIDATED) | DSR≈0 y placebo en la mediana en 2/3 buckets; `riesgo_alto` además confirma sesgo de supervivencia material (26.21% con universo curado a mano vs. 11.57% con muestra neutral) |
| **EXP-004** Short Pressure Reversal | Presión de venta en corto + agotamiento de precio predice reversión | `REJECTED` | Vence a su baseline en 2/3 horizontes pero DSR (0.27) no cruza ni el umbral de rechazo (0.5) y el placebo no distingue del azar (percentil 85.7%) |
| **EXP-005** Reverse Winners | Características pre-subida de las mayores ganadoras de 30 días, más allá de momentum simple, predicen el próximo ganador | `INCONCLUSIVE` | Supera a los 4 baselines con 87.9% de bootstrap a favor, pero DSR (0.534) no alcanza el umbral de validación (0.95) tras corregir por 81 variantes — forward validation sigue en curso |
| **EXP-006** Strategy DNA | Reverse-engineering de reglas de entrada/salida de traders de eToro | Cerrado `EXPERIMENTAL` | 5 sujetos, sin alfa detectable, sin relación efectivo-drawdown; evidencia insuficiente para pasar a backtest |
| **EXP-007** Piloto eToro | La fricción real de ejecución coincide con el spread estático medido | `LOCKED`, bloqueado | No es un fallo metodológico — espera que el usuario conecte una key de escritura de eToro (`agent-portfolio:write`); nunca llegó a correr |
| **EXP-008** Portfolio Architecture | Una asignación entre estrategias complementarias mejora Calmar/CAGR sin subir drawdown | "Prometedor, no concluyente" | Patrón monótono real (más peso a Mean Reversion RSI2 → mejor Calmar, hasta 3.01 vs 1.78) pero 0/148 configuraciones cruza DSR>0.95 (mejor: 0.875) — **este resultado luego contradijo directamente** la auditoría de producción de Mean Reversion RSI2 (ver sección 2) |
| **EXP-009** Institutional Strategies Lab | 9 estrategias institucionales (Markowitz/CVaR/Monte Carlo/stop loss/factor/quality/combinado) superan a un portafolio simple | Mayormente `REJECTED`/bloqueado | STR-001/002/003 negativos tras corregir un artefacto de diseño (sin piso de retorno, colapsaban a cash-like); STR-007 negativo; STR-005/008 bloqueados por decisión explícita de no gastar en datos fundamentales point-in-time |
| **EXP-010** Dividend Compounding Engine | Selección activa de pagadores de dividendos supera a ETFs pasivos de dividendos | `REJECTED` | Seleccionar por yield puro cae en la "trampa del yield" (yield alto = precio deprimido); pierde contra VIG/SCHD/DGRO y contra su propio buy-and-hold; placebo percentil 0.0 (peor que elegir al azar) |
| **Exploratorio cortos** (DAN/BHF/WAFD) | Señales técnicas bajistas anticipan caídas a 5 sesiones | Sin poder estadístico | "Ganó" +13.38% pero BHF cayó 18.3% por una noticia de M&A cancelado (no por la señal) y la ventana completa fue bajista para todo el mercado — el propio experimento lo declara sin valor concluyente |

**Ninguno de los 10 experimentos + el exploratorio llegó a `VALIDATED`.**
Esto por sí solo es un dato: no es que un experimento haya fallado por
mala suerte aislada — es el resultado sistemático de aplicarle a cada
idea la misma vara (DSR, placebo, walk-forward, costos reales) y que
esa vara, con pocas excepciones parciales, no se supere.

## 2. El motor IBKR en vivo: cronología y diagnóstico

**Pregunta directa del usuario: ¿nació mal o fue otra cosa?** Respuesta
corta, con evidencia: **nació con buena ingeniería pero con una
secuencia de aprobación invertida** — el capital real (paper) se
desplegó repetidamente ANTES de que existiera la validación rigurosa
que después, aplicada en retrospectiva, encontró que no había ventaja
demostrable. Esto pasó tres veces, no una.

### Cronología reconstruida de los ADRs de `algo_trading_platform`

1. **ADR 0015** (antes de conectar IBKR): se fija "la cifra oficial" del
   sistema — backtest de 36 meses, **+31.07% acumulado (~9.44% anual
   compuesto)**, drawdown 13.83% — como referencia válida. Es un
   backtest de muestra completa, sin walk-forward ni DSR ni placebo
   (esas pruebas no existían todavía en este proyecto en ese momento).
2. **ADR 0022/0023** (4-nov-2026): se conecta IBKR real (cuenta paper)
   vía IBC + `ib_async`, y se despliega el motor en vivo **con los 4
   buckets desde el día uno** (decisión explícita del usuario, "sin
   esperar a validar con uno solo primero") — incluyendo
   `mean_reversion`, que en ese momento solo tenía el respaldo de un
   backtest de muestra completa (ver punto 4).
3. **ADR 0029** (5-nov-2026): al reiniciar el capital se descubre un bug
   de moneda (el reset fue a $100,000 **MXN**, no USD — ~$5,400 USD
   reales) y el usuario decide limitar el motor en vivo a **$2,000
   USD** deliberadamente, no el total disponible.
4. **ADR 0019** (antes de nov): se aprueba Mean Reversion RSI(2) como
   4° bucket (35% del capital) basado en un backtest de muestra
   completa (+47.90% aislado) — **sin walk-forward**. Se despliega con
   dinero (paper) real de inmediato, dentro del motor en vivo de IBKR.
5. **ADR 0026**: al auditar esa misma estrategia con walk-forward
   rolling (5 ventanas OOS) — la misma prueba que acababa de descartar
   a otro candidato (Bollinger %B) — el resultado es **Sharpe OOS
   promedio -0.032**, 2/5 ventanas con pérdida, y una relación
   **monotónicamente negativa**: cualquier peso >0% en esta estrategia
   empeoraba el portafolio. Además, el backtest original resultó
   **irreproducible** (+47.90% original vs. +19.09% al reproducirlo con
   el mismo código y universo — discrepancia nunca resuelta). Para
   cuando se descubre esto, la estrategia ya llevaba semanas operando
   con dinero (paper) real al 35% del capital en los dos motores
   (simulado y en vivo contra IBKR).
6. **ADR 0027** (6-nov-2026): se revierte — se elimina el bucket, se
   restaura la proporción original de 3 buckets.
7. **EXP-003** (en `pulso-research-lab`, corregido el 19-20 nov-2026,
   **después de todo lo anterior**): la validación externa rigurosa
   (DSR + placebo con potencia verificada, diseñadas específicamente
   para distinguir habilidad real de azar) encuentra que **ninguno de
   los 3 buckets que quedaron en producción** (los que se consideraban
   "la configuración estable") muestra ventaja distinguible del azar en
   2 de las 2 pruebas diseñadas para medir eso directamente —
   `riesgo_alto` además confirma sesgo de supervivencia material.
8. **ADR 0044** (6-dic-2026): tercera vuelta de la misma estrategia.
   `EXP-008` corre un walk-forward equivalente sobre Mean Reversion
   RSI(2) con datos de hoy y encuentra el resultado **opuesto** al de
   ADR 0026 (Sharpe +0.85, monotónicamente positivo) — contradicción
   irresoluble porque ni el código ni los datos de ADR 0026 quedaron
   congelados. La respuesta, explícitamente, es dejar de discutir el
   pasado y medir hacia adelante con un piloto aislado que sí congela
   snapshots (lección directa de este incidente).

### El patrón de fondo, dicho sin rodeos

El mismo error se repitió al menos dos veces de forma documentada
(Bollinger %B en ADR 0025, Mean Reversion RSI2 en ADR 0019/0026): **una
estrategia se aprueba para capital real con solo un backtest de
muestra completa, y la validación que de verdad distingue habilidad de
azar (walk-forward, y más tarde DSR+placebo) llega después, como
auditoría reactiva, no como condición previa.** Cuando esa validación
por fin se aplicó al núcleo mismo de producción (EXP-003), encontró lo
mismo que ya había encontrado dos veces en los candidatos descartados:
sin la prueba correcta, cualquier cosa puede parecer que funciona.

### El otro factor, más mundano: la muestra real es diminuta

El historial de trades real del motor en vivo (`jesus-site/lib/
trading-historico-vivo.json`, único registro de trades accesible desde
este análisis) muestra, desde que arrancó hasta la fecha de este
documento: **15 operaciones en total** entre los 3 buckets — 8 cerradas
(**-$51.93 realizados**) y 7 abiertas (+$24.63 no realizado), sobre un
capital de ~$1,624 repartido en 3 buckets. Esto es consistente con la
Capa 1 de EXP-003 (walk-forward) quedando `INCONCLUSIVE` por "pocas
operaciones" en los 3 buckets — con 15 operaciones en 5 semanas, ni
siquiera con una ventaja real se podría separar la señal del ruido
todavía. El límite de capital de $2,000 (ADR 0029, deliberado) agrava
esto: con fricción real de 0.05-0.1% por lado y posiciones de unos
cientos de dólares, el costo de transacción es una fracción no trivial
de cualquier operación individual.

**Conclusión de esta sección**: no hay evidencia de que el motor
"naciera mal diseñado" en el sentido de mala ingeniería — los circuit
breakers, la reconciliación de posiciones, el manejo de
`OrdenNoLlenada`, la separación de estados simulado/vivo, todo eso está
cuidado y documentado. El problema es anterior al código: **la
secuencia de aprobación puso dinero real antes que la validación
estadística que existe específicamente para decidir si vale la pena
poner dinero real.** Esa misma lección es, literalmente, el motivo por
el que `pulso-research-lab` nació con la disciplina de pre-registro
que tiene hoy (bloquear el diseño antes de ver resultados, exigir DSR y
placebo, congelar datos con manifiesto) — es la respuesta institucional
directa a estos incidentes.

## 3. Patrones que se repiten a través de experimentos

- **DSR + placebo son la red de seguridad real, no el Sharpe/Calmar
  solos.** En EXP-002, EXP-004, EXP-009 (antes de corregir) y EXP-010,
  la estrategia se veía bien en Calmar/Sharpe/bootstrap simple y el DSR
  o el placebo la tumbaron. En EXP-003, el mismo patrón se confirmó
  sobre producción real. Ninguna estrategia nueva debería evaluarse sin
  estas dos pruebas desde el primer diseño.
- **Sesgo de supervivencia es la limitación más peligrosa y la menos
  resuelta.** Confirmado material (no hipotético) en EXP-003
  `riesgo_alto` (26.21% vs 11.57%, más del doble). Todo universo de
  acciones individuales en este laboratorio (EXP-004/005/009/010) parte
  de constituyentes ACTUALES, nunca point-in-time — es una limitación
  declarada en todos, nunca resuelta en ninguno, por el mismo bloqueo de
  datos fundamentales de pago.
- **Momentum/trend-following es la señal con más evidencia acumulada,
  pero inconsistente entre contextos.** Ayudó como filtro crudo en
  EXP-004/005 (supera baselines, aunque sin pasar DSR) y es la base de
  `largo_plazo`/`mediano_plazo`/`riesgo_alto` en producción (ADR
  0033 encontró que el filtro cross-sectional de momentum, #3, fue el
  mejor overlay individual sobre esas 3 estrategias: Sharpe 1.33→2.25 en
  `largo_plazo`). Pero en EXP-010 (dividendos), el mismo tipo de filtro
  de momentum **empeoró** el resultado. No es una señal universal — su
  valor depende del universo y de qué se está seleccionando.
- **Datos fundamentales point-in-time son el bloqueo transversal más
  grande.** STR-005 (EXP-009) y buena parte de H3/DIV-01-03-05-06
  (EXP-010) quedaron bloqueados por la misma decisión de no gastar
  dinero (2026-12-10). Cualquier estrategia nueva que dependa de
  calidad fundamental (ROIC, FCF, payout sostenible) choca con el mismo
  muro — hay que diseñar asumiendo esto, no descubrirlo a medio camino.
- **El costo de transacción real se come la ventaja marginal
  rápido.** En el motor IBKR en vivo, con posiciones de unos cientos de
  dólares, 0.05-0.1% por lado no es trivial. En EXP-004, aun venciendo
  al baseline en 2/3 horizontes, el margen no sobrevivió DSR. El patrón
  general: cuando el margen bruto de una estrategia es "vence al
  baseline mas no por mucho", los costos y el ajuste por selección
  múltiple casi siempre lo consumen.
- **Backtests de muestra completa sin walk-forward producen falsos
  positivos repetibles.** Documentado 3 veces sobre la misma estrategia
  (Mean Reversion RSI2: ADR 0019 vs 0026 vs EXP-008) y una vez más
  entre proveedores de datos duplicados dentro de `pulso-research-lab`
  (el artefacto de diseño de Markowitz/Monte Carlo en EXP-009, corregido
  solo al agregar el mismo piso de retorno que CVaR ya tenía). El split
  discovery→validation→locked-test, con el locked test tocado una sola
  vez, es la única defensa que ha funcionado consistentemente contra
  esto en este programa.
- **Tamaños de muestra insuficientes son la causa #1 de `INCONCLUSIVE`**
  (EXP-001: 3 episodios de crisis; EXP-003 Capa 1: pocas operaciones por
  bucket; exploratorio de cortos: 3 acciones en 5 días). Una estrategia
  nueva necesita, desde el pre-registro, una cuenta explícita de cuántos
  eventos/trades independientes generará — no asumir que "correrá
  suficiente tiempo".

## 4. Qué construir y qué NO repetir, para una estrategia nueva que combine lo aprendido

**Estructura de validación, no negociable desde el día 1** (no como
auditoría posterior):
- Pre-registro bloqueado por commit antes de ver cualquier resultado
  (igual que EXP-005/009/010 ya hacen).
- DSR sobre el tamaño REAL de la grilla probada, no sobre la mejor
  variante aislada.
- Placebo con potencia verificada (no solo "parece distinto del azar" —
  medir la varianza entre réplicas antes de interpretar el percentil).
- Split discovery → validation → locked-test, con el locked test tocado
  una sola vez. Nunca aprobar capital real (ni paper) con solo un
  backtest de muestra completa — esa es, literalmente, la causa raíz
  documentada del incidente de Mean Reversion RSI2.
- Congelar datos y código de cada corrida (manifiesto con hashes) —
  la razón por la que ADR 0026 vs ADR 0044/EXP-008 nunca se pudo
  reconciliar es que ninguno de los dos quedó congelado.

**Señales/filtros con la mejor evidencia acumulada (parcial, ninguna
`VALIDATED`, pero con más a favor que en contra):**
- Momentum cross-sectional (ranking relativo dentro del universo, no
  solo momentum absoluto) — el mejor overlay individual encontrado
  sobre producción (ADR 0033, #3) y la base de EXP-004/005 (aunque
  ninguno pasó DSR, ambos vencieron sus baselines).
- Filtro de calidad por correlación/diversificación del tamaño de
  posición (ADR 0033, #2) — mejora consistencia (menor varianza del
  Sharpe entre ventanas) más que retorno pico.
- Trend efficiency ratio (Kaufman) como filtro de "qué tan limpio es el
  movimiento" — ayudó fuerte en `mediano_plazo`/trend-following (ADR
  0033, #5), aunque rompió `riesgo_alto` — contexto-dependiente, no
  universal.

**Qué NO repetir:**
- Seleccionar por nivel absoluto de una métrica sin anclar a una
  referencia de calidad/crecimiento — exactamente el error de EXP-010
  (yield puro = trampa del yield) y, en espíritu, el de Markowitz/Monte
  Carlo en EXP-009 antes de la corrección (optimizar sin piso de
  retorno).
- Combinar varios filtros "ganadores" individuales asumiendo que suman
  — ADR 0033 encontró que los 5 candidatos se solapan 78% entre sí
  (miden la misma idea con otro nombre) y que apilarlos empeora
  progresivamente el retorno al descartar demasiadas señales.
- Meta-modelos de ML sobre pocos cientos de trades — ADR 0033 #10
  mostró overfitting numérico claro (AUC in-sample 0.93 → OOS 0.25,
  peor que azar) con solo 51 trades históricos.
- Aprobar capital real basado en un backtest de muestra completa sin
  walk-forward — el patrón de fallo más caro y más repetido de todo el
  programa.

**Del motor IBKR, qué conservar vs. qué evitar:**
- Conservar: la arquitectura de ejecución (IBC + adapter + reconciliación
  de posiciones + manejo explícito de `OrdenNoLlenada`, nunca asumir un
  fill que no ocurrió) — es sólida y no es la causa del problema.
- Conservar: el patrón de ADR 0044 (piloto forward aislado, con capital
  propio y snapshots fechados) como forma correcta de introducir una
  estrategia nueva a producción — medir hacia adelante con evidencia
  reproducible, en vez de aprobar con un backtest retrospectivo.
- Evitar: desplegar con dinero (paper o real) antes de que exista DSR +
  placebo + walk-forward sobre la configuración EXACTA que se va a
  correr — no sobre una versión parecida ni sobre un backtest de
  muestra completa.
- Evitar: lanzar varios buckets/estrategias nuevas el mismo día (ADR
  0023, "los 4 buckets desde el día uno") — complica aislar qué
  funciona y qué no si algo sale mal.

## 5. Limitaciones de este análisis

- El P&L histórico completo de la cuenta IBKR en vivo (curva de equity
  diaria desde el inicio) no estaba disponible como serie de tiempo en
  los archivos accesibles — solo se encontró el log de trades
  individuales (`trading-historico-vivo.json`, 15 registros) y el
  snapshot de estado actual. La cifra de -$51.93/+$24.63 es exacta para
  esos 15 trades, pero no es necesariamente el P&L total de la cuenta
  si hubo trades anteriores no reflejados en ese archivo.
- No se revisó el código fuente completo de `algo_trading_platform`
  (solo ADRs y snapshots) — el diagnóstico de "nació mal en la
  secuencia de aprobación" se apoya en lo que los propios ADRs
  documentan, no en una auditoría de código independiente nueva.
- No se encontró una carpeta `research/` equivalente en
  `pulso-research-lab` para síntesis transversales previas a esta — este
  documento es, hasta donde se pudo verificar, el primero de su tipo en
  ese repo (la síntesis de EXP-003 vive en `algo_trading_platform/
  research/`, repo distinto).
- No se leyeron en detalle los ADRs 0001-0002, 0004-0014, 0016-0018,
  0020-0021, 0024-0025, 0028, 0030-0043 completos — se priorizaron los
  directamente relevantes a la pregunta del motor en vivo. Podrían
  contener contexto adicional no reflejado aquí (en particular 0025,
  Bollinger %B, mencionado solo de pasada como el otro caso del mismo
  patrón).
- `EXP-005` (Forward Validation) y `EXP-007`/`EXP-008` siguen con
  procesos en curso (validación forward, piloto bloqueado, dashboard
  pendiente respectivamente) — sus filas en la tabla reflejan el estado
  al momento de escribir este documento, no un cierre definitivo.
