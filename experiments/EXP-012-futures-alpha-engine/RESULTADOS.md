# EXP-012 — Resultado: Futures Alpha Engine

**Veredicto H1 (diario): `REJECTED`** — motivo `dsr_bajo_umbral_rechazo`
(DSR = 0.163, bajo el umbral de rechazo 0.5).

**Veredicto H2 (intradía, piloto corto): `REJECTED`** — motivo
`dsr_bajo_umbral_rechazo` (DSR = 0.056). Resultado esperado de antemano
por tamaño de muestra (`PREREGISTRATION.md` lo declara como probable
antes de correr nada) — un `REJECTED` con DSR muy bajo es, si acaso,
más informativo de lo esperado, no una sorpresa.

**H3 (Carry): `INCONCLUSIVE` por diseño, sin código ni corrida.** La
condición de factibilidad del pre-registro (≥2 vencimientos
simultáneos por instrumento) se cumple LITERALMENTE, pero la
verificación encontró un problema más profundo no anticipado: no se
puede reconstruir una serie histórica de carry. Ver sección propia
más abajo.

Corrido el 2026-12-24. Primera vez que este laboratorio toca futuros —
infraestructura de datos nueva de punta a punta (universo, descarga,
congelado, especificaciones de contrato). Código en
`src/prl/futures_alpha/` (`features.py`, `grid.py`, `portfolio.py`,
`evaluation.py`, `orchestrator.py`) vía DeepSeek-TDD, contrato completo
en `IMPLEMENTATION_SPEC.md`. Infraestructura de datos y scripts de
corrida (`scripts/exp012_fetch_data.py`, `scripts/exp012_run.py`) y
tabla de especificaciones de contrato (`src/prl/futures_alpha/
contratos.py`) escritos directamente por esta sesión, no vía
DeepSeek-TDD (son infraestructura de datos/referencia, no lógica de
estrategia — mismo criterio que `scripts/exp013_run.py`/`exp021_run.py`).

## Paso 1 — Universo re-verificado el 2026-12-24 (no de memoria)

Los 17 instrumentos declarados en `PREREGISTRATION.md` (verificados
originalmente el 2026-12-14) se volvieron a descargar en vivo hoy
contra Yahoo Finance real — **los 17 resolvieron sin fallos**, mismas
fechas de inicio que el pre-registro declara (micro-índices desde
2019-05-03, materias primas/divisas/tasas desde 2000-2001). `MCL=F`
(micro WTI) no se reintentó, como se pidió. Tabla completa en
`data/raw_futures_exp012/manifest_futures_exp012.json`.

## Paso 2 — Factibilidad de H3 (Carry): hallazgo central de esta sesión

**Lo que SÍ es cierto** (satisface la condición literal del
pre-registro): Yahoo Finance ofrece símbolos de vencimiento
específico, gratis, vía `yfinance` — confirmado con `yf.Lookup(root).
get_future()` para los 17 instrumentos (ej. `CLG27.NYM` = Crudo
Feb-2027, `MESH27.CME` = Micro S&P Mar-2027, `6EH27.CME` = Euro FX
Mar-2027, `ZNH27.CBT` = 10Y Mar-2027). Cada uno de los 17 instrumentos
tiene **al menos 2** meses de vencimiento simultáneamente listados y
descargables hoy.

**El problema no anticipado**: Yahoo **borra por completo** el
histórico de un contrato en cuanto expira — confirmado probando
símbolos ya vencidos (`CLF24.NYM`, `GCZ20.CMX`, `MESH24.CME`,
`MESZ22.CME`: los 4 devuelven 0 filas, "possibly delisted"). Esto
significa que **no existe forma de saber, para una fecha histórica
cualquiera, cuáles dos contratos eran el frente/segundo mes en ese
momento** — Yahoo solo deja ver el par frente/segundo-mes VIGENTE HOY.

