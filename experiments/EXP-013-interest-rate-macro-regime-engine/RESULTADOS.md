# EXP-013 — Resultado: Interest Rate & Macro Regime Engine (Modelo B)

**Veredicto global: `INCONCLUSIVE`** · Secundario por activo: QQQ
`INCONCLUSIVE`, GLD `REJECTED`, BND `REJECTED`.

Corrido el 2026-12-24 sobre datos reales congelados: universo narrow
VOO/QQQ/BND/GLD (`data/raw/`), tasas `DGS10` (FRED) y efectivo `DTB3`
(FRED), split fijado en `PREREGISTRATION.md` (discovery 2010-09-09→
2019-12-31, validation 2020-01-01→2022-12-31, locked-test 2023-01-01→
2026-12-10, ventana común real de los 4 ETFs + `DGS10`). Código en
`src/prl/rate_regime/` (`regime.py`, `rules.py`, `portfolio.py`,
`grid.py`, `evaluation.py`, `orchestrator.py`), contrato completo en
`IMPLEMENTATION_SPEC.md`. Script de corrida: `scripts/exp013_run.py`.
Resultados completos en
`runs/EXP-013-interest-rate-macro-regime-engine/{principal,secundario_QQQ,secundario_GLD,secundario_BND}/<timestamp>/results.json`.

## Verificación antes de confiar en el resultado

Se leyó a mano el código generado por DeepSeek de los 6 módulos (1
llamada cada uno, salvo `orchestrator.py`: 2 llamadas, 94,401 tokens de
salida — el más caro del experimento), siguiendo la advertencia de
esta sesión sobre EXP-011/EXP-017 (el riesgo real de que un
orquestador reimplemente localmente la estadística en vez de llamar a
las funciones ya probadas). Confirmado:

- `prl.rate_regime.evaluation.dsr_modelo_b` es un passthrough literal
  a `prl.stats.deflated_sharpe_ratio` (test de `monkeypatch`:
  `test_dsr_modelo_b_invoca_prl_stats_deflated_sharpe_ratio`).
  `control_placebo` llama literalmente a
  `prl.stats.percentil_real_vs_placebo` — nunca redefine la fórmula.
- `prl.rate_regime.orchestrator` **reutiliza
  `prl.growth_max.backtest.ejecutar_backtest`/`metricas`** (el motor
  de backtest de EXP-002, ya probado) para las 3 corridas completas por
  variante (Modelo A, Modelo B por cada una de las 24 variantes de la
  grilla, y cada réplica placebo del control de exposición aleatoria)
  — no existe un motor de backtest nuevo ni reimplementado en este
  experimento. Confirmado con un test de `monkeypatch` adicional
  (`test_correr_modelo_b_reutiliza_backtest_y_evaluation_compartidos`)
  que cuenta las llamadas reales a `ejecutar_backtest` y a
  `dsr_modelo_b` durante una corrida de integración sintética.
- `rules.derivar_regla` reutiliza literalmente
  `regime.episodios_independientes` (no reimplementa el conteo de
  episodios independientes una segunda vez).
- La regla del Modelo B se deriva **solo** con datos de discovery y se
  aplica sin cambios en validation y locked-test (verificado leyendo
  `correr_modelo_b`: `rules.derivar_regla` se llama una sola vez por
  variante, antes de calcular cualquier retorno de validation/locked).

**Limitación de diseño encontrada al revisar el código, documentada en
`IMPLEMENTATION_SPEC.md` ANTES de correr el backtest real** (no es un
ajuste posterior): el control de exposición aleatoria de la sección 18
solo se calcula para celdas cuya regla ganadora es `"cash"` — una celda
de tipo `"tilt"` nunca puede alcanzar `VALIDATED` bajo
`evaluation.etiqueta_celda` (su techo es `REJECTED`/`INCONCLUSIVE`),
porque no hay un control de "¿el momento importa?" que aplique a una
reasignación entre activos sin reducir exposición. Se decidió mantenerlo
así (la lectura más escéptica, no la más permisiva).

## Nota aritmética (ya señalada en `PREREGISTRATION.md`, se repite aquí)

