# Project Alpha Hunter — Candidato 7: auditoría independiente de `prl.stats`

Auditoría pura, sin construir ni modificar nada. Objetivo: `src/prl/stats.py`
(`deflated_sharpe_ratio`, `bootstrap_bloques`, `placebo_aleatorio`,
`percentil_real_vs_placebo`) gatea el veredicto de los 25+ experimentos de
este laboratorio — nunca se había verificado de forma independiente contra
una referencia externa, solo con tests unitarios internos.

## 1. Fórmula de DSR: coincide término a término con Bailey & López de Prado (2014)

Se comparó `deflated_sharpe_ratio` (líneas 95-142 de `src/prl/stats.py`)
contra:
- El paper original (Bailey & López de Prado, 2014, *JPM* 40(5)) vía resumen
  verificado de Wikipedia/fuentes secundarias (no se pudo acceder al PDF
  original — bloqueo de red, ver sección 4).
- Una implementación de referencia real y verificable:
  [`endgame-ml`](https://endgame-ml.readthedocs.io/en/latest/_modules/endgame/utils/sharpe.html)
  (paquete Python real, cita explícitamente Bailey & López de Prado 2014 y
  Lo 2002 — confirmado leyendo el código fuente completo, no solo el nombre).

**Varianza del Sharpe estimado (PSR)**: `(1 - g3*sr + (g4-1)/4*sr²)/(n-1)`
— coincide exactamente con `sharpe_ratio_std` de `endgame-ml` y con la
fórmula clásica de Lo (2002)/Mertens (2002). `g4` en `prl.stats` se
construye como `serie.kurt() + 3.0` — correcto: pandas `.kurt()` devuelve
curtosis EN EXCESO (normal=0), y la fórmula necesita curtosis de Pearson
(normal=3); la conversión está bien hecha.

**SR0 (máximo esperado bajo nula, N intentos)**:
`sr_std * ((1-γ)*Φ⁻¹(1-1/N) + γ*Φ⁻¹(1-1/(N·e)))` con γ=0.5772156649015329
— coincide exactamente con `expected_max_sharpe` de `endgame-ml` y con la
fórmula citada en la literatura secundaria verificada.

**Veredicto de esta sección: la fórmula codificada SÍ es la fórmula de
Bailey & López de Prado, correctamente transcrita.**

## 2. Verificación numérica independiente (caso sintético, sin tocar el paper)

Se re-derivó la fórmula a mano en un script aparte (no se reutilizó ningún
código de `prl.stats`, excepto para la comparación final) sobre una serie
sintética de 500 retornos con shocks inyectados deliberadamente (skew
real -0.89, curtosis real 5.85 — no una normal perfecta, para forzar que
los términos de asimetría/curtosis realmente participen):

```
n=500  SR=-0.053105  skew=-0.893326  kurtosis(Pearson)=5.849978
hand-rolled sr_std = 0.0437697346
hand-rolled SR0    = 0.0944770538
hand-rolled DSR    = 0.000373403972
prl.stats DSR      = 0.000373403972
diferencia absoluta = 0.00e+00 (coincide a precisión de punto flotante)
```

**El código reproduce la fórmula documentada exactamente, para un caso con
asimetría/curtosis reales, no solo para el caso trivial normal.**

## 3. Hallazgo real: la aproximación de `sharpe_std_trials` (no es un bug, es una simplificación con consecuencias medibles)

La fórmula de Bailey & López de Prado necesita DOS varianzas distintas:

1. **Var[SR̂]** — la varianza de la ESTIMACIÓN del Sharpe de la variante
   ganadora (usada como denominador del z-score final). `prl.stats` la
   calcula bien (sección 1-2).
2. **Var[{SR_n}]** — la varianza ENTRE las N variantes realmente probadas
   (cuánto varían los Sharpes de los distintos intentos del grid). Esta es
   la que escala SR0 (el "listón" que hay que superar por haber probado N
   cosas). `endgame-ml` la trata como un parámetro aparte
   (`sharpe_std_trials`), calculado idealmente como
   `np.std(all_sharpes, ddof=1)` sobre los Sharpes reales de los N
   intentos.

**`prl.stats.deflated_sharpe_ratio` no recibe ni usa (2) en absoluto.** Su
firma es `(returns, n_trials)` — solo la serie de retornos de la variante
ganadora y un conteo. Internamente reutiliza `sr_std` (la varianza de (1),
calculada sobre la variante ganadora) como sustituto de (2). Es decir,
asume implícitamente que "qué tan incierta es mi propia estimación de
Sharpe" ≈ "qué tanto variaron entre sí los Sharpes de las 5/15/37/300
variantes que realmente probé" — dos cantidades conceptualmente distintas
que esta convención trata como iguales.

Esto es una simplificación **documentada en la literatura aplicada** (no
es una invención de este laboratorio — es la salida práctica habitual
cuando no se retiene la distribución completa de Sharpes de cada intento),
pero nunca se había cuantificado su efecto en las cifras ya publicadas de
este laboratorio.

### Cuantificación (simulación bajo la nula verdadera, 400 repeticiones por escenario)

Se simuló N variantes con SR verdadero = 0 (ningún edge real en ninguna),
se eligió la más "afortunada" de cada tanda (igual que hace cualquier
orchestrator real del laboratorio), y se comparó el DSR de la convención
del laboratorio contra el DSR "propio" (usando la dispersión real entre
los N Sharpes simulados, no la auto-varianza de la ganadora):

| n_trials | DSR medio (lab) | DSR medio (propio) | diferencia media | % que cruzaría el umbral 0.95 | % que cruzaría el umbral 0.5 |
|---|---|---|---|---|---|
| 5 | 0.493 | 0.514 | -0.021 | 0.3% | **21.5%** |
| 15 | 0.476 | 0.495 | -0.019 | 0.3% | **19.8%** |
| 37 | 0.480 | 0.490 | -0.011 | 0.0% | **17.7%** |
| 300 | 0.480 | 0.494 | -0.014 | 0.0% | **7.7%** |

**Lectura honesta de esta tabla**:
- Para el umbral de **validación (0.95)**, la convención del laboratorio
  nunca difiere lo suficiente como para cambiar una decisión
  `VALIDATED`/no-`VALIDATED` en esta simulación (0.0-0.3% de las veces) —
  ningún experimento de los 25+ corre este riesgo retroactivamente.
- Para el umbral de **rechazo (0.5)**, la convención SÍ introduce ruido
  real: entre 8% y 22% de probabilidad de que el DSR cruce ese umbral en
  una dirección distinta a la que daría la fórmula "propia" — más alto
  cuanto menor es `n_trials`.

### Caso concreto donde esto importa en este laboratorio

**EXP-005 (Reverse Winners)**: `n_trials=81`, DSR reportado = **0.534** —
apenas 0.034 por encima del umbral de rechazo 0.5. Es, por un margen
amplio, el DSR más cercano a ese umbral específico de los 25+ experimentos
de este laboratorio (ver corte transversal hecho anteriormente en esta
sesión). Dado que la simulación muestra una dispersión típica de ±0.01 a
±0.02 entre ambas convenciones (y una probabilidad de cruce de umbral de
doble dígito para `n_trials` de esa magnitud), **el margen de EXP-005
sobre 0.5 es del mismo orden que la incertidumbre introducida por esta
aproximación conocida**. No se puede recalcular con la convención
"propia" sin inventar datos: `experiments/EXP-005-reverse-winners/run_real/results.json`
no guarda el array de Sharpes de las 81 variantes (solo el de la
ganadora) — ese dato ya no existe, no es recuperable sin re-correr el
grid completo de EXP-005. Esto no cambia el veredicto `REJECTED` de
EXP-005 (ya era `REJECTED` por DSR < 0.95, el umbral que importa para
"validado" — el 0.5 es el piso de "rechazo limpio" vs. "ambiguo", una
distinción secundaria), pero sí explica por qué EXP-005 fue identificado
como el "casi" con evidencia secundaria más fuerte (bootstrap 87.9%,
placebo 99.7%) pese a tener el DSR numéricamente más lejano del 0.95: su
DSR específicamente vive en la zona donde esta convención es menos
estable.

**EXP-012 (futuros, construido days atrás en esta sesión) SÍ guarda el
array completo** (`sharpe_validation_por_variante` en su `results.json`)
— es la primera vez que un orchestrator de este laboratorio retiene ese
dato. Recomendación concreta para el futuro: que todo orchestrator nuevo
guarde el array completo de Sharpes de validación de cada variante del
grid (no solo el de la ganadora) — permite este tipo de verificación de
sensibilidad sin tener que re-correr nada, a costo casi nulo (ya se
calculan esos 5/15/37/300 números, solo falta persistirlos).

## 4. `bootstrap_bloques` — verificado, sin hallazgos

- Bootstrap de bloques móviles (Künsch 1989), no circular: cada bloque
  empieza en un índice entre 0 y `n - tamano_bloque` inclusive, así que
  nunca se sale del rango — comportamiento correcto, implica una
  pérdida marginal y esperada de posibles puntos de inicio cerca del
  final de la serie (no un bug, es la variante no-circular estándar).
- Verificado con un caso sintético (50 filas × 2 columnas, bloque=5,
  20,000 réplicas): forma de salida correcta `(réplicas, n, columnas)`,
  **la relación fila-a-fila entre columnas se preserva en el 100% de
  los casos** (crítico para comparaciones pareadas estrategia-vs-benchmark),
  determinismo confirmado con la misma semilla.

## 5. `placebo_aleatorio` / `percentil_real_vs_placebo` — verificado, sin hallazgos

- Muestreo sin reemplazo del pool en cada placebo (cada placebo es un
  sorteo independiente y fresco, no se "consume" el pool entre placebos)
  — correcto.
- Verificado con un pool sintético bimodal (950 ceros + 50 valores de
  10): la media de las medias placebo converge a la media real del pool
  (0.5011 vs. 0.5 esperado); un valor real deliberadamente extremo
  (10.0) obtiene percentil 1.0 (domina a todos los placebos, como debe
  ser); un valor real deliberadamente bajo (-5.0) obtiene percentil 0.0;
  un sorteo con `n_senales` igual al tamaño del pool (permutación
  completa) reproduce exactamente la media del pool.

## 6. Lo que NO se pudo verificar en esta sesión

- No hubo acceso de red al PDF original de Bailey & López de Prado (2014)
  ni al código fuente real de `stefan-jansen/machine-learning-for-trading`
  (GitHub bloqueado para esta sesión sin repo adjunto; `gitlab.io` bloqueado
  por Cloudflare; el sitio de documentación del propio libro devolvió 404
  en vivo, solo se pudo leer vía Wayback Machine — también bloqueado). Se
  usó en su lugar `endgame-ml` (paquete real, mismo linaje de fórmulas,
  cita explícita a los mismos papers), confirmado accesible y leído en su
  totalidad — considero esta sustitución válida para el propósito de la
  auditoría, pero se declara la limitación en vez de ocultarla.
- No existe una función compartida de "walk-forward" en este laboratorio
  — cada experimento reimplementa su propio split discovery/validation/
  locked-test dentro de su propio orchestrator. Candidato 7 mencionaba
  "DSR/walk-forward" como una sola auditoría; en la práctica son dos cosas
  separadas. Esta sesión auditó solo `prl.stats` (el DSR/bootstrap/
  placebo compartido). Una auditoría de walk-forward tendría que revisar
  cada orchestrator por separado — no se hizo aquí, queda fuera de
  alcance de este candidato tal como estaba planteado.

## Conclusión

`prl.stats` implementa correctamente la fórmula de Bailey & López de Prado
tal como está documentada en su propio código fuente — verificado contra
una referencia externa real y contra una re-derivación manual independiente,
coincidencia exacta en ambos casos. El hallazgo real no es un bug sino una
simplificación conocida (usar la varianza propia de la variante ganadora
como sustituto de la varianza entre todas las variantes probadas) que no
pone en riesgo ningún veredicto `VALIDATED` de este laboratorio (no hay
ninguno), pero sí introduce ruido medible (ruido de doble dígito en
probabilidad de cruce) alrededor del umbral de rechazo 0.5 — relevante
concretamente para EXP-005, el experimento cuyo DSR vive más cerca de esa
línea. No se modifica ningún código ni ningún veredicto como resultado de
esta auditoría.