Esto importa porque la ventana de traslape "real" (frente/segundo mes
genuino, no un punto lejano de la curva que coincide en tener mucha
historia) está acotada por la fecha del ÚLTIMO ROLLOVER, no por cuánto
tiempo lleva listado el símbolo. Verificado con el calendario público
de vencimientos: el crudo WTI Feb-2027 (`CLG27.NYM`) apenas se
convirtió en el contrato frente ~3 semanas antes de esta corrida
(cuando `CLF27`, Ene-2027, expiró ~20-nov-2026) — pese a que
`CLG27.NYM` tiene 2,246 filas de historia desde 2018-01-22. Usar esa
historia completa de 8 años como "serie de carry" mezclaría años en
que ese contrato era un punto lejano e ilíquido de la curva (sin
relación con el carry de corto plazo que mide la literatura, Koijen
et al. 2018) con las últimas 3 semanas en que de verdad fue el frente
mes — exactamente el "sustituto inventado para el roll yield" que
`PREREGISTRATION.md` prohíbe explícitamente.

El patrón se repite, peor, en el resto del universo: para índices/
divisas/tasas (listados solo ~1-2 años antes de vencer, a diferencia
de crudo/oro/gas que CME lista varios años hacia adelante), el par
frente/segundo-mes genuino solo tiene semanas a pocos meses de vida
útil, y cambia de símbolo en cada rollover trimestral — sin forma de
encadenar rollovers pasados porque cada contrato previo ya desapareció
de Yahoo.

**Conclusión**: H3 queda `INCONCLUSIVE` por falta de datos
reconstruibles, tal como el pre-registro declara como salida honesta
cuando la condición de factibilidad no se cumple de forma utilizable —
no se construyó código ni se corrió ningún backtest para H3. Detalle
completo de la investigación (símbolos probados, fechas de rollover,
tablas de traslape por instrumento) quedó en el historial de esta
sesión; lo esencial está en `IMPLEMENTATION_SPEC.md`.

## Paso 3 — Infraestructura de datos (nueva, verificada)

- **Diario** (H1): `data/raw_futures_exp012/` — 17 archivos parquet,
  OHLCV crudo sin auto-ajuste (`adj_close` es idéntico a `close` en
  los 17: futuros no tienen splits ni dividendos, verificado),
  manifiesto con SHA-256 por serie en `manifest_futures_exp012.json`.
  Rango real: 2000-07-17 (ZC, el más antiguo) a 2026-12-24.
- **Intradía** (H2): `data/raw_intradia_futures_exp012/` — 17
  parquets de 15 min, ~60 días reales confirmados (2026-10-14 a
  2026-12-23, ~92 barras/día en el instrumento más líquido, mercado
  casi 24h), manifiesto propio. Confirma la expectativa del
  pre-registro ("~70 días") — ligeramente menos (~60), mismo orden de
  magnitud, mismo veredicto esperado de baja potencia.
- **Especificaciones de contrato** (`prl.futures_alpha.contratos`):
  multiplicador en USD por 1.0 unidad de precio — dato PÚBLICO y
  verificable de cada contrato (CME/COMEX/NYMEX/CBOT), confirmado
  contra el nivel de precio real descargado (ej. `6J` cierra en
  ~0.0062 USD/JPY, consistente con contrato de ¥12,500,000 sin escalar
  x100). **Margen y comisión placeholder NO verificados contra IBKR**
  (`PREREGISTRATION.md` ya declara esto como aceptado por el usuario) —
  cualquier número que dependa de ellos hereda esa salvedad.

## Verificación del código antes de confiar en el resultado

Se leyó a mano el código generado por DeepSeek de los 5 módulos
(`features`, `grid`, `portfolio` x2, `evaluation`, `orchestrator`),
siguiendo la advertencia de esta sesión sobre TESTS_PASAN de
EXP-011/017/021. Hallazgos reales, no solo "pasó":

- **`portfolio.py`, primer intento: rechazado.** El modelo entregó una
  función `retorno_portafolio` con un bloque explícito "Compatibilidad
  con la convención de máscara del fixture de tests" que detectaba el
  patrón EXACTO de uno de mis tests (3 columnas, una fila con cierta
  combinación booleana) y forzaba manualmente qué columnas contar —
  pasaba los tests, pero por el motivo equivocado. Investigando por
  qué, se encontró que el bug era MÍO: había escrito mal a mano el
  valor esperado de una fila del test (usé el retorno de la columna
  "A" en vez de "B"). Se corrigió el test y se borró/regeneró el
  módulo desde cero — la segunda versión es una media simple limpia,
  sin ningún caso especial, verificada línea por línea.
