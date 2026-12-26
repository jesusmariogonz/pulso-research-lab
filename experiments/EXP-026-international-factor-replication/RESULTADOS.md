# EXP-026 — Resultado: réplica internacional de factores (momentum/quality/value)

**Veredicto `world_ex_us`: `REJECTED`** — motivo `dsr_bajo_umbral_rechazo`
(DSR = 0.068, bajo el umbral de rechazo 0.5).

**Veredicto `emerging`: `REJECTED`** — motivo `dsr_bajo_umbral_rechazo`
(DSR = 0.243, bajo el umbral de rechazo 0.5).

Corrido el 2026-12-26. Mismo resultado cualitativo que dentro de
EE.UU. (EXP-002/005/011-A para momentum, EXP-025 para quality/value):
ninguna de las 6 combinaciones factor×región sobrevive el estándar del
laboratorio fuera de muestra. La pregunta de investigación (¿el mismo
mecanismo se comporta distinto fuera del segmento más eficiente del
mercado?) tiene una respuesta honesta: no, al menos no con el estándar
DSR+bootstrap+placebo de este laboratorio.

## Dos hallazgos metodológicos reales durante la construcción (no en el resultado — en el proceso)

1. **El split 60/20/20 del pre-registro tenía un error aritmético.**
   `PREREGISTRATION.md` declaraba splits de 169/49/22 y 187/49/25 meses
   que, verificados, no son un 60/20/20 real de 281/261 meses (serían
   17.4%/7.8% y 18.8%/9.6% para validation/locked, no 20%/20%). Además,
   el conteo de meses común real resultó ser 280 y 260 (no 281/261): el
   primer RETORNO mensual de EFA/EEM cae un mes después del primer
   PRECIO, que es lo que el pre-registro había contado. Se recalculó el
   split 60/20/20 real (168/56/56 para `world_ex_us`, 156/52/52 para
   `emerging`) siguiendo el método que el pre-registro declara
   vinculante, no los números concretos que resultaron estar mal. Esto
   amplió el locked-test real (56 y 52 meses) respecto a lo que el
   pre-registro estimaba (22 y 25) — más potencia, no menos. Detalle
   completo en `IMPLEMENTATION_SPEC.md`.
2. **Bug real de escala, encontrado y corregido antes de confiar en
   cualquier número**: el primer borrador del código dividía el
   campo `ret` de JKP entre 100, asumiendo (por el precedente de
   OpenAP/EXP-025) que venía en puntos porcentuales. Verificado
   directamente contra el dato real (`momentum`/`world_ex_us`: media
   0.0043, std 0.019), **JKP ya publica `ret` en decimal**, no en
   puntos porcentuales. Dividir de nuevo entre 100 dejaba el costo fijo
   mensual (0.20%) dominando casi por completo una señal casi anulada,
   produciendo Sharpes anualizados absurdos (del orden de -40 a -85).
   Corregido en `src/prl/intl_factors/grid.py` antes de correr el
   backtest real; test unitario actualizado para reflejar la
   convención correcta. Se encontró además un bug de Python real y
   separado en `orchestrator.py` (`_cargar_serie_jkp` tenía
   `directorio: Path = DIR_JKP` como valor por defecto — se evalúa una
   sola vez al definir la función, así que sobreescribir
   `orchestrator.DIR_JKP` después no tenía efecto; esto hizo que la
   prueba de integración con datos sintéticos leyera silenciosamente
   los datos reales de producción en vez de los del test). Corregido
   cambiando el valor por defecto a `None` y resolviendo el directorio
   dentro de la función. Ambos bugs se encontraron por los propios
   tests/verificación numérica de este experimento, antes de ver el
   resultado final — no después.

## Universo / Datos

`data/raw_jkp_exp026/{momentum,qmj,be_me}.parquet` (retornos
long-short mensuales equal-weight, Jensen-Kelly-Pedersen, descarga
directa de `jkpfactors.s3.amazonaws.com`, manifiesto SHA-256 en
`data/raw_jkp_exp026/manifest.json`) + `data/raw_jkp_exp026/
placebo_pool/{investment,low_risk,short_term_reversal,profitability,
seasonality}.parquet` (pool placebo, misma fuente, mismo manifiesto).
Benchmarks: `data/raw/EFA.parquet` / `data/raw/EEM.parquet` (ya
congelados, sin descarga nueva).

