# Cierre de sistemas anteriores (2026-12-18)

El usuario decidió consolidar todo el seguimiento de trading en
**EXP-014** (cuenta demo de eToro), apagando las 12 tareas programadas
que operaban y documentaban los sistemas anteriores (ver `LOG.md` de
este experimento, entrada 2026-12-18). Este documento deja el estado
final de cada uno, para que no se pierda el historial al quitarlos del
sitio público.

## 1. Motor IBKR en vivo (`algo_trading_platform`, `src/paper_trading/live_engine.py`)

Cuenta paper de IBKR, 3 buckets (`largo_plazo`, `mediano_plazo`,
`riesgo_alto`), ADR 0022/0023. Corrió del **2026-11-04 al
2026-12-17** (última fecha con historial antes de apagarse).

| Bucket | Capital inicial | Equity final (2026-12-17) | Retorno |
|---|---|---|---|
| largo_plazo | $565.03 | $560.02 | -0.89% |
| mediano_plazo | $689.20 | $647.74 | -6.02% |
| riesgo_alto | $369.64 | $362.56 | -1.91% |

El 2026-12-18, antes de apagar el motor, se cerraron manualmente las
4 posiciones reales que quedaban abiertas vía
`/admin/live/cerrar-posicion-manual` (detalle completo ya en `LOG.md`
de este experimento): VNQ y DBC (largo_plazo, +$1.68 y +$2.97), BILL y
WOLF (riesgo_alto, +$0.54 y +$5.80) — total +$10.99, verificado en
cero contra `/live/posiciones-reales`. Fuente:
`https://ibkr.jgonzalez.app/live/exportar`.

**Por qué se retira:** EXP-014 ya opera en vivo (eToro demo) la misma
lógica subyacente de estos buckets (ver su pata "mezcla EXP-008" en
`PREREGISTRATION.md`), sin necesidad de mantener una segunda cuenta
paper separada en IBKR.

## 2. Paper trading simulado (`algo_trading_platform`, `src/paper_trading/engine.py`)

Mismos 3 buckets de producción + `benchmark_diversificado` +
`blend_spy_gld`, simulados (no contra ningún broker). Estado final al
**2026-12-17** (`data/paper_trading/state.json`,
`jesus-site/lib/paper-trading-snapshot.json`):

| Bucket | Capital inicial | Equity final | Retorno | Estado |
|---|---|---|---|---|
| largo_plazo | — | $404.87 | -5.52% | **suspendido** — drawdown 6.8% alcanzó el límite de revisión (6%) |
| mediano_plazo | — | $336.17 | -8.53% | **suspendido** — drawdown 10.2% alcanzó el límite de revisión (10%) |
| riesgo_alto | — | $232.53 | +9.87% | activo |
| benchmark_diversificado | $1,683.23 | $1,631.50 | -3.07% | activo |
| blend_spy_gld | — | $379.27 | -4.61% | activo |

Dos de los tres buckets de producción quedaron **suspendidos por
drawdown** antes del cierre — no se reautorizaron (requería decisión
del usuario, nunca ocurrió). Capital inicial exacto de
largo_plazo/mediano_plazo/riesgo_alto no quedó registrado en el
snapshot disponible (solo `start_date`); el retorno acumulado reportado
viene directo del campo `cumulative_return_pct` del propio motor, no
recalculado a mano.

**Por qué se retira:** mismo motivo que el motor IBKR — réplica
paralela de la misma lógica que ya no aporta nada que EXP-014 no
cubra.

## 3. Pilotos aislados de Mean Reversion RSI(2) (`algo_trading_platform`)

Tres variantes exploratorias, $1,000 virtuales cada una, aisladas de
los 3 buckets de producción y de IBKR (nunca tocaron ninguno). Estado
final al **2026-12-17**:

| Piloto | Inicio | Equity final | Retorno | Posiciones (abiertas/cerradas) |
|---|---|---|---|---|
| A (`pilot_mean_reversion.py`, ADR 0044, salida clásica Connors) | 2026-12-06 | $1,000.00 | 0.00% | 0 / 0 |
| B (`pilot_mean_reversion_b.py`, entrada con prioridad + salida RSI/ATR/15 sesiones) | 2026-12-01 | $977.21 | -2.28% | 4 / 7 |
| C (`pilot_mean_reversion_c.py`, entrada con prioridad + salida clásica Connors, sin stop) | 2026-12-15 | $997.74 | -0.23% | 2 / 0 |

El Piloto A no registró ninguna operación en sus 11 días de vida. Los
tres fueron explícitamente de acumulación de muestra, no de
validación — su veredicto de investigación original (walk-forward en
`EXPLORATORIO-mean-reversion-walkforward` de este repo) ya era que
esta salida no mostró ventaja.

**Por qué se retira:** acumulación de muestra de bajo volumen que ya
no es prioridad frente a la operación real en eToro.

## 4. EXP-005 — Paper Portfolio (`pulso-research-lab/experiments/EXP-005-reverse-winners/run_paper_portfolio/paper_portfolio.json`)

**Esto es distinto de la validación hacia adelante de EXP-005**
(`FORWARD_VALIDATION.md`), que sigue corriendo de forma independiente
y no se retira — esto es solo la vista operativa de cartera. Corrió
del **2026-11-13 al 2026-12-17**:

- Capital inicial: $1,000.00
- Equity final: $1,150.36 (retorno +15.04% bruto, +14.74% neto de
  costos)
- Win rate: 71.7%
- Posiciones: 81 abiertas, 60 cerradas
- P&L realizado neto: +$58.49 · P&L no realizado: +$90.01

**Por qué se retira:** EXP-014 ahora opera esta misma estrategia (pata
EXP-005) en vivo contra la cuenta demo de eToro — mantener la cartera
simulada en paralelo ya no aporta información nueva.

## 5. Cortos semanales (`EXPLORATORIO-cortos-*`)

Serie exploratoria de cohortes semanales de 3 posiciones cortas,
**nunca conectada a ningún broker** (hasta que el usuario anuló esa
regla para EXP-014 — ver `PREREGISTRATION.md`).

- **Cohorte 1** (`EXPLORATORIO-cortos-5-dias`, DAN/BHF/WAFD, fijada
  2026-12-04): cerrada el 2026-12-10, **+13.38% neto** promedio de las
  3 (control de 39 acciones: +3.70%; SPY en la misma ventana: -4.17%).
  El propio resultado señala que BHF explica la mayor parte del
  retorno por un evento corporativo (cancelación de una adquisición),
  no por la señal técnica — sin BHF, el promedio de las otras 2 fue
  +5.75%, dentro del ruido del grupo de control.
- **Cohorte 2** (`EXPLORATORIO-cortos-cohorte-2`, RH/FIS/..., fijada
  2026-12-14 con $170.07 ≈ 3,401.40 MXN, capital compuesto de la
  cohorte 1): **quedó sin cerrar**. Su salida estaba programada para
  hoy, 2026-12-18 (cierre de mercado), pero la tarea automatizada que
  la habría ejecutado y registrado se apagó antes de esa fecha. Último
  dato disponible (2026-12-17): -0.24% / -$0.40, sin stops activados.
  **No hay un resultado final de cierre para esta cohorte** — se deja
  así registrado en vez de inventar un cierre que nunca se ejecutó.

**Por qué se retira:** el usuario decidió operar estas mismas reglas
(con el stop de 2.5×ATR ya calibrado desde el inicio, no como parche)
dentro de EXP-014, en la cuenta demo de eToro.
