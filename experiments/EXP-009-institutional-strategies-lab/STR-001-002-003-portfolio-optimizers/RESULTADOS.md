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
