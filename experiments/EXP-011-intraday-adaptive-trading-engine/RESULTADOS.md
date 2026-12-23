# EXP-011 — Resultado: Intraday Adaptive Trading Engine

**Veredictos: A `REJECTED` · B `REJECTED` · C `REJECTED` · D `REJECTED` · E `BLOQUEADO` (no corrido — ver limitación)**

Corrido el 2026-12-23 sobre datos reales: universo de 25 instrumentos
(5 ETFs + Top 20 por volumen en dólares, `data/universo.json`), velas
de 15 min de Massive filtradas a sesión regular 9:30-16:00 ET
(`data/raw_intradia_sesion_regular/`, script reproducible
`scripts/filtrar_sesion_regular.py`), split fijado en
`PREREGISTRATION.md` (discovery 2025-02-24→2025-10-31, validation
2025-11-01→2026-05-31, locked-test 2026-06-01→2026-12-11). Código en
`src/prl/intraday_adaptive/` (`features.py`, `engine.py`, `grid.py`,
`baselines.py`, `regime.py`, `evaluation.py`, `orchestrator.py`),
contrato completo en `IMPLEMENTATION_SPEC.md`. Resultados completos en
`runs/EXP-011-intraday-adaptive-trading-engine/{A,B,C,D}/<timestamp>/results.json`.

## Limitación real: H-E (Adaptive Regime Switching) no se pudo correr

El módulo `prl.intraday_adaptive.exp011_e` (orquestador de H-E) debía
construirse vía el ciclo DeepSeek-TDD (`python -m prl.implement
intraday_adaptive_exp011_e`), igual que los otros 7 módulos de este
experimento. La llamada falla de forma reproducible (3 intentos, en
momentos distintos) con:

```
RuntimeError: DeepSeek respondió HTTP 402:
{"error":{"message":"Insufficient Balance", "code":"insufficient_balance_error"}}
```

Esto es un bloqueo real externo (saldo agotado en la cuenta de
DeepSeek que respalda el network secret `DEEPSEEK_API_KEY`), no un
error de este laboratorio ni de los datos — los otros 7 módulos del
experimento (incluido el orquestador de A-D, el más caro en tokens:
84,842 de salida en 2 llamadas) se construyeron y verificaron sin
problema **antes** de que el saldo se agotara. **H-E queda sin correr,
marcado explícitamente como NO disponible** — no se reporta ningún
veredicto fabricado ni degradado para H-E. Para desbloquear: recargar
saldo en la cuenta de DeepSeek (platform.deepseek.com) que respalda
ese network secret, y volver a correr
`python -m prl.implement intraday_adaptive_exp011_e --max-iter 6`
seguido de `python3 scripts/exp011_run_e.py` (script de corrida real,
pendiente de escribir una vez exista el módulo). Todo lo necesario para
H-E ya está preparado: `IMPLEMENTATION_SPEC.md` fija su contrato
completo (`decidir_mapa_regimen`, `seleccionar_posicion_por_regimen`,
`run`), sus tests están escritos
(`tests/intraday_adaptive/test_intraday_adaptive_exp011_e.py`), y los
4 resultados reales de A-D que necesita como insumo ya existen.

## Verificación independiente antes de confiar en el resultado

Se leyó a mano el código generado por DeepSeek de los 8 módulos
(7 completos — features, engine, grid, baselines, regime, evaluation,
orchestrator — más el intento fallido de exp011_e), siguiendo la
advertencia de esta sesión sobre EXP-017 (el orquestador había
reimplementado localmente las funciones estadísticas en vez de llamar
a `prl.stats`). **Confirmado explícitamente con un test de
`monkeypatch`** (`test_dsr_variante_invoca_prl_stats_deflated_sharpe_ratio`)
que `prl.intraday_adaptive.evaluation.dsr_variante` llama literalmente
a `prl.stats.deflated_sharpe_ratio` — no hay reimplementación local del
DSR ni del placebo (`placebo_aleatorio`/`percentil_real_vs_placebo`
también importados de `prl.stats`, nunca redefinidos).

Dos desviaciones menores, declaradas, respecto a `IMPLEMENTATION_SPEC.md`
(ninguna es un error — ambas son interpretaciones razonables de puntos
donde el contrato era ambiguo, revisadas y aceptadas antes de correr
el backtest real):

1. **`features.volumen_relativo` excluye la barra actual** de su propio
   promedio móvil (`volumen.shift(1).rolling(...)`), mientras el
   contrato escrito no especificaba el `shift`. Es la interpretación
   más conservadora (sin fuga de la barra actual hacia su propio
   denominador) y así se mantuvo.
