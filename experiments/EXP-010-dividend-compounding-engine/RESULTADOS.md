# EXP-010 — Dividend Compounding Engine · Resultado real

**Etiqueta final: `REJECTED`.**

Corrida real completa sobre datos congelados: universo de 1,112
pagadores elegibles (S&P 1500 de EXP-004/005 filtrado por
`data/raw/dividends_manifest.json`), 2010-01-01 → 2026-12-10, grilla
cerrada de 48 variantes, split discovery/validation/locked-test fijado
por cobertura real en `PREREGISTRATION.md` antes de correr nada.
Resultado completo: `runs/EXP-010-dividend-compounding-engine/20261211T071953Z/results.json`.

## Limitación operativa declarada antes de leer el resultado

El criterio de `PREREGISTRATION.md` "sin depender de <20% de los
holdings" **no se evalúa en el código** — ningún módulo de este
experimento (`features`/`grid`/`baselines`/`evaluation`/`exp010`)
descompone el retorno del locked test por holding individual. No se
inventó una cifra para este criterio: queda sin verificar. Dado que el
resultado es `REJECTED` por un margen amplio en todos los demás
criterios (ver abajo), esta limitación no cambia la conclusión, pero
se declara igual, siguiendo la misma convención que el resto del
laboratorio.

## El criterio de éxito, aplicado literalmente

`PREREGISTRATION.md` exige, para `VALIDATED`, que la variante ganadora
**supere a VIG, SCHD y DGRO a la vez** (no solo a SPY), con DSR≥0.95
sobre las 48 variantes, bootstrap consistente contra esos 3 benchmarks,
y que el placebo distinga el resultado del azar. Ninguna de las 4
condiciones se cumple:

| Criterio | Resultado | Umbral | ¿Pasa? |
|---|---|---|---|
| Calmar del locked test vs. VIG/SCHD/DGRO | 0.267 vs. 0.549 / 0.723 / 0.633 | superar los 3 | **No — pierde contra los 3** |
| DSR (n_trials=48) | 0.096 | ≥0.95 (validación) / <0.5 (rechazo) | **No — cae bajo el umbral de rechazo** |
| Bootstrap vs. VIG/SCHD/DGRO (fracción de réplicas a favor) | 0.298 / 0.254 / 0.247 | ≥0.95 | **No** |
| Placebo (percentil del retorno real vs. azar) | 0.0 | ≥0.95 | **No — peor que el 100% de las réplicas placebo** |

## Variante ganadora (elegida por Calmar en validation, nunca en locked test)

`yn_nomom_M_efectivo`: criterio `yield_naive` (no `dividend_growth`),
sin filtro de momentum, rebalanceo mensual, dividendos a efectivo
(reinvertidos solo en el siguiente rebalanceo, no al momento de
recibirlos).

## Resultado completo en el locked test (2021-01-01 → 2026-12-10)

| | CAGR | Max DD | Sharpe | Sortino | Calmar | Vol. anual. |
|---|---|---|---|---|---|---|
| **Variante ganadora** | **6.33%** | 23.67% | 0.394 | 0.577 | **0.267** | 21.39% |
| Baseline buy-and-hold (universo elegible) | 9.64% | 22.45% | 0.617 | 0.902 | 0.430 | 17.41% |
| Baseline high-yield naive (sin filtros) | 7.86% | 29.01% | 0.467 | 0.681 | 0.271 | 20.97% |
| SPY | 14.08% | 24.50% | 0.863 | 1.251 | 0.575 | 16.27% |
| VOO | 12.74% | 24.52% | 0.791 | 1.137 | 0.520 | 16.34% |
| VIG | 11.18% | 20.39% | 0.816 | 1.183 | 0.549 | 13.70% |
| SCHD | 12.18% | 16.84% | 0.860 | 1.262 | **0.723** | 14.05% |
| DGRO | 12.22% | 19.31% | 0.905 | 1.316 | 0.633 | 13.29% |

