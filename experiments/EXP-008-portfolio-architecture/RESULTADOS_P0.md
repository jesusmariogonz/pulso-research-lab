# EXP-008 — Primer entregable: P0 (baseline) y benchmarks, congelados

**Corrida real el 2026-12-06.** Esto NO es el resultado final del
experimento (eso requiere correr la grilla completa de portafolios
candidatos y su evaluación OOS, pendiente) — es el primer entregable que
exige `PREREGISTRATION.md` sección 1: construir y congelar P0 antes de
evaluar cualquier combinación nueva, y usar su Max Drawdown real para
contrastar los umbrales de referencia de `PROPUESTA.md`.

## Corrección a la Sección 1 de `PREREGISTRATION.md`

El pre-registro decía que P0 se construiría corriendo
`src/backtesting/walk_forward.py`. Al ejecutarlo se encontró que ese
script no reproduce el esquema walk-forward exacto que EXP-003 Capa 1
usó (5 ventanas, 12m train/6m test, paso 4m) — ese esquema vive en
`research/2026-11-filtros-sizing-adr0033/harness.py` (`rolling_windows`
+ `simulate_bucket`), un módulo de investigación distinto, construido
específicamente para esa validación. El código de este entregable
(`research/2026-12-exp008-baseline/build_baseline.py` en
`algo_trading_platform`) reutiliza ese harness **sin modificarlo**, no
`walk_forward.py`. Se documenta aquí como corrección, no se edita el
texto original del pre-registro en silencio — ver Registro de cambios.

## Dato importante sobre la frescura de los datos

`data/raw/` y `data/processed/` de `algo_trading_platform` están
gitignored (nunca versionados) y los triggers diarios de producción los
regeneran con `--years 2` cada día — es decir, **en cualquier momento,
el pipeline estándar de producción solo mantiene 2 años de historia
cruda**, insuficiente para la ventana 1 del esquema de EXP-003 (necesita
~2.9 años hacia atrás desde hoy). Para este entregable se re-descargó
explícitamente con `--years 5` (el default real de `src/data/download.py`,
no el `--years 2` que usan los triggers diarios) — sin eso, las primeras
corridas de este mismo script dieron resultados visiblemente distintos e
inconsistentes entre sí (un hallazgo real durante esta corrida, no
hipotético: la primera corrida tenía datos de hace ~3 semanas, la
segunda truncó a solo 2 años de historia y colapsó el periodo común de
P0 a 300 días). **Cualquier re-corrida futura de este script debe
redescargar con `--years 5` explícitamente, nunca asumir que los
Parquet ya presentes en el contenedor bastan.**

## Snapshot de datos de esta corrida

- Descarga: `python -m src.data.download --universe <config/universe*.txt> --years 5`, `python -m src.indicators.compute`, `python -m src.indicators.relative_strength --benchmark SPY` — todos el 2026-12-06.
- Última fecha con datos: **2026-12-04** (viernes; 2026-12-05/06 es fin de semana).
- Símbolos: los 3 universos de producción (`config/universe.txt`, `universe_largo_plazo.txt`, `universe_riesgo_alto.txt`) + SPY/QQQ/AGG/GLD/VNQ para benchmarks.

## P0 — periodo completo (2022-09-23 a 2026-12-04, ~4.2 años, 1,054 días)

Combinación de los 3 buckets de producción al peso vigente hoy (13/10/7
= 43.3%/33.3%/23.3%, `src/portfolio/allocation.py`), cada uno corrido con
`filter_fn=None` (configuración exacta de hoy, sin filtro de tamaño) y,
para `largo_plazo`, con el filtro cross-sectional corregido en EXP-003.
Fricción: 0.05%+0.05% por lado (idéntica a EXP-003).

| | CAGR | Max DD | Sharpe |
|---|---|---|---|
| **P0 (13/10/7)** | **21.34%** | **13.08%** | **1.37** |
| `largo_plazo` (solo) | 9.69% | 15.98% | 0.77 |
| `mediano_plazo` (solo) | 28.70% | 17.41% | 1.36 |
| `riesgo_alto` (solo) | 27.74% | 26.25% | 0.96 |

## Comparación contra los 4 benchmarks (mismo periodo exacto que P0 — 2022-09-23 a 2026-12-04)

Los benchmarks (precios puros) tienen historia más larga que P0 (que
exige calentamiento de SMA-200 antes de producir señales); se recortaron
y rebasaron exactamente al rango de fechas de P0 para que la comparación
sea válida — comparar CAGR sobre periodos distintos no lo sería.

| Portafolio | CAGR | Max DD | Sharpe |
|---|---|---|---|
| **P0 (producción, 13/10/7)** | **21.34%** | **13.08%** | **1.37** |
| SPY Buy & Hold | 17.66% | 18.99% | 1.09 |
| QQQ Buy & Hold | 22.89% | 22.88% | 1.06 |
| 60/40 (60% SPY / 40% AGG) | 10.41% | 11.86% | 1.00 |
| `benchmark_diversificado` (40/30/20/10 SPY/AGG/GLD/VNQ, ADR 0039) | 11.93% | 10.34% | 1.16 |

