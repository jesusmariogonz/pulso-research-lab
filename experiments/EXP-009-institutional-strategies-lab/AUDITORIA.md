# EXP-009 — Institutional Investment Strategies Research & Validation Engine

## Auditoría previa (obligatoria antes de investigar o programar)

El usuario pidió este programa bajo el nombre "EXP-006", pero ese ID ya
está tomado por [Strategy DNA](../EXP-006-strategy-dna/PROPUESTA.md)
(cerrado 2026-12-03). Los siguientes (007, 008) también existen. **El
siguiente ID libre es EXP-009** — este documento y todo lo que siga usa
ese identificador hasta que el usuario confirme o pida otro.

Antes de investigar o programar nada nuevo, se auditaron a fondo los
tres repositorios del proyecto (`pulso-research-lab`,
`algo_trading_platform`, `jesus-site`) para no duplicar investigación
ni código ya existente, siguiendo la regla explícita del usuario.

## Matriz de auditoría (consolidada, los dos repos de código)

| Estrategia | Investigación existente | Implementación | Backtesting/Validación | Pendiente real | Estado |
|---|---|---|---|---|---|
| **STR-001** Markowitz (media-varianza) | **Completado el 2026-12-09, corregido el 2026-12-10** — ver [`STR-001-002-003-portfolio-optimizers/RESULTADOS.md`](STR-001-002-003-portfolio-optimizers/RESULTADOS.md), sección "Resultado tras la Corrección de diseño #1". Frontera eficiente + mínima varianza con piso de retorno (`portafolio_minima_varianza_con_retorno_minimo`, ya no el tangente), 65 ETFs, 21 ventanas walk-forward reales | `prl.portfolio_optimizers.markowitz`, cero cambios a producción | Hecho. La corrida original "cumplía" el criterio literal mediante un artefacto (sin piso de retorno, colapsaba a mínima-varianza pura en SHY/BIL/BNDX/UUP, CAGR 2.43%). **Corregido con piso de retorno = Equal Weight de la ventana: el "cumplimiento" se revierte a NO CUMPLE** (Calmar 3.29 y DSR 0.908 sí superan sus umbrales, pero solo 62% de ventanas con Sharpe>0, por debajo del 65% exigido) — confirma que el resultado original era enteramente un artefacto de diseño | Nada — resultado negativo válido tras la corrección | **RESEARCHED — resultado negativo tras corregir el artefacto de diseño original** |
| **STR-002** Monte Carlo portfolio (Fintual) | **Completado el 2026-12-09, corregido el 2026-12-10** — mismo documento. Bootstrap de bloques ya existente (`growth_max.evaluation.bootstrap_bloques_retornos`) + mínima varianza con piso de retorno promediada sobre escenarios | `prl.portfolio_optimizers.monte_carlo`, cero cambios a producción | Hecho, con limitación operativa declarada: corrido con 200 escenarios (no 1,000 — medición real en dos puntos de calibración da ~6.2h para 1,000, inviable en el tiempo de esta sesión; 200 sí, con medición real de 74.3 min). **El artefacto de colapso a ~100% cash-like desapareció** (CAGR sube de 1.78% a 3.14%; cash-like/FX baja de ~100% a ~45% del portafolio final, mezclado con activos de riesgo diversificados) pero **sigue "cumpliendo" el criterio** (Calmar 3.38, DSR 0.912, 67% ventanas Sharpe>0) — ahora por una mejora proporcional modesta en Calmar, no por un colapso desproporcionado del drawdown; aun así el CAGR real sigue siendo menos de la mitad del de Equal Weight (8.66%) | Nada ejecutable sin que el usuario decida correr con los 1,000 escenarios pre-registrados en un entorno con más tiempo/núcleos | **RESEARCHED — artefacto de diseño corregido; el "cumplimiento" persiste pero de forma más defendible, sin ser una mejora real en retorno absoluto** |
| **STR-003** CVaR optimization | **Completado el 2026-12-09, sin cambios en la corrección del 2026-12-10** — mismo documento. Formulación LP exacta de Rockafellar-Uryasev (óptimo global), con restricción de retorno mínimo = retorno de Equal Weight en cada ventana (ya la tenía desde el inicio, por eso no sufrió el artefacto ni necesitó cambios) | `prl.portfolio_optimizers.cvar`, cero cambios a producción | Hecho. Resultado idéntico bit a bit antes y después de la corrección (su código no se tocó): Calmar 3.15 apenas supera el de Equal Weight y DSR 0.848>0.80, pero solo 62% de ventanas con Sharpe>0 (umbral 65%) — **no cumple el criterio**, por margen estrecho | Nada — resultado negativo válido | **RESEARCHED — resultado negativo, sin cambio recomendado** |
| **STR-004** Momentum (3/6/12m, ranking) | Sustancial y repetida: EXP-002 (`ts_momentum_signal`), EXP-005 (`momentum()`, `fuerza_relativa()` como *baseline obligatorio*), EXP-003 (bucket `largo_plazo` de producción = time-series momentum + filtro cross-sectional, ADR 0034) | Funciones reutilizables ya testeadas en 3 lugares | **Validado en producción** (EXP-003, 7 capas): DSR ambiguo, **placebo REJECTED** en la configuración corregida | Nada que repetir; a lo sumo un ranking multi-horizonte dedicado con filtros de liquidez explícitos (STR-004 tal cual no existe aislado, pero su evidencia ya es débil) | **ALREADY RESEARCHED — no repetir sin razón nueva** |
| **STR-005** Quality & Value (fundamentales) | Ninguna | **Ninguna — bloqueo real de datos.** Ningún repo tiene balance sheet, income statement ni ratios (P/E, P/B, ROE, ROIC, EV/EBITDA) en ningún catálogo. Solo hay precios OHLCV y macro FRED | Ninguno | Nada ejecutable sin gasto — proveedores investigados (EODHD $99.99/mes, Norgate+Tiingo ~$930/año+infra Windows, Sharadar $29/mes) y el usuario decidió explícitamente no contratar ninguno (2026-12-10) | **BLOQUEADO INDEFINIDAMENTE POR DECISIÓN DEL USUARIO — no se gasta dinero; no hay ruta gratuita conocida** |
| **STR-006** Trend Following (SMA, rupturas) | Sustancial: EXP-002 (`trend_signal`, `breakout_signal` Donchian), EXP-005 (`distancia_sma`, `cruce_sma`), EXP-003 (buckets `mediano_plazo`/`riesgo_alto` de producción) | Funciones ya existen y testeadas | **Validado en producción** (EXP-003, 7 capas): DSR≈0 y placebo en la mediana en ambos buckets; **`riesgo_alto` REJECTED explícitamente por sesgo de supervivencia confirmado** (26.21% con universo curado a mano vs. 11.57% con muestra neutral S&P 500 — ver `research/exp-003-validacion-motor-produccion/SINTESIS-FINAL.md`) | Nada que repetir con el mismo diseño — cualquier variante nueva de Trend Following debe partir reconociendo este resultado negativo, no ignorarlo | **ALREADY RESEARCHED Y VALIDADO (negativamente) — no repetir sin resolver primero el sesgo de supervivencia del universo** |
| **STR-007** Volatility-adjusted stop loss | **Completado el 2026-12-09** — ver [`STR-007-stop-loss/RESULTADOS.md`](STR-007-stop-loss/RESULTADOS.md). Comparación A/B limpia corrida (sin stop / fijo / ATR sin ratchet / trailing con ratchet=control / Chandelier Exit) × 3 estrategias de producción, walk-forward de 5 ventanas | Código nuevo en `algo_trading_platform/research/2026-12-str007-stop-loss/`, cero cambios a producción | Hecho. **Resultado: ninguna de las 12 variantes nuevas supera al mecanismo actual** (trailing ATR con ratchet) con los 3 criterios pre-registrados a la vez. DSR bajo en TODA la comparación (incluido el control) — poca potencia estadística con 5 ventanas, no necesariamente que el mecanismo actual sea insuperable. Dos pistas sin confirmar: Chandelier en `riesgo_alto` (DSR 0.535, el más alto de los 15) y ATR-sin-ratchet en `mediano_plazo` (DSR 0.405) | Nada — no se recomienda ningún cambio al mecanismo de producción | **RESEARCHED — resultado negativo documentado, sin cambio recomendado** |
| **STR-008** Combined/multi-factor ranking | Precedente de diseño (no de código): EXP-002 ya construyó un `composite_score()` ponderado combinando momentum+trend+breakout+reversión+overlay macro (**REJECTED** en su conjunto) | Patrón reusable, código no (fue para ETFs/macro, no acciones individuales + fundamentales) | Corrido en EXP-002 (rechazado) | Dependía de que STR-004/005/006 individuales dieran evidencia que valiera combinar — STR-005 quedó bloqueado por decisión de no gastar (2026-12-10) y STR-004/006 ya muestran evidencia débil/negativa en EXP-003. No hay base para empezarlo | **NOT STARTED — sin justificación para empezar, no por falta de dato sino por falta de evidencia individual que combinar** |
| **STR-009** Comparación contra motores existentes | **Resuelto con el usuario (2026-12-09): "Modelo B" no es una entidad del repo — se refiere a comparar cada estrategia nueva de EXP-009 contra el motor IBKR en vivo, el motor Paper simulado y los benchmarks pasivos.** Los tres ya producen snapshots públicos en jesus-site (`lib/trading-snapshot-vivo.json`, `lib/paper-trading-snapshot.json`, benchmarks de `lib/trading/public-snapshot.js`) | N/A — es un requisito de comparación, no una estrategia a implementar | N/A | Incorporar IBKR-en-vivo y Paper-simulado como columnas de comparación adicionales en cada backtest/forward-test de EXP-009, junto a S&P 500/Nasdaq 100/benchmark apropiado (sección 8 del programa) | **Resuelto — no es una estrategia nueva, es un requisito de reporte transversal** |

