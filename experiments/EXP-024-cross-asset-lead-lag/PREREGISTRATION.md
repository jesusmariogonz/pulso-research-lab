# EXP-024 — Cross-Asset Lead-Lag

**Estado:** `LOCKED` — auditoría y pre-registro el 2026-12-24, de la
sub-idea "Cross-Asset Lead-Lag" registrada en
`experiments/EXP-018-ai-trading-community-ideas/PROPUESTA.md`
("EXP-008" en la numeración original del usuario) y formalizada como
Candidato 5 en `research/alpha-hunter/RESEARCH_BACKLOG.md`. El usuario
confirmó avanzar ("Dale a los 3").

## Pregunta de investigación

¿Existen pares concretos de activos donde el retorno reciente del
"líder" predice el retorno del día siguiente del "seguidor", más allá
de lo que ya explica el propio momentum del seguidor — y esa
predictibilidad sobrevive costos reales y corrección de multiplicidad?

**Mecanismo genuinamente nuevo para este laboratorio** (confirmado en
`research/alpha-hunter/EXISTING_EXPERIMENT_AUDIT.md`: "cross-asset
lead-lag (dentro de EXP-018, propuesta)", sin experimento previo que lo
cubra — EXP-013 es régimen macro/tasas sobre la exposición de
estrategias existentes, EXP-012 es momentum dentro de futuros, ninguno
apuesta a que UN activo anticipe a OTRO activo distinto). Referencia
académica: lead-lag intersectorial e inter-activos documentado en Hou
(2007, *Review of Financial Studies*, "Industry Information Diffusion
and the Lead-lag Effect in Stock Returns") y Menzly & Ozbas (2010,
*Journal of Finance*, "Market Segmentation and Cross-predictability of
Returns") — difusión de información más lenta entre segmentos de
mercado distintos que dentro del mismo segmento.

## Hipótesis

- **H1**: para al menos uno de los pares declarados abajo, el retorno
  acumulado del líder en una ventana de `N` días predice el signo/
  magnitud del retorno del día siguiente del seguidor, con significancia
  estadística en el periodo de discovery, y esa ventaja — convertida en
  una regla de posición simple — genera retorno ajustado por riesgo
  superior al de mantener el seguidor en buy & hold, una vez corregido
  por el número real de combinaciones (par × ventana) probadas.
- **H0 (nula)**: ninguna combinación par-ventana genera ventaja
  distinguible del azar fuera de muestra tras la corrección de
  multiplicidad.

## Universo (acotado deliberadamente — 5 pares, no una búsqueda combinatoria)

**Decisión de diseño explícita, antes de ver ningún resultado**: las 4
categorías del pitch original (semis→fabricantes, bonos/tasas→rotación
sectorial, Bitcoin→cripto-acciones, ETF sectorial→acción individual) se
auditan con **1-2 pares concretos cada una**, elegidos por mecanismo
económico declarado y por usar datos ya congelados en este laboratorio
(o, en un solo caso, un dato nuevo trivial a descargar) — nunca por
inspección visual de qué par "se ve" predictivo. Mismo principio de
"empezar acotado" que EXP-008/011/013/023.

| # | Categoría | Líder | Seguidor | Mecanismo económico declarado | Datos |
|---|---|---|---|---|---|
| 1 | Semis equipo→fabricante | `AMAT` (Applied Materials) | `NVDA` | Los pedidos/capex de equipo de fabricación de semiconductores (book-to-bill) anticipan el ciclo de producción y ventas de los fabricantes de chips — ciclo de la industria bien documentado. | Ya congelados (`data/raw/AMAT.parquet`, `NVDA.parquet`). |
| 2 | Bonos/tasas→rotación sectorial | `TLT` (Tesoro 20+ años) | `XLU` (utilities) | Utilities es el sector "proxy de bono" clásico — sensible a tasas largas por su alto apalancamiento y flujos de caja estables; un movimiento en TLT puede tardar en reflejarse completo en XLU. | Ya congelados (`TLT.parquet`, `XLU.parquet`), mismo universo que EXP-008/013. |
| 3 | Bonos/tasas→rotación sectorial | `TLT` | `XLF` (financials) | Mecanismo en dirección opuesta al par 2: tasas largas afectan el margen de intermediación de bancos — relación negativa esperada, a diferencia de XLU. Se incluye como segundo par de la misma categoría para no depender de una sola dirección de efecto. | Ya congelados (`TLT.parquet`, `XLF.parquet`). |
| 4 | Bitcoin→acción cripto-relacionada | `BTC-USD` | `COIN` (Coinbase) | El precio de Bitcoin es el insumo directo del ingreso por comisiones de trading de Coinbase — mecanismo de flujo de caja, no solo sentimiento. | **Dato nuevo**: `BTC-USD` no estaba en el catálogo — agregado este experimento (`data/catalog.yaml`, commit previo a este pre-registro), descarga trivial vía Yahoo/`yfinance` (igual fuente que el resto del catálogo), 2014-09-17→hoy. `COIN` ya congelado desde su IPO (2021-04-14). |
| 5 | ETF sectorial→acción individual | `XLE` (energy) | `OXY` (Occidental) | Un movimiento del ETF sectorial agrega información de todo el sector antes de que cada nombre individual la incorpore. `OXY` se eligió sobre `XOM`/`CVX` (los pesos dominantes de `XLE`) deliberadamente: con un peso dominante, el lead-lag sería mecánico (el ETF se mueve PORQUE ese nombre se movió, causalidad invertida); `OXY` es un peso menor del sector, mecanismo de difusión más limpio. | Ya congelados (`XLE.parquet`, `OXY.parquet`). |

**Hallazgo de disponibilidad de datos, declarado explícitamente (auditoría
previa al pre-registro)**:
- `ASML` (el fabricante de equipo más citado del mecanismo, monopolio de
  litografía EUV) **no está en los datos congelados** de este
  laboratorio — se excluye en v1 en vez de descargarlo sin más
  (decisión de alcance, no un bloqueo de datos real: `AMAT`/`LRCX` ya
  cubren la categoría con datos existentes). `LRCX` sí está disponible
  pero no se usa en v1 para no duplicar la misma categoría con un
  segundo par de equipo→fabricante sin necesidad (grilla cerrada).
- `MARA`/`RIOT`/`MSTR` se consideraron como seguidores alternativos de
  Bitcoin. `MARA` está en datos congelados desde 2012-05-04, pero esa
  empresa (entonces "Marathon Patent Group") no era un negocio
  cripto-relacionado hasta su pivote de 2021 — usar su historia completa
  mezclaría un mecanismo económico que no existía antes del pivote. Se
  excluye en v1 para no introducir ese sesgo; `COIN` es cripto-nativo
  desde su propia existencia como empresa pública. `RIOT`/`MSTR` no
  están en datos congelados (dato nuevo no agregado en v1 — fuera de
  alcance, ver abajo).
- Ningún otro par de la lista requiere dato nuevo.

## Mecanismo de predictibilidad (regresión auditable, no ML de caja negra)

Para cada par (líder, seguidor) y cada ventana `N` de la grilla:

```
retorno_fwd_seguidor(t) = a + b1 * retorno_trail_lider_N(t) + b2 * retorno_trail_seguidor_N(t) + e(t)
```

- `retorno_trail_X_N(t) = precio_X(t) / precio_X(t-N) - 1` (retorno
  acumulado de `N` días hasta `t`, inclusive).
- `retorno_fwd_seguidor(t) = precio_seguidor(t+1) / precio_seguidor(t) - 1`
  (retorno del día siguiente — la única parte "hacia adelante" del
  diseño, y vive SOLO en el ajuste OLS de discovery, nunca en el
  backtest real, que rezaga la posición como el resto del laboratorio).
- Controla explícitamente por el momentum propio del seguidor (`b2`) —
  la pregunta no es "¿el seguidor tiene momentum?" (ya sabido y
  descartado muchas veces en este laboratorio, ver EXP-015/016), sino
  "¿el líder añade información MÁS ALLÁ del propio momentum del
  seguidor?".
- OLS simple (`numpy.linalg.lstsq`, igual herramienta que
  `pairs_trading.cointegration.hedge_ratio_ols`), error estándar
  analítico de `b1`, prueba `t` de `H0: b1=0`, **ajustado SOLO sobre el
  periodo de discovery**. `p<0.05` → la combinación par-ventana "pasa el
  filtro" y fija la DIRECCIÓN de la regla de posición
  (`signo(b1)` estimado en discovery, nunca re-estimado después).
- Regla de posición (ejecutada con el rezago estándar de
  `ejecutar_backtest`, sin look-ahead en el backtest real):
  `posicion(t) = signo(b1_discovery) * signo(retorno_trail_lider_N(t))`,
  `{-1, 0, +1}` — apuesta direccional simple al seguidor, el líder NUNCA
  se opera (a diferencia de `pairs_trading`, que es dólar-neutral a dos
  patas; aquí es una sola pata, una sola comisión por operación).

No es un modelo de ML (sin features de caja negra, sin selección de
variables fuera de las 2 declaradas aquí) — mismo criterio que ADR 0033
de este laboratorio.

## Variables y grilla (cerrada)

**Ventana `N` del retorno trailing del líder y del seguidor**: `{1, 5,
10}` días — 3 variantes, ventana única compartida por ambos términos
(`b1`/`b2`) de la regresión para no triplicar la grilla con una segunda
dimensión. El horizonte de predicción se fija en 1 día (no se agrega un
segundo horizonte en v1 — grilla cerrada, mismo criterio que
`pairs_trading` con su salida única a z=0).

**Grilla cerrada: 5 pares × 3 ventanas = 15 combinaciones.**
`n_trials` para DSR = **15**, fijado aquí, antes de correr nada — no se
reduce a "solo las que sobrevivieron discovery" (a diferencia de
`pairs_trading`, donde el filtro de cointegración decide qué pares
SIQUIERA se construyen; aquí las 15 combinaciones se declaran de
antemano como el universo completo de búsqueda, y el filtro de
discovery decide solo si cada una califica para pasar a
validation/locked, no si cuenta para la corrección de multiplicidad).

## Riesgo conocido, declarado antes de correr nada

1. **Ventanas de calendario distintas por par** (decisión explícita,
   no descubierta después de ver resultados): a diferencia de
   `pairs_trading`/EXP-023 (que forzó una ventana común única para los
   23 pares), aquí **cada par usa su propia ventana de calendario
   máxima disponible** (intersección líder-seguidor), con el mismo
   método de split proporcional (60/20/20 por días calendario) aplicado
   por separado. Razón: el par 4 (`BTC-USD`-`COIN`) solo tiene historia
   desde 2021-04-14 (IPO de Coinbase); forzar una ventana común
   sacrificaría ~15-22 años de historia de los otros 4 pares (que
   cubren desde 1999-2002) para igualar la ventana más corta, un costo
   desproporcionado frente al beneficio de comparabilidad estricta
   entre pares. **Limitación aceptada explícitamente**: la selección
   del "mejor par" entre los 5 compara Sharpes de validation calculados
   sobre periodos de mercado distintos (régimenes distintos) — no es una
   comparación perfectamente controlada, y se declara así en
   `RESULTADOS.md`, no se oculta.
2. **`BTC-USD`-`COIN` tiene la muestra más corta del experimento**
   (~5.7 años totales, ~287 observaciones de locked-test) — cualquier
   resultado de este par específico debe leerse con ese tamaño de
   muestra en mente, igual que se declaró para `DGRO` en EXP-010.
3. **Dirección del par 3 (`TLT`→`XLF`) no se asume de antemano**: el
   pitch original no especifica signo; lo decide la regresión de
   discovery, sea cual sea.
4. **Problema de causalidad inversa en el par 5** (ETF sectorial→acción):
   mitigado eligiendo `OXY` (peso menor) en vez de `XOM`/`CVX` (pesos
   dominantes de `XLE`), pero no eliminado del todo — se declara como
   limitación conocida, no se pretende que esto resuelva el problema de
   forma perfecta.

## Periodo y split

Walk-forward 60/20/20 por días calendario, por par (ver punto 1 de
"Riesgo conocido" arriba), fijado sobre cobertura real de datos
congelados ANTES de correr el filtro de discovery real:

| Par | Discovery | Validation | Locked-test |
|---|---|---|---|
| `AMAT`-`NVDA` | 1999-01-22 → 2015-10-23 | 2015-10-23 → 2021-05-21 | 2021-05-21 → 2026-12-23 |
| `TLT`-`XLU` | 2002-07-30 → 2017-03-13 | 2017-03-13 → 2022-01-26 | 2022-01-26 → 2026-12-11 |
| `TLT`-`XLF` | 2002-07-30 → 2017-03-20 | 2017-03-20 → 2022-02-04 | 2022-02-04 → 2026-12-23 |
| `BTC-USD`-`COIN` | 2021-04-14 → 2024-09-12 | 2024-09-12 → 2025-10-31 | 2025-10-31 → 2026-12-23 |
| `XLE`-`OXY` | 1998-12-22 → 2015-10-09 | 2015-10-09 → 2021-05-17 | 2021-05-17 → 2026-12-23 |

Fechas calculadas mecánicamente (60%/80% de los días calendario totales
de la ventana común de cada par, ajustado a la fecha de dato real más
cercana `<=`), mismo método que el split secundario de EXP-013 y el
split de EXP-023.

## Costos

0.05% comisión + 0.05% slippage por lado (`costo_por_lado=0.001`),
cargado vía `prl.growth_max.backtest.ejecutar_backtest` sobre la única
pata operada (el seguidor) — a diferencia de `pairs_trading`, aquí NO
hay una segunda pata (el líder nunca se opera), así que el turnover es
el de una sola posición direccional `{-1,0,+1}`.

## Benchmarks

Por par, en locked-test: el propio seguidor en buy & hold, `SPY`,
efectivo (`DTB3`, mismo mecanismo que EXP-013/023) — CAGR de cada uno.

## Validación

- **DSR**: `n_trials=15` (grilla completa declarada, ver arriba) sobre
  el retorno neto de la variante ganadora en locked-test.
- **Bootstrap de bloques**: `prl.stats.bootstrap_bloques`,
  `tamano_bloque=10`, `n_replicas=10000`, `seed=0` — comparación pareada
  contra cada benchmark en la misma réplica (mismo método que
  EXP-021/023).
- **Placebo con potencia verificada — pool declarado de antemano, NUNCA
  elegible a ser el "mejor par"** (no cuenta para `n_trials`, es
  exclusivamente el mecanismo de placebo): 10 pares adicionales,
  económicamente implausibles, elegidos ANTES de correr nada:
  `XLP`-`NVDA`, `XLV`-`AMAT`, `GLD`-`XLF`, `XLU`-`COIN`, `SHY`-`OXY`,
  `XLB`-`NVDA`, `IEF`-`COIN`, `XLI`-`AMAT`, `XLY`-`OXY`, `GLD`-`NVDA`
  (mezclan categorías sin cadena de suministro ni sensibilidad
  macro/sectorial compartida declarada — mismo criterio que el par de
  control `XLP`-`XLK` de EXP-023, extendido a un pool de 10 en vez de 1
  solo para tener potencia real de placebo con solo 5 pares reales
  declarados). Cada par del pool corre con la MISMA ventana `N` ganadora
  real (su propia dirección, vía su propia regresión de discovery — no
  reutiliza el `b1` del par ganador), recortado a locked-test; sobre su
  retorno neto, `prl.stats.bootstrap_bloques` (`tamano_bloque=10`,
  `n_replicas=100`, `seed=0`) genera 100 réplicas de Sharpe — 10 pares ×
  100 réplicas = **1000 valores de placebo**. `potencia_confirmada =
  std(placebos) > 1e-8` (mismo criterio que EXP-005/021).
  `percentil = prl.stats.percentil_real_vs_placebo(sharpe_real_ganador,
  placebos)`. `placebo_distingue = (percentil >= 0.95) if
  potencia_confirmada else None`.
- **Ruptura del mecanismo (descriptivo, nunca un segundo filtro)**: la
  misma regresión del par/ventana ganador, re-estimada por separado
  sobre el tramo de validation y sobre el tramo de locked-test (sin
  recalcular `b1` para la regla de posición, que sigue siendo la de
  discovery) — reporta si `b1` sigue siendo significativo (`p<0.05`) en
  cada tramo, igual que EXP-023 reporta si la cointegración se sostiene.
  Menos de 20 observaciones comunes en un tramo → `None` ("no
  evaluable"), no cuenta como ruptura.

## Criterios de éxito

`VALIDATED`: la variante ganadora supera los 3 benchmarks en CAGR de
locked-test, `DSR > 0.95`, el placebo distingue
(`placebo_distingue is True`), y la relación de predictibilidad se
sostiene (`p<0.05`) en validation Y en locked-test.
`REJECTED`: no supera algún benchmark, o `DSR < 0.5` (estricto), o la
relación se rompe (`p>=0.05`, no `None`) en validation o en locked-test.
`INCONCLUSIVE`: cualquier otro caso, incluido "ninguna de las 15
combinaciones par-ventana pasó el filtro de discovery" (resultado
legítimo, no un fallo del diseño, mismo criterio que EXP-023).

## Restricciones

No modifica ningún motor de producción ni experimento existente. No se
amplía el universo de pares en v1 sin resultado real de estos 5
primero. `BTC-USD` es la única serie cuyo calendario de negociación (7
días/semana) difiere del resto del laboratorio — se alinea siempre al
calendario de negociación de `COIN` (el seguidor), nunca al revés
(declarado en `data/catalog.yaml`).

## Fuera de alcance de v1

Equipo de litografía (`ASML`, dato no disponible en este laboratorio),
`RIOT`/`MSTR` como seguidores adicionales de Bitcoin (datos nuevos no
agregados en v1), un segundo horizonte de predicción además de 1 día,
un segundo par de equipo→fabricante (`LRCX`), modelos de ML para
selección de variables, tamaño de posición proporcional a la magnitud
de `b1` (v1 usa solo signo, posición binaria `{-1,0,+1}`).

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-24 | Pre-registro inicial, auditoría de la sub-idea Cross-Asset Lead-Lag de EXP-018/Candidato 5 del backlog. 5 pares declarados (1-2 por categoría del pitch original), grilla cerrada 5×3=15, `BTC-USD` agregado al catálogo como dato nuevo trivial (commit previo), splits fijados por cobertura real de datos congelados, pool de placebo de 10 pares declarado antes de correr nada. LOCK. | (este commit) |
