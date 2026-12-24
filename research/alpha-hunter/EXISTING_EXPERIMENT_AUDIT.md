# Project Alpha Hunter — Fase 1: Auditoría de experimentos existentes

Compilado directamente del repo `pulso-research-lab` (22 experimentos
registrados, EXP-000 a EXP-022) y de `algo_trading_platform` (motor de
producción referenciado por EXP-003/009). Ningún experimento existente
fue modificado para producir este documento. Costos de transacción:
salvo que se indique otra cosa, todo el laboratorio usa 0.05% comisión +
0.05% slippage por lado (`METHODOLOGY.md`), benchmark primario SPY
buy & hold.

## Tabla maestra

| Experiment ID | Strategy family | Hypothesis | Assets | Data period | DSR (umbral) | Status | Duplicidad real |
|---|---|---|---|---|---|---|---|
| EXP-001 | Macro overlay / crisis detection | Modelo multifactor de "emergencia" detecta régimen de crisis antes que señales simples (SMA200) | ETFs amplios | n=162 episodios | DSR 0.903 (no es el criterio decisivo — gate real es un IC de bootstrap sobre Calmar vs. SMA200, que incluye cero) | **Inconclusive** | — |
| EXP-002 | Momentum / crecimiento geométrico | Asignación de riesgo multi-activo con crecimiento geométrico supera 60/40 | Multi-activo global | n_trials=17,280 | DSR≈0 | **Tested unsuccessfully (REJECTED)** | Mecanismo = momentum, mismo que EXP-005/011-A |
| EXP-003 | Validación de motor de producción | Los 3 buckets de producción (`algo_trading_platform`) muestran ventaja real una vez corregido por intentos | Universo S&P1500 + ETFs | 47 configs históricas (Capa 3), placebo (Capa 4) | Capa 3 largo_plazo: contradicción interna no resuelta (0.00 vs 1.00 según qué Sharpe se use — bug de cálculo de percentil ya corregido mencionado en el propio documento); mediano/riesgo_alto: DSR≈0 | **Mixto / sin etiqueta única** — mediano_plazo y riesgo_alto REJECTED; largo_plazo con hallazgo sin resolver | STR-004/006 de EXP-009 heredan este resultado sin recorrer |
| EXP-004 | Short pressure reversal | Reversión tras caída bajo presión short elevada | S&P1500, grilla 140 variantes | DSR 0.27 (umbral 0.95, piso 0.5) | **Tested unsuccessfully (REJECTED)** | Placebo 85.7% (no distingue); bootstrap 64.6% (necesitaba 80%) |
| EXP-005 | Reverse Winners (caso-control) | Características previas a subidas extraordinarias predicen continuación | S&P1500, 2022-2026 locked-test | DSR 0.534 (umbral 0.95) — mejor evidencia secundaria del lab: bootstrap 87.93%, placebo percentil 99.7%, PBO 32.9% | **Inconclusive** (único piso de DSR no superado pese a evidencia corroborante fuerte) | Mecanismo compartido con EXP-016 (cerrado como duplicado explícito) |
| EXP-006 | Strategy DNA (reverse-engineering de traders) | Reglas de 4-5 traders de eToro son reconstruibles y replicables | 5 sujetos eToro | Sin backtest | **Tested unsuccessfully** — CERRADO 2026-12-03, evidencia insuficiente, sin alfa detectable | Sin overlap mecánico con el resto |
| EXP-007 | Piloto de ejecución (fricción real) | La fricción real de eToro coincide con el spread estático ya medido | Bucket Mediano Plazo | n/a | **Not tested** — `LOCKED`, bloqueado esperando key de escritura `agent-portfolio:write` | No evalúa alfa, evalúa fricción |
| EXP-008 | Combinación de portafolio (A-D) | Pesos óptimos entre 4 estrategias ya existentes mejoran Calmar sin subir Max DD | A momentum / B trend / C breakout / D mean-reversion RSI2 | n_trials=300 (146 grilla + 146 con overlay + 8 nombrados) | Mejor DSR 0.822 (umbral 0.95) | **Inconclusive** — patrón monótono real (más peso a D → mejor Calmar) pero no cruza el umbral; overlay de régimen empeora el DSR en 146/146 pares | D (mean-reversion RSI2) es el mismo mecanismo que la pata "D" en EXP-011 |
| EXP-009 | Lab institucional (9 sub-estrategias) | Estrategias institucionales publicadas (Markowitz, Monte Carlo, CVaR, momentum, trend, stops) superan Equal Weight | Universo ETF | STR-001 DSR 0.908, STR-002 0.912, STR-003 0.848 (clears su propio umbral 0.80) | **Tested unsuccessfully** en los 3 (STR-001/003 fallan un gate DISTINTO al DSR: 62% de ventanas con Sharpe>0 vs. 65% exigido, por margen estrecho; STR-002 cumple el gate pero CAGR 3.14% vs. 8.66% de Equal Weight — no es útil aunque "pase") | STR-004 (momentum) y STR-006 (trend) ya investigados vía EXP-003, STR-006 además REJECTED por sesgo de supervivencia confirmado (26.21% universo curado vs. 11.57% neutral) |
| EXP-009 STR-005 | Quality & Value | Factores fundamentales de calidad/valor generan alfa | — | — | **Not tested** — bloqueado, sin fuente gratis de datos fundamentales point-in-time (EODHD $99.99/mes, Norgate+Tiingo ~$930/año, Sharadar $29/mes, todas declinadas) |
| EXP-009 STR-007 | Stop-loss dinámico | 12 variantes nuevas de stop superan el ATR-trailing de producción | 3 estrategias de producción | 15 variantes, mejor DSR 0.535 (Chandelier) | **Tested unsuccessfully** — ninguna variante nueva supera las 3 condiciones a la vez |
| EXP-009 STR-008 | Combinación de factores | — | — | — | **Not tested** — sin justificación, estrategias alimentadoras (004/005/006) demasiado débiles |
| EXP-010 | Dividend Compounding | Selección/reinversión sistemática de dividendos supera benchmarks pasivos | ETFs de dividendos | DSR 0.096 (umbral 0.95, piso 0.5) | **Tested unsuccessfully (REJECTED)** — placebo percentil 0.0 (peor que el azar); pierde contra su propio buy&hold y contra VIG/SCHD/DGRO los tres a la vez | — |
| EXP-011 | Intraday Adaptive (5 candidatos) | Decisión cada 15 min (momentum/mean-rev/breakout/short-pressure/selector de régimen) supera benchmarks pasivos | 25 instrumentos, sesión regular, 2025-02→2026-12 | A 3.7e-7, B 5.9e-7, C 1.7e-8, D 0.0013 (umbral 0.95, piso 0.5) | **Tested unsuccessfully** en A-D (REJECTED); **E Inconclusive** (0 operaciones — selector se negó a apostar por falta de soporte) | D (short pressure intraday) supera benchmarks en CAGR crudo pero es exactamente el falso positivo que la corrección por multiplicidad existe para atrapar |
| EXP-012 | Futures Alpha (momentum) | Time-series momentum sobrevive en futuros con costos reales | 17 instrumentos (índices/commodities/FX/tasas) | — | **Not tested** — `LOCKED`, infraestructura de datos sin construir | Mecanismo = momentum (igual que EXP-002/005/011-A), nueva clase de activo |
| EXP-013 | Interest Rate & Macro Regime | Régimen de tasas (nivel×dirección) permite ajustar exposición | VOO/QQQ/BND/GLD, 2010-2026 | Principal 0.792, QQQ 0.511, GLD 0.396, BND 0.051 (umbral 0.95, piso 0.5) | **Inconclusive** (principal, QQQ); **Tested unsuccessfully** (GLD, BND) — 6/9 celdas sin ningún caso en locked-test | BND: placebo "ganó" en un control aislado (percentil 0.969) pero DSR lo rechaza — mismo patrón de falso positivo que EXP-011-D |
| EXP-014 | Producción/paper trading multi-estrategia | — (no es un experimento de descubrimiento, es ejecución en demo) | eToro demo | n/a | **No aplica clasificación de DSR** — simulación histórica 2026 completo: cartera combinada -9.0% vs. SPY +7.8% en la misma ventana | Replica EXP-005/008 en producción |
| EXP-015 | Dynamic Profit Taking | Take-profit total/parcial mejora Calmar de las 3 estrategias de producción | 3 estrategias de producción | Mejor DSR 0.467 (**umbral 0.80**, distinto al resto del lab) | **Tested unsuccessfully (REJECTED)** | Menú de salidas (stop ATR/trailing/parcial) se repite en la propuesta de EXP-020 |
| EXP-016 | Early Surge Predictability | Características previas a subidas extraordinarias (caso-control + ML) | S&P1500 | — | **Invalidated — duplicado confirmado de EXP-005**, cerrado por decisión del usuario sin correr | Mismo mecanismo que EXP-005 |
| EXP-017 | Short Squeeze Intelligence | Escasez de oferta prestable + demanda de recompra enciende squeezes | 200 small/micro-cap, 2025-02→2026-11 | DSR 0.38 (umbral 0.95, piso 0.5) | **Tested unsuccessfully (REJECTED)** — PBO 0.95; variante ganadora es la MENOS restrictiva (sin ningún disparador de demanda) | — |
| EXP-018 | 5 ideas de comunidad AI trading | Varias (event intelligence, alpha decay, cross-asset lead-lag, PEAD, selector de régimen) | — | n/a | **Not tested** — propuesta registrada, sin auditar | Alpha Decay Predictor = mismo mecanismo que EXP-015; Adaptive Strategy Selector = misma pregunta central que EXP-013 |
| EXP-019 | PEAD (post-earnings drift) | El mercado subestima sorpresas de resultados, deriva post-anuncio | — | n/a | **Not tested** — bloqueado, requiere estimaciones de analistas point-in-time gratis (no encontradas) | Elaboración de la sub-idea de EXP-018 |
| EXP-020 | Volatility Compression Breakout | Compresión de volatilidad anticipa ruptura direccional | — | n/a | **Not tested** — propuesta registrada | Entrada comparte mecanismo con H-C de EXP-011 (nunca corrida); salidas = mismo menú que EXP-015 (REJECTED) |
| EXP-021 | Overnight Alpha | Retorno overnight (cierre→apertura) distinto de retorno intradía | — | n/a | **Not tested** — propuesta registrada, sin bloqueo de datos, lista para auditar | Ningún experimento existente lo cubre |
| EXP-022 | Replicación prospectiva (P-α/β/γ, R-005) | Candidatos "casi" (DSR cercano al umbral) replicados hacia adelante en demo | 4 candidatos, eToro demo | n/a (observación, no backtest nuevo) | **Partially implemented** — en curso, evaluación a 90 días | Reusa EXP-008/EXP-005 sin modificar sus hallazgos |