**Lectura correcta de esto — lo que NO dice:** esto es descriptivo, no
una validación estadística. P0 gana en CAGR a 3 de los 4 benchmarks y
tiene mejor Sharpe que los 4, pero **esto no contradice el resultado ya
documentado de EXP-003** (ninguno de los 3 buckets mostró ventaja
distinguible del azar en DSR/placebo) — EXP-003 pregunta si el edge es
estadísticamente real; esta tabla solo pregunta cuánto rindió en los
hechos durante este periodo específico. Ambas cosas pueden ser ciertas a
la vez. La pregunta de EXP-008 (¿alguna combinación de pesos mejora esto
de forma robusta fuera de muestra?) sigue sin contestarse — esto es solo
el punto de partida contra el que se compara.

## Comparación contra los umbrales de referencia de `PROPUESTA.md` (sección 3 del pre-registro)

| Nivel | Umbral Max DD | P0 (13.08%) |
|---|---|---|
| Bueno | ≤ 15% | ✅ cumple |
| Excelente | ≤ 12% | ❌ no cumple (por 1.08 puntos) |
| Excepcional | ≤ 10% | ❌ no cumple |

Los umbrales de la propuesta son alcanzables (P0 ya está cerca del nivel
"Excelente") — no hace falta tratarlos como aspiracionales ni
reemplazarlos.

## Candidata D (Mean Reversion RSI2) — agregada después de la corrida inicial

La primera corrida de este entregable solo construyó A/B/C (los 3 buckets
de producción, que son los únicos que P0 usa). Para poder armar la grilla
de pesos de la sección 3 del pre-registro hace falta también la curva de
**D** (Mean Reversion RSI2), que **nunca está en `harness.BUCKETS` ni en
`STRATEGIES` de `run.py`** — se revirtió de producción (ADR 0026/0027) y
el código del harness no la conoce. Se agregó al script usando su propio
universo (`config/universe_mean_reversion.txt`, unión de
mediano_plazo+riesgo_alto, 119 símbolos) y `risk_pct=2%`, ambos tal como
quedaron documentados en ADR 0019 — no son números nuevos, son los
mismos con los que se validó originalmente.

| | CAGR | Max DD | Sharpe |
|---|---|---|---|
| A (Time-Series Momentum / `largo_plazo`) | 9.83% | 15.73% | 0.77 |
| B (Trend Following / `mediano_plazo`) | 32.60% | 17.75% | 1.46 |
| C (Momentum/Breakout / `riesgo_alto`) | 27.76% | 26.26% | 0.96 |
| **D (Mean Reversion RSI2)** | **14.35%** | **12.23%** | **1.10** |

(Mismo periodo exacto que P0, 2022-09-23 a 2026-12-04, capital pleno
$100,000 cada una — no a su fracción de peso, porque estas 4 series son
el INSUMO de la grilla de combinaciones, no parte de P0 todavía.)

D tiene el segundo mejor Sharpe de las 4 y, junto con A, el Max DD más
bajo — consistente con lo que documentó ADR 0019 sobre su baja
correlación con el resto del sistema. Esto no prejuzga si alguna
combinación que la incluya termina siendo mejor que P0: esa es
exactamente la pregunta que contesta la grilla, todavía pendiente.

También se recongelaron las ventanas rolling de las 4 candidatas
(`data/rolling_windows_por_candidata.json`, reemplaza al archivo
anterior `rolling_windows_por_bucket.json` que solo tenía A/B/C).

## Qué sigue

Con P0 y los 4 benchmarks congelados, y las ventanas rolling por bucket
también congeladas (`data/rolling_windows_por_bucket.json`, mismo
esquema de EXP-003 Capa 1 pero ancladas a 2026-12-04 — las fechas
exactas de ventana difieren ligeramente de las de EXP-003 porque el
esquema es "rolling": se ancla a la fecha más reciente disponible, que
avanzó ~18 días desde que corrió EXP-003), el siguiente paso es escribir
el contrato de implementación (`IMPLEMENTATION_SPEC.md`) de los 6 módulos
de `prl.portfolio_architecture` y empezar el ciclo DeepSeek-TDD — esos
módulos consumen estos JSON como datos de entrada (nunca vuelven a
invocar el harness de `algo_trading_platform` directamente: el código
sandboxed de DeepSeek no tiene permitido ese import).

## Reproducibilidad

- Script: `research/2026-12-exp008-baseline/build_baseline.py` en
  `algo_trading_platform` (no modifica nada de producción).
- Datos de entrada: re-descarga con `--years 5` el día que se corra (ver
  advertencia arriba) — el resultado exacto puede variar ligeramente
  entre corridas si yfinance revisa datos históricos, y las ventanas
  rolling se desplazan con el calendario (correcto, no es un bug).
