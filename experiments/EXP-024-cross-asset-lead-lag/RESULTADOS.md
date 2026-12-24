# EXP-024 — Resultado: Cross-Asset Lead-Lag

**Veredicto global: `REJECTED`.**

Corrido el 2026-12-24 sobre datos reales congelados. 5 pares candidatos
(`AMAT`-`NVDA`, `TLT`-`XLU`, `TLT`-`XLF`, `BTC_USD`-`COIN`, `XLE`-`OXY`),
grilla cerrada de 3 ventanas por par (`N` ∈ {1, 5, 10}),
`n_trials=15` fijado en `PREREGISTRATION.md` antes de correr nada.
Splits walk-forward 60/20/20 por par, calculados mecánicamente sobre
cobertura real (coinciden exactamente con la tabla de
`PREREGISTRATION.md`, recalculados de forma independiente por
`scripts/exp024_run.py` para evitar un error de transcripción). Código
en `src/prl/lead_lag/` (`regression.py` — escrito directo, no por
DeepSeek; `grid.py`/`signals.py`/`evaluation.py`/`orchestrator.py` — vía
DeepSeek-TDD), contrato completo en `IMPLEMENTATION_SPEC.md`. Script de
corrida: `scripts/exp024_run.py`. Resultado completo en
`runs/EXP-024-cross-asset-lead-lag/20261224T143003Z/results.json` (+
`bootstrap_benchmarks.json`).

## Verificación antes de confiar en el resultado

Se leyó a mano el código generado por DeepSeek de los 4 módulos (1
llamada cada uno para `grid`/`signals`/`evaluation`, 2 corridas para
`orchestrator` — la primera se cortó por el timeout del harness a los
600s, con 1 sola prueba fallando ya en el primer intento), siguiendo la
advertencia de esta sesión sobre EXP-011/013/017/023. Confirmado:

- `prl.lead_lag.evaluation.dsr_par`/`placebo_percentil` son passthrough
  literal a `prl.stats.deflated_sharpe_ratio`/`percentil_real_vs_placebo`
  (tests de `monkeypatch`:
  `test_dsr_par_invoca_prl_stats_deflated_sharpe_ratio`,
  `test_placebo_percentil_invoca_prl_stats_percentil_real_vs_placebo`).
- `prl.lead_lag.orchestrator` reutiliza literalmente
  `prl.growth_max.backtest.ejecutar_backtest`/`metricas` para TODO
  backtest (cada ventana candidata de cada par, cada benchmark, cada
  réplica del pool de placebo) y `prl.stats.bootstrap_bloques` para las
  réplicas de placebo — nunca un motor de backtest ni una fórmula
  estadística reimplementados. Los wrappers internos `_bt`/`_met`/`_boot`
  que escribió DeepSeek sí llaman siempre a la función real (verificado
  leyendo el código: solo existen para que el monkeypatch funcione tanto
  si se parchea el nombre importado en `orchestrator` como el atributo
  del módulo origen — no hay una ruta donde se reimplemente la
  estadística). Se agregó un test de `monkeypatch` adicional sobre
  `bootstrap_bloques` (no estaba en el contrato original, ver abajo)
  para cubrir ese punto no negociable también en el mecanismo de
  placebo — pasa.
- El filtro de discovery (`regresion_lead_lag`, OLS con prueba `t` de
  `b1`) nunca mira un día de validation/locked-test: se confirmó a mano
  que `backtest_variante` descarta la última fecha del tramo de ajuste
  (`idx_fit = idx_disc[:-1]`) antes de calcular el retorno forward del
  seguidor, exactamente como fija `IMPLEMENTATION_SPEC.md` punto 3.

