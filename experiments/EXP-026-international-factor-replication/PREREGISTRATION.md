# EXP-026 — Réplica internacional de factores (momentum/quality/value) vía Jensen-Kelly-Pedersen

**Estado:** `LOCKED` — pre-registro el 2026-12-26, parte de Project Alpha
Hunter (`research/alpha-hunter/RESEARCH_BACKLOG.md`/`RESEARCH_PRIORITIZATION.md`,
Candidato 8). Ver `research/alpha-hunter/INTERNATIONAL_EXPANSION_FEASIBILITY.md`
para la investigación de factibilidad completa (Step 1) antes de este diseño.

## Pregunta de investigación

Momentum, Quality y Value ya perdieron, repetidamente, dentro de
EE.UU. large-cap/liquid en este laboratorio (EXP-002/005/011-A para
momentum, EXP-025 para quality/value). La pregunta que nunca se había
probado: **¿el mismo mecanismo, exactamente igual, se comporta distinto
fuera del segmento de mercado más eficiente y más arbitrado del
mundo?** No es una estrategia nueva — es la misma estrategia, en un
terreno donde la literatura (Jensen-Kelly-Pedersen 2023, *JF*,
"Is There a Replication Crisis in Finance?") documenta tasas de
réplica distintas por región.

## Hipótesis

- **H1**: una exposición long-short a Momentum, Quality (`qmj`) o Value
  (`be_me`) en `world_ex_us` o `emerging` mantiene, fuera de muestra
  (validation y locked-test) y neta de costos estimados, un Sharpe
  positivo y superior al benchmark pasivo regional correspondiente
  (EFA para `world_ex_us`, EEM/VWO para `emerging`) y a efectivo, con
  DSR y placebo que distinguen la señal del azar tras corregir por las
  6 variantes del grid.
- **H0 (nula)**: ninguna de las 6 variantes genera ventaja distinguible
  del azar fuera de muestra tras la corrección de multiplicidad — el
  mismo resultado que ya se encontró dentro de EE.UU., solo que fuera
  de EE.UU. también.

Riesgo conocido y declarado de antemano: el propio paper de origen
(JKP) documenta explícitamente que muchas anomalías "famosas" en EE.UU.
no replican fuera de EE.UU. con la misma fuerza — este pre-registro no
asume el resultado del paper, lo prueba con el estándar propio de este
laboratorio (DSR + bootstrap + placebo), que es más estricto que un
simple t-stat.

## Universo / Datos

**No usa `data/raw/` para la señal** (solo para los benchmarks pasivos,
ver abajo). La señal usa exclusivamente retornos de portafolio de
factor ya agregados por región, publicados gratis por Jensen-Kelly-
Pedersen:

- Fuente: bucket público `jkpfactors.s3.amazonaws.com` (sin
  autenticación, confirmado en `INTERNATIONAL_EXPANSION_FEASIBILITY.md`),
  archivos `[region]_[factor]_[monthly]_[ew].zip` para
  `factor ∈ {momentum, qmj, be_me}` × `region ∈ {world_ex_us, emerging}`
  — 6 archivos, cada uno con columnas `location, name, freq, weighting,
  n_countries, date, ret`.
- Congelar en `data/raw_jkp_exp026/` con manifiesto SHA-256 por archivo
  descargado (mismo patrón que `data/raw_openap_exp025/`).
- Benchmarks pasivos (ya congelados, `data/raw/`): `EFA.parquet`
  (desarrollados ex-EE.UU., desde 2001-08) para la familia
  `world_ex_us`; `EEM.parquet` (emergentes, desde 2003-04) para la
  familia `emerging`. Efectivo: 0.0% mensual nominal, mismo criterio
  que EXP-025.
- **Ventana real**: JKP cubre 1986-04 → 2024-12. La ventana común con
  cada benchmark pasivo es la restricción vinculante: `world_ex_us` ∩
  EFA → **2001-08 → 2024-12** (281 meses); `emerging` ∩ EEM → **2003-04
  → 2024-12** (261 meses). Estas ventanas se confirman exactas al
  momento de construir (0 huecos declarados de antemano como
  condición, no asumidos) — si al descargar aparece algún hueco no
  anticipado en EFA/EEM/JKP dentro de estos rangos, se declara en
  `RESULTADOS.md`, no se rellena.
- **Corte de datos en 2024-12-31**: el locked-test de este experimento
  NO cubre 2025-2026 — límite real de la fuente, declarado desde ya,
  no descubierto después.

## Metodología

1. Restringir cada factor×región a la ventana común con su benchmark
   pasivo correspondiente (ver arriba).
2. Aplicar costo estimado (ver "Costos") al retorno mensual bruto de
   cada serie JKP.
3. Seleccionar la variante ganadora por Sharpe en **validation**
   únicamente, por separado dentro de cada familia regional (no se
   mezcla `world_ex_us` con `emerging` en una sola selección — son dos
   universos de inversión distintos con benchmarks distintos).
4. Reportar métricas finales (CAGR, Sharpe, Sortino, Calmar, DSR,
   bootstrap, placebo) de la variante ganadora de CADA familia regional
   en locked-test, cada una comparada contra su propio benchmark pasivo
   y efectivo.

## Grilla (cerrada, 6 variantes, fijada antes de ver resultados)

| Variante | Factor | Región | Benchmark pasivo |
|---|---|---|---|
| `wxus_momentum` | momentum | world_ex_us | EFA |
| `wxus_quality` | qmj | world_ex_us | EFA |
| `wxus_value` | be_me | world_ex_us | EFA |
| `em_momentum` | momentum | emerging | EEM |
| `em_quality` | qmj | emerging | EEM |
| `em_value` | be_me | emerging | EEM |