## Infraestructura reutilizable (no reconstruir)

- **Validación estadística**: `deflated_sharpe_ratio`, bootstrap por
  bloques, placebo aleatorio/circular, leave-one-out/leave-one-group-out
  y PBO ya existen — **casi idénticos, duplicados en 4 módulos**
  (`prl.reverse_winners.evaluation`, `prl.short_pressure.evaluation`,
  `prl.growth_max.evaluation`, y las métricas descriptivas en
  `prl.portfolio_architecture.baseline`). Antes de escribir una quinta
  copia para EXP-009, **consolidar en un módulo común** (`prl.stats` o
  similar) — es trabajo de refactor, no de investigación nueva, y
  reduce el riesgo de que las 5 copias diverjan con el tiempo.
- **Walk-forward de 7 capas** (look-ahead, slippage/comisión,
  survivorship, DSR+PBO, leave-one-group-out, perturbación de
  parámetros, ejecución realista): ya construido y corrido en
  `algo_trading_platform/research/exp-003-validacion-motor-produccion/`
  — es la metodología más rigurosa que ya existe en el proyecto y
  debería generalizarse a un harness reutilizable, no reescribirse.
- **Monte Carlo de secuencia de trades** (robustez de un backtest ya
  corrido, no optimización de portafolio):
  `algo_trading_platform/src/backtesting/monte_carlo.py`, reusable para
  la sección 9 (forward validation) de cualquier estrategia nueva.