## Clasificación agregada (22 experimentos / sub-líneas evaluadas)

| Clasificación | Conteo | Experimentos |
|---|---|---|
| Tested unsuccessfully (REJECTED) | 11 | EXP-002, EXP-003 (2 de 3 buckets), EXP-004, EXP-006, EXP-009 STR-001/002/003/007 (4), EXP-010, EXP-011 A-D (4), EXP-015, EXP-017 |
| Inconclusive | 5 | EXP-001, EXP-005, EXP-008, EXP-011-E, EXP-013 (principal+QQQ) |
| Invalidated (duplicado confirmado) | 1 | EXP-016 |
| Not tested (bloqueado por datos/decisión) | 6 | EXP-007, EXP-009 STR-005/008, EXP-012, EXP-019, EXP-018 (parcial) |
| Not tested (propuesta sin auditar, sin bloqueo) | 2 | EXP-020, EXP-021 |
| Partially implemented | 1 | EXP-022 |

**Ni un solo experimento, de los 22, alcanzó la etiqueta `VALIDATED`**
bajo el criterio de este laboratorio (DSR por encima de su propio
umbral declarado, placebo que distingue del azar, walk-forward con
locked-test tocado una sola vez).

## Familias de estrategia ya cubiertas (para evitar duplicar en Fase 2-5)

