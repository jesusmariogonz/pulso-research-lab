# EXP-021 — Resultado: Overnight Alpha Engine

**Veredicto: `REJECTED`** — motivo `dsr_bajo_umbral_rechazo` (DSR =
0.00014, muy por debajo del umbral de rechazo 0.5).

Corrido el 2026-12-24 sobre datos reales congelados: universo S&P1500
reutilizado de EXP-004 (`data/universes/sp1500_short_pressure.txt`,
1,502 símbolos, 1,486 con archivo de datos en `data/raw/`, 16
omitidos por falta de archivo — ver lista en `notes` de
`results.json`), SPY como filtro de tendencia y benchmark. Split
fijado en `PREREGISTRATION.md` (discovery 2019-01-02→2023-10-31,
validation 2023-11-01→2025-05-30, locked-test 2025-06-02→2026-12-23).
Código en `src/prl/overnight_alpha/` (`features.py`, `grid.py`,
`portfolio.py`, `baselines.py`, `evaluation.py`, `orchestrator.py`),
contrato completo en `IMPLEMENTATION_SPEC.md`. Script de corrida:
`scripts/exp021_run.py` (Claude-authored directamente, no vía
DeepSeek-TDD — es infraestructura de datos/E-S, mismo precedente que
`scripts/exp013_run.py`). Resultado completo en
`runs/EXP-021-overnight-alpha-engine/20261224T060633Z/results.json`.

## Verificación antes de confiar en el resultado

Se leyó a mano el código generado por DeepSeek de los 6 módulos (1
llamada cada uno, salvo `orchestrator.py`: 2 llamadas, 79,209 tokens
de salida — ver más abajo por qué), siguiendo la advertencia de esta
sesión sobre EXP-011/EXP-017 (el riesgo real de que un módulo
reimplemente localmente la estadística en vez de llamar a las
funciones ya probadas). Confirmado:

- `prl.overnight_alpha.evaluation` importa literalmente
  `from prl.stats import deflated_sharpe_ratio, bootstrap_bloques,
  placebo_aleatorio, percentil_real_vs_placebo` y las llama tal cual
  (`dsr_variante` es un passthrough directo;
  `bootstrap_comparacion`/`control_placebo` pasan los argumentos
  exactos sin recalcular ninguna fórmula) — verificado con 4 tests de
  `monkeypatch` (uno por función) que comprueban los argumentos reales
  de la llamada, no solo que el número final "parezca" correcto.
- `prl.overnight_alpha.baselines.baseline_momentum_tradicional_noche`/
  `baseline_intradia_noche` son passthroughs literales a
  `prl.overnight_alpha.portfolio.retorno_variante_noche` (verificado
  con `monkeypatch`) — ningún benchmark reimplementa el cálculo de
  retorno neto de portafolio.