2. **"Buy & Hold del universo" se calcula como el promedio simple de
   las métricas (CAGR, retorno neto, etc.) de los 25 Buy & Hold
   individuales** (comprar una vez, mantener, sin rebalanceo), NO como
   el CAGR de una cartera igual-ponderada rebalanceada diariamente.
   Esto es importante porque **promediar CAGRs anualizados de un tramo
   corto (~6.3 meses) con un instrumento apalancado 3x (TQQQ, -46.6%
   crudo → CAGR anualizado de -69.6% aislado) es sensible a outliers**
   — infla la magnitud del benchmark "BH universo" en CAGR mucho más
   que en retorno crudo (ver tabla de verificación abajo). Se verificó
   que esta sensibilidad **no cambia ningún veredicto**: los 4
   candidatos que fallan contra SPY (el benchmark más simple, sin esta
   ambigüedad) fallan también en términos de retorno crudo sin anualizar,
   así que ninguna etiqueta depende de esta convención. Se reporta
   aquí por transparencia, no porque cambie el resultado.

```
Verificación de la sensibilidad del benchmark "BH universo" (locked-test, 2026-06-01→2026-12-11):
  CAGR promedio de los 25 BH individuales (método usado):     -32.35%
  Retorno neto total promedio de los 25 BH individuales:      -21.52%
  (SNDK -61.2%, ORCL -60.9%, INTC -50.1%, TQQQ -46.7%, NVDA -43.3%
   ... LLY +26.8%, META +14.3%, PLTR +11.7%, AAPL +10.3% — ver detalle)
```

## Régimen de mercado observado en la ventana real (obligatorio, PREREGISTRATION.md)

Clasificación diaria (tendencia SPY vs. media de 50 días × volatilidad
realizada de 20 días vs. 15% anualizado), calculada sobre el cierre
diario derivado de las velas de Massive de SPY — los 4 regímenes
aparecen en la ventana completa de discovery+validation+locked
(2025-02-24→2026-12-11, 454 días, 16 sin clasificar por calentamiento):

| Régimen | Días (ventana completa) | Días (solo locked-test) |
|---|---|---|
| Alcista, baja vol | 253 | 71 |
| Bajista, alta vol | 66 | 27 |
| Alcista, alta vol | 62 | 17 |
| Bajista, baja vol | 57 | 21 |

El locked-test (jun-dic 2026) coincide con una **caída real y severa**
concentrada en semiconductores/tecnología (SNDK -61%, ORCL -61%, INTC
-50%, NVDA -43%) y en TQQQ (-47%, apalancado 3x), con algunos nombres
subiendo (LLY +27%, META +14%, PLTR +12%, AAPL +10%) — los 4 regímenes
definidos sí aparecen dentro del locked-test, pero la ventana de solo
~2 años cubre un único ciclo bajista real, no episodios bajistas
independientes repetidos (limitación ya declarada en
`PREREGISTRATION.md`).

## Resultado real por candidato

| Campo | A (Momentum) | B (Mean Reversion) | C (Volatility Breakout) | D (Short Pressure) |
|---|---|---|---|---|
| Variantes en la grilla | 81 | 54 | 48 | 36 |
| Variante ganadora (validation) | `a_v4_m0.005_vol2.0_h4` | `b_v26_z2.5_vol1.5_h4` | `c_vc16_vl78_c0.5_r16_h4` | `d_v26_r0.25_vol2.0_h4` |
| Operaciones en locked-test | 3,065 | 2,188 | 3,369 | 416 |
| Operaciones independientes (clusters, locked) | 318 | 208 | 358 | 131 |
| Exposición al mercado (locked) | 13.5% | 9.8% | 13.7% | 1.8% |
| CAGR ganadora (locked) | -35.03% | -31.62% | -32.70% | **-5.71%** |
| Retorno neto total (locked) | -20.41% | -18.22% | -18.91% | **-3.07%** |
| Profit factor | 0.871 | 0.803 | 0.879 | 0.867 |
| Win rate | 45.7% | 45.6% | 43.6% | 45.9% |
| Expectativa por operación | -0.082% | -0.126% | -0.054% | -0.085% |
| CAGR BH-universo (locked) | -32.35% (igual para los 4) | | | |
| CAGR BH-SPY (locked) | -13.15% (igual para los 4) | | | |
| ¿Supera BH-universo? | No | No | No | **Sí** |
| ¿Supera SPY? | No | No | No | **Sí** |
| DSR (n_trials = tamaño de grilla) | 3.7e-07 | 5.9e-07 | 1.7e-08 | **0.0013** |
| Placebo (percentil real vs. azar) | 0.9425 | 0.0455 | 1.0000 | 0.1675 |
| ¿Placebo distingue del azar? | No | **Sí** (peor que el azar) | **Sí** (mejor que el azar) | No |
| **Veredicto** | **REJECTED** | **REJECTED** | **REJECTED** | **REJECTED** |

Todos los costos ya incluidos: 0.05% comisión + 0.05% slippage por
lado (`costo_por_lado=0.001`), cobrados sobre el turnover real de la
posición, incluido el cierre forzado de fin de día (sin arrastre
overnight, decisión de diseño de `IMPLEMENTATION_SPEC.md`).

### Por qué cada uno es REJECTED (criterio exacto de PREREGISTRATION.md)