- **Momentum / trend-following** (precio pasado predice continuación): EXP-002, EXP-005*, EXP-009 STR-004/006, EXP-011-A, EXP-012 (nueva clase de activo, mismo mecanismo). *EXP-005 es un caso especial: no es momentum puro, es "características de un caso-control antes de una subida extraordinaria" — comparte ingredientes (volatilidad, beta, distancia a máximo) pero la pregunta es distinta.
- **Mean reversion**: EXP-004 (reversión post-caída bajo presión short), EXP-008-D / EXP-011-B (RSI2 intraday).
- **Volatility breakout**: EXP-008-C / EXP-011-C, propuesta en EXP-020 (no corrida aún como entrada independiente).
- **Short pressure / squeeze**: EXP-004 (post-caída), EXP-011-D (intraday), EXP-017 (ignición de squeeze).
- **Dividendos / quality compounding**: EXP-010 (REJECTED), EXP-009 STR-005 (bloqueado, no corrido).
- **Combinación/optimización de portafolio**: EXP-008 (grid + Risk Parity + Calmar/Sharpe opt), EXP-009 STR-001/002/003 (Markowitz/Monte Carlo/CVaR).
- **Régimen macro/overlay de riesgo**: EXP-001, EXP-013.
- **Stop-loss / gestión de salida**: EXP-009 STR-007, EXP-015.
- **Reconstrucción de traders humanos**: EXP-006.

