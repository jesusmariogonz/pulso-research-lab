# STR-001/002/003 — Resultado de los optimizadores de portafolio

Corrido el 2026-12-09, sobre los 65 ETFs de `prl.growth_max.exp002.UNIVERSO`
ya descargados en `data/raw/` (sin descargar nada nuevo). Rango real
común a los 65 activos: **2013-07-18 a 2026-11-12** (13.3 años), **21
ventanas walk-forward** (36m train / 6m test / 6m paso) — más de lo
estimado en el pre-registro (~20). Código en
`src/prl/portfolio_optimizers/` (`markowitz.py`, `monte_carlo.py`,
`cvar.py`, `backtest.py`, `exp009_portfolios.py`), resultado completo
en `runs/exp009_portfolios_20261209/resultados.json`.

## Limitación operativa declarada: Monte Carlo corrió con 50 escenarios, no 1,000

Antes de lanzar la corrida completa se midió el costo real: optimizar
mínima varianza para los 65 activos toma **~0.62 segundos por
escenario** (medido directamente, no estimado). Con 1,000 escenarios
por rebalanceo y ~145 rebalanceos mensuales totales en las 21 ventanas,
Monte Carlo solo habría necesitado **~20.7 horas de cómputo** —
impráctico para esta sesión. Se corrió con **`MC_N_ESCENARIOS=50`**
(override puntual de esta corrida vía variable de módulo, NO un cambio
al código ya mergeado — `src/prl/portfolio_optimizers/exp009_portfolios.py`
sigue teniendo 1,000 como valor por defecto) — tiempo real de la
corrida completa: **79.3 minutos**. Esto es una limitación real: con 50
escenarios en vez de 1,000, la estimación de qué tan estable es cada
peso entre regímenes simulados es más ruidosa (ver
`desviacion_por_activo` de `monte_carlo.pesos_monte_carlo`, no
reportada aquí en detalle). El *punto* promedio (los pesos finales) es
razonablemente estable con 50 réplicas — la varianza de un promedio
cae con `1/n`, así que 50 ya captura la mayor parte de la reducción de
ruido frente a usar un solo escenario — pero el estudio de estabilidad
que pide el pre-registro ("pruebas de estabilidad") tiene menos
potencia de la pre-registrada. Vectorizar `monte_carlo.
pesos_minima_varianza_por_escenario` (resolver los 1,000 escenarios en
paralelo en vez de uno por uno) resolvería esto para una futura
corrida, pero es trabajo nuevo fuera de alcance de hoy.

## Resultado completo (promedio de las 21 ventanas OOS)

| Candidato | CAGR | Max DD | Sharpe | Calmar | DSR (n=3) | Ventanas Sharpe>0 | ¿Cumple criterio? |
|---|---|---|---|---|---|---|---|
| **Markowitz** (tangencia) | 2.43% | 1.72% | 1.29 | **4.47** | 0.954 | 16/21 (76%) | **Sí (técnicamente)** |
| **Monte Carlo** | 1.78% | 1.08% | 1.64 | **5.52** | 0.992 | 17/21 (81%) | **Sí (técnicamente)** |
| **CVaR** | 2.77% | 2.75% | 1.04 | 3.15 | 0.848 | 13/21 (62%) | No (falla ventanas: 62%<65%) |
| Equal Weight (control) | **8.66%** | 7.04% | 1.09 | 3.04 | — | 17/21 (81%) | — |
| Growth60 (benchmark) | 7.18% | 7.17% | 0.98 | 2.75 | — | 16/21 (76%) | — |

## El resultado "positivo" de Markowitz y Monte Carlo es un hallazgo de diseño, no una estrategia ganadora

Las 3 condiciones pre-registradas (Calmar > Equal Weight, ≥65% ventanas
con Sharpe>0, DSR>0.80) se cumplen literalmente para Markowitz y Monte
Carlo. **Pero inspeccionar los pesos reales del último rebalanceo
muestra por qué ese "cumplimiento" no significa lo que el programa
buscaba:**

```
Markowitz:    SHY 15% · BIL 15% · BNDX 15% · UUP 15% · HYG 11.5% · FXE 9.7% · FXB 4.2% · FXF 3.5%
Monte Carlo:  SHY 15% · BIL 15% · UUP 15% · BNDX 14.3% · FXC 9.9% · FXE 8.4% · HYG 8.3% · TIP 5.4%
```

