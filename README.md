# Pulso Research Lab

Laboratorio de investigación cuantitativa de
[Pulso de Mercado](https://jgonzalez.app/pulso-mercado/research):
experimentos **pre-registrados, reproducibles y auditables** sobre
volatilidad, predictibilidad de retornos, regímenes y riesgo sistémico.

> Un hallazgo no cuenta como válido sin validación fuera de muestra, y un
> resultado negativo se documenta igual que uno positivo.

## Estructura

```
data/            catálogo de series, manifiesto (hashes) y reporte de calidad
src/prl/         código: descarga, validación (y, próximamente, features y backtest)
experiments/     un directorio por experimento, con su PREREGISTRATION.md
tests/           pruebas del código
METHODOLOGY.md   las reglas que rigen todo lo anterior
```

## Reproducir la base de datos

```bash
pip install -e ".[dev]"
python -m prl.data.build        # descarga, valida y congela (manifest.json)
pytest
```

Los datos crudos no se versionan en git (son grandes y de terceros): se
regeneran con el comando anterior o se descargan de los *Releases* de este
repo, y se verifican contra los SHA-256 del manifiesto.

## Experimentos

| ID | Tema | Estado |
|---|---|---|
| [EXP-001](experiments/EXP-001-emergency-model/PREREGISTRATION.md) | Modelo de emergencia multifactor | `INCONCLUSIVE` (cumple 3 de 4 criterios; pocos episodios independientes para distinguir la mejora de ruido — ver [README](experiments/EXP-001-emergency-model/README.md)) |
| [EXP-002](experiments/EXP-002-growth-max-global/PREREGISTRATION.md) | Growth-Max Global (crecimiento geométrico, universo multi-activo, frontera de apetito de riesgo) | `REJECTED` (no superó al benchmark 60/40 en el locked test 2020–2026 — ver [README](experiments/EXP-002-growth-max-global/README.md)) |
| [EXP-003](experiments/EXP-003-validacion-motor-produccion/PREREGISTRATION.md) | Validación estadística y robustez del motor de trading algorítmico (3 buckets de producción, repositorio externo `algo_trading_platform`) | **mixto, sin etiqueta única** — ninguno de los 3 buckets muestra ventaja distinguible del azar en DSR/placebo; `riesgo_alto` además `REJECTED` por sesgo de supervivencia; ninguno es frágil a parámetros/sector/ejecución — ver [RESULTADOS](experiments/EXP-003-validacion-motor-produccion/RESULTADOS.md) |
| [EXP-004](experiments/EXP-004-short-pressure-reversal/PREREGISTRATION.md) | Short Pressure Reversal (discovery de buckets de reversión bajo presión short elevada + agotamiento de precio, universo S&P 1500, grilla cerrada de 140 variantes) | `REJECTED` — corrida real completa (1,501 símbolos, 2019-2026): vence a su mejor baseline en 2/3 horizontes y 64.6% del bootstrap, pero el Deflated Sharpe Ratio (0.27) no supera ni el umbral de rechazo (0.5) y el placebo no distingue del azar (percentil 85.7%) — ver [RESULTADOS.md](experiments/EXP-004-short-pressure-reversal/RESULTADOS.md) |
| [EXP-005](experiments/EXP-005-reverse-winners/PREREGISTRATION.md) | Reverse Winners (ingeniería inversa de las mayores ganadoras de 30 días: qué características tenían antes de subir, grilla cerrada de hasta 243 variantes, debe superar un baseline de momentum de un solo factor) | `INCONCLUSIVE` — corrida real completa (1,501 símbolos, 2010-2026): el bucket descubierto supera a los 4 baselines pero el Deflated Sharpe Ratio (0.534) no alcanza el umbral de validación (0.95) tras corregir por las 81 variantes probadas. Ver [RESULTADOS.md](experiments/EXP-005-reverse-winners/RESULTADOS.md) |

| [EXP-006](experiments/EXP-006-strategy-dna/PROPUESTA.md) | Strategy DNA (reverse-engineering de las reglas de entrada/sizing/salida de traders de eToro, sin copiar sus operaciones) | **CERRADO 2026-12-03 — EXPERIMENTAL, evidencia insuficiente** ([RESULTADOS.md](experiments/EXP-006-strategy-dna/RESULTADOS.md), [CIERRE.md](experiments/EXP-006-strategy-dna/CIERRE.md)): 5 sujetos, sin alfa detectable ni relación efectivo–drawdown; el único patrón que se sostiene es que mick_repo compra tras caídas (🟠). Sin backtest ni reglas ejecutables |
| [EXP-007](experiments/EXP-007-etoro-pilot-ejecucion/PREREGISTRATION.md) | Piloto de ejecución en eToro (Agent Portfolio de balance virtual, solo bucket Mediano Plazo/Trend Following, confirmación manual por operación) — mide si la fricción real de ejecución coincide con el spread estático medido en la investigación de factibilidad de `algo_trading_platform` | `LOCKED` — bloqueado en espera de que el usuario conecte una key de eToro con escritura (`agent-portfolio:write`) |
| [EXP-008](experiments/EXP-008-portfolio-architecture/PREREGISTRATION.md) | Portfolio Architecture & Risk Efficiency (si una asignación entre estrategias cuantitativas complementarias mejora el Calmar/CAGR del portafolio actual sin subir el Max DD ni usar leverage; walk-forward, OOS bloqueado, aislado de producción) | **Prometedor, no concluyente** — grilla de 148 configuraciones corrida: el patrón (más peso a Mean Reversion RSI2 → mejor Calmar, hasta 3.01 vs. 1.78 de P0) es monótono y consistente, pero 0/148 cruza el umbral DSR>0.95 que exige este proyecto (mejor DSR: 0.875) — ver [RESULTADOS_GRILLA.md](experiments/EXP-008-portfolio-architecture/RESULTADOS_GRILLA.md) |
| [EXP-009](experiments/EXP-009-institutional-strategies-lab/AUDITORIA.md) | Institutional Investment Strategies Research & Validation Engine (9 estrategias institucionales propuestas, auditadas/reconstruidas sobre el universo ETF ya existente) | STR-001/002/003/007 `RESEARCHED` (resultado negativo); STR-005/008 **bloqueados/sin justificación** — ver [AUDITORIA.md](experiments/EXP-009-institutional-strategies-lab/AUDITORIA.md) |
| [EXP-010](experiments/EXP-010-dividend-compounding-engine/PREREGISTRATION.md) | Dividend Compounding Engine (si una estrategia sistemática de selección/reinversión de dividendos supera a benchmarks pasivos de dividendos — crecimiento del dividendo, no solo yield) | `REJECTED` — corrida real completa (1,112 pagadores elegibles del S&P 1500, 2010-2026, grilla cerrada de 48 variantes): la variante ganadora pierde contra VIG/SCHD/DGRO y contra su propio baseline buy-and-hold en el locked test 2021-2026, DSR (0.096) bajo el umbral de rechazo, y el placebo (percentil 0.0) indica que su selección fue peor que el azar — ver [RESULTADOS.md](experiments/EXP-010-dividend-compounding-engine/RESULTADOS.md) |
| [EXP-011](experiments/EXP-011-intraday-adaptive-trading-engine/PREREGISTRATION.md) | Intraday Adaptive Trading Engine (motor de decisión cada 15 min — 5 candidatos: momentum, mean reversion, volatility breakout, short pressure y selector de régimen — primera vez que este laboratorio necesita datos intradía) | `LOCKED` — universo de 25 instrumentos fijado (5 ETFs + Top 20 por volumen en dólares del S&P1500), datos vía Massive Stocks Basic (gratis, ~2 años), TQQQ limitado a backtest/validación — infraestructura de datos intradía ya construida y congelada — ver [PREREGISTRATION.md](experiments/EXP-011-intraday-adaptive-trading-engine/PREREGISTRATION.md) |
| [EXP-012](experiments/EXP-012-futures-alpha-engine/PREREGISTRATION.md) | Futures Alpha Engine (si los mercados de futuros — índices micro, materias primas, divisas, tasas — ofrecen ventaja estadística sostenible; primera vez que este laboratorio investiga futuros) | `LOCKED` — universo de 17 instrumentos verificado en Yahoo (100% gratis, decisión del usuario), horizonte diario (7.5-26 años, validación rigurosa) + intradía (piloto corto, ~70 días, `INCONCLUSIVE` esperado), Trend Following/Momentum primero (evidencia académica, Moskowitz et al. 2012) — pendiente de construir la infraestructura de datos — ver [PREREGISTRATION.md](experiments/EXP-012-futures-alpha-engine/PREREGISTRATION.md) |
| [EXP-013](experiments/EXP-013-interest-rate-macro-regime-engine/PREREGISTRATION.md) | Interest Rate & Macro Regime Engine (si los regímenes de tasas/macro permiten adaptar dinámicamente la exposición de las estrategias existentes) | `LOCKED` — Modelo B primero (solo tasas, régimen simplificado nivel×dirección, 6 celdas), universo narrow (VOO/QQQ/BND/GLD, 2010-hoy), datos de EE.UU. y México ya descargados y congelados (Banxico resuelto) — pendiente construir el clasificador de régimen y los Modelos A/B — ver [PREREGISTRATION.md](experiments/EXP-013-interest-rate-macro-regime-engine/PREREGISTRATION.md) |
| [EXP-015](experiments/EXP-015-dynamic-profit-taking-engine/PREREGISTRATION.md) | Dynamic Profit Taking Engine (si agregar take-profit total o parcial a las 3 estrategias de producción mejora el Calmar/consistencia OOS frente a no tener ninguno) — complemento directo de STR-007 (stop-loss) en EXP-009 | `REJECTED` — corrida real completa (15 variantes nuevas × 3 estrategias, R-multiples 1R/2R/3R + agotamiento de momentum + híbrido): ninguna supera las 3 condiciones pre-registradas en ningún bucket, DSR máximo 0.467 (umbral 0.80); `hybrid` (parcial + breakeven + trailing continuado) es la más cercana en los 3 buckets pero no alcanza el umbral — ver [RESULTADOS.md](experiments/EXP-015-dynamic-profit-taking-engine/RESULTADOS.md) |
| [EXP-016](experiments/EXP-016-early-surge-predictability/AUDITORIA.md) | Early Surge Predictability (qué características comparten las acciones antes de subidas extraordinarias — caso-control pareado + ML) | **CERRADO 2026-12-20 por decisión del usuario** — la auditoría encontró que la pregunta central ya es, en lo esencial, EXP-005 (Reverse Winners, `INCONCLUSIVE` en backtest y **-36.43% en producción real vía EXP-014**); el usuario decidió no continuar en vez de duplicarlo — ver [AUDITORIA.md](experiments/EXP-016-early-surge-predictability/AUDITORIA.md) |
| [EXP-017](experiments/EXP-017-short-squeeze-intelligence/RESULTADOS.md) | Short Squeeze Intelligence (identificar cuándo la escasez de oferta prestable frente a la demanda de recompra puede convertirse en combustible para un squeeze — distinto de la reversión post-caída de EXP-004) | `REJECTED` — corrida real completa (200 small/micro-cap, FINRA+Massive, 2025-02→2026-11): 5/30 variantes con soporte suficiente, pero la ganadora (`sp75_dtninguna`, el umbral MÁS BAJO y SIN disparador de demanda) no supera los 4 baselines en ningún horizonte, DSR 0.38 (umbral 0.5), PBO 0.95, placebo no distingue (percentil 0.79) y los vecinos revierten el signo — ver [RESULTADOS.md](experiments/EXP-017-short-squeeze-intelligence/RESULTADOS.md) |
| [EXP-018](experiments/EXP-018-ai-trading-community-ideas/PROPUESTA.md) | Ideas de la comunidad de AI trading (5 sub-ideas: Event Intelligence, Alpha Decay Predictor, Cross-Asset Lead-Lag, Earnings Surprise Drift/PEAD, Adaptive Strategy Selector) | `PROPUESTA` — registrada sin auditar; revisión preliminar de duplicación ya hecha: Alpha Decay Predictor se solapa con EXP-015 (`REJECTED`) y Adaptive Strategy Selector con la pregunta central de EXP-013 (`LOCKED`, sin correr); las 3 restantes (Event Intelligence, Cross-Asset Lead-Lag, Earnings Surprise Drift) no chocan con nada existente pero comparten riesgo de fuente de datos point-in-time gratis — la sub-idea Earnings Surprise Drift se elaboró después en su propio documento, ver EXP-019 — pendiente decisión del usuario sobre el resto — ver [PROPUESTA.md](experiments/EXP-018-ai-trading-community-ideas/PROPUESTA.md) |
| [EXP-019](experiments/EXP-019-post-earnings-announcement-drift/PROPUESTA.md) | Post-Earnings Announcement Drift Engine (PEAD) — si las acciones con sorpresa positiva de resultados siguen subiendo tras el anuncio; elaboración detallada de la sub-idea "Earnings Surprise Drift" de EXP-018 | `PROPUESTA` — registrada sin auditar; sin choque con experimentos existentes; bloqueo de datos conocido y no resuelto: requiere estimaciones de analistas (EPS/revenue estimado, revisiones) con fecha de publicación histórica real, point-in-time y gratis — mismo tipo de riesgo que borrow fee en EXP-017; los 3 repos de referencia de la propuesta no se han leído todavía — ver [PROPUESTA.md](experiments/EXP-019-post-earnings-announcement-drift/PROPUESTA.md) |
| [EXP-020](experiments/EXP-020-volatility-compression-breakout/PROPUESTA.md) | Volatility Compression Breakout Engine (si la compresión de volatilidad —squeeze de Bollinger/ATR— anticipa rupturas direccionales operables) | `PROPUESTA` — registrada sin auditar; solapamiento parcial: la entrada (squeeze→ruptura) comparte mecanismo con H-C "Volatility Breakout" de EXP-011 (`LOCKED`, nunca corrida — no hay resultado que duplicar), pero con metodología mucho más rica (6 variantes, retest, VIX) — vale como experimento propio; la sección de salidas (stop ATR, trailing, parciales) es casi el mismo menú que EXP-015 ya corrió y rechazó (`REJECTED`, DSR 0.467) — señal de alerta previa, no bloqueo — ver [PROPUESTA.md](experiments/EXP-020-volatility-compression-breakout/PROPUESTA.md) |
| [EXP-021](experiments/EXP-021-overnight-alpha-engine/PROPUESTA.md) | Overnight Alpha Engine (si el retorno overnight —cierre a apertura siguiente— es una ventaja operable distinta del retorno intradía) | `PROPUESTA` — registrada sin auditar; sin choque con experimentos existentes (ninguno descompone overnight vs. intradía como señal propia: EXP-011 es decisión continua intradía, EXP-017 usa el gap solo como disparador binario de otra hipótesis); sin bloqueo de datos obvio (precios diarios ya rutinarios en el laboratorio) — ver [PROPUESTA.md](experiments/EXP-021-overnight-alpha-engine/PROPUESTA.md) |

## Agenda de investigación futura

Temas guardados para después, sin hipótesis ni diseño todavía (un
nivel anterior a la lista de experimentos de arriba) — ver
[AGENDA-INVESTIGACION.md](AGENDA-INVESTIGACION.md): Volatility
Research, Return Predictability, Market Regimes, Market Anomalies,
Factor Research, Financial Machine Learning, Fondos de seguimiento de
tendencia (CTA), y patrones de precio reconocibles (chart/candlestick
patterns).

## Aviso

Material de investigación y educativo. No es asesoría de inversión.