La variante ganadora no solo no supera a los 3 benchmarks de
dividendos (VIG/SCHD/DGRO): **pierde incluso contra su propio baseline
buy-and-hold del universo elegible** (Calmar 0.267 vs. 0.430, CAGR
6.33% vs. 9.64%) y queda prácticamente empatada con el baseline
high-yield naive que el programa original pidió usar explícitamente
como referencia de "lo que no se debe asumir que funciona" (Calmar
0.271). SCHD, el mejor benchmark de dividendos en Calmar (0.723), más
que triplica el de la variante ganadora.

## El placebo es la señal más clara: la selección no distingue del azar

El placebo compara el retorno forward promedio de lo que la variante
ganadora realmente eligió en cada fecha de rebalanceo del locked test
contra 1,000 muestras de "elegir al azar entre los mismos candidatos
elegibles ese día" (mismo principio que el placebo de EXP-004/005: pool
de candidatos reales, no la curva de equity). El resultado — **percentil
0.0** — significa que la selección real tuvo un retorno forward
promedio **peor que las 1,000 réplicas de selección aleatoria**, no
solo "no mejor". El criterio de selección por yield puro (sin filtrar
por crecimiento del dividendo, momentum ni recortes) parece haber
seleccionado sistemáticamente peor que el azar en esta ventana, no
simplemente "sin ventaja".

## Qué dicen los 48 resultados de discovery/validation sobre las hipótesis individuales (exploratorio, no la etiqueta final)

La etiqueta final (`REJECTED`) depende solo del locked test. Pero los
48 resultados de discovery/validation son evidencia honesta sobre las
hipótesis que motivaron el diseño — se reportan aquí como lo que son:
exploratorio, no confirmatorio (no pasaron por ningún split adicional).

* **H1 (Dividend Growth > Yield puro)**: en **media y mediana** del
  Calmar de validation, las 24 variantes por `dividend_growth` superan
  a las 24 por `yield_naive` (media 0.130 vs. 0.090; mediana 0.122 vs.
  0.061) — consistente con H1. Pero el **punto máximo** de Calmar en
  validation es justo una variante `yield_naive`
  (`yn_nomom_M_efectivo`, 0.231) — ligeramente por encima del máximo de
  `dividend_growth` (0.221, `dg_nomom_Q_efectivo`). El proceso de
  selección del experimento (elegir SIEMPRE el máximo puntual de la
  grilla) eligió precisamente esa excepción, no el patrón típico — un
  ejemplo concreto, con datos reales, de por qué el DSR existe: el
  máximo de 48 variantes está inflado por selección, y en este caso el
  máximo resultó ser la variante atípica, no la que el patrón general
  habría favorecido.
* **H4 (Momentum mejora el resultado)**: **rechazada por los datos**,
  en la dirección opuesta a la hipótesis — las 24 variantes CON filtro
  de momentum promedian Calmar de validation 0.074, contra 0.146 de las
  24 SIN filtro. Excluir candidatos con momentum(60)≤0 empeoró el
  resultado en esta ventana, no lo mejoró.
* **H2 (Reinversión sistemática mejora el crecimiento)**: **sin
  diferencia detectable** en el horizonte de validation — Calmar
  promedio prácticamente idéntico entre `total` (0.110), `efectivo`
  (0.111) y `condicional` (0.110). El modo de reinversión no fue el
  factor que separó variantes en esta ventana; el efecto de
  compounding que motiva H2 necesitaría un horizonte más largo o una
  comparación directa de CAGR a muy largo plazo, no Calmar de 4 años,
  para evaluarse con más fuerza.
* **Frecuencia de rebalanceo**: mensual domina claramente sobre
  trimestral/semestral/anual en validation (Calmar promedio 0.209 vs.
  0.097 / 0.084 / 0.051) — consistente con que un universo de
  pagadores de dividendos cambia de composición (altas/bajas de
  elegibilidad, recortes) con suficiente frecuencia como para que
  rebalancear más seguido ayude, al menos en este periodo.