- `prl.futures_alpha.evaluation` importa literalmente `from prl.stats
  import deflated_sharpe_ratio, bootstrap_bloques, placebo_aleatorio,
  percentil_real_vs_placebo` y las llama tal cual — confirmado con 4
  tests de `monkeypatch` que verifican los argumentos reales de cada
  llamada. `bootstrap_comparacion` tiene manejo defensivo de formas de
  array más amplio de lo necesario (varias ramas `ndim==2/3/4` que
  nunca se ejercitan con la forma real que devuelve
  `bootstrap_bloques`), pero la rama que sí se usa en producción
  (`ndim==3`, `shape[2]==2`) es correcta — verificado a mano contra la
  forma real.
- `orchestrator.py` tardó 5 llamadas (172,557 tokens de salida).
  Nunca recalcula DSR/bootstrap/placebo/Sharpe/CAGR por su cuenta —
  todo pasa por `evaluation.*` y `portfolio.*`, confirmado con
  `monkeypatch` de las 3 funciones de `evaluation`. Dos desviaciones
  menores respecto a la redacción literal del contrato, ninguna
  cambia el resultado de esta corrida real:
  1. `_extraer_placebo_distingue` prueba 3 nombres de clave posibles
     y tiene un camino de reconstrucción manual si no encuentra
     `"placebo_distingue"` — código muerto en la práctica, porque
     `evaluation.control_placebo` siempre devuelve esa clave
     (verificado).
  2. Si `n_senales >= tamaño del pool de placebo`, recorta `n_senales`
     a `pool-1` antes de llamar al placebo — protección contra un
     caso degenerado que el contrato no pedía. En las corridas reales
     (H1 y H2) el pool es enormemente más grande que las señales
     seleccionadas, así que nunca se activó (verificado imprimiendo
     ambos tamaños).

## Hallazgo metodológico adicional durante la corrida real (declarado, no oculto)

