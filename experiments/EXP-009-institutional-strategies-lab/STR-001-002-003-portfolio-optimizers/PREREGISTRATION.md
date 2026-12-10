# STR-001/002/003 — Optimizadores de portafolio (Markowitz, Monte Carlo, CVaR)

Sub-estudio de [EXP-009](../AUDITORIA.md). Las 3 estrategias comparten
universo, datos, mecánica de rebalanceo y comparación — solo cambia la
función objetivo del optimizador — así que se pre-registran juntas en
un solo documento, siguiendo el mismo patrón que la grilla conjunta de
EXP-008.

## Por qué estas 3 juntas

La auditoría (`AUDITORIA.md`) encontró que las 3 están en el mismo
punto: la MÉTRICA de riesgo ya existe en el repo para 2 de las 3
(`prl.portfolio_architecture.baseline.cvar_historico` para CVaR; el
bootstrap de bloques de `prl.growth_max.evaluation` para escenarios
Monte Carlo), pero **ningún optimizador de pesos de portafolio existe
en ningún repo** — ni para media-varianza, ni para CVaR, ni para Monte
Carlo multi-activo. Nada de esto está bloqueado por datos: se reusa el
universo de ETFs que EXP-002 ya descargó y validó.

## Universo (reusado de EXP-002, sin cambios)

Los 65 ETFs exactos de `prl.growth_max.exp002.UNIVERSO`
(`src/prl/growth_max/exp002.py:17-27`) — SPY, QQQ, IWM, DIA, EFA, EEM,
EWJ, los 9 sectores (XLK...XLB), 18 países/factor (EWG...VLUE), renta
fija (TLT, IEF, SHY, BIL, HYG, LQD, TIP, EMB, BNDX, MBB), materias
primas (GLD, SLV, USO, UNG, DBC, DBA), divisas (UUP, FXE...FXA) y bienes
raíces (VNQ, VNQI). Mismo motivo que EXP-002: ETFs/índices, no acciones
individuales (sin universo point-in-time de constituyentes disponible,
ver `AUDITORIA.md` sección de sesgo de supervivencia).

**Todos los 65 ya están descargados en `data/raw/` — verificado antes
de escribir esto (0 faltantes).** No se descarga nada nuevo.

## Ventana de datos (decisión declarada antes de correr nada)

El activo de inicio más tardío del universo es `QUAL` (2013-07-18); los
demás (incluidos `MTUM`, `VLUE`, `BNDX`) también empiezan en 2013. Se
fija **2013-07-18 como inicio común para los 65 a la vez** — a
diferencia de EXP-002 (que no asume un inicio común y deja entrar
activos a mitad de muestra), aquí se prefiere la versión simple: un
solo universo fijo de 65 activos simultáneamente desde el día 1, sin
lógica de entrada escalonada. Se declara la pérdida real: esto deja
fuera los ~20 años de historia más larga de `SPY`/sectores/países que
sí tienen desde los 90s/2000s — es una decisión de simplicidad, no un
intento de maximizar la muestra. Datos hasta `2026-11-12` (última fecha
ya descargada en `data/raw/`; no se vuelve a descargar).

Resultado: **~13.3 años** de historia común (2013-07 a 2026-11) — con
las ventanas de abajo (36m train / 6m test / 6m paso) da **~20 ventanas
OOS**, bastante más poder estadístico que los 5 de EXP-003/STR-007.

## Mecánica de portafolio (igual para los 3 optimizadores)

- **Long-only, sin apalancamiento**: pesos en `[0, peso_máximo]`,
  suman 1.0.
- **Restricción de concentración** (lo que pide STR-001
  explícitamente): `peso_máximo = 15%` por activo — fijado antes de
  ver resultados, no ajustado después. Con 65 activos, el equal-weight
  puro ya da 1.54% cada uno; 15% es generoso para dejar que el
  optimizador concentre donde la señal sea fuerte, sin permitir que un
  solo activo domine el portafolio.
- **Rebalanceo**: mensual, al cierre del último día hábil del mes. Los
  pesos del mes se recalculan usando SOLO datos hasta ese cierre (sin
  look-ahead) — tanto en el train de cada ventana walk-forward como,
  dentro del test, en cada rebalanceo mensual sucesivo dentro de la
  ventana (no se "congela" el peso del inicio del test: se re-optimiza
  cada mes con una ventana móvil de retornos, igual que haría un
  administrador real).
- **Ventana de estimación para retornos/covarianza**: 36 meses móviles
  de retornos diarios hacia atrás desde cada fecha de rebalanceo
  (dentro del walk-forward: en el primer rebalanceo del test, usa los
  36 meses de TRAIN; en los rebalanceos siguientes dentro del mismo
  test, la ventana de 36 meses avanza con la fecha, nunca mirando hacia
  el futuro).
