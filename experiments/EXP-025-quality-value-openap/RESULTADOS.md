# EXP-025 — RESULTADOS

**Estado final: `REJECTED`.** Corrida real completa sobre datos
congelados de Open Source Asset Pricing (`data/raw_openap_exp025/`,
manifiesto con SHA-256 en `data/raw_openap_exp025/manifest.json`) y
SPY (`data/raw/SPY.parquet`), ventana 1993-01 → 2025-12, split fijado
en `PREREGISTRATION.md` antes de ver ningún resultado.

## Tramos reales usados (vs. lo estimado en el pre-registro)

| Tramo | Rango real (primer/último dato disponible) | n meses | n meses estimado en PREREGISTRATION.md |
|---|---|---:|---:|
| Discovery | 1993-02-26 → 2012-09-28 | 236 | 237 |
| Validation | 2012-10-31 → 2019-04-30 | 79 | 79 |
| Locked-test | 2019-05-31 → 2025-12-31 | 80 | 80 |

Diferencia de 1 mes en discovery: el primer dato real de OpenAP dentro
de la ventana cae en 1993-02-26, no en 1993-01-31 (fin de mes exacto
del parámetro `ventana_inicio`) — el filtro `.loc[ts_ini:ts_fin]` sobre
un índice mensual de fin-de-mes de OpenAP simplemente no incluye un mes
que no existe exactamente en esa fecha. No afecta el split 60/20/20
(validation y locked-test quedan exactamente como se fijó).

## Selección de la variante ganadora (por Sharpe en validation, regla fijada antes de correr)

| Variante | Sharpe discovery | **Sharpe validation (criterio de selección)** | CAGR locked-test | Sharpe locked-test | DSR locked-test (n_trials=4) |
|---|---:|---:|---:|---:|---:|
| `value` (BM) | +0.833 | -0.654 | **+12.90%** | +0.664 | 0.756 |
| **`quality`** (GP+PS) | +0.380 | **+0.535** ← ganadora | **-0.52%** | +0.062 | **0.186** |
| `investment` (AssetGrowth) | +1.120 | -0.002 | +3.46% | +0.306 | 0.407 |
| `quality_value_combinado` | +1.024 | +0.155 | +4.88% | +0.519 | 0.592 |

**`quality` gana la selección por tener el mejor Sharpe en
validation (+0.535)** — la única regla pre-registrada para elegir. En
locked-test resulta ser, de las 4, la que PEOR se comporta (CAGR
negativo, DSR más bajo). Esto se reporta explícitamente, no se oculta
ni se "corrige" post-hoc.

**Nota honesta, no una desviación del protocolo:** `value` (BM solo)
habría tenido el mejor resultado en locked-test (CAGR +12.90%, Sharpe
0.664, DSR 0.756 — ni siquiera esta, la "mejor" de las 4 vistas en
retrospectiva, cruza el umbral `VALIDATED` de 0.95) pero tuvo el PEOR
Sharpe en validation (-0.654), así que la regla pre-registrada
correctamente NO la elige. Si el orden de selección se hubiera fijado
después de ver locked-test, se habría "encontrado" una historia
distinta — exactamente el tipo de fuga que el pre-registro existe para
evitar. Se documenta aquí como evidencia de que la disciplina de
`LOCKED` + regla de selección fija-antes-de-ver-resultado funcionó
como debía, no como una curiosidad lateral.

## Variante ganadora (`quality`) vs. benchmarks, locked-test (2019-05 → 2025-12)

| | CAGR | Sharpe anualizado |
|---|---:|---:|
| **`quality` (neta de costo estimado)** | **-0.52%** | **0.062** |
| SPY buy & hold | +9.79% | 0.872 |
| Efectivo | 0.00% | -∞ (std nula, por definición) |

`quality` no supera a SPY ni es claramente mejor que efectivo (CAGR
negativo). Pierde en los 2 benchmarks.

## Validación estadística (variante ganadora, locked-test)

