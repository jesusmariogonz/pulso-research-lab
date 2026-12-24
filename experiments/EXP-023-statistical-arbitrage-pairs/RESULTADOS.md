# EXP-023 — Resultado: Statistical Arbitrage / Pairs Trading (cointegración)

**Veredicto global: `REJECTED`.**

Corrido el 2026-12-24 sobre datos reales congelados: universo de 11
símbolos (`data/raw/{XLE,XLF,XLI,XLK,XLP,XLV,XLY,SPY,VOO,QQQ,GLD}.parquet`)
— 23 pares candidatos (21 sectoriales de los 7 SPDR + `SPY-VOO` +
`QQQ-XLK`), filtro de cointegración Engle-Granger en discovery
únicamente, grilla cerrada de 4 variantes por par sobreviviente. Split
fijado en `PREREGISTRATION.md` (discovery 2010-09-09→2020-06-10,
validation 2020-06-11→2023-09-10, locked-test 2023-09-11→2026-12-11 —
ventana común real de los 11 símbolos, `VOO` es el límite tanto de
inicio como de fin). Código en `src/prl/pairs_trading/` (`cointegration.py`
— escrito directo, no por DeepSeek; `signals.py`, `grid.py`,
`evaluation.py`, `orchestrator.py` — vía DeepSeek-TDD), contrato completo
en `IMPLEMENTATION_SPEC.md`. Script de corrida: `scripts/exp023_run.py`.
Resultado completo en
`runs/EXP-023-statistical-arbitrage-pairs/20261224T055151Z/results.json`.

## Verificación antes de confiar en el resultado

Se leyó a mano el código generado por DeepSeek de los 4 módulos (1
llamada cada uno para `signals`/`grid`/`evaluation`, 3 llamadas para
`orchestrator`, 126,763 tokens de salida — el más caro del experimento),
siguiendo la advertencia de esta sesión sobre EXP-011/EXP-017/EXP-013
(el riesgo real de que un orquestador reimplemente localmente la
estadística en vez de llamar a las funciones ya probadas). Confirmado:

- `prl.pairs_trading.evaluation.dsr_par` es un passthrough literal a
  `prl.stats.deflated_sharpe_ratio`; `placebo_percentil` llama
  literalmente a `prl.stats.percentil_real_vs_placebo` — nunca redefine
  la fórmula (tests de `monkeypatch`:
  `test_dsr_par_invoca_prl_stats_deflated_sharpe_ratio`,
  `test_placebo_percentil_invoca_prl_stats_percentil_real_vs_placebo`).
- `prl.pairs_trading.orchestrator` **reutiliza
  `prl.growth_max.backtest.ejecutar_backtest`/`metricas`** (el motor de
  backtest de EXP-002, ya probado) para TODO backtest: el par real (cada
  una de las 4 variantes de la grilla), cada benchmark (`buy & hold` de
  cada pata, `SPY`, efectivo vía `DTB3`), el par de control, y cada una
  de las réplicas del pool de placebo — no existe un motor de backtest
  nuevo ni reimplementado. Confirmado con un test de `monkeypatch`
  adicional (`test_correr_par_reutiliza_ejecutar_backtest_y_dsr_par`) que
  cuenta las llamadas reales a `ejecutar_backtest` (≥8 por una sola
  corrida de `correr_par`: 4 variantes + 4 benchmarks) y a `dsr_par`
  durante una corrida de integración sintética.
- El costo de las DOS patas de cada par se contabiliza correctamente: el
  tamaño de posición es dólar-neutral normalizado por el hedge ratio
  (`peso_a = s/(1+|beta|)`, `peso_b = -s*beta/(1+|beta|)`), y el
  `turnover` de `ejecutar_backtest` (`sum(abs(diff(pesos)))`) suma el
  cambio en AMBAS columnas simultáneamente — abrir o cerrar la posición
  de un par siempre carga comisión+slippage de las dos patas a la vez,
  nunca de una sola.