- **Costos**: 0.05% de comisión + 0.05% de slippage por lado en cada
  rebalanceo, sobre el valor nocional que cambia de peso (no sobre el
  valor total del portafolio) — misma magnitud que el resto del
  proyecto (ADR 0011 de `algo_trading_platform`).
- **Retornos**: `adj_close` (retorno total, incluye dividendos) — a
  diferencia de STR-007, aquí SÍ importa: los ETFs de renta fija/REIT
  tienen yield relevante que `close` crudo no captura.

## Las 3 funciones objetivo

### STR-001 — Markowitz (media-varianza)

Cada rebalanceo: con la ventana móvil de 36m, calcula retornos
esperados (media histórica anualizada, simple, sin shrinkage —
declarado como limitación, no una elección "mejorada") y matriz de
covarianza (histórica, anualizada). Construye la **frontera eficiente**
completa (al menos 50 puntos de retorno objetivo entre el mínimo-
varianza y el máximo-retorno-activo-individual) y selecciona el
**portafolio de máximo Sharpe (tangency portfolio)** sobre esa
frontera, sujeto a `peso_máximo=15%` y long-only, como el portafolio
único a rebalancear cada mes (comparable 1 a 1 contra los otros 2
optimizadores y contra Equal Weight).

### STR-002 — Monte Carlo (estilo Fintual, escenarios sintéticos)

Reusa `prl.growth_max.evaluation.bootstrap_bloques_retornos` (bootstrap de
bloques móviles — YA genera "diferentes regímenes de mercado" al
muestrear bloques de distintos períodos históricos reales, sin
necesidad de inventar una simulación paramétrica nueva) para generar
**1,000 escenarios sintéticos** de 126 días (6 meses) de retornos
diarios de los 65 activos, a partir de la ventana móvil de 36m. Para
cada escenario, calcula el portafolio de mínima varianza (mismo
optimizador que Markowitz, pero sobre la covarianza DE ESE escenario,
no la histórica única) sujeto a las mismas restricciones. El **peso
final del mes es el promedio de los 1,000 pesos óptimos por escenario**
(no un solo punto, sino la política robusta a través de regímenes
simulados — esto es lo que distingue a STR-002 de STR-001: STR-001 usa
UNA estimación de covarianza, STR-002 usa 1,000 y promedia).
**Prueba de estabilidad**: se reporta la desviación estándar de cada
peso a través de los 1,000 escenarios (un peso con alta dispersión
entre escenarios es una señal menos confiable que uno estable).

### STR-003 — CVaR (Conditional Value at Risk)