- **Métricas descriptivas** (CAGR, Sharpe, Sortino, Calmar, VaR, CVaR,
  volatilidad anualizada, correlación): ya implementadas y testeadas en
  `prl.portfolio_architecture.baseline` (EXP-008) — cubren directamente
  la mayoría de lo que pide la sección 8 del programa.
- **Dashboard**: `EquityChart`/`StatCard`/`DonutAsignacion`
  (`components/TradingPublicoExplorer.js`), curva underwater/drawdown
  ya construida (`components/research/Curvas.js:88`), y el patrón
  standalone de reporte por experimento (`ExpCortosReporte.js`,
  `PilotoMeanReversionReporte.js`) — todos reusables tal cual.

## Qué falta construir de cero (confirmado, no hay nada parecido)

- **Optimizadores** de Markowitz, CVaR y Monte Carlo multi-activo
  (STR-001/002/003) — las métricas existen, los optimizadores no.
- **Datos fundamentales point-in-time** (bloquea STR-005 por completo).
- **Universo libre de sesgo de supervivencia** (constituyentes
  históricos, incluyendo empresas delistadas/adquiridas) — confirmado
  como NO resuelto en ninguno de los dos repos; el propio
  `equity_universe.py` lo declara explícitamente, y EXP-003 ya
  encontró un caso material (`riesgo_alto` REJECTED por esto). Esto
  afecta a CUALQUIER estrategia nueva sobre acciones individuales
  (STR-004/005/006/008), no solo a las nuevas.