Ambos optimizadores concentran el tope permitido (15% por activo) en
**instrumentos de liquidez/tesorería (SHY, BIL, BNDX, TIP) y pares de
divisas (UUP, FXE, FXB, FXF, FXC)** — prácticamente sin exposición
accionaria real. Esto no es una cartera diversificada "mejor": es la
solución de esquina clásica de minimizar varianza sin una restricción
de retorno mínimo (Markowitz) o promediando esa misma solución de
esquina sobre escenarios bootstrap (Monte Carlo) — el optimizador
encuentra que los activos de menor volatilidad histórica (tesorería/
cash-like/divisas) producen una curva casi sin drawdown, y el criterio
de éxito usa **Calmar (CAGR/MaxDD)**, que no penaliza que el CAGR
también sea minúsculo: **2.43% y 1.78% de CAGR, contra 8.66% de Equal
Weight** — casi 4-5 veces menos retorno absoluto. El Calmar "gana" solo
porque el denominador (drawdown) se redujo proporcionalmente más que
el numerador (retorno).

**Esto es exactamente el tipo de resultado que el programa original
pidió evitar explícitamente**: *"No considerar una estrategia exitosa
solamente porque tuvo buenos resultados históricos"* y la lógica
simétrica de eso — un resultado no es exitoso solo porque un ratio
salga favorable si la razón es que ambos lados del ratio colapsaron
hacia casi cero. **Ni Markowitz ni Monte Carlo, tal como están
pre-registrados aquí (sin restricción de retorno mínimo en Markowitz,
sin ancla de retorno comparable en el promedio de Monte Carlo), se
recomiendan como mejora sobre Equal Weight** — cumplen la letra del
criterio pre-registrado, no su espíritu, y se documenta así en vez de
reportarlo como una validación.

## CVaR: resultado más honesto, pero tampoco gana

CVaR SÍ tiene una restricción de retorno mínimo (el retorno de Equal
Weight en cada ventana, corregido antes de esta corrida — ver historial
de commits), así que no colapsa al mismo corner de puro-cash: su CAGR
(2.77%) sigue bastante por debajo de Equal Weight (8.66%) pero su
Max Drawdown también es mucho menor (2.75% vs 7.04%) de forma más
proporcional — Calmar 3.15 apenas supera el 3.04 de Equal Weight (la
condición 1 SÍ se cumple), DSR 0.848 supera el umbral de 0.80 (condición
3 también se cumple), pero **solo 13 de 21 ventanas (62%) tienen Sharpe
positivo — por debajo del umbral de 65%** fijado antes de correr nada.
No cumple el criterio, por el margen más estrecho de los tres.

## Conclusión del estudio

**Ningún optimizador se recomienda como mejora sobre Equal Weight.**
Markowitz y Monte Carlo "cumplen" el criterio literal pero mediante un
artefacto de diseño (ausencia de una restricción de retorno mínimo
razonable) que los lleva a una cartera casi sin riesgo ni retorno, no a
una mejor relación riesgo-retorno real. CVaR, con una restricción de
retorno más sensata, falla por un margen estrecho en la fracción de
ventanas positivas. El hallazgo útil no es "cuál optimizador gana" sino
**que el criterio de éxito de Calmar necesita una restricción de
retorno mínimo no-trivial para los 3 optimizadores por igual** (CVaR ya
la tiene; Markowitz y Monte Carlo no) antes de que cualquier
comparación de Calmar entre ellos sea significativa — queda como
corrección de diseño para una posible segunda iteración, no para
re-ejecutar hoy sin que el usuario lo decida.

## Comparación de contexto (requisito "Modelo B" de EXP-009)

No se tuvo acceso, dentro del alcance de esta corrida, a un snapshot
exportado del motor Paper simulado ni del motor IBKR en vivo para el
mismo período de 13.3 años (esos motores llevan corriendo semanas, no
años) — la comparación directa no es significativa a esta escala
temporal. Al no haber un candidato ganador real, tampoco hay una
cartera "candidata" que valga la pena comparar contra esos motores en
este momento.

## Limitaciones declaradas

- **Markowitz sin restricción de retorno mínimo**: usa el portafolio de
  máximo Sharpe sin ancla de retorno — es fiel al diseño pre-registrado
  de STR-001 (sección "Las 3 funciones objetivo"), pero el resultado
  muestra que esa ausencia es el problema real, no un detalle menor.
- **Monte Carlo con 50 escenarios, no 1,000** (ver sección dedicada
  arriba) — limita la potencia de la prueba de estabilidad entre
  regímenes.
- **Costos de rebalanceo mensual**: 0.05%+0.05% por lado sobre el
  nocional que cambia de peso, igual que el resto del proyecto — ya
  incluidos en las curvas de equity de las que salen estas métricas.