Ninguno de estos cuatro puntos cambia la etiqueta `REJECTED` — se
reportan porque son el tipo de patrón que, de replicarse en un
re-diseño futuro con su propio split y pre-registro, valdría la pena
investigar con más cuidado (en particular, por qué el momentum
perjudicó en vez de ayudar, que es lo opuesto de lo que EXP-004/005
encontraron para acciones en general).

## Cobertura real de pagadores elegibles (contexto del split)

| Año de corte | % del universo elegible (≥5 años de historia) |
|---|---|
| 2017 | 64.5% |
| 2020 | 74.3% |
| 2021 (inicio locked test) | 74.9% |
| 2026 | 80.7% |

Consistente con lo medido en `PREREGISTRATION.md` antes de correr nada
— no hay sorpresas de cobertura que expliquen el resultado.

## Conclusión del estudio

**`REJECTED`.** Con datos reales, 1,112 pagadores de dividendos del
S&P 1500, 2010-2026, y la arquitectura discovery→validation→locked
test ya establecida en este laboratorio: ninguna de las 48 variantes
de la grilla (combinaciones de criterio de selección, filtro de
momentum, frecuencia de rebalanceo y modo de reinversión, todas libres
de fundamentales por el bloqueo de H3 ya declarado) produjo una
estrategia que supere de forma distinguible del azar a un benchmark
pasivo de dividendos (VIG/SCHD/DGRO) en el locked test 2021-2026. La
variante elegida por el proceso de validación no solo pierde contra
los 3 benchmarks de dividendos sino contra su propio baseline
buy-and-hold, y el placebo indica que su selección fue, en este
periodo, peor que elegir al azar entre los candidatos elegibles. El
patrón exploratorio más interesante — que `dividend_growth` tiende a
superar a `yield_naive` en media, pero que el máximo puntual de la
grilla resultó ser precisamente la excepción `yield_naive` — es en sí
mismo evidencia de por qué este laboratorio exige DSR y placebo en vez
de reportar el mejor resultado de una grilla sin corregir por cuántas
variantes se probaron.

## Qué NO decide este resultado

* No decide que los dividendos "no sirven" como clase de activo — SPY,
  VOO, VIG, SCHD y DGRO (todos con dividendos) tuvieron Calmar/CAGR
  claramente superiores a la variante activa de este experimento. Lo
  que no funcionó, en este periodo y con este diseño, es la selección
  activa de pagadores individuales por crecimiento/yield con las
  reglas probadas — no la inversión pasiva en dividendos.
* No decide nada sobre H3 (Dividend Quality) — sigue bloqueada, sin
  datos.
* No decide sobre horizontes distintos a 2021-2026, ni sobre
  universos distintos al S&P 1500 actual (sesgo de supervivencia
  heredado y declarado, igual que EXP-004/005).

## Limitaciones declaradas

* Mismo sesgo de supervivencia que el resto del laboratorio: universo
  S&P 1500 **actual**, no point-in-time — empresas que quebraron, fueron
  adquiridas o salieron del índice no están.
* H3 y las partes fundamentales-dependientes de DIV-01/02/03/05/06
  bloqueadas por decisión explícita del usuario (2026-12-10, no gastar
  dinero en datos point-in-time).
* Criterio "sin depender de <20% de los holdings" no evaluado en
  código (ver arriba) — dado el margen del resultado, no cambiaría la
  etiqueta.
* `ex_date` se usa como aproximación de la fecha de reinversión real
  (fecha de pago), declarado desde `IMPLEMENTATION_SPEC.md`.
* Sin impuestos (fuera de alcance de v1, declarado desde
  `PREREGISTRATION.md`).

## Registro de cambios

| Fecha | Cambio |
|---|---|
| 2026-12-11 | Corrida real completa, etiqueta `REJECTED`, este documento. |
