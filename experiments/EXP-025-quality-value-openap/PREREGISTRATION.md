# EXP-025 — Quality & Value Factor Strategy vía Open Source Asset Pricing

**Estado:** `LOCKED` — pre-registro el 2026-12-24, parte de Project Alpha
Hunter (`research/alpha-hunter/RESEARCH_BACKLOG.md`, Candidato 3).
Reabre **STR-005** de EXP-009 (`experiments/EXP-009-institutional-strategies-lab/AUDITORIA.md`),
bloqueado desde 2026-12-10 por falta de datos fundamentales
point-in-time gratuitos. Ver `AUDITORIA.md` de este experimento para la
investigación completa de datos (Step 1) antes de este diseño.

## Pregunta de investigación

¿La exposición sistemática, mensual, a los factores académicos
Quality/Value/Investment ya calculados y publicados gratis por el
proyecto Open Source Asset Pricing (Chen & Zimmermann) genera una
ventaja ajustada por riesgo distinguible del azar, neta de una
estimación conservadora de costos, frente a mantener SPY o efectivo?

**Cambio de diseño obligado por el dato real** (ver `AUDITORIA.md` §4):
esto **no es** una estrategia de selección de acciones individuales
sobre el universo S&P1500 ya congelado en `data/raw/` — el panel
firma-por-firma de OpenAP usa PERMNO (CRSP) como identificador, sin
crosswalk gratis a ticker. Es un backtest sobre las series de retorno
long-short mensual que el propio proyecto ya publica por predictor
(`Portfolios/Full Sets OP/PredictorLSretWide.parquet`), congeladas en
`data/raw_openap_exp025/`.

## Hipótesis

- **H1**: una canasta equal-weight de predictores Quality+Value+
  Investment académicamente establecidos mantiene, fuera de muestra
  (validation y locked-test) y neta de costos estimados, un Sharpe
  positivo y superior a SPY/efectivo, con DSR y placebo que distinguen
  la señal del azar tras corregir por las 4 variantes del grid.
- **H0 (nula)**: ninguna de las 4 variantes genera ventaja distinguible
  del azar fuera de muestra tras la corrección de multiplicidad — ya
  sea porque el retorno bruto no compensa el costo asumido, porque el
  DSR no cruza el umbral, o porque el placebo no distingue.

Riesgo conocido y declarado de antemano (ver
`research/alpha-hunter/OPEN_ASSET_PRICING.md` §6): McLean & Pontiff
(2016) documentan una caída de ~26-58% en el retorno de anomalías
publicadas fuera de muestra/post-publicación; Chen & Velikov
(2018/2020) muestran que buena parte de la dispersión entre anomalías
es ruido estadístico. Este pre-registro fija el umbral de validación
ANTES de correr nada, precisamente para no caer en esa selección de
ruido.

## Universo / Datos

**No usa `data/raw/` (acciones individuales).** Usa exclusivamente:

- `data/raw_openap_exp025/predictor_ls_returns.parquet` — retornos
  long-short mensuales (puntos porcentuales) de 4 predictores
  pre-registrados, congelados desde
  `huggingface.co/datasets/OpenSourceAP/CrossSection`
  (`Portfolios/Full Sets OP/PredictorLSretWide.parquet`, ver manifiesto
  `data/raw_openap_exp025/manifest.json` con SHA-256 de la fuente y del
  archivo congelado). Construidos por OpenAP con la metodología EXACTA
  del paper original de cada señal (ver `SignalDoc.csv`, columnas
  `Portfolio Period`/`Stock Weight`/`LS Quantile`), ya con signo
  aplicado (columna `Sign`) para que un valor positivo favorezca
  siempre la hipótesis original.
- `data/raw/SPY.parquet` — benchmark pasivo (único benchmark de activo
  real disponible en el catálogo con cobertura 1993-2025; `VOO`/`BND`/
  `AGG` empiezan después de 2003 y no alcanzan a cubrir todo el periodo
  de este experimento, así que no se usa un benchmark 60/40 como
  criterio primario — limitación declarada, no un hueco oculto).
- Efectivo: benchmark plano en 0.0% mensual nominal, mismo criterio que
  `prl.overnight_alpha.baselines.baseline_cash`.

**Los 4 predictores pre-registrados** (criterio: el más canónico y más
citado de cada categoría que pedía STR-005 — ver `AUDITORIA.md` §6 para
la tabla completa de coberturas reales confirmadas):

| Predictor OpenAP | Categoría | Referencia | Cobertura real |
|---|---|---|---|
| `BM` | valuation | Stattman (1980) | 1951-07 → 2025-12 |
| `GP` | profitability | Novy-Marx (2013) | 1951-07 → 2025-12 |
| `PS` | composite accounting (Piotroski F-score) | Piotroski (2000) | 1972-01 → 2025-12 |
| `AssetGrowth` | investment | Cooper, Gulen & Schill (2008) | 1952-07 → 2025-12 |

## Metodología

1. Restringir las 4 series al rango donde **las 4 y SPY** tienen datos
   simultáneamente: `PS` (1972-01) y `SPY` (1993-01-29) son las
   restricciones vinculantes → ventana común **1993-01 → 2025-12**
   (confirmado: 396 meses, 0 valores faltantes en ninguno de los 4
   predictores dentro de esa ventana — ver "Split" abajo).
2. Aplicar el costo estimado por variante (ver "Costos") a cada
   predictor individual, mes a mes, ANTES de combinar.
3. Construir las 4 variantes del grid (ver tabla) como promedio simple
   (equal-weight) de los predictores netos de costo que la componen.
4. Seleccionar la variante ganadora por Sharpe en **validation**
   únicamente (nunca en discovery, nunca mirando locked-test antes de
   fijar cuál gana).