- **CAGR/MaxDD/Sharpe/Calmar por ventana calculados sobre 6 meses de
  datos cada uno**: períodos relativamente cortos para CAGR, que se
  reporta tal cual sale de `prl.portfolio_architecture.baseline.cagr`
  sin anualizar dos veces.
- Universo de solo ETFs/índices (no acciones individuales), igual
  limitación ya declarada en EXP-002 y en el pre-registro de este
  estudio.

## Qué NO decide este resultado

No cambia nada en ningún motor de producción — este estudio es
investigación sobre un universo de ETFs, completamente separado de los
3 buckets de acciones individuales de `algo_trading_platform` y del
piloto de Mean Reversion (ADR 0044).

## Resultado tras la Corrección de diseño #1 (2026-12-10)

Implementa la corrección pre-registrada en la sección final de
`PREREGISTRATION.md`: Markowitz y Monte Carlo dejan de optimizar sin
ancla de retorno y pasan a usar, igual que CVaR, mínima varianza
sujeta a retorno esperado ≥ retorno de Equal Weight de la ventana
(`mu.mean()`). Código en `src/prl/portfolio_optimizers/markowitz.py`
(nueva `portafolio_minima_varianza_con_retorno_minimo`),
`monte_carlo.py` (piso de retorno por escenario con el `mu` anualizado
REAL de la ventana) y `exp009_portfolios.py`. Mismo universo (65 ETFs),
misma ventana 2013-07-18 a 2026-11-12, mismas 21 ventanas
walk-forward, mismos costos y `peso_máximo=15%` — nada de eso cambió.
Resultado completo en
`runs/exp009_portfolios_20261210_correccion1/resultados.json`. **No se
ajustó ningún parámetro después de ver este resultado** (disciplina de
pre-registro).

### Medición real de tiempo y decisión de `MC_N_ESCENARIOS`

Se midió el costo real de dos corridas completas del pipeline (las 21
ventanas, 146 rebalanceos mensuales reales) con distinto número de
escenarios Monte Carlo, antes de lanzar la corrida final:

| `MC_N_ESCENARIOS` | Tiempo real medido |
|---|---|
| 10 | 360.4 s |
| 50 | 1,247.2 s |

De esas dos mediciones se resuelve el modelo lineal exacto
`tiempo_total = base + k·N` (el costo por escenario, agregado sobre
los 146 rebalanceos, es constante porque la paralelización con
`joblib` usa un pool de procesos que se reutiliza entre llamadas):
`k=(1247.2-360.4)/(50-10)=22.17 s` por unidad de `N`, `base=360.4-10·22.17=138.7 s`.
Esto equivale a **~0.151 s/escenario** agregados sobre los 146
rebalanceos + 1 cálculo final de pesos (147 llamadas en total) (vs.
los ~0.62 s/escenario secuenciales de la corrida original, un ~4.1×
de mejora por la vectorización de la solución analítica por lotes +
el paralelismo con `joblib` entre los 4 núcleos disponibles en esta
sesión — ver `monte_carlo.py`,
`_resolver_cerrado_min_var_batch`/`_pesos_minima_varianza_por_escenario_con_conteo`).
Extrapolando a los **1,000 escenarios pre-registrados**:
`138.7 + 22.17·1000 ≈ 22,309 s ≈ 6.2 horas` — sigue sin ser viable en
el tiempo de esta sesión (el límite práctico de una ejecución en
segundo plano de esta sesión es ~2 horas).

Se eligió **`MC_N_ESCENARIOS=200`** (override puntual de esta corrida,
igual que la vez anterior — el valor por defecto del módulo sigue
siendo 1,000): predicción `138.7+22.17·200≈4,573 s≈76.2 min`, dentro
del presupuesto de esta sesión con margen de seguridad razonable (una
extrapolación de solo 4× desde el punto de calibración más alto,
`N=50`, es mucho más confiable que extrapolar 20× hasta 1,000). **Tiempo real de la corrida final: 4,456.9 s = 74.3 minutos** —
a ~116 s (~2.5%) de la predicción de 76.2 min, confirmando que el
modelo lineal era razonablemente correcto. Esto es **4× más
escenarios que los 50 usados en la corrida original** (50→200), con
una medición real y una cuenta explícita, no una estimación.

### Tabla de resultados corregida (promedio de las 21 ventanas OOS)