- **A (Momentum)**: no supera a BH-universo (-35.03% vs. -32.35%) ni a
  SPY (-35.03% vs. -13.15%) → `REJECTED` por la regla 1 directamente
  (no hace falta llegar al DSR). El placebo tampoco distingue
  (percentil 0.94, no cruza ningún umbral de las dos colas).
- **B (Mean Reversion)**: tampoco supera ningún benchmark. El placebo
  SÍ distingue la señal del azar (percentil 0.045, cola inferior) —
  pero en el sentido de que las operaciones reales fueron
  **sistemáticamente peores** que operaciones aleatorias del mismo
  pool, consistente con "comprar la caída" durante una tendencia
  bajista real que siguió cayendo. DSR prácticamente cero (5.9e-07).
- **C (Volatility Breakout)**: tampoco supera ningún benchmark. Dato
  interesante: el placebo distingue en la dirección correcta
  (percentil 1.0 — el retorno medio por operación de la variante
  ganadora superó a los 2,000 placebos), pero el DSR es
  prácticamente cero (1.7e-08) una vez corregido por las 48 variantes
  de la grilla — el margen por operación no alcanza para compensar la
  baja exposición y los costos acumulados de 3,369 operaciones.
- **D (Short Pressure intradía)**: es el único candidato que **sí
  supera a ambos benchmarks en CAGR y retorno neto** (-5.71%/-3.07% vs.
  -32.35%/-13.15% de los benchmarks) — perdió mucho menos que el
  mercado en una caída real. Pero el DSR (0.0013) está muy por debajo
  del umbral de rechazo (0.5) y el placebo no distingue del azar
  (percentil 0.1675) → `REJECTED` por la regla 1 (DSR ≤ 0.5), pese a
  "ganarle" a los benchmarks en el número crudo. Es exactamente el tipo
  de falso positivo que la corrección por número de variantes probadas
  (36 en este caso) existe para atrapar: con solo 416 señales y 131
  observaciones independientes, el resultado no es distinguible de
  suerte una vez se cuentan las 36 variantes que se probaron para
  llegar a esta.

## Desempeño por régimen (ya reportado completo en cada `results.json`)

Los 4 candidatos muestran retornos medios por operación negativos en
casi todos los regímenes durante discovery+validation y locked-test —
no hay un régimen donde alguno de A-C muestre una ventaja clara y
sostenida. D es la única excepción parcial: retorno medio positivo en
`alcista_alta_vol` y `bajista_baja_vol` del locked-test, pero negativo
en `bajista_alta_vol` (el régimen con más observaciones, 77) y con
muestras demasiado pequeñas por régimen (53-77 operaciones) para
sostener una conclusión robusta incluso antes de llegar al DSR.

## Conclusión sobre H0 (los 4 candidatos corridos)

**No hay evidencia de una ventaja operable real en ninguno de los 4
candidatos corridos (A-D)**, una vez incluidos costos reales y
corregido por el tamaño de cada grilla. El único resultado que superó
los benchmarks en términos crudos (D) no sobrevive la corrección
estadística ni el placebo — exactamente el resultado que
`PREREGISTRATION.md` anticipó como riesgo real dado que ~2 años de
datos a 15 minutos dejan pocas observaciones independientes (de 131 a
358 clusters según el candidato). No se puede todavía concluir nada
sobre H-E (no corrido).

## Lo que falta para cerrar este experimento

1. **Desbloquear H-E**: recargar saldo de DeepSeek y correr
   `python -m prl.implement intraday_adaptive_exp011_e`, verificar el
   código a mano (mismo estándar que los 7 anteriores), y correrlo de
   verdad con los 4 resultados ya obtenidos de A-D (todos `REJECTED`,
   lo cual es información real y utilizable para H-E: por ejemplo, si
   ningún candidato muestra soporte suficiente con retorno medio
   positivo en algún régimen durante discovery+validation, el mapa de
   régimen de H-E asignaría `"cash"` a los 4 regímenes por diseño —
   un resultado legítimo, no un error, dado el histórico de selectores
   de régimen sobreajustados de este laboratorio).
2. Una vez H-E tenga resultado real, actualizar este documento y el
   `README.md` con los 5 veredictos completos.

## Reproducibilidad

```bash
python3 scripts/filtrar_sesion_regular.py        # ya corrido, congelado en data/raw_intradia_sesion_regular/
python3 scripts/exp011_run.py A                  # y B, C, D
```

Determinista (mismo seed=0, mismos datos congelados). Tests:
`python -m pytest tests/intraday_adaptive/ --ignore=tests/intraday_adaptive/test_intraday_adaptive_exp011_e.py -q`
(84/84 pasan). `test_intraday_adaptive_exp011_e.py` (8 tests) falla en
la fase de *collection* con `ImportError` porque el módulo no existe
todavía (bloqueado por saldo de DeepSeek, ver arriba) — no es una
regresión; el resto de la suite del repositorio (768 tests) pasa sin
problema con ese archivo excluido.