## Familias NO cubiertas por ningún experimento corrido (confirmado, no bloqueadas por datos)

- Overnight vs. intraday return decomposition (EXP-021, propuesta, lista para auditar).
- Cross-asset lead-lag (dentro de EXP-018, propuesta).
- Statistical arbitrage / cointegration / pairs trading — **cero experimentos en este laboratorio**.
- Market microstructure (order book imbalance, bid-ask dynamics, closing/opening auction effects) — **cero experimentos**.
- Futures carry / term structure (roll yield, contango/backwardation) — **cero experimentos** (EXP-012 solo cubre momentum en futuros, no carry).
- Volatility risk premium (implied vs. realized) — **cero experimentos**.
- Machine learning para selección de factores / detección de régimen (más allá de reglas simples) — explícitamente fuera de alcance v1 en EXP-011/EXP-013 por el antecedente de sobreajuste de ADR 0033.
- Factor momentum académico (Open Source Asset Pricing, Gu/Kelly/Xiu, etc.) — **cero experimentos**.
- PEAD — propuesto (EXP-019), bloqueado por datos, nunca corrido.

## Limitaciones metodológicas transversales ya documentadas en el repo

1. Umbrales de DSR **no son uniformes**: la mayoría usa 0.95 (validación) / 0.5 (rechazo), pero EXP-015 usa 0.80 — cualquier comparación cruda entre experimentos debe normalizar por el umbral propio, no comparar el DSR crudo.
2. Sin fuente gratis de borrow fee / float histórico point-in-time (afecta EXP-004/EXP-017).
3. Sin fuente gratis de estimaciones de analistas / noticias con fecha de publicación real (afecta EXP-018/EXP-019 y bloquea STR-005 de EXP-009 salvo pago).
4. Historia intradía gratis limitada a ~2 años (Massive/Polygon Stocks Basic) — afecta EXP-011/EXP-012/EXP-017.
5. Sesgo de supervivencia confirmado en al menos un universo "curado a mano" (STR-006/riesgo_alto).
6. Comisión modelada (0.05-0.15%/lado) es más baja que la comisión real observada en eToro ($1 plano por compra en acciones largas, verificado en fills reales de EXP-014) — todo resultado de este tipo probablemente sobreestima el retorno neto real.