- **DSR (n_trials=4): 0.186** — muy por debajo del umbral de rechazo
  (0.5). `prl.stats.deflated_sharpe_ratio` llamado literalmente desde
  `prl.quality_value_openap.evaluation.dsr_variante` (confirmado con
  test de monkeypatch, `tests/quality_value_openap/
  test_quality_value_openap_evaluation.py::
  test_dsr_variante_llama_a_prl_stats_literal`).
- **Bootstrap de bloques** (`tamano_bloque=6`, `n_replicas=1000`,
  `seed=0`, vía `prl.stats.bootstrap_bloques`): la variante ganadora
  supera a SPY en **0 de 1000 réplicas** (`frac_supera_bootstrap =
  0.0`) — consistente con el CAGR negativo observado.
- **Placebo** (pool = las ~208 predictores de OpenAP que NO están en
  el grid, cada uno con su media de retorno bruto en el mismo tramo
  locked-test; `n_senales=2` porque `quality = promedio(GP, PS)`, vía
  `prl.stats.placebo_aleatorio` + `prl.stats.percentil_real_vs_placebo`):
  **percentil 0.457** — el retorno bruto medio de `quality` está
  prácticamente en la MEDIANA de combinar 2 predictores académicos al
  azar del mismo dataset. El placebo **no distingue** la señal elegida
  del azar (`placebo_distingue = False`, potencia confirmada —
  `std(placebos) > 1e-8`, el test sí tenía capacidad de detectar una
  diferencia si hubiera existido).

## Etiqueta final

`REJECTED` — motivo `dsr_bajo_umbral_rechazo` (ya con el primer
criterio de la regla de `IMPLEMENTATION_SPEC.md` el resultado es
negativo; además no supera benchmarks, y el placebo tampoco
distingue — 3 de 3 criterios fallan, no solo 1).

## Interpretación — ¿por qué perdió el factor Quality/Value?

Consistente con lo que `research/alpha-hunter/OPEN_ASSET_PRICING.md`
§6 ya advertía citando McLean & Pontiff (2016) y Chen & Velikov
(2018/2020): el retorno de anomalías publicadas cae sustancialmente
fuera de muestra, y buena parte de la dispersión entre anomalías
"ganadoras" y "perdedoras" en cualquier recorte de tiempo es ruido
estadístico, no diferencia real de calidad. El patrón observado aquí
— `quality` gana en validation pero es la peor en locked-test, `value`
es la peor en validation pero habría sido la "mejor" en locked-test —
es exactamente esa dispersión de ruido en acción, capturada en vivo
por el propio pre-registro de este experimento.

## Qué NO se investigó / limitaciones que quedan abiertas

- **No es una estrategia desplegable** sobre el universo propio
  (`data/raw/`, acciones individuales) — ver `AUDITORIA.md` §4. Es un
  backtest sobre los retornos de factor ya publicados por OpenAP.
- El costo asumido (`IMPLEMENTATION_SPEC.md`, ~0.17-0.20%/mes de drag
  según predictor) es una aproximación declarada, no turnover real
  medido — un resultado tan negativo como este probablemente no se
  explica solo por el costo (SPY le gana por casi 10 puntos
  porcentuales de CAGR anual, muy por encima de cualquier variación
  razonable del supuesto de costo).
- Solo se probaron 4 de los 212 predictores reales de OpenAP (los más
  canónicos de cada categoría, fijados antes de ver resultados) — no
  se puede generalizar este `REJECTED` a "todos los factores
  académicos no sirven", solo a esta combinación específica
  pre-registrada.
- Benchmark 60/40 no se pudo incluir como criterio primario (ver
  `PREREGISTRATION.md` → Universo/Datos, limitación de cobertura de
  bonos en `data/raw/`).

## Reproducibilidad

```
python -m prl.data.openap_quality_value   # re-descarga y congela (opcional, ya está congelado)
python -c "from prl.quality_value_openap.orchestrator import run; import json; print(json.dumps(run(), indent=2))"
pytest tests/quality_value_openap/ tests/test_openap_quality_value.py -q
```