**Omisión encontrada en el contrato, corregida antes de la corrida
real**: `IMPLEMENTATION_SPEC.md` v1 nunca asignó una función concreta al
punto 13 ("bootstrap de bloques pareado contra benchmarks") que sí exige
`PREREGISTRATION.md` ("Validación"). Se agregó
`prl.lead_lag.evaluation.comparacion_bootstrap_benchmarks`, escrita
directamente por esta sesión (no por DeepSeek — reutilización mecánica
de `prl.stats.bootstrap_bloques`, sin lógica de estrategia nueva), con
sus tests, antes de correr el backtest real. No cambia ningún criterio
de éxito — es evidencia suplementaria, igual que en EXP-021/023.

**Test propio intermitente, corregido antes de confiar en
`TESTS_PASAN`**: el primer intento de `orchestrator` falló 6/6
iteraciones en el mismo test
(`test_correr_exp024_ningun_par_pasa_da_inconclusive`). Al investigar
con `prl.lead_lag.regression` directamente (no con el código de
DeepSeek, que ya pasaba todo lo demás), se confirmó que el test en sí
era intermitente: 3 pares "independientes" por construcción, pero 3
pares × 3 ventanas = 9 pruebas de significancia al 5% — con las
semillas originales, uno de los 9 daba un falso positivo real
(`p=0.0437`, nada raro: ~37% de probabilidad de al menos 1 falso
positivo en 9 pruebas a `p<0.05` por puro azar). Se corrigió eligiendo 3
semillas verificadas de antemano (script ad-hoc, documentado en el
propio test) sin ningún falso positivo en las 9 combinaciones — no se
tocó el código de DeepSeek, que era correcto.

## Resultado por par

| Par | ¿Pasó discovery? | Ventana ganadora | p-value discovery | Sharpe validation | Sharpe locked | CAGR locked | DSR (n_trials=15) | Relación sostenida val./locked |
|---|---|---|---:|---:|---:|---:|---:|---|
| `AMAT`-`NVDA` | Sí | 1 | 0.0066 | -1.201 | -0.801 | -43.5% | 0.00011 | Sí / **No** |
| `TLT`-`XLU` **(mejor par)** | Sí | 10 | 0.0022 | 0.190 | 0.019 | -1.2% | **0.042** | No / No |
| `TLT`-`XLF` | **No** — ninguna de las 3 ventanas dio `p<0.05` en discovery | — | — | — | — | — | — | — |
| `BTC_USD`-`COIN` | **No** | — | — | — | — | — | — | — |
| `XLE`-`OXY` | **No** | — | — | — | — | — | — | — |

- **`AMAT`-`NVDA`**: la dirección encontrada en discovery (positiva —
  equipo subiendo anticipa a `NVDA` subiendo) seguía siendo
  significativa en validation (`p=0.0011`) pero **se rompió por
  completo en locked-test** (`p=0.905`) — exactamente el tipo de
  ruptura de mecanismo que el pre-registro pidió declarar, no ocultar.
  El Sharpe catastrófico (-0.80 en locked) viene de que la regla
  "sigue el signo del retorno trailing del líder" estuvo del lado
  equivocado durante buena parte del rally de `NVDA` 2021-2026 — perder
  contra un `buy & hold` que subió +50% anual compuesto no es
  sorprendente dado ese patrón.
- **`TLT`-`XLU`** (seleccionado como "mejor par" por Sharpe de
  validation entre los 2 que pasaron discovery): el mecanismo de
  discovery (`p=0.0022`) **no se sostuvo descriptivamente en ningún
  tramo posterior** (`p=0.115` en validation, `p=0.386` en locked) — un
  caso límite donde el filtro de discovery (ajustado sobre ~15 años,
  1999-01-22→2017-03-13 según el par) encontró una relación que ya no
  está presente ni en el propio tramo de validation. CAGR de locked-test
  (-1.2%) **no supera ninguno** de los 3 benchmarks (`XLU` +7.7%, `SPY`
  +11.9%, efectivo +4.0%).

## Validación del par ganador (`TLT`-`XLU`)

- **DSR = 0.042** (n_trials=15) — muy por debajo del umbral de rechazo
  (0.5), sin ambigüedad.