- **Panel de Risk Analysis** (CVaR, concentración, correlación, stress
  testing como bloque visual) y **Experiment Log tabular**
  (fecha/estrategia/versión/parámetros/hipótesis/resultado/decisión) —
  cero precedente en jesus-site, hay que diseñarlos desde cero.
- **Histograma de distribución de retornos** y **comparación
  simultánea contra múltiples benchmarks** en un mismo gráfico — no
  existen en ningún componente actual.

## Riesgos técnicos

1. **Sesgo de supervivencia no resuelto** es el riesgo más serio y ya
   se materializó una vez (EXP-003, `riesgo_alto`). Cualquier resultado
   positivo nuevo en STR-004/005/006/008 sobre el universo actual
   (constituyentes de HOY) es sospechoso hasta que se corrija con datos
   point-in-time.
2. **Infraestructura estadística duplicada 4 veces** — si se agrega una
   quinta copia para EXP-009 en vez de consolidar, el riesgo de que
   diverjan (y de que un bug se corrija en una copia y no en las otras)
   crece.
3. **STR-008 combina factores ya débiles** (STR-004 DSR ambiguo, STR-006
   DSR≈0): el propio programa exige que "cada factor debe demostrar
   valor incremental fuera de muestra" — es la regla correcta, pero
   ejecutarla con rigor real (y no terminar combinando ruido) es el
   mayor riesgo de sobreoptimización del programa completo. Por eso se
   recomienda dejarlo al final.
4. **"Modelo B" sin definición** — proceder asumiendo que es EXP-005
   completo podría no ser lo que el usuario pidió.

## Costos potenciales

- **Proveedor de datos fundamentales point-in-time** (STR-005) —
  costo recurrente nuevo, no presupuestado hoy en ningún repo. Requiere
  decisión explícita del usuario (cuál proveedor, qué costo).
- **Universo histórico libre de sesgo de supervivencia** — con
  frecuencia viene del mismo tipo de proveedor que los fundamentales
  (ej. point-in-time constituents); podría resolverse junto con el
  punto anterior en una sola decisión de proveedor.
- **Ciclo DeepSeek-TDD** por cada módulo nuevo (optimizadores de
  Markowitz/CVaR/Monte Carlo, ranking combinado): mismo patrón de
  costo que los 6 módulos de EXP-008 — no es dinero, es tiempo/tokens
  de sesión, multiplicado por cuántos módulos nuevos se autoricen.
- Todo lo demás (dashboard, consolidación de `prl.stats`, STR-007) no
  tiene costo nuevo: son refactors y backtests sobre datos que ya se
  descargan hoy.

## Plan de implementación propuesto (pendiente de autorización)

Orden recomendado, de menor a mayor riesgo/costo, respetando que nada
de esto empieza sin confirmación:

1. **Consolidar `prl.stats`** (refactor, cero investigación nueva,
   reduce riesgo para todo lo que sigue).
2. **STR-007** (stop loss aislado) — más barato, usa código ya
   existente, sin bloqueo de datos, responde una pregunta real que
   nunca se aisló limpiamente.