El pre-registro dice "6 celdas (3 niveles × 3 direcciones)" — 3×3 da
matemáticamente 9, no 6. La implementación usa el cruce completo real:
**9 celdas**, reportadas todas abajo.

## Régimen de tasas observado en la ventana real (obligatorio, `PREREGISTRATION.md`)

196 fechas de rebalanceo mensual en total (112 discovery, 36
validation, 48 locked-test). Distribución de celdas por tramo (fechas
de rebalanceo; 36 meses de discovery quedan sin clasificar por el
calentamiento de 756 días hábiles del tercil expansivo):

| Celda | Discovery (meses) | Validation (meses) | Locked-test (meses) |
|---|---|---|---|
| `medio_estable` | 21 | 0 | 0 |
| `bajo_bajando` | 16 | 8 | 0 |
| `alto_subiendo` | 10 | 9 | 19 |
| `medio_subiendo` | 9 | 1 | 0 |
| `medio_bajando` | 8 | 0 | 0 |
| `alto_estable` | 7 | 0 | 19 |
| `bajo_estable` | 4 | 10 | 0 |
| `alto_bajando` | 1 | 0 | 10 |
| `bajo_subiendo` | 0 | 8 | 0 |
| *(sin clasificar)* | 36 | 0 | 0 |

**Hallazgo honesto, no buscado**: el tercil de nivel es **expansivo
sobre toda la historia de `DGS10` desde 1962** — por eso, pese a que
las tasas subieron muy rápido en 2022 (del ~1.5% al ~4%+), la
ventana de **validation (2020-2022) completa queda clasificada como
nivel `"bajo"` o `"medio"`** (nunca `"alto"`): relativo a 64 años de
historia que incluyen la década de 1970-1980 (tasas de dos dígitos),
un DGS10 de 4% todavía no cruza el tercil superior expansivo de esa
fecha. Solo en **locked-test (2023-2026) el nivel pasa a `"alto"`
de forma sostenida** (las 3 celdas con soporte en locked-test son las
3 únicas de nivel `"alto"`) — consistente con un régimen real de
"tasas altas por más tiempo" seguido de cierta reversión de dirección,
exactamente el tercer régimen que `PREREGISTRATION.md` anticipó al
fijar el split ("un tercer régimen no visto en discovery"). Último
valor de la serie: `DGS10=4.93`, celda `alto_subiendo`.

**6 de las 9 celdas nunca aparecen en locked-test** (`bajo_bajando`,
`bajo_estable`, `bajo_subiendo`, `medio_bajando`, `medio_estable`,
`medio_subiendo`) — quedan `INCONCLUSIVE` con motivo
`observaciones_independientes_insuficientes` (0 episodios), exactamente
el resultado honesto que `PREREGISTRATION.md`/`AUDITORIA.md` anticiparon
como legítimo, no un fallo a ocultar.

## Resultado global (Modelo B vs. Modelo A, locked-test 2023-01-01→2026-12-10)

| Métrica | Modelo A (baseline 25/25/25/25) | Modelo B (rate adaptive, ganadora) |
|---|---|---|
| Variante ganadora | — (sin info de tasas) | `t0.05_c0.15_u0.0_m2` (tilt_amount=0.05, cash_fraction=0.15, cash_trigger_umbral=0.0, min_obs_cell=2) |
| CAGR | 17.14% | **17.52%** |
| Sharpe | 1.430 | 1.411 |
| Sortino | 1.949 | 1.930 |
| Max drawdown | -12.64% | -12.82% |
| Calmar | 1.355 | 1.366 |
| Días (locked-test) | 989 | 989 |

- **¿Modelo B supera a Modelo A en CAGR?** Sí, por 0.38pp (17.52% vs.
  17.14%) — diferencia pequeña, con Sharpe/Sortino ligeramente
  *peores* que el baseline (más drawdown, más volatilidad relativa).
- **DSR (n_trials=24, tamaño real de la grilla): 0.792** — no cruza el
  umbral de validación (`>0.95`) ni el de rechazo (`<=0.5`).