5. Reportar métricas finales (CAGR, Sharpe, Sortino, Calmar, DSR,
   bootstrap, placebo) de la variante ganadora en **locked-test**,
   tocado una sola vez, comparada contra SPY buy&hold y efectivo en el
   mismo tramo.

## Grilla (cerrada, 4 variantes, fijada antes de ver resultados)

| Variante | Composición | n predictores |
|---|---|---|
| `value` | `BM` | 1 |
| `quality` | promedio(`GP`, `PS`) | 2 |
| `investment` | `AssetGrowth` | 1 |
| `quality_value_combinado` | promedio(`BM`, `GP`, `PS`, `AssetGrowth`) | 4 |

`n_trials` para DSR = **4** (las 4 variantes; no se varía ningún otro
parámetro — ni ventana, ni pesos, ni costo — por diseño, para mantener
la grilla genuinamente cerrada).

## Split (fijado por cobertura real, no por calendario redondo)

Ventana común real: **1993-01 → 2025-12** (396 meses, confirmado con
los datos ya descargados, cero huecos). Split 60/20/20 mecánico sobre
el conteo de meses (mismo método que el split secundario de EXP-013 y
el split de EXP-023):

- **Discovery**: 1993-01 → 2012-09 (237 meses)
- **Validation**: 2012-10 → 2019-04 (79 meses)
- **Locked-test**: 2019-05 → 2025-12 (80 meses)

## Costos (estimación declarada, no inferida de datos reales de turnover)

OpenAP publica retornos **brutos** (sin costos de transacción) — el
proyecto no reporta turnover ni holdings exactos, así que el costo se
aproxima con el mismo criterio de este laboratorio (0.05% comisión +
0.05% slippage por lado, EXP-023) aplicado según la frecuencia de
rebalanceo real de cada predictor (columna `Portfolio Period` de
`SignalDoc.csv`, confirmada en el dato):

- `BM`, `GP`, `AssetGrowth` (`Portfolio Period=12`, rebalanceo anual):
  costo anual = 0.10% × 2 patas (larga+corta) = 0.20%/año, repartido
  como 0.20%/12 ≈ 0.0167% de drag mensual constante.
- `PS` (`Portfolio Period=1`, rebalanceo mensual): 0.10% × 2 patas =
  0.20% de costo CADA mes.

Esta es una aproximación explícita y conservadora en el sentido de
"repartir el costo anual como drag mensual constante" (en la realidad
sería un costo puntual el mes del rebalanceo, no repartido) — se
declara aquí, no se descubre en `RESULTADOS.md`.

## Benchmarks

- SPY buy & hold (retorno mensual del cierre ajustado, sin costos).
- Efectivo (0.0% mensual nominal).

## Validación

Mismo estándar del laboratorio: `prl.stats.deflated_sharpe_ratio`
(n_trials=4) y `prl.stats.bootstrap_bloques` +
`prl.stats.placebo_aleatorio` + `prl.stats.percentil_real_vs_placebo`
sobre los retornos netos de costo de la variante ganadora en
locked-test, contra un pool placebo construido de los **otros
predictores `Predictor`** de `SignalDoc.csv` que NO están en el grid
(excluye los 4 elegidos y excluye los 114 `Placebo` oficiales de
OpenAP, que ya son señales sin fundamento por diseño del propio
proyecto y no sirven como pool neutral de comparación).

## Criterios de éxito

- `VALIDATED`: la variante ganadora supera SPY y efectivo en CAGR y
  Sharpe en locked-test, DSR > 0.95, el placebo distingue (percentil >
  0.95).
- `REJECTED`: no supera ambos benchmarks en locked-test, o DSR < 0.5,
  o el placebo no distingue (percentil < 0.95 pero > umbral de
  rechazo no aplica aquí — se usa el mismo criterio binario que
  EXP-021/023: DSR < 0.5 basta para rechazar).
- `INCONCLUSIVE`: cualquier otro caso (ej. supera benchmarks pero DSR
  entre 0.5 y 0.95).

## Restricciones

- **No es una estrategia desplegable sobre acciones individuales** del
  universo propio (`data/raw/`) — ver `AUDITORIA.md` §4. No se conecta
  a producción, a eToro, ni a ningún motor existente. Es una
  validación de si el factor Quality/Value tiene edge genuino, no un
  componente listo para operar.
- No modifica ningún experimento ni motor de producción existente.
- El costo es una aproximación declarada (ver sección Costos), no un
  cálculo de turnover real — cualquier resultado positivo debe leerse
  con esa limitación en mente.
- Benchmark 60/40 NO es criterio primario (datos de bonos en
  `data/raw/` no cubren 1993-2003 — ver Universo/Datos).

## Fuera de alcance de v1

Los 205 predictores restantes de OpenAP (incluye momentum, que ya se
investigó repetidamente en este laboratorio — ver STR-004 en
EXP-009). Reconstruir el panel firma-por-firma vía WRDS. Cualquier
crosswalk PERMNO↔ticker propio (descartado explícitamente por riesgo
de introducir errores de identificación). `jkpfactors.com` /
`bkelly-lab/ReplicationCrisis` como fuente alternativa (pista sin
resolver de `OPEN_ASSET_PRICING.md` §7, no investigada en esta
sesión).

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-24 | Pre-registro inicial. Investigación real de `SignalDoc.csv` y del panel firma-por-firma confirma bloqueo de identificador (PERMNO sin crosswalk gratis) — rediseño obligado hacia backtest de factor publicado, no selección de acciones. Grid cerrado a 4 variantes (value/quality/investment/combinado), split fijado por cobertura real (1993-01→2025-12, 396 meses, 0 huecos). LOCK. | (este commit) |