3. **STR-001/002/003** (optimizadores de portafolio sobre el universo
   ETF/índice que EXP-002 ya usó) — sin bloqueo de datos nuevos,
   comparables directo contra Equal Weight y contra el propio EXP-002.
4. **Resolver sesgo de supervivencia + decidir proveedor de
   fundamentales** — un solo punto de decisión que desbloquea STR-005
   y hace confiable cualquier resultado nuevo de STR-004/006/008.
5. **STR-005** (Quality & Value), una vez resuelto el punto 4.
6. **STR-008** (combinado) al final, solo si STR-004/005/006/007 por
   separado dieron evidencia que vale la pena combinar.
7. **Dashboard de EXP-009** (Overview, Strategy Research, Backtesting,
   Risk Analysis, Forward Testing, Experiment Log) en paralelo, una vez
   que haya al menos 2-3 estrategias con resultados reales que mostrar.

## Decisiones resueltas con el usuario (2026-12-09)

1. **ID**: confirmado **EXP-009**.
2. **"Modelo B"**: no es EXP-005 ni ninguna entidad del repo — es un
   requisito de reporte: comparar cada estrategia nueva contra el
   motor IBKR en vivo, el motor Paper simulado y los benchmarks
   pasivos. Incorporado arriba en STR-009 y en la sección 8 de
   métricas (ver nota de implementación).
3. **Datos fundamentales/sesgo de supervivencia**: autorizado investigar
   proveedores (costo, cobertura point-in-time) y presentarlos antes de
   contratar nada. Resultado de la investigación abajo.
4. **Orden de implementación**: aprobado tal cual.

## Corrección al paso 1 (consolidar `prl.stats`): no es un refactor seguro

Al intentar moverlo, se encontró que lo que parecía duplicación
literal entre `reverse_winners/evaluation.py`,
`short_pressure/evaluation.py`, `growth_max/evaluation.py` y
`portfolio_architecture/baseline.py` en realidad tiene diferencias de
fórmula reales, no solo de estilo: `deflated_sharpe_ratio` maneja
casos borde (`n<2`, `sd==0`) distinto en cada módulo;
`bootstrap_bloques` consume el RNG en orden distinto entre
`reverse_winners` (loop) y `short_pressure` (vectorizado) — misma
semilla, **números distintos**; `comparacion_bootstrap` ni siquiera
calcula lo mismo en los 3 módulos (medias vs. diferencias vs. CAGR).
Fusionarlas habría exigido arbitrar cuál fórmula es "la correcta" y
eso podría cambiar cifras ya publicadas en `RESULTADOS.md` de
EXP-002/004/005/008 — exactamente lo que la regla de "no modificar
experimentos existentes sin autorización" prohíbe. **Se decidió no
tocar los 4 módulos existentes.**

En su lugar: `prl.stats` se escribe **desde cero, hacia adelante, solo
para EXP-009** (no es un refactor de lo viejo, es el estándar nuevo
para lo que sigue) — usando las versiones más defensivas ya existentes
como referencia (ej. las de `short_pressure`, que sí guardan contra
`NaN`/`n<2`/`sd==0`) pero como código nuevo con sus propios tests,
sin cambiar ni una línea de los 4 módulos existentes ni sus resultados
publicados.

## Proveedores de datos investigados (STR-005 + sesgo de supervivencia)

