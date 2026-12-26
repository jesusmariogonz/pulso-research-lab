# EXP-026 — Contrato de implementación

Nota de proceso: a diferencia de la mayoría de experimentos de este
laboratorio, el código de este experimento se escribió **directamente**
(no vía DeepSeek-TDD) porque es una adaptación casi literal del patrón
de `src/prl/quality_value_openap/` (EXP-025) — mismo tipo de dato
(retornos de factor ya agregados, netos de costo fijo, selección de
ganador por Sharpe en validation, evaluación con `prl.stats` en
locked-test), ya auditado término a término en
`research/alpha-hunter/STATS_AUDIT.md`. Generar una variante nueva vía
DeepSeek de un patrón ya verificado no reduce el riesgo, solo el
tiempo; se documenta esta desviación en vez de ocultarla.

## Hallazgo real durante la construcción (declarado antes de ver resultados)

El pre-registro (`PREREGISTRATION.md`) declaró las ventanas comunes
`world_ex_us` ∩ EFA = 281 meses (2001-08→2024-12) y `emerging` ∩ EEM =
261 meses (2003-04→2024-12), con splits 60/20/20 de 169/49/22 y
187/49/25 meses respectivamente.

**Verificado contra los datos reales descargados, ambos números están
mal por dos razones separadas**:

1. El pre-registro usó la fecha de inicio del precio DIARIO de EFA/EEM
   (2001-08-27, 2003-04-14) como si fuera la fecha del primer RETORNO
   MENSUAL — pero el primer retorno mensual necesita un precio de
   cierre de mes previo. El primer retorno real de EFA es 2001-09-30;
   el de EEM, 2003-05-31. Esto resta exactamente 1 mes a cada ventana
   (280 y 260 meses reales, no 281/261).
2. Los splits 169/49/22 y 187/49/25 que el pre-registro escribió **no
   son en realidad un 60/20/20** de 281/261 (169/281=60.1%, pero
   49/281=17.4% y 22/281=7.8% — no 20%/20%). Es un error aritmético del
   propio documento, no una intención de diseño distinta.

Siguiendo la instrucción explícita del pre-registro ("Split...
mecánico... mismo método que EXP-013/EXP-023/EXP-025" — el MÉTODO es
lo vinculante, no los números concretos escritos, que resultan ser
incorrectos), se recalculó el split 60/20/20 real:

| Familia | n meses reales | Discovery | Validation | Locked-test |
|---|---|---|---|---|
| `world_ex_us` (∩ EFA) | 280 (2001-09→2024-12) | 168 meses, 2001-09→2015-08 | 56 meses, 2015-09→2020-04 | 56 meses, 2020-05→2024-12 |
| `emerging` (∩ EEM) | 260 (2003-05→2024-12) | 156 meses, 2003-05→2016-04 | 52 meses, 2016-05→2020-08 | 52 meses, 2020-09→2024-12 |

Este cambio **amplía** el locked-test real respecto a lo que el
pre-registro declaraba (56 y 52 meses, no 22 y 25) — más potencia
estadística en el tramo que más importa, no menos. Se declara aquí,
antes de correr nada, exactamente como pide el pre-registro para
cualquier hueco/diferencia no anticipada.

## Datos congelados

`data/raw_jkp_exp026/{momentum,qmj,be_me}.parquet` — cada uno contiene
TODAS las ubicaciones publicadas por JKP (`developed`, `emerging`,
`frontier`, `world`, `world_ex_us`), columnas
`location, name, freq, weighting, [direction,] n_countries, date, ret`.
Se filtra a `world_ex_us`/`emerging` en el orchestrator, no en la
descarga, para no perder información si un experimento futuro quiere
otra región. Manifiesto con SHA-256 del ZIP fuente y del parquet
resultante en `data/raw_jkp_exp026/manifest.json`.

Verificado en vivo (no de memoria): `direction` en `qmj`/`be_me` es
constante = 1 en las 2 regiones usadas aquí (ya viene con signo
aplicado por JKP para que positivo favorezca la hipótesis); `momentum`
no tiene columna `direction`. 0 valores NaN en `ret` para las 6
combinaciones factor×región usadas.

## Módulos (`src/prl/intl_factors/`)

- `grid.py`: `GRID = {"momentum": ..., "quality": ..., "value": ...}`
  (quality=`qmj`, value=`be_me`), `COSTO_MENSUAL = 0.0020` constante
  (igual para las 3 variantes, rebalanceo mensual por construcción de
  JKP), `N_TRIALS = 6`, `REGIONES = {"world_ex_us": "EFA", "emerging":
  "EEM"}`.
- `evaluation.py`: mismas funciones que
  `prl.quality_value_openap.evaluation` (`sharpe_anualizado`, `cagr`,
  `sortino_anualizado`, `calmar`, `dsr_variante` → llama literalmente
  `prl.stats.deflated_sharpe_ratio`, `bootstrap_comparacion` → llama
  literalmente `prl.stats.bootstrap_bloques`, `control_placebo` →
  llama literalmente `prl.stats.placebo_aleatorio` +
  `prl.stats.percentil_real_vs_placebo`, `etiqueta`).
- `orchestrator.py`: función `run_familia(region, benchmark_symbol,
  discovery_fin, validation_fin)` ejecuta el pipeline completo para
  UNA familia regional (reutilizable para `world_ex_us` y `emerging`
  por separado, nunca mezclados). Guarda
  `sharpe_validation_por_variante` (array completo de las 3, no solo
  la ganadora) — requisito explícito del pre-registro siguiendo
  `STATS_AUDIT.md`.

## Placebo

Pool: los demás factores temáticos del bucket JKP, misma región, que
NO están en el grid (`investment`, `low_risk`, `short_term_reversal`,
`profitability`, `seasonality` — descargados ad-hoc solo para el pool,
no como parte del grid de decisión, mismo criterio que EXP-025 excluyó
los 114 "Placebo" oficiales de OpenAP).

## Pruebas

`tests/intl_factors/` — incluye pruebas de `monkeypatch` que verifican
que `evaluation.dsr_variante`/`bootstrap_comparacion`/`control_placebo`
llaman literalmente a las funciones de `prl.stats` con los argumentos
esperados (mismo patrón que verificó `STATS_AUDIT.md` para el resto
del laboratorio), más pruebas de `grid.py` (costo neto, construcción de
variantes) y de `orchestrator.py` con datos sintéticos de 3 variantes
y una ganadora conocida de antemano.