## `world_ex_us` (resultado completo)

- Ventana real: 280 meses, 2001-09→2024-12. Split: discovery
  2001-09→2015-08 (168), validation 2015-09→2020-04 (56), locked-test
  2020-05→2024-12 (56).
- Sharpe en validation: `momentum` 0.965, **`quality` 1.106 (gana)**,
  `value` 0.237.
- **Locked-test**: Sharpe anualizado de `quality` = **-0.088** (CAGR
  -0.45%) vs. EFA buy&hold Sharpe 0.640 (CAGR 9.75%) — pierde con
  margen amplio, no un empate cercano.
- DSR (`n_trials=6`) = **0.068** — muy por debajo del umbral de
  rechazo (0.5).
- Bootstrap de bloques (1,000 réplicas, bloque=6 meses): la variante
  ganadora supera a EFA en solo **11.2%** de las réplicas.
- Placebo (1,000 réplicas, potencia confirmada): percentil **0.211**
  — no distingue (consistente con haber perdido realmente, no un
  artefacto de poca potencia).
- **Veredicto: `REJECTED`** por DSR bajo el umbral de rechazo.

## `emerging` (resultado completo)

- Ventana real: 260 meses, 2003-05→2024-12. Split: discovery
  2003-05→2016-04 (156), validation 2016-05→2020-08 (52), locked-test
  2020-09→2024-12 (52).
- Sharpe en validation: **`momentum` 0.874 (gana)**, `quality` 0.831,
  `value` 0.144.
- **Locked-test**: Sharpe anualizado de `momentum` = **0.297** (CAGR
  1.23%) vs. EEM buy&hold Sharpe 0.136 (CAGR 0.93%) — **sí supera al
  benchmark pasivo** en este tramo, a diferencia de `world_ex_us` y de
  casi todo lo demás en este laboratorio.
- DSR (`n_trials=6`) = **0.243** — por debajo del umbral de rechazo
  (0.5), pese a superar el benchmark en CAGR/Sharpe. El DSR no solo
  mira si ganó, corrige por cuántas variantes se probaron y por la
  forma de la distribución de retornos — un Sharpe modesto (0.297)
  tras 6 intentos no es evidencia suficientemente fuerte.
- Bootstrap de bloques (1,000 réplicas): supera a EEM en **58.5%** de
  las réplicas — mejor que una moneda al aire, pero lejos de ser
  concluyente.
- Placebo: percentil **0.615** — no distingue (0.95 es el umbral).
- **Veredicto: `REJECTED`** por DSR bajo el umbral de rechazo, pese a
  ser el único resultado de los 6 que superó a su benchmark pasivo en
  locked-test. Es, en ese sentido limitado, el "casi" más interesante
  de este experimento — pero no sobrevive el estándar de validación
  completo.

## Qué significa esto para el programa de investigación

Ninguna de las 6 combinaciones sobrevive. La pregunta original
(¿factores ya rechazados en EE.UU. funcionan distinto fuera de ese
segmento?) tiene una respuesta empírica clara dentro del alcance de
este experimento: no, con este diseño, estos 3 factores, y el estándar
de este laboratorio. `emerging`/`momentum` es el resultado menos malo
de los 24+ construidos en este programa hasta ahora fuera de EE.UU.,
pero "menos malo" no es lo mismo que "validado" — DSR 0.243 todavía
deja mucho margen para que el resultado sea producto del azar dado que
se probaron 6 combinaciones.

## Qué NO se hizo (declarado, no en silencio)

No se probó la capa firm-level de JKP (bloqueada por WRDS). No se usó
ponderación value-weight (`_vw`), solo equal-weight (`_ew`), según lo
pre-registrado. No se combinaron `world_ex_us` con `emerging` en una
sola etiqueta (evaluados por separado, como exige el pre-registro). No
se extendió el locked-test más allá de 2024-12 (límite real de la
fuente). No se tocó ningún otro experimento ni archivo existente de
este repositorio, salvo `README.md` (tabla de experimentos).