Ninguno de estos precios viene confirmado desde la página oficial
vigente del proveedor (varios requieren cuenta/login o "contactar
ventas") — esto es un mapa de candidatos para decidir cuál probar
primero, no una cotización final.

| Proveedor | Fundamentales point-in-time | Survivorship-free (delistadas) | Costo (sin confirmar oficialmente) | Notas |
|---|---|---|---|---|
| **EODHD** | Sí (producto separado) | **Sí, documentado oficialmente** | ~$20-60/mes por producto, ~$100/mes o ~$1,000/año el bundle (cifras de terceros) | Única marca con AMBAS piezas documentadas oficialmente — mejor punto de partida |
| **Tiingo** | **Sí, explícito** ("As-Reported", ligado a fecha de filing) | No confirmado oficialmente | Plan bajo/gratuito + ~$50/mes sin confirmar | Fundamentales más claramente point-in-time de la lista |
| **Norgate Data** | No (solo precios) | **Sí, confirmado** (bases "US Equities"/"US Equities Delisted") | Conflictivo entre fuentes ($35/mes a ~$780/año) | Estándar de facto de la comunidad quant para esto específicamente |
| Sharadar (Nasdaq Data Link) | SF1 cubre fundamentales | SEP es survivorship-free | No encontrado (requiere contacto) | — |
| Polygon.io (Massive.com) | Sí desde tier Advanced | Documentado | ~$199/mes (el más caro) | — |
| SimFin+ | Sí | No confirmado | Por créditos, no confirmado | — |

**Recomendación de la investigación**: empezar por **EODHD** (prueba
modular, producto por producto, antes de comprometerse al bundle). Si
sus fundamentales no resultan verdaderamente point-in-time al
probarlos, la alternativa es **Norgate (precios/delistadas) + Tiingo
(fundamentales as-reported)** — dos proveedores en vez de uno, pero
cada pieza más sólida. Ninguna compra se hace sin que el usuario la
apruebe explícitamente, con el precio ya verificado directamente en la
fuente oficial.

### Precios oficiales confirmados (2026-12-09, segunda vuelta)

Verificado directo en la página de pricing vigente de cada proveedor
(no estimados de terceros):

- **EODHD**: ALL-IN-ONE (fundamentales+EOD+intraday+dividends/splits)
  **$99.99/mes ó $999.90/año**. Su documentación técnica de
  fundamentales **no menciona en ningún lugar** el concepto de
  point-in-time/restatements — solo lo documentan para la membresía
  histórica del S&P 500, no para fundamentales de empresas. Delistadas
  antes de 2018 traen solo precio, sin fundamentales. **No se confirma
  point-in-time real.**
- **Norgate (Platinum, el tier mínimo con delistadas) + Tiingo
  (Power)**: ~$930/año combinado, sin contar un posible add-on de
  fundamentales de Tiingo cuyo precio no es público. Además, **Norgate
  no es una API en la nube** — requiere una máquina Windows dedicada
  corriendo su software "Norgate Data Updater" 24/7, incompatible con
  este entorno Linux/cloud sin infraestructura adicional.
- **Sharadar (sharadar.com/subscribe)**: **el más barato con precio
  público real** — Fundamentals $19/mes, Prices $9/mes, Investors
  $19/mes, **Bundle de los tres $29/mes**. Su FAQ confirma
  explícitamente que la vista As-Reported (ARQ/ARY/ART) es point-in-time
  y no se reescribe con restatements — la única confirmación oficial
  real de las tres. El precio público está bajo "Personal Use License";
  uso comercial requiere contactar `contact@sharadar.com`.

### Decisión final (2026-12-10): no se contrata ningún proveedor de pago

El usuario decidió explícitamente no gastar dinero en esto ("no quiero
gastar, saltemos todo lo que tenga costo"). Con esa instrucción:

- **STR-005 (Quality & Value) queda bloqueado indefinidamente** — no
  hay ruta gratuita conocida a fundamentales point-in-time confiables.
  No se investigan más proveedores de pago salvo que el usuario cambie
  esta decisión explícitamente.
- **El sesgo de supervivencia en el universo de acciones individuales
  (STR-004/006/008) queda sin resolver** por el mismo motivo — ningún
  proveedor gratuito confirmado cubre constituyentes históricos +
  delistadas de forma confiable.
- **STR-008 (combinado)** ya dependía de que STR-004/005/006
  individuales dieran evidencia que valiera combinar — con STR-005
  bloqueado y STR-004/006 ya evidenciados como débiles/negativos en
  EXP-003, no hay base para iniciarlo. Queda **NOT STARTED, sin
  bloqueo de dato nuevo por resolver, sino sin justificación para
  empezar**.
- Los pasos 4-6 del plan de implementación (sección anterior) quedan
  **cerrados sin ejecutar** por esta decisión, no pendientes de datos.