**Problema encontrado y corregido al revisar el código, antes de correr
el backtest real**: `orchestrator.py`, tal como lo escribió DeepSeek,
traía ~170 líneas de una función (`_procesar_items_eg`) que intentaba
"adivinar" por heurísticas de nombre de clave la forma del `dict` que
devuelven `prl.pairs_trading.cointegration.engle_granger_test`/
`hedge_ratio_ols`, en vez de leer directo las claves fijas
(`"pvalue"`/`"cointegrado_p05"`/`"alpha"`/`"beta"`) que esos módulos
(escritos por esta sesión, no por DeepSeek) garantizan siempre. No era
una reimplementación de la estadística en sí — seguía llamando a las
funciones reales — pero sí complejidad innecesaria y una fuente real de
riesgo de extracción silenciosamente equivocada si el `dict` alguna vez
cambiara de forma. Se simplificó a lectura directa de las claves antes
de confiar en el módulo; los 45 tests de `tests/pairs_trading/` siguen
pasando igual tras la simplificación.

**Bug propio encontrado y corregido** (en `scripts/exp023_run.py`, no en
el código de DeepSeek): el par de control se pasó inicialmente como
`("XLP","XLK")`, pero `itertools.combinations(SECTORES, 2)` genera el
mismo par como `("XLK","XLP")` (XLK precede a XLP en la lista de
sectores) — la comparación de tuplas exacta en `orchestrator` nunca
coincidía, así que el par de control no se excluía del pool de placebo
(quedaba un 22º miembro, una copia en dirección espejo del propio par de
control). Corregido antes de reportar cualquier cifra — el pool de
placebo real tiene **21 pares** (23 − 1 sobreviviente − 1 control),
exactamente el tamaño declarado en `IMPLEMENTATION_SPEC.md`. Determinismo
verificado con 2 corridas adicionales tras la corrección: `results.json`
idéntico byte a byte (solo difiere el timestamp del directorio).

## Filtro de cointegración en discovery (23 pares, 2010-09-09→2020-06-10, 2455 días)

**1 de 23 pares sobrevive** el umbral `p<0.05` (prueba de Engle-Granger,
`statsmodels.tsa.stattools.coint`, `trend="c"`):

| Par | p-value (discovery) | ¿Cointegra? |
|---|---|---|
| **XLF-XLI** | **0.00075** | **Sí** |
| XLP-XLV | 0.125 | No |
| XLE-XLK | 0.126 | No |
| XLE-XLY | 0.146 | No |
| XLE-XLP | 0.203 | No |
| XLV-XLY | 0.205 | No |
| XLE-XLI | 0.214 | No |
| XLI-XLP | 0.217 | No |
| XLE-XLV | 0.219 | No |
| XLI-XLV | 0.281 | No |
| XLE-XLF | 0.281 | No |
| XLF-XLP | 0.311 | No |
| XLF-XLV | 0.380 | No |
| **SPY-VOO** | 0.410 | No |
| XLP-XLY | 0.546 | No |
| QQQ-XLK | 0.730 | No |
| XLF-XLY | 0.852 | No |
| XLI-XLY | 0.858 | No |
| XLK-XLV | 0.985 | No |
| XLK-XLP (control) | 0.988 | No |
| XLI-XLK | 0.992 | No |
| XLK-XLY | 0.993 | No |
| XLF-XLK | 0.993 | No |

**Hallazgo honesto, no buscado**: `SPY-VOO` — dos vehículos que replican
el mismo índice (S&P 500), de emisores distintos — **no cointegra** bajo
esta prueba en esta ventana (p=0.41), pese a ser el par con la relación
económica más fuerte posible del universo. La lectura más plausible,
visible en los datos: la diferencia de *expense ratio* entre `SPY`
(0.0945%) y `VOO` (0.03%) genera un *tracking difference* que se acumula
lentamente con el tiempo (un drift casi-lineal, no un spread
mean-reverting de ruido estacionario) — el residuo de la regresión OLS
entre ambos se parece más a un paseo aleatorio con tendencia que a un
proceso estacionario, exactamente lo que la prueba de Engle-Granger (con
`trend="c"`, fijado en el código antes de correr nada) está diseñada
para rechazar. Esto no es un error del filtro: es evidencia de que ni
siquiera el par "más cointegrado posible" del universo produce un spread
operable con esta especificación — refuerza, no contradice, la hipótesis
nula.

