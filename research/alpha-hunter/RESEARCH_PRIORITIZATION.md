# Project Alpha Hunter — Fase 3-5: catálogo cruzado y priorización

Síntesis de `ACADEMIC_PAPERS.md`, `OPEN_ASSET_PRICING.md`,
`GITHUB_DISCOVERIES.md`, `QUANT_COMPETITIONS.md`,
`SYSTEMATIC_FUNDS.md`, `STRATEGY_FAMILIES.md`, cruzados contra
`EXISTING_EXPERIMENT_AUDIT.md`. No se presenta este ranking como
predicción de rentabilidad — es originalidad + evidencia +
reproducibilidad + viabilidad de datos/ejecución para un inversor
individual, en ese orden de peso.

## Matriz de cobertura (familia vs. estado en este laboratorio)

| Familia | Estado en el lab | Evidencia académica encontrada | Bloqueo real |
|---|---|---|---|
| Momentum / trend-following | REJECTED 3x (EXP-002/005/011-A) | Fuerte pero ya explotada | Ninguno — ya se probó y perdió |
| Mean reversion | REJECTED 2x (EXP-004, EXP-008/011-B) | — | — |
| Dividendos/calidad (fundamentales) | REJECTED (EXP-010), bloqueado (STR-005) | AQR/DFA, fuerte | **Resuelto parcialmente** — ver OpenAP abajo |
| Combinación de portafolio | Inconclusive (EXP-008), REJECTED (STR-001/002/003) | — | — |
| Régimen macro | Inconclusive (EXP-001, EXP-013) | — | — |
| **Arbitraje estadístico / cointegración** | **Cero experimentos** | Gatev-Goetzmann-Rouwenhorst 2006 (RFS), top journal, muy replicado | Ninguno de datos — código real disponible (`arbitragelab`) |
| **Overnight Alpha** | **Registrada (EXP-021), nunca corrida** | Lou-Polk-Skouras, Bogousslavsky — sólida | Ninguno — datos ya existen |
| **PEAD** | Registrada (EXP-019), bloqueada | Bernard-Thomas 1989, clásico, muy replicado | Estimaciones de analistas point-in-time gratis — **parcialmente resoluble con OpenAP** |
| **Futures carry** | Cero experimentos (EXP-012 solo cubre momentum) | Koijen-Moskowitz-Pedersen-Vrugt 2018 (JFE) | Mismo que EXP-012 (infra de datos sin construir) |
| **Cross-asset lead-lag** | Registrada (EXP-018), sin auditar | Parcial (cross-asset momentum, Asness-Moskowitz-Pedersen 2013) | Ninguno |
| Volatility risk premium | Cero experimentos | Carr-Wu 2009 (RFS) | Datos de volatilidad implícita — probablemente sin fuente gratis, no confirmado |
| Market microstructure | Cero experimentos | Real pero requiere L2/L3 + colocation | **Infeasible para individuo** — no entra al backlog |
| ML para selección de factores/régimen | Explícitamente fuera de alcance (ADR 0033) | Gu-Kelly-Xiu y similares | No es dato, es disciplina — el lab ya decidió no usarlo sin justificación nueva |

## Hallazgo con más impacto práctico inmediato

**Open Source Asset Pricing (212 factores, gratis, mensual) potencialmente
desbloquea STR-005 (Quality & Value) de EXP-009**, que llevaba
bloqueado desde su auditoría original por falta de una fuente gratis de
fundamentales point-in-time (se habían descartado EODHD $99.99/mes,
Norgate+Tiingo ~$930/año, Sharadar $29/mes). **Limitación real que no
desaparece**: los datos son mensuales, no diarios — usarlos como señal
de entrada diaria repetiría el mismo problema de desajuste de
frecuencia que ya le costó caro a EXP-011. Antes de prometer que esto
resuelve el bloqueo hay que: (1) abrir el Signal Browser /
`SignalDoc.csv` de OpenAP para confirmar qué predictores específicos de
calidad/valor/profitabilidad están disponibles, y (2) diseñar el
pre-registro asumiendo rebalanceo mensual, no diario, desde el inicio.

## Top 10 oportunidades, rankeadas

1. **Overnight Alpha (EXP-021)** — ya registrada, cero bloqueo de datos, literatura sólida, infraestructura mínima (solo precios de apertura/cierre que ya tenemos). **Listo para auditar y construir ya.**
2. **Arbitraje estadístico / pairs trading con cointegración** — cero experimentos previos en el lab (mecanismo genuinamente distinto de todo lo ya probado), evidencia académica de primer nivel (RFS 2006), código de referencia real y con licencia abierta (`hudson-and-thames/arbitragelab`, BSD-3) para consultar metodología (no copiar ciegamente). **Candidato a nuevo experimento (EXP-023).**
3. **Desbloquear STR-005 (Quality & Value) vía Open Source Asset Pricing** — resuelve un bloqueo ya documentado sin pagar, pero exige rediseñar el experimento a frecuencia mensual desde el pre-registro, no diaria.
4. **Futures carry, como segunda hipótesis dentro de EXP-012** — mecanismo distinto de la hipótesis de momentum ya planeada para EXP-012; agregar antes de construir la infraestructura de datos de futuros (se comparte el mismo trabajo de datos).
5. **Cross-asset lead-lag (dentro de EXP-018)** — sin bloqueo, pero el diseño actual es todavía vago; necesita una auditoría formal antes de pre-registrar.
6. **PEAD, revisando si OpenAP resuelve el bloqueo de datos** — si el Signal Browser tiene un predictor de sorpresa de resultados utilizable, esto se desbloquea igual que STR-005.
7. **Comparar la implementación de DSR/walk-forward de `stefan-jansen/machine-learning-for-trading` contra la propia (`prl.stats`)** — no es una estrategia nueva, es control de calidad metodológico de bajo costo y alto valor.
8. **Jensen-Kelly-Pedersen "Replication Crisis" (153 factores, 93 países)** — extiende la investigación fuera de EE.UU.; interesante pero secundario frente a 1-4.
9. **Volatility risk premium** — evidencia académica real (Carr-Wu 2009), pero probablemente bloqueado por falta de datos de volatilidad implícita gratis — confirmar antes de invertir tiempo.
10. **Reconstrucción de estrategias de AQR (value+momentum combinado, factor momentum)** — bibliografía pública sólida, pero el mecanismo (momentum/value) ya se probó 3 veces y perdió — bajo valor marginal salvo que se combine de una forma genuinamente distinta a lo ya intentado.

**Explícitamente fuera del backlog, no por falta de evidencia sino por
inviabilidad de ejecución para un inversor individual:** microestructura
de mercado (order book imbalance, efectos de subasta) — requiere datos
L2/L3 en tiempo real y latencia de colocation.