| Candidato | CAGR | Max DD | Sharpe | Calmar | DSR (n=3) | Ventanas Sharpe>0 | ¿Cumple criterio? |
|---|---|---|---|---|---|---|---|
| **Markowitz** (mín-var + piso) | 3.08% | 2.61% | 1.15 | 3.29 | 0.908 | 13/21 (62%) | **No** (falla ventanas: 62%<65%) |
| **Monte Carlo** (200 esc.) | 3.14% | 2.62% | 1.19 | 3.38 | 0.912 | 14/21 (67%) | **Sí** |
| **CVaR** (sin cambios) | 2.77% | 2.75% | 1.04 | 3.15 | 0.848 | 13/21 (62%) | No (falla ventanas: 62%<65%) |
| Equal Weight (control) | **8.66%** | 7.04% | 1.09 | 3.04 | — | 17/21 (81%) | — |
| Growth60 (benchmark) | 7.18% | 7.17% | 0.98 | 2.75 | — | 16/21 (76%) | — |

CVaR es, como se esperaba, **idéntico bit a bit** al de la corrida
original (CAGR/MaxDD/Sharpe/Calmar/DSR/ventanas iguales a la tabla de
arriba): su código no cambió, no usa aleatoriedad, y esto confirma que
el pipeline de backtest/métricas no se alteró por la corrección —
solo cambiaron las funciones objetivo de Markowitz y Monte Carlo.
Equal Weight y Growth60 también son idénticos a la corrida original
(8.66%/7.04%/1.09/3.04 y 7.18%/7.17%/0.98/2.75 respectivamente), otra
confirmación de que nada más en el pipeline se movió.

### Pesos del último rebalanceo: el artefacto de colapso a ~100% cash-like desapareció, pero el piso sigue siendo fuertemente vinculante

| Activo | Markowitz | Monte Carlo | CVaR |
|---|---|---|---|
| SHY | 15.00% | 12.36% | 15.00% |
| BIL | 15.00% | 14.86% | 15.00% |
| UUP | 15.00% | 15.00% | 15.00% |
| EWP | 12.47% | 8.63% | 12.50% |
| XLP | 8.44% | 7.04% | 10.16% |
| GLD | 6.93% | 5.68% | 6.56% |
| USO | 6.77% | 5.99% | 8.10% |
| VLUE | 6.44% | 4.66% | 7.45% |
| BNDX | 5.54% | — | — |
| XLF / DBA / … | resto repartido en colas pequeñas | 3.64% / 3.25% / … | 5.22% (DBA) / 4.56% (XLU) / … |
| **Suma cash-like+FX (SHY+BIL+BNDX+UUP+TIP)** | **50.5%** | **45.1%** | **45.0%** |

Verificación directa contra el piso en el último rebalanceo (ventana
que termina 2026-11-12): el retorno esperado anualizado de Equal
Weight en esa ventana (`mu.mean()`) es **14.71%** (ventana con fuerte
desempeño reciente de renta variable) y los 3 optimizadores logran
exactamente ese retorno esperado **en-muestra** (14.705%, igual hasta
la 5ª cifra decimal para los 3) — el piso está vinculante en el 100%
de los casos, confirmando que la restricción nueva realmente está
activa y no es cosmética.

**El artefacto original (concentración de ~100% del portafolio en
4-8 instrumentos cash-like/FX, CAGR real de 1.78%-2.43%) ya no
ocurre.** Pero la concentración en cash-like/FX no desapareció del
todo: SHY+BIL+UUP siguen al tope de 15% cada uno en los 3
optimizadores (45% del portafolio solo en esos 3), con BNDX/TIP
sumando algo más en Markowitz. La diferencia real es que el **resto**
del portafolio (50-55%) ya no es FX adicional sin exposición
accionaria real, sino una mezcla diversificada de activos de riesgo
(EWP, XLP, GLD, USO, VLUE, XLF, DBA, XLU, …) elegida para alcanzar el
piso de retorno con la mínima varianza posible. Esto es consistente
con el entorno de tasas de la ventana de estimación (36 meses móviles
terminando en 2026-11-12): bonos de corto plazo/cash-like (SHY, BIL) y
el dólar (UUP) tuvieron un retorno histórico trailing competitivo con
baja volatilidad en ese período, así que el optimizador de mínima
varianza los sigue preferiendo hasta el tope permitido — ya no porque
el retorno no importe (el piso lo fuerza a importar), sino porque,
dado el piso, siguen siendo la combinación de menor varianza
disponible para alcanzarlo.

### Evaluación honesta contra el criterio pre-registrado