`n_trials` para DSR = 1 sobreviviente × 4 variantes = **4**.

**Nota de convención de fechas**: el código corta cada tramo con
`.loc[inicio:fin]` de pandas (ambos extremos inclusive), así que el día
exacto de cada corte (`discovery_end`, `validation_end`) queda contado
en los DOS tramos que comparte — 1 día de 818-2455 por tramo, efecto
despreciable, misma convención de corte ya usada en el resto del
laboratorio.

## Resultado del único sobreviviente: XLF-XLI

Hedge ratio estático (OLS de discovery): `XLF = -0.690 + 0.366 * XLI`
(`alpha=-0.690`, `beta=0.366`). Variante ganadora de la grilla (mayor
Sharpe en validation): `z1.5_w120` (`entrada_z=1.5`, `ventana=120`).

| Métrica | Validation (818 días) | Locked-test (818 días) |
|---|---|---|
| CAGR | -1.22% | -1.08% |
| Sharpe | -0.061 | -0.089 |
| Sortino | -0.083 | -0.117 |
| Max drawdown | -16.63% | -14.45% |
| Calmar | -0.073 | -0.075 |

**El par pierde dinero en ambos tramos fuera de discovery** — no es solo
"no supera benchmarks", el CAGR neto es negativo en validation y en
locked-test.

### Benchmarks (locked-test, 2023-09-11→2026-12-11)

| Benchmark | CAGR | ¿XLF-XLI lo supera? |
|---|---|---|
| Buy & hold XLF | 16.81% | No |
| Buy & hold XLI | 15.98% | No |
| Buy & hold SPY | 16.33% | No |
| Efectivo (`DTB3`) | 4.33% | No |
| Par aleatorio (`XLK-XLP`, control) | 1.69% | No |

**XLF-XLI no supera NINGUNO de los 5 benchmarks** en locked-test,
incluido el control de par aleatorio (que en este resultado, con CAGR
positivo de 1.69%, le fue MEJOR que al único par que sí pasó el filtro
de cointegración real — un hallazgo honesto que pesa en contra de H1,
no a favor).

### DSR y placebo

- **DSR (n_trials=4): 0.113** — muy por debajo del umbral de rechazo
  (`<0.5`).
- **Placebo** (pool de 21 pares candidatos no-sobrevivientes/no-control,
  misma variante ganadora `z1.5_w120` aplicada a cada uno, recortada a
  locked-test): el Sharpe real (-0.089) está en el **percentil 0.381**
  de la distribución placebo — **no distingue** del azar (`>=0.95`
  necesario). Casi el 62% de los 21 pares sin relación de cointegración
  declarada obtuvieron, aplicando la MISMA regla mecánica, un Sharpe
  peor que el único par que sí cointegró en discovery — consistente con
  que el resultado de XLF-XLI no se distingue de ruido genérico de
  reversión a la media de cualquier spread.

### Ruptura estructural (sección obligatoria del pre-registro)

| Tramo | p-value Engle-Granger (re-test descriptivo) | ¿Cointegra (p<0.05)? |
|---|---|---|
| Discovery (gate original) | 0.00075 | Sí |
| Validation | 0.832 | **No** |
| Locked-test | 0.581 | **No** |