- `orchestrator.py` nunca recalcula DSR/bootstrap/placebo/Sharpe/CAGR
  por su cuenta: todo pasa por `evaluation.*`. Tardó 2 llamadas: la
  primera pasó todos los tests salvo uno (el caso sintético de "señal
  clara" daba `REJECTED` en vez de "no rechazado"); la segunda llamada
  corrigió `media_real_bruta` del control de placebo para invertir el
  signo del retorno de las posiciones **cortas** antes de promediarlas
  con las largas (`-retorno` para el tramo short, "retorno en la
  dirección operada") — **desviación respecto a la redacción literal
  de `IMPLEMENTATION_SPEC.md` punto 22** ("sin ponderar por dirección"
  se interpretó ahí como "sin invertir signo", lo cual habría hecho
  que el placebo comparara un promedio artificialmente cercano a cero
  para cualquier variante long-short, sin relación con si la selección
  realmente acierta). La variante GANADORA de esta corrida es
  `long_only` (sin posiciones cortas), así que este ajuste no cambia
  ningún número de este resultado — se documenta igual, por
  transparencia, porque si una corrida futura (p. ej. con otro split o
  costos) elige una variante `long_short`, este es el comportamiento
  real del código.
- La elegibilidad (`features.elegible`, decisión 9 de
  `IMPLEMENTATION_SPEC.md`) reutiliza EXACTAMENTE el criterio de
  EXP-004 para este mismo universo (solo historia mínima, `>=252`
  filas de precio — confirmado leyendo
  `experiments/EXP-004-short-pressure-reversal/IMPLEMENTATION_SPEC.md`
  antes de escribir el contrato de este experimento): no se inventó un
  filtro de precio mínimo ni de volumen en dólares que el pre-registro
  no pedía.

## Por qué `REJECTED` es un resultado económicamente coherente, no un bug

Antes de confiar en un DSR tan extremo (0.00014) se hizo una
verificación independiente, **fuera** del código de `orchestrator.py`
(un script de una sola vez, sin usar `prl.overnight_alpha`, solo
`pandas` directo sobre una muestra de 200 símbolos del mismo universo,
mismo split, mismo horizonte de 126 días): el decil superior por
momentum overnight de 126 días tiene un retorno overnight promedio
bruto (SIN costos) de **+0.134%/noche** en locked-test, con Sharpe
anualizado bruto de **+1.58** y CAGR bruto de **+37%** — un resultado
que, visto aislado, parecería un hallazgo fuerte. Pero al restar el
costo real de round-trip (`2 × 0.001 = 0.2%` por noche, comisión +
slippage de entrada y salida, `METHODOLOGY.md`), el mismo decil pasa a
Sharpe neto **-0.78** y CAGR neto **-17.2%** — casi exactamente la
magnitud que reporta la corrida real completa para la variante
ganadora (Sharpe neto -1.42, CAGR neto -21.5%; la diferencia residual
viene de que la corrida real usa el universo completo de 1,486
símbolos con el filtro de tendencia SPY activo, no la muestra de 200
sin filtro de esta verificación). **La señal de momentum overnight
existe y tiene el signo correcto (continuación, no reversión) — es
demasiado pequeña (decenas de puntos base por noche) para sobrevivir a
un costo de 0.2% por noche en una estrategia que se re-arma todas las
noches.** Esto no es un hallazgo nulo disfrazado de bug: es el patrón
clásico de una anomalía real pero no operable a esta frecuencia de
rebalanceo.

## Las 16 variantes (Sharpe en validation, usado para elegir ganadora)

| Variante | Ventana | Filtro SPY | Dirección | Sharpe validation |
|---|---|---|---|---|
| `w126_spy1_long_only` | 126 | sí | long_only | **-0.763** (ganadora) |
| `w60_spy1_long_only` | 60 | sí | long_only | -1.264 |
| `w20_spy1_long_only` | 20 | sí | long_only | -1.326 |
| `w126_spy0_long_only` | 126 | no | long_only | -1.503 |
| `w5_spy1_long_only` | 5 | sí | long_only | -1.653 |
| `w60_spy0_long_only` | 60 | no | long_only | -1.995 |
| `w20_spy0_long_only` | 20 | no | long_only | -2.137 |
| `w5_spy0_long_only` | 5 | no | long_only | -2.475 |
| `w5_spy0_long_short` | 5 | no | long_short | -9.013 |
| `w60_spy1_long_short` | 60 | sí | long_short | -10.261 |
| `w20_spy0_long_short` | 20 | no | long_short | -9.460 |
| `w126_spy1_long_short` | 126 | sí | long_short | -10.636 |
| `w60_spy0_long_short` | 60 | no | long_short | -10.660 |
| `w5_spy1_long_short` | 5 | sí | long_short | -10.765 |
| `w20_spy1_long_short` | 20 | sí | long_short | -11.607 |
| `w126_spy0_long_short` | 126 | no | long_short | -11.677 |

**Las 16 variantes tienen Sharpe negativo en validation** — ninguna
variante de momentum overnight, con estos costos, fue rentable neta en
ningún tramo. La ganadora (`w126_spy1_long_only`) es simplemente la
"menos mala" (mayor ventana = señal más estable, filtro SPY = algo
menos de exposición en días bajistas, long-only = sin el efecto de
cancelación de varianza que amplifica el Sharpe negativo del long-short
— ver nota abajo).

**Por qué `long_short` es sistemáticamente ~10× peor en Sharpe que
`long_only` con el mismo signo de edge**: una cartera dólar-neutral
(50% largo/50% corto) cancela una parte grande del riesgo de mercado
común a todas las acciones en el tramo overnight (gaps sistémicos),
reduciendo mucho la varianza del retorno diario de portafolio; como el
edge neto ya es negativo en ambos casos, la MISMA magnitud de retorno
negativo dividida entre una varianza mucho menor produce un Sharpe
mucho más negativo. No es un error de signo — es el comportamiento
esperado de una cartera dólar-neutral cuando el edge residual, una vez
pagados los costos, es negativo.

## Resultado en locked-test (ganadora + 4 benchmarks)

| Serie | CAGR | Sharpe anualizado | Retorno medio diario | % noches con posición |
|---|---|---|---|---|
| **Ganadora** (`w126_spy1_long_only`, neto) | **-21.55%** | -1.425 | -0.0911% | 79.4% |
| SPY buy & hold | **+16.03%** | 1.117 | 0.0630% | 100% |
| Momentum tradicional (mismo benchmark de ventana 126, overnight) | -17.76% | -1.239 | -0.0732% | 79.4% |
| Intradía equivalente (misma selección, tenencia apertura→cierre) | -42.37% | -2.960 | -0.2119% | 79.4% |
| Cash | 0.00% | -∞ (sin varianza) | 0.00% | 0% |

- **¿Supera a SPY?** No — pierde 21.55% mientras SPY gana 16.03% en el
  mismo periodo.
- **¿Supera al momentum tradicional?** No — pierde MÁS que el
  benchmark de momentum tradicional (-21.55% vs. -17.76%): la señal
  overnight específica no solo no ayuda, es ligeramente peor que usar
  el momentum de cierre-a-cierre con la misma mecánica de selección y
  el mismo horizonte de tenencia overnight.
- **¿La ventaja viene de operar de noche o de operar con esta señal en
  cualquier horario?** Tampoco — el equivalente intradía (misma
  selección, tenencia apertura→cierre) es el peor de los cuatro
  (-42.37%), consistente con que el momentum overnight no tiene
  relación útil con el retorno intradía siguiente.
- **DSR (n_trials=16, tamaño real de la grilla): 0.00014** — muy por
  debajo del umbral de rechazo (0.5). `REJECTED` se decide aquí,
  primero, antes de evaluar ningún otro criterio (mismo orden que
  `evaluation.etiqueta`).
- **Bootstrap de bloques** (`tamano_bloque=10`, `n_replicas=10000`,
  `seed=0`): fracción de réplicas donde la ganadora supera a SPY =
  **0.14%**; fracción donde supera al momentum tradicional = **12.05%**
  — en ningún caso cerca de mostrar ventaja consistente.
- **Placebo** (pool = retorno overnight-forward de todos los símbolos
  elegibles en locked-test, `n_senales` = nombre-noches realmente
  seleccionados por la ganadora, 1,000 réplicas, potencia confirmada —
  `std(placebos) > 1e-8`): percentil real = **0.916**. La selección
  por momentum overnight SÍ superó al 91.6% de selecciones aleatorias
  del mismo tamaño (consistente con el edge bruto positivo encontrado
  en la verificación independiente de arriba) pero **no cruza el
  umbral de 0.95** — `placebo_distingue = False`. En este resultado el
  placebo es el segundo criterio que habría rechazado la estrategia de
  todas formas; el DSR ya lo hizo primero.

## Conclusión sobre H0/H1

**H0 no se rechaza.** El retorno overnight sí muestra una capacidad
predictiva propia, pequeña y con el signo de continuación (no
reversión) — confirmado de forma independiente fuera del código de la
corrida principal — pero **no es suficiente para generar una ventaja
operable una vez descontados costos reales** a la frecuencia de
tenencia de una noche. El DSR (0.00014) rechaza decisivamente la
hipótesis de que cualquiera de las 16 variantes, corregidas por el
tamaño de la grilla, produce una ventaja distinguible del azar en el
locked-test; el placebo (percentil 0.916, no cruza 0.95) es consistente
con esa misma conclusión por una vía distinta. La pregunta secundaria
del pre-registro (ventanas de 2/5/10 sesiones) queda sin justificación
para construirse: el pre-registro la condicionaba a que "H1 a una
noche muestre evidencia que lo justifique", y no la muestra.

## Reproducibilidad

```bash
python3 scripts/exp021_run.py
```

Determinista (`seed=0`, mismos datos congelados en `data/raw/`;
manifiesto `data/manifest.json`). Tests:
`python -m pytest tests/overnight_alpha/ -q` (62/62 pasan). Suite
completa del repositorio: `python -m pytest -q` — ver README.md para
el conteo total más reciente; 0 regresiones confirmadas antes y
después de este experimento.