- **Control de exposición aleatoria (sección 12 del programa, sección
  18 de `IMPLEMENTATION_SPEC.md`): no aplicable.** La regla ganadora
  (`cash_trigger_umbral=0.0`) nunca activó el paso de reducción de
  exposición en ninguna de las 48 fechas de rebalanceo del locked-test
  (las 3 celdas con soporte — todas `"alto"` — resultaron en `"tilt"`
  hacia QQQ, nunca en `"cash"`). No hay nada que controlar porque el
  Modelo B, en este resultado, nunca estuvo menos invertido que el
  Modelo A.
- **Veredicto**: `INCONCLUSIVE` — supera el baseline en CAGR pero el
  DSR no cruza ningún umbral (motivo `dsr_no_significativo`).

### Regla ganadora completa (derivada solo de discovery)

| Celda | Regla |
|---|---|
| `alto_bajando` | sin_regla (1 episodio en discovery, bajo `min_obs_cell=2`) |
| `alto_estable` | tilt → QQQ (+5pp) |
| `alto_subiendo` | tilt → QQQ (+5pp) |
| `bajo_bajando` | tilt → QQQ (+5pp) |
| `bajo_estable` | sin_regla (insuficiente) |
| `bajo_subiendo` | sin_regla (insuficiente) |
| `medio_bajando` | tilt → GLD (+5pp) |
| `medio_estable` | tilt → QQQ (+5pp) |
| `medio_subiendo` | tilt → QQQ (+5pp) |

**Hallazgo adicional, honesto**: al derivar la regla para las 24
variantes de la grilla sobre los datos reales de discovery,
**ninguna de las 24 activó nunca el paso `"cash"`** — en todas las
celdas con soporte suficiente, el retorno adelantado medio del mejor
activo en discovery fue positivo (por encima de ambos
`cash_trigger_umbral` probados, `0.0` y `-0.01`). Esto es coherente
con que 2010-2019 fue, en general, una década alcista para acciones y
oro — el control de exposición aleatoria (diseñado para distinguir
"reducir exposición a tiempo" de "reducir exposición al azar") quedó,
en esta corrida, sin ningún caso real que ejercitar en el tramo
principal. Sí se ejercitó (y funcionó como se diseñó) en el análisis
secundario de BND — ver abajo.

## Resultado por celda (locked-test, 9 celdas)

| Celda | Episodios | CAGR A | CAGR B | DSR (n=216) | Placebo distingue | Veredicto | Motivo |
|---|---|---|---|---|---|---|---|
| `alto_bajando` | 6 | -0.07% | -0.09% | 0.003 | — | `REJECTED` | no supera a Modelo A |
| `alto_estable` | 10 | 17.86% | 18.35% | 0.862 | — | `INCONCLUSIVE` | DSR no significativo |
| `alto_subiendo` | 6 | 2.17% | 2.13% | 0.012 | — | `REJECTED` | no supera a Modelo A |
| `bajo_bajando` | 0 | — | — | — | — | `INCONCLUSIVE` | observaciones insuficientes |
| `bajo_estable` | 0 | — | — | — | — | `INCONCLUSIVE` | observaciones insuficientes |
| `bajo_subiendo` | 0 | — | — | — | — | `INCONCLUSIVE` | observaciones insuficientes |
| `medio_bajando` | 0 | — | — | — | — | `INCONCLUSIVE` | observaciones insuficientes |
| `medio_estable` | 0 | — | — | — | — | `INCONCLUSIVE` | observaciones insuficientes |
| `medio_subiendo` | 0 | — | — | — | — | `INCONCLUSIVE` | observaciones insuficientes |

**Ninguna de las 9 celdas alcanza `VALIDATED`.** Las 3 con soporte real
(`alto_*`) tienen sus propios activos "tilt" ganadores (siempre QQQ) —
`alto_estable` es la más cercana a mostrar algo (CAGR B > CAGR A, pero
DSR=0.862, bajo el umbral de 0.95), mientras que `alto_bajando` y
`alto_subiendo` directamente pierden contra el baseline. Al no haber
ninguna celda de tipo `"cash"` con soporte en locked-test, ninguna
celda tuvo placebo calculado (ver limitación de diseño arriba) — el
placebo nunca fue la razón de ningún veredicto en esta corrida; el DSR
y el CAGR ya decidieron todo.

## Análisis secundario: cada activo contra su propia historia completa de tasas

