# EXP-008 — Resultado de la grilla (148 configuraciones), corrida real

**Corrida real el 2026-12-06**, sobre los datos ya congelados en
`data/` (snapshot hasta 2026-12-04, `--years 5`, ver `RESULTADOS_P0.md`
para el detalle de esa descarga). Esto SÍ contesta la pregunta de
investigación de `PREREGISTRATION.md` — con el alcance declarado de la
primera versión de `exp008` (146 combinaciones A-D + P1 + P2, sin
overlay E, sin P3/P7, sin selección post-hoc P4/P5/P6/P8).

Resultado completo: `runs/exp008_grilla_20261206/results.json` (148
configuraciones, cada una con métricas de periodo completo, DSR, y las
5 ventanas OOS).

## P0 por la misma tubería, para comparar manzanas con manzanas

El P0 de `RESULTADOS_P0.md` se calculó con el harness de EXP-003
directamente; aquí se recalcula con la MISMA tubería que evalúa las 148
configuraciones (`adapters`→`baseline`), para que la comparación sea
exacta (pequeñas diferencias de redondeo/alineación de fechas entre
ambos métodos son normales y no cambian la conclusión):

| | CAGR | Max DD | Sharpe | Calmar | DSR (con n_trials=148) |
|---|---|---|---|---|---|
| **P0 (13/10/7, sin D)** | 22.56% | 12.68% | 1.50 | **1.78** | 0.674 |

## Top 10 por Calmar de la grilla

| Config | Pesos (A/B/C/D) | CAGR | Max DD | Sharpe | Calmar | DSR | Etiqueta walk-forward |
|---|---|---|---|---|---|---|---|
| grilla_006 | 0 / 0.3 / 0.2 / 0.5 | 24.10% | 8.02% | 1.83 | **3.01** | 0.867 | VALIDATED |
| grilla_010 | 0 / 0.4 / 0.1 / 0.5 | 24.26% | 8.20% | 1.83 | 2.96 | 0.859 | VALIDATED |
| grilla_007 | 0 / 0.3 / 0.3 / 0.4 | 25.65% | 8.75% | 1.75 | 2.93 | 0.853 | VALIDATED |
| grilla_004 | 0 / 0.2 / 0.4 / 0.4 | 25.24% | 8.65% | 1.59 | 2.92 | 0.783 | VALIDATED |
| grilla_011 | 0 / 0.4 / 0.2 / 0.4 | 25.92% | 9.08% | 1.84 | 2.86 | **0.875** (mejor DSR de toda la grilla) | VALIDATED |
| grilla_003 | 0 / 0.2 / 0.3 / 0.5 | 23.79% | 8.41% | 1.70 | 2.83 | 0.826 | VALIDATED |
| grilla_008 | 0 / 0.3 / 0.4 / 0.3 | 27.09% | 9.75% | 1.63 | 2.78 | 0.807 | INCONCLUSIVE (3/5 ventanas) |
| grilla_026 | 0.1 / 0.2 / 0.2 / 0.5 | 21.72% | 7.83% | 1.77 | 2.77 | 0.834 | VALIDATED |
| grilla_016 | 0 / 0.5 / 0.1 / 0.4 | 26.06% | 9.41% | 1.81 | 2.77 | 0.857 | VALIDATED |
| grilla_027 | 0.1 / 0.2 / 0.3 / 0.4 | 23.25% | 8.45% | 1.68 | 2.75 | 0.819 | INCONCLUSIVE (3/5 ventanas) |

**8 de las 10 mejores por Calmar llevan la etiqueta VALIDATED** del
walk-forward (≥4/5 ventanas OOS con Sharpe>0, sin que una sola ventana
domine >60% del retorno compuesto). Todas las 10 mejores tienen
**`A_time_series_momentum` en 0% o 10%** (la estrategia más floja de
las 4 por separado, ver `RESULTADOS_P0.md`) y **`D_mean_reversion_rsi2`
entre 30% y 50%** (el tope permitido por el pre-registro).