**La cointegración se rompe por completo fuera de discovery.** El único
par que pasó un filtro estricto (p=0.00075, muy por debajo de 0.05) deja
de mostrar cualquier evidencia de cointegración tanto en validation como
en locked-test, cada tramo evaluado con su propia prueba de
Engle-Granger independiente (no reutiliza el hedge ratio de discovery
para esto). Esto es exactamente el riesgo que `PREREGISTRATION.md`
declaró de antemano ("la relación de cointegración puede romperse sin
previo aviso") — se reporta aquí como el hallazgo central del
experimento, no se oculta ni se usa para excluir el par retroactivamente
(ya corrió el backtest completo de todas formas, como exige el
pre-registro).

## Par de control (XLK-XLP, "par aleatorio")

Elegido ANTES de correr el filtro de cointegración real por no compartir
cadena de suministro ni sensibilidad de ciclo declarada (Technology vs.
Consumer Staples). Corrido a través del mismo pipeline completo, sin
pasar por el filtro de discovery:

| Métrica | Validation | Locked-test |
|---|---|---|
| CAGR | -0.65% | **+1.69%** |
| Sharpe | -0.028 | 0.193 |
| DSR (n_trials=4) | — | 0.241 |
| Cointegra validation/locked | No / No | — |

El par de control, sin ninguna relación económica declarada, terminó con
CAGR positivo y un DSR MÁS ALTO (0.241 vs. 0.113) que el único par que sí
pasó el filtro de cointegración real — un resultado que, si algo,
contradice H1 en vez de ser neutral: no hay evidencia de que la
cointegración real seleccione algo mejor que un par elegido sin ningún
criterio económico.

## Conclusión sobre H0

**`REJECTED` por 3 vías independientes, cualquiera de las cuales ya
basta por sí sola según los criterios de éxito de `PREREGISTRATION.md`**:

1. No supera NINGÚN benchmark en locked-test (ni siquiera el control de
   par aleatorio).
2. DSR (0.113) < 0.5 (umbral de rechazo).
3. La cointegración se rompe tanto en validation (p=0.832) como en
   locked-test (p=0.581).

**No hay evidencia de que la cointegración entre ETFs sectoriales/de
índice, filtrada con un umbral estricto de Engle-Granger en discovery,
genere una ventaja operable al apostar a la reversión del spread**, en
el universo acotado de 23 pares de ETFs disponible (2010-2026). El
resultado es consistente y honesto en sus 3 patas: el único par
"ganador" de un filtro de significancia severo pierde dinero neto, no
supera ni al benchmark más débil (efectivo), su DSR corregido por
multiplicidad lo rechaza directamente, su cointegración desaparece por
completo fuera de muestra, y un par elegido sin ningún criterio
económico le fue mejor en el mismo periodo. `SPY-VOO` — la relación más
fuerte posible del universo — ni siquiera pasa el filtro de discovery,
reforzando que el problema no es "el par equivocado": con este diseño
(ventana común de 11 ETFs 2010-2026, `trend="c"`, umbral p<0.05, hedge
ratio estático), el universo de ETFs sectoriales de EE.UU. no ofrece
pares cointegrados estables lo bastante como para operar.

Fuera de alcance de v1 (declarado en `PREREGISTRATION.md`, no explorado
aquí): pares de acciones individuales, hedge ratio dinámico/Kalman,
cópulas, pares cross-asset. Nada en este resultado sugiere que valga la
pena relajar esas restricciones sin evidencia adicional — el fallo
ocurre antes del filtro de cointegración (0/23 relaciones "reales"
sobreviven de forma robusta fuera de muestra, solo 1 lo hace en
discovery y se rompe después), no en la construcción de la grilla ni en
los costos.

## Reproducibilidad

```bash
python3 scripts/exp023_run.py
```

Determinista (sin semillas aleatorias en el camino principal — el
placebo usa `prl.stats.percentil_real_vs_placebo`, que no tiene
componente aleatorio propio; cada "réplica" de placebo es un backtest
mecánico de la misma variante ganadora sobre un par distinto, no un
remuestreo). Verificado con 2 corridas adicionales: `results.json`
idéntico byte a byte salvo el timestamp del directorio. Tests:
`python -m pytest tests/pairs_trading/ -q` (45/45 pasan). Suite completa
del repositorio: ver sección final de verificación en el mensaje de
cierre de este experimento.