Declarado en `PREREGISTRATION.md` como secundario, no la corrida
principal — universo de 1 solo activo + efectivo, split proporcional
(mismas proporciones relativas que el principal: ~57%/18.5%/24.5%)
sobre la ventana real de cada activo:

| Activo | Ventana real | Split (disc./valid./locked) | DSR | CAGR A (locked) | CAGR B (locked) | Control expos. aleatoria | Veredicto |
|---|---|---|---|---|---|---|---|
| QQQ | 1999-03-10→2026-12-10 | 1999-03-10 / 2015-01-03 / 2020-02-21 / 2026-12-10 | 0.511 | 16.71% | 17.13% | aplicable, percentil 0.895, no distingue | `INCONCLUSIVE` (DSR no significativo) |
| GLD | 2004-11-18→2026-12-10 | 2004-11-18 / 2017-06-15 / 2021-07-15 / 2026-12-10 | 0.396 | 13.44% | 13.13% | aplicable, percentil 0.499, no distingue | `REJECTED` (no supera a Modelo A) |
| BND | 2007-04-10→2026-12-10 | 2007-04-10 / 2018-06-25 / 2022-02-13 / 2026-12-10 | **0.051** | 0.62% | 0.78% | aplicable, **percentil 0.969, SÍ distingue** | `REJECTED` (DSR ≤ 0.5) |

**El caso de BND es la pieza más informativa de todo el experimento**:
el control de exposición aleatoria (sección 12/18) **sí se activó y sí
distinguió del azar** (percentil 0.969 — la variante ganadora, con su
timing de reducción de exposición basado en régimen, superó al 96.9%
de 1,000 réplicas que reducían exposición en meses aleatorios). Visto
aislado, esto parecería evidencia de que el régimen SÍ aporta algo
sobre cuándo reducir exposición en bonos. Pero el **DSR (0.051) está
muy por debajo del umbral de rechazo (0.5)** una vez corregido por las
24 variantes de la grilla — exactamente el tipo de falso positivo que
la corrección de multiplicidad existe para atrapar (mismo patrón que
el candidato D de EXP-011: "gana" en un control aislado, pero el DSR lo
descarta). `REJECTED`, no `VALIDATED` ni `INCONCLUSIVE`.

## Conclusión sobre H0

**No hay evidencia de que el régimen de tasas (nivel×dirección de
`DGS10`, clasificación de 2 dimensiones) mejore una asignación
VOO/QQQ/BND/GLD frente al baseline estático 25/25/25/25**, en la
ventana real disponible (2010-2026) ni en los 3 análisis secundarios
por activo. El resultado global es `INCONCLUSIVE` (no `REJECTED`): el
Modelo B gana en CAGR crudo por un margen pequeño, pero el DSR no cruza
ningún umbral — ni suficiente para validar, ni tan bajo como para
rechazar directamente. El único caso donde el control de exposición
aleatoria mostró evidencia aparente a favor del timing por régimen
(BND) fue descartado por el DSR, reforzando — en vez de contradecir —
la lección de `AUDITORIA.md` (ADR 0033, EXP-002) sobre selectores de
régimen con pocas observaciones independientes: 6 de 9 celdas del
locked-test no tuvieron ningún episodio, y las que sí lo tuvieron (solo
3, todas `"alto"`) no alcanzan a mostrar nada robusto. El Modelo C
(macro completo) sigue fuera de alcance — nada en este resultado
justifica agregar más variables a un sistema que todavía no muestra
evidencia real con solo 2 dimensiones de régimen.

## Reproducibilidad

```bash
python3 scripts/exp013_run.py principal
python3 scripts/exp013_run.py secundario QQQ
python3 scripts/exp013_run.py secundario GLD
python3 scripts/exp013_run.py secundario BND
```

Determinista (mismo `seed=0`, mismos datos congelados en `data/raw/`;
manifiesto `data/manifest.json`). Tests:
`python -m pytest tests/rate_regime/ -q` (63/63 pasan). Suite completa
del repositorio: `python -m pytest -q` → **839 passed, 0 failed** (776
previos + 63 nuevos de `tests/rate_regime/`, corrida el 2026-12-24,
9m32s) — 0 regresiones.