## El patrón es monótono y consistente, no un artefacto de una sola combinación

Promedio de Calmar de TODAS las combinaciones de la grilla, agrupado
por cuánto peso le dan a D:

| Peso de D | Calmar promedio (n combinaciones) |
|---|---|
| 0% | 1.86 (n=21) |
| 10% | 1.96 (n=25) |
| 20% | 2.09 (n=27) |
| 30% | 2.25 (n=27) |
| 40% | 2.40 (n=25) |
| 50% (tope permitido) | 2.44 (n=21) |

Sube de forma monótona y pareja — no es que una sola combinación rara
se dispare: **cuanto más peso lleva D (Mean Reversion RSI2) dentro del
tope de 50%, mejor Calmar promedio tiene cualquier combinación**, sin
excepción por bucket.

## Pero ninguna combinación cruza el umbral estadístico que este proyecto exige

**0 de 148 configuraciones alcanza DSR > 0.95** (el umbral de
"VALIDATED" que usaron EXP-003/004/005 para hablar de ventaja
distinguible del azar, corrigiendo por el número real de intentos). El
mejor DSR de toda la grilla es **0.875** (`grilla_011`), y solo 29 de
148 superan 0.80. De las 41 configuraciones con etiqueta VALIDATED del
walk-forward, solo 16 además tienen DSR > 0.80.

**Esto significa que el patrón (más D → mejor Calmar) es real y
consistente en los datos, pero no se puede todavía llamar una ventaja
estadísticamente confirmada** con el mismo rigor que este proyecto le
exigió a EXP-003/004/005 — exactamente el mismo tipo de resultado
"prometedor pero no concluyente" que ya se documentó en EXP-004
(Short Pressure Reversal) y EXP-005 (Reverse Winners).

## P1 y P2 (los portafolios con regla fija, no de la grilla)

| | Pesos (A/B/C/D) | Calmar | DSR | Etiqueta |
|---|---|---|---|---|
| P1 Equal Weight | 25/25/25/25 | 2.24 | 0.800 | INCONCLUSIVE (3/5 ventanas) |
| P2 Volatility Weight | 32.3/20.6/14.2/33.0 | 2.14 | 0.774 | VALIDATED |

Ambos superan a P0 (Calmar 1.78) con solo repartir el capital entre las
4 candidatas en vez de excluir D por completo — ninguno de los dos
necesitó optimizarse para lograrlo.

## Limitaciones importantes de ESTA versión (declaradas, no silenciadas)

- **El modelo de combinación asume rebalanceo diario gratuito entre
  las 4 candidatas** (`adapters.combinar_portafolio`, misma técnica que
  `benchmark_diversificado`/ADR 0039) — no modela el costo de
  reequilibrar el capital entre 4 "libros" de estrategia todos los
  días. La fricción POR OPERACIÓN de cada estrategia individual (A-D)
  sí está incluida (viene de los backtests de `algo_trading_platform`),
  pero el costo de mover capital ENTRE estrategias no.
- Sin overlay E (régimen/riesgo de EXP-001), sin P3 (Risk Parity real),
  sin P7 (Baseline+Overlay) — quedan para una iteración posterior.
- D (Mean Reversion RSI2) ya tiene un antecedente real importante: se
  probó en producción como bucket independiente y se revirtió (ADR
  0019/0026/0027) — el motivo de esa reversión no es parte del alcance
  de este análisis y no se investiga aquí, pero cualquier decisión de
  llevar esto a producción debería revisarlo primero.
- Esto sigue siendo, igual que P0, un resultado DESCRIPTIVO sobre un
  periodo histórico específico (2022-09 a 2026-12) — no una garantía
  hacia adelante.

## Qué sigue

Esto no decide nada por sí solo — per `PROPUESTA.md`: "ningún resultado
positivo promueve automáticamente una estrategia a producción". El
patrón es lo bastante consistente como para justificar invertir en la
siguiente iteración (overlay E, Risk Parity real, el presupuesto
completo de 292 con el overlay) antes de sacar cualquier conclusión
operativa.