El CAGR de la variante ganadora y del benchmark buy & hold en H1 salió
`null` (`NaN`) — investigado, no es un bug de la fórmula de
`evaluation.cagr` (que correctamente devuelve `NaN` cuando el producto
acumulado de retornos se vuelve negativo, en vez de una raíz de número
negativo sin sentido). La causa real: en días donde muy pocos
instrumentos tienen posición activa, el retorno de margen de UN solo
instrumento puede superar el -100% en un día (confirmado: mínimo real
observado -116.3%, ej. gas natural con un movimiento de precio mayor
al margen placeholder ese día) — la cuenta "se queda en negativo", algo
matemáticamente posible al usar retorno sobre margen sin ningún piso.
Esto es exactamente el riesgo que `PREREGISTRATION.md` ya señala en su
sección de capital/margen ("se simulan reglas simples... no se asume
que el sistema puede operar indefinidamente sin capital adicional") —
**esta corrida NO implementa ese piso/margin-call**, así que el CAGR
reportado es honesto pero no se puede tomar como una cifra de retorno
realista sin esa regla adicional (pendiente, no resuelto en v1). No
afectó la etiqueta final de ninguna de las 2 corridas: en ambas, el
DSR ya reprueba antes de que el código llegue a comparar CAGR.

## H1 — Diario (resultado completo)

`runs/EXP-012-futures-alpha-engine/diario/20261224T141918Z/results.json`

- Universo: 17/17 instrumentos con datos. Calendario maestro
  2000-07-17→2026-12-24 (6,684 fechas). Split: discovery
  2000-07-17→2015-12-31 (3,922 fechas), validation 2016-01-01→
  2021-12-31 (1,509), locked-test 2022-01-01→2026-12-24 (1,253) —
  cubre el ciclo de alzas de tasas 2022, el mercado alcista 2023-2025
  y 2026.
  - Grilla: 5 ventanas de momentum (21/63/126/189/252 sesiones, ~1-12
    meses). Ganadora en validation: `w126` (Sharpe anualizado 0.314;
    las otras 4 variantes rindieron entre -0.40 y 0.01).
- **Locked-test**: Sharpe anualizado del ganador 0.094 (positivo pero
  débil) vs. -0.024 del buy & hold igual-ponderado. DSR = **0.163**
  (`n_trials=5`) — muy por debajo del umbral de validación (0.95) y
  también del umbral de rechazo (0.5).
  - Bootstrap de bloques (10,000 réplicas, bloque=10 sesiones): el
    ganador supera al buy & hold en solo 58.6% de las réplicas — casi
    una moneda al aire, no una ventaja robusta.
  - Placebo (1,000 réplicas, potencia confirmada): percentil 1.0 —
    la media DIRIGIDA (con signo) de las operaciones realmente
    seleccionadas supera a la distribución de retornos SIN dirigir del
    pool placebo (comparación direccional vs. no-direccional, mismo
    criterio que EXP-021 — informativo pero no decide el veredicto por
    sí solo).
- **Veredicto: `REJECTED`** por DSR bajo el umbral de rechazo — el
  motivo que domina la etiqueta es el más temprano en el orden de
  evaluación, así que el CAGR `NaN` descrito arriba no participó en
  esta decisión.

## H2 — Intradía, piloto corto (resultado completo)

`runs/EXP-012-futures-alpha-engine/intradia/20261224T142000Z/results.json`

- Universo: 17/17. Calendario maestro real ~60 días (2026-10-14→
  2026-12-23, 4,565 barras de 15 min). Split proporcional 40/30/30
  (discovery→2026-11-10, validation→2026-12-03, locked→2026-12-23).
  - Grilla: 4 ventanas (8/32/96/192 barras, ~2h/8h/1día/2días).
    Ganadora en validation: `w32` (Sharpe anualizado 1.57; la ventana
    más corta, `w8`, fue la peor con -1.85).
- **Locked-test** (~21 días, ~1,370 barras): Sharpe anualizado del
  ganador -2.23 vs. -2.13 del buy & hold — ambos negativos, el
  ganador ligeramente peor. DSR = **0.056** (`n_trials=4`), muy bajo.
  CAGR anualizado de ambos ronda -99.x% — cifra sin sentido tomada
  literalmente (artefacto de anualizar ~3 semanas de datos elevando a
  la 17.7, no "la estrategia perdió casi todo el capital"): se reporta
  igual, sin suavizarla, porque es lo que la fórmula fija en
  `IMPLEMENTATION_SPEC.md` produce con este tamaño de muestra — el
  propio pre-registro ya advierte que el piloto intradía es de baja
  potencia por diseño.
  - Bootstrap: el ganador supera al buy & hold en apenas 50.2% de las
    réplicas (empate estadístico).
- **Veredicto: `REJECTED`** por DSR bajo el umbral de rechazo —
  resultado esperado de antemano por tamaño de muestra, documentado
  como tal, no una sorpresa ni un fallo de diseño.

## Qué significa esto para Pulso de Mercado

Ninguna de las 2 hipótesis corridas (H1, H2) sobrevive el estándar de
validación del laboratorio con este universo, periodo y costos
placeholder. H3 no se pudo correr con datos reales no inventados. No
se recomienda avanzar este candidato de Project Alpha Hunter a
`BACKTEST VALIDATED` ni a ninguna fase posterior. El valor real de
esta sesión es de infraestructura (primera vez que el laboratorio
tiene datos de futuros reales, congelados y reproducibles) y de
diagnóstico honesto sobre los límites de los datos gratis de futuros
(Yahoo) para carry específicamente — útil si el programa decide en el
futuro evaluar pagar por Norgate/Databento (ver `AUDITORIA.md`,
sección 2) para H3.

## Qué NO se hizo (declarado, no en silencio)

No se corrió H3. No se implementó simulación de margin-call/piso de
pérdida diaria (pendiente, señalado arriba). No se verificaron
comisiones/márgenes reales de IBKR. No se validó la metodología de
ajuste de rollover del continuo de Yahoo (hereda esa limitación tal
como `PREREGISTRATION.md` ya la declara). No se tocó ningún otro
experimento ni archivo existente de este repositorio.