`n_trials` para DSR = **6** (las 6 variantes; selección de ganadora
corre dentro de cada familia de 3, pero el DSR de cada resultado final
se calcula con n_trials=6, el total de combinaciones realmente
probadas en este pre-registro — mismo criterio conservador que EXP-008
aplicó tras la corrección de multiplicidad).

## Split (fijado por cobertura real, no por calendario redondo)

Split 60/20/20 mecánico sobre el conteo de meses de cada ventana común
(mismo método que EXP-013/EXP-023/EXP-025):

- **`world_ex_us`** (281 meses, 2001-08→2024-12): discovery 2001-08→
  2018-12 (169 meses), validation 2019-01→2023-02 (49 meses),
  locked-test 2023-03→2024-12 (22 meses).
- **`emerging`** (261 meses, 2003-04→2024-12): discovery 2003-04→2018-
  10 (187 meses), validation 2018-11→2022-11 (49 meses), locked-test
  2022-12→2024-12 (25 meses).

**Limitación declarada de antemano**: los locked-test resultantes son
cortos (22 y 25 meses) — consecuencia directa del corte de datos en
2024-12 combinado con el split 60/20/20 estándar del laboratorio. Esto
reduce la potencia estadística del tramo que más importa; se reporta
el resultado de placebo (que confirma potencia) como corrección
parcial, igual que se hizo en EXP-012 H2 (piloto corto).

## Costos (estimación declarada, no inferida de turnover real)

JKP publica retornos **brutos** mensuales de portafolios equal-weight
(`_ew`). Igual criterio que EXP-025: 0.05% comisión + 0.05% slippage
por lado × 2 patas (larga+corta) = 0.20% de costo mensual constante
por rebalanceo mensual (JKP republica estos factores con rebalanceo
mensual por construcción — a diferencia de EXP-025, aquí no hay
variación de `Portfolio Period` por predictor, todos son mensuales).

## Benchmarks

- EFA buy & hold (familia `world_ex_us`) / EEM buy & hold (familia
  `emerging`) — retorno mensual del cierre ajustado, sin costos.
- Efectivo (0.0% mensual nominal), ambas familias.

## Validación

Mismo estándar del laboratorio: `prl.stats.deflated_sharpe_ratio`
(n_trials=6), `prl.stats.bootstrap_bloques`,
`prl.stats.placebo_aleatorio` + `prl.stats.percentil_real_vs_placebo`
sobre los retornos netos de costo de cada variante ganadora (una por
familia regional) en locked-test. Pool placebo: los demás factores
temáticos disponibles en el mismo bucket JKP para la misma región que
NO están en el grid (ej. `investment`, `low_risk`,
`short_term_reversal`, `profitability`, `seasonality` — excluye los 3
elegidos por región).

**Siguiendo el hallazgo de `research/alpha-hunter/STATS_AUDIT.md`
(candidato 7, auditoría de `prl.stats`)**: este orchestrator debe
guardar el array completo de Sharpes de validation de las 3 variantes
de cada familia regional (no solo el de la ganadora) en `results.json`
— mismo patrón ya adoptado por EXP-012, para permitir verificación de
sensibilidad futura sin re-correr nada.

## Criterios de éxito (por familia regional, evaluados por separado)

- `VALIDATED`: la variante ganadora supera a su benchmark pasivo y a
  efectivo en CAGR y Sharpe en locked-test, DSR > 0.95, el placebo
  distingue (percentil > 0.95).
- `REJECTED`: no supera ambos benchmarks en locked-test, o DSR < 0.5,
  o el placebo no distingue.
- `INCONCLUSIVE`: cualquier otro caso (ej. supera benchmarks pero DSR
  entre 0.5 y 0.95).

El veredicto global del experimento reporta ambas familias por
separado — no se promedia ni se combina `world_ex_us` con `emerging`
en una sola etiqueta.

## Restricciones

- **No es una estrategia desplegable sobre acciones individuales** —
  igual que EXP-025, es un backtest de retornos de factor ya agregados
  por región, no una selección de acciones por mercado. No se conecta
  a producción, a eToro, ni a ningún motor existente.
- Licencia de datos JKP: CC BY-NC 4.0 (no comercial) — uso de
  investigación/análisis interno. Si en algún momento este hallazgo
  informara una decisión comercial de jgonzalez.app/Pulso de Mercado,
  esa es una decisión explícita del usuario, no asumida aquí.
- El costo es una aproximación declarada (ver sección Costos), no un
  cálculo de turnover real.
- Los datos agregados por región mezclan empresas de muchos países con
  distinta liquidez — cualquier resultado positivo debe leerse con esa
  limitación en mente (mismo criterio que EXP-021 aplicó a costos
  reales destruyendo edge bruto).
- El corte de datos en 2024-12-31 significa que ningún resultado de
  este experimento dice nada sobre 2025-2026 — se declara, no se
  extrapola.

## Fuera de alcance de v1

Los demás factores del bucket JKP (`investment`, `low_risk`,
`short_term_reversal`, `profitability`, `seasonality`, etc. — quedan
como pool placebo, no como variantes del grid). La capa firm-level de
JKP (bloqueada por WRDS, ver `INTERNATIONAL_EXPANSION_FEASIBILITY.md`).
Cualquier selección de acciones individuales por país. Ponderación
value-weight (`_vw`) de JKP — v1 usa solo equal-weight (`_ew`),
consistente con la mayoría de los benchmarks ya usados en este
laboratorio.

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-26 | Pre-registro inicial. Universo/costos/split fijados a partir de la investigación de factibilidad real (`INTERNATIONAL_EXPANSION_FEASIBILITY.md`). Grid cerrado a 6 variantes (momentum/quality/value × world_ex_us/emerging). LOCK. | (este commit) |