- **Placebo** (pool de 10 pares económicamente implausibles × 100
  réplicas de bootstrap de bloques cada uno = 1000 valores de placebo,
  ninguno excluido): `potencia_confirmada=True` (el pool sí varía,
  `std > 1e-8`), percentil real = **0.658** — el Sharpe de locked-test
  de `TLT`-`XLU` queda en el percentil 66 del pool de placebo, lejos del
  umbral de 0.95 que haría falta para "distinguir del azar".
  `placebo_distingue=False`.
- **Bootstrap de bloques pareado contra benchmarks** (10,000 réplicas,
  bloque de 10 días): fracción de réplicas donde el retorno neto de la
  ganadora supera al benchmark, EN LA MISMA réplica —
  `seguidor (XLU buy&hold)`: 21.8%, `SPY`: 12.7%, `efectivo`: 30.3%. En
  los 3 casos la ganadora pierde en la mayoría de las réplicas, no solo
  en el punto estimado.
- **Relación sostenida**: `False` en validation y en locked-test (ver
  tabla arriba) — el criterio de "ruptura del mecanismo" del
  pre-registro por sí solo ya habría bastado para `REJECTED`.

Todas las vías de evaluación (benchmarks, DSR, placebo, bootstrap
pareado, sostenibilidad de la relación) apuntan en la misma dirección:
no hay evidencia de que `TLT`-`XLU` (ni ningún otro de los 5 pares
declarados) tenga una ventaja real distinguible del azar.

## Por categoría del pitch original (EXP-018)

1. **Semis equipo→fabricante** (`AMAT`→`NVDA`): mecanismo detectado en
   discovery, se rompió en locked-test. Sin evidencia de ventaja
   operable.
2. **Bonos/tasas→rotación sectorial** (`TLT`→`XLU`, `TLT`→`XLF`): solo
   `TLT`→`XLU` pasó discovery, y no se sostuvo en ningún tramo
   posterior; `TLT`→`XLF` nunca pasó el filtro en ninguna de las 3
   ventanas — el pitch original no aseguraba una dirección de efecto
   para este par y la regresión tampoco encontró una suficientemente
   estable.
3. **Bitcoin→acción cripto-relacionada** (`BTC-USD`→`COIN`): **ninguna
   de las 3 ventanas pasó el filtro de discovery** (p≥0.05 en las 3).
   Dado que esta era la única sub-idea con dato genuinamente nuevo
   (`BTC-USD`, agregado al catálogo en este experimento) y la muestra es
   la más corta del experimento (~860 observaciones de discovery,
   2021-04-14→2024-09-12), este resultado negativo debe leerse con esa
   limitación en mente — no se puede distinguir "no hay mecanismo" de
   "la muestra es demasiado corta para detectarlo con este método",
   y el pre-registro ya lo advertía explícitamente.
4. **ETF sectorial→acción individual** (`XLE`→`OXY`): tampoco pasó el
   filtro en ninguna ventana. La elección deliberada de `OXY` (peso
   menor de `XLE`, para evitar el problema de causalidad inversa de
   `XOM`/`CVX`) pudo, precisamente por eso, ser la razón de que no se
   encontrara una relación detectable con este método simple — es el
   trade-off que el pre-registro ya declaró.

## Qué NO se concluye de este resultado

- No se concluye que el lead-lag cross-asset no exista en ningún par ni
  ventana imaginable — se concluye que, para estos 5 pares concretos y
  esta grilla declarada de antemano, con este mecanismo simple
  (regresión lineal de 2 variables, posición binaria por signo), no hay
  evidencia que sobreviva la corrección de multiplicidad y el placebo.
- El hallazgo de `AMAT`-`NVDA` (significativo en discovery Y en
  validation, roto solo en locked-test) es el más cercano a "casi
  funciona" de los 5 — pero una relación que se rompe en el único tramo
  que nunca se tocó antes de decidir es, por diseño de este laboratorio,
  exactamente el tipo de resultado que NO cuenta como validado.

## README

Fila agregada a `README.md` (ver commit de esta corrida).