Minimiza el CVaR histórico al 95% de confianza (promedio del 5% peor de
los retornos diarios simulados del portafolio en la ventana móvil de
36m) sujeto a un retorno esperado mínimo = el retorno del Equal Weight
en esa misma ventana (restricción de rendimiento, como pide el
programa: "minimizar pérdidas extremas sujeto a restricciones de
rendimiento"), `peso_máximo=15%` y long-only. Optimización numérica
(`scipy.optimize`, SLSQP o similar — no se usa una librería de
programación lineal nueva, es research a escala de este proyecto, no
un sistema de producción).

## Comparación (benchmarks fijados antes de correr nada)

- **Equal Weight** sobre los 65 activos (pide el programa
  explícitamente para STR-001; se usa como control de los 3).
- **SPY buy & hold**.
- **"Growth60"**: 60% equal-weight {SPY, EFA, EEM} + 40% equal-weight
  {TLT, IEF, LQD} — el benchmark de riesgo-moderado que EXP-002 ya
  definió (`PREREGISTRATION.md` línea 226), reusado tal cual, no
  reinventado.
- **Resultado ya publicado de EXP-002** (Growth50, REJECTED) como
  referencia de contexto — mismo universo, metodología de validación
  distinta (discovery/validation/locked-test vs. walk-forward aquí),
  así que la comparación es informativa, no una métrica más del
  criterio de éxito.

## Validación: walk-forward + DSR (reusa `prl.stats`, no reinventa)

~20 ventanas rolantes (36m train / 6m test / 6m paso) sobre los 13.3
años de historia común. Por cada optimizador, Sharpe/CAGR/MaxDD/Calmar
OOS por ventana (igual metodología de "capital fresco por ventana" que
corrigió STR-007) y promedio de las ~20. DSR con
`prl.stats.deflated_sharpe_ratio` — `n_trials=3` (los 3 optimizadores
son las únicas "pruebas" nuevas; Equal Weight/SPY/Growth60 son
benchmarks fijos, no cuentan como intentos).

## Criterio de éxito (fijado antes de correr nada)

Un optimizador "funciona" si, en el promedio de las ~20 ventanas OOS:

1. Calmar Ratio OOS promedio **estrictamente mayor** que Equal Weight, Y
2. **≥65% de las ventanas** (umbral más alto que STR-007 porque aquí
   hay ~20 ventanas en vez de 5 — con más ventanas, exigir solo "60%"
   sería más laxo en términos absolutos; 65% de 20 ≈ 13 ventanas) con
   Sharpe OOS > 0, Y
3. DSR (n_trials=3) > 0.80.

Si ninguno cumple las 3, el resultado es "ningún optimizador supera a
Equal Weight con evidencia suficiente en este universo y período" — un
resultado negativo válido, igual que STR-007.

## Qué NO cubre este estudio

- No usa acciones individuales (ver limitación de universo arriba).
- No es optimización multi-periodo con costos de transacción
  explícitamente en la función objetivo (los costos se aplican
  mecánicamente al rebalancear, no se minimizan dentro del
  optimizador).
- No decide nada sobre producción: estos 3 optimizadores son
  candidatos de investigación sobre un universo de ETFs, separados por
  completo de los 3 buckets de acciones individuales de
  `algo_trading_platform`.

## Corrección de diseño #1 (2026-12-10, antes de re-correr — ver `RESULTADOS.md` para el resultado original)

La corrida original (documentada en `RESULTADOS.md`) encontró que
Markowitz y Monte Carlo "cumplían" las 3 condiciones del criterio de
éxito mediante un artefacto: sin restricción de retorno mínimo, ambos
convergen a la solución de esquina de mínima varianza pura —
concentrando el tope de 15% en instrumentos cash-like/FX (SHY, BIL,
BNDX, UUP) con CAGR real de 1.78%-2.43%, contra 8.66% de Equal Weight.
El Calmar "ganaba" solo porque el denominador (drawdown) colapsaba más
que el numerador (retorno) — no porque la cartera fuera mejor. CVaR, el
único de los 3 que ya tenía una restricción de retorno mínimo (= Equal
Weight de la ventana), no sufrió este artefacto.

**Se corrige el diseño para que los 3 optimizadores sean comparables
bajo la misma restricción de retorno**, antes de volver a correr nada:

1. **Markowitz** deja de seleccionar el portafolio de máximo Sharpe
   (tangency, sin ancla de retorno) y pasa a seleccionar, **sobre la
   misma frontera eficiente ya construida**, el portafolio de **mínima
   varianza sujeto a retorno esperado ≥ retorno de Equal Weight en esa
   ventana** — exactamente la misma estructura de restricción que ya
   usa CVaR (objetivo distinto — varianza en vez de CVaR — pero misma
   restricción de rendimiento). Si ningún punto de la frontera alcanza
   ese retorno mínimo, se usa el portafolio de máximo retorno disponible
   en la frontera (documentado como caso borde, no silencioso).
2. **Monte Carlo** aplica la misma restricción **dentro de cada
   escenario**: en vez de mínima varianza pura por escenario, cada uno
   de los 1,000 escenarios optimiza mínima varianza sujeto al mismo
   retorno mínimo (Equal Weight de la ventana, no del escenario — para
   que los 1,000 escenarios compartan la misma ancla y sean
   promediables). El peso final sigue siendo el promedio de los pesos
   por escenario, y se reporta la misma prueba de estabilidad
   (desviación por activo) que antes.
3. **CVaR no cambia** — ya tenía esta restricción desde la corrida
   original.
4. **Monte Carlo corre con los 1,000 escenarios pre-registrados
   originalmente**, no los 50 de la corrida anterior — se vectoriza
   `pesos_minima_varianza_por_escenario` (resolver los 1,000 escenarios
   en paralelo en vez de uno por uno) para que sea viable en el tiempo
   de esta sesión. Esto es una corrección operativa (velocidad), no de
   metodología.

**Lo que NO cambia**: universo (65 ETFs), ventana 2013-07-18 a
2026-11-12, ~20 ventanas walk-forward, costos, rebalanceo mensual,
`peso_máximo=15%`, benchmarks, fórmula DSR (`n_trials=3`), y el
criterio de éxito de la sección anterior (Calmar > Equal Weight, ≥65%
ventanas con Sharpe>0, DSR>0.80) — se evalúa igual, solo que ahora los
3 optimizadores comparten la misma restricción de retorno y la
comparación de Calmar entre ellos es significativa.

**Compromiso explícito**: esta es la metodología final. Se corre una
sola vez con este diseño y se reporta el resultado que salga —
positivo, negativo o mixto — sin ajustar ningún parámetro después de
ver el resultado. Si ninguno cumple el criterio incluso con esta
corrección, es un resultado negativo válido y se documenta como tal,
igual que la corrida original.
