# EXP-017 — Resultado: Short Squeeze Intelligence

**Veredicto: `REJECTED`**

Corrido el 2026-12-21 sobre datos reales: universo de 200 small/micro-cap
(construido y verificado en esta misma ronda, ver manifest con
`market_cap_lookup.bloqueado_a_mitad: false`, 5,677/5,677 candidatos
procesados), FINRA (short volume + short interest, 2019-02→hoy, acotado
al universo real), precios diarios (yfinance, 200/200 sin errores) y
gap premarket real de Massive (200/200, 2025-02-01→2026-11-30, sin
cortes). Código en `src/prl/short_squeeze/` (`features.py`, `grid.py`,
`baselines.py`, `evaluation.py`, `exp017.py`), resultado completo en
`data/run_real/results.json`.

## Verificación independiente antes de confiar en el resultado

El ciclo DeepSeek-TDD reportó "TESTS_PASAN" para el orquestador en 4
iteraciones — **ese self-report no bastaba**. Leer el código a mano
encontró que reimplementaba localmente las 7 funciones estadísticas
(DSR, bootstrap, PBO, concentración, leave-one-ticker-out, placebo) en
vez de llamar a `prl.short_squeeze.evaluation` (ya construida y
probada, 23/23 tests), que es exactamente lo que pedía
`IMPLEMENTATION_SPEC.md`. Dos problemas concretos:

1. **DSR con fórmula simplificada y ventana equivocada**: la
   reimplementación local no corregía por skewness/kurtosis (fórmula
   real de Bailey–López de Prado) y se calculaba sobre los retornos de
   **locked test** en vez de **validation** (la ventana que
   efectivamente se usó para elegir la variante ganadora — mismo
   criterio que EXP-004).
2. **Bootstrap IID simple sobre retornos pooled**, no bootstrap de
   bloques pareado por fecha de corte (requiere series con el mismo
   índice, que es justo lo que exige `evaluation.comparacion_bootstrap`).

Se corrigió reemplazando las 7 reimplementaciones por llamadas directas
a `evaluation.*` (ver commit `df463eb`), se agregó un test de
integración con `monkeypatch` que falla si el orquestador deja de
llamarlas, y se corrigió además un bug real en la fixture sintética de
prueba (`short_volume_ratio` constante y cada 2 días hacía que
`short_volume_ratio_zscore_20d` fuera `NaN` siempre, sin importar los
datos — **ninguna de las pruebas anteriores había ejercitado nunca la
rama con un ganador real**, incluida la que "pasaba"). Con la
corrección: 53/53 tests pasan, y la suite completa del repositorio
(684 tests) sigue pasando sin regresiones.

## Resultado real

| Campo | Valor |
|---|---|
| Universo con datos | 200/200 símbolos (precio + Massive) |
| Variantes de la grilla | 30 (5 umbrales × 6 configuraciones DEMAND_TRIGGER) |
| Variantes que pasan el filtro de soporte (discovery, ≥20 señales) | **5 de 30** |
| Variante ganadora (validation) | `sp75_dtninguna` — **el umbral de presión short MÁS BAJO (P75) y NINGÚN disparador de demanda** |
| Señales en locked test | 409 |
| `n_horizontes_superados` | **0 de 3** (no supera a los 4 baselines simultáneamente en ningún horizonte) |
| DSR (n_trials=30, sobre validation) | **0.38** (umbral de rechazo: ≤0.5) |
| PBO (discovery+validation) | **0.952** — 95% de las particiones indican sobreajuste |
| Placebo | percentil 0.79 (necesita ≥0.95 para distinguirse del azar) — **no distingue** |
| Bootstrap vs. mejor baseline | **no calculable** — ver limitación abajo |
| Sensibilidad a vecinos | **revierte signo Y destruye >50%** del efecto en los umbrales adyacentes (P80 da retorno medio *negativo*, P90 da el triple del de P75) |
| Concentración | `frac_max_ticker` 0.032 (MPT) — no es un problema de concentración |
| Leave-one-ticker-out | no revierte signo |

## Limitación real encontrada al correr sobre datos reales (no oculta)

El "mejor baseline" en el horizonte principal (10d) resultó ser
`baseline_combo_ingenuo` — pero con **una sola señal en los ~8 meses
de locked test** (media 0.12, trivialmente "la mejor" con n=1, sin
ningún poder estadístico real). Esto hizo que el bootstrap pareado no
tuviera fechas en común entre el ganador y ese baseline y no se pudiera
calcular (`frac_supera_baseline: null`). No cambia el veredicto —
`n_horizontes_superados == 0` ya fuerza `REJECTED` por sí solo, y DSR/
PBO/placebo apuntan los tres en la misma dirección — pero es una
limitación real del diseño de baselines con un universo de 200 nombres
y ~22 meses, declarada aquí en vez de forzar una interpretación.

## Por qué `REJECTED` y no `INCONCLUSIVE`

El pre-registro ya advirtió que, dado el tamaño acotado del universo y
la ventana, `INCONCLUSIVE` por soporte insuficiente era un resultado
esperado con probabilidad no trivial. Lo que pasó es más contundente
que eso: **5 de 30 variantes sí tuvieron soporte suficiente**, así que
no es un problema de falta de señales — es que la señal que existe no
sobrevive ningún control de robustez. Las cuatro líneas de evidencia
(DSR 0.38, PBO 0.95, placebo 0.79, reversión total en los vecinos) van
en la misma dirección, y la variante ganadora siendo la de umbral MÁS
BAJO y SIN ningún disparador de demanda es, en sí mismo, evidencia de
que agregar presión short + demanda no mejora sobre un filtro casi
trivial — el mecanismo central de la hipótesis ("escasez de oferta
prestable encontrándose con demanda de recompra") no se sostiene en
este universo y ventana.

## Qué NO se prueba aquí

Esto no descarta que el fenómeno de short squeeze exista en general —
descarta esta implementación concreta (proxies de FINRA en vez de
borrow fee real, universo de 200 nombres acotado por el límite de
descarga de Massive, ventana de ~22 meses). Un universo más amplio, una
fuente real de borrow fee, o una ventana más larga podrían dar un
resultado distinto — pero eso sería un experimento nuevo, con su propio
pre-registro, no una reinterpretación de este.

## Fuera de alcance (igual que el pre-registro)

MFE/MAE/drawdown post-entrada/tiempo-a-objetivo no se calcularon (fuera
de alcance v1, declarado en `IMPLEMENTATION_SPEC.md`). No se toca
ningún sistema de producción.