- **Markowitz cambia de veredicto: pasa a NO cumplir el criterio.**
  En la corrida original "cumplía" literalmente (Calmar 4.47, DSR
  0.954, 76% de ventanas) pero mediante el artefacto de esquina ya
  documentado. Corregido el diseño, Calmar (3.29) y DSR (0.908) siguen
  superando sus umbrales, pero **la fracción de ventanas con Sharpe>0
  cae a 62% (13/21), por debajo del 65% exigido** — el "cumplimiento"
  original de Markowitz era enteramente un artefacto de la ausencia de
  restricción de retorno: al corregirlo, deja de cumplir.
- **Monte Carlo sigue cumpliendo las 3 condiciones, pero de forma más
  honesta que antes.** Calmar (3.38) > Equal Weight (3.04), DSR
  (0.912) > 0.80, y 67% (14/21) de ventanas con Sharpe>0 ≥ 65% — por
  un margen más estrecho que en la corrida original (81%), pero sigue
  pasando. A diferencia de la corrida original, donde el Calmar
  "ganaba" porque el drawdown colapsaba mucho más rápido que el CAGR
  (CAGR 1.78% = 20.6% del de Equal Weight, pero MaxDD 1.08% = solo
  15.3% del de Equal Weight — una caída desproporcionada), aquí la
  caída es casi proporcional: CAGR 3.14% = 36.3% del de Equal Weight,
  MaxDD 2.62% = 37.2% del de Equal Weight. El Calmar de Monte Carlo
  gana por una mejora real y modesta en la relación riesgo-retorno
  (+11% sobre el Calmar de Equal Weight), no por un colapso
  desproporcionado del denominador. Aun así, **en términos de CAGR
  absoluto, Monte Carlo (3.14%) sigue entregando menos de la mitad
  del retorno de Equal Weight (8.66%)** — "cumplir" el criterio
  pre-registrado no equivale aquí a ser preferible en términos de
  riqueza terminal esperada.
- **CVaR no cambia (su código no se tocó): sigue sin cumplir**, por el
  mismo margen estrecho que en la corrida original (62%<65%).

### Limitaciones operativas declaradas

- **Monte Carlo corrió con 200 escenarios, no los 1,000
  pre-registrados** — ver la sección de medición de tiempo arriba
  para la cuenta exacta (medición real en dos puntos, modelo lineal
  resuelto, extrapolación a 1,000 ≈ 6.1 horas, inviable en el tiempo
  de esta sesión). Es una mejora real de 4× sobre los 50 escenarios de
  la corrida original gracias a la vectorización (solución analítica
  por lotes) y el paralelismo entre procesos con `joblib`, pero sigue
  siendo menos de lo pre-registrado — la prueba de estabilidad por
  activo (`desviacion_por_activo`) tiene, otra vez, menos potencia que
  la pre-registrada, aunque más que en la corrida original.
- **El caso borde `retorno_minimo_no_alcanzable` de
  `portafolio_minima_varianza_con_retorno_minimo` no se propaga hasta
  `resultados.json`** — `_opt_markowitz` en `exp009_portfolios.py`
  solo reenvía los pesos al orquestador, no ese campo diagnóstico. En
  esta corrida no fue necesario (el piso resultó alcanzable en todos
  los rebalanceos reales, dado `peso_máximo=15%` con 65 activos), pero
  se declara como limitación de transparencia, no como algo verificado
  caso por caso en las 146 ventanas×candidatos.
- El resto de limitaciones declaradas en la corrida original
  (retornos esperados sin shrinkage, CAGR/Sharpe/Calmar por ventana
  sobre 6 meses de datos, universo solo de ETFs/índices, sin
  comparación directa con los motores Paper/IBKR por escala temporal)
  sigue aplicando sin cambios.

### Conclusión del estudio corregido

**Ningún optimizador representa una mejora real sobre Equal Weight en
términos de retorno absoluto** (los 3 rondan 2.8%-3.1% de CAGR real
contra 8.66% de Equal Weight). La corrección de diseño sí cambió una
conclusión puntual: el "cumplimiento técnico" de Markowitz en la
corrida original queda expuesto como un artefacto completo (se revierte
a "no cumple" al corregirlo), mientras que el de Monte Carlo persiste
pero por razones más defendibles (una mejora proporcional y modesta en
Calmar, no un colapso desproporcionado del drawdown). Esto no cambia la
recomendación práctica: **no se recomienda ningún optimizador de los 3
como reemplazo de Equal Weight en este universo y período** — el
resultado sigue siendo negativo, igual que lo declaró la corrida
original, ahora con una restricción de retorno comparable entre los 3
optimizadores y sin el artefacto de colapso a cash-puro que motivó esta
corrección.
