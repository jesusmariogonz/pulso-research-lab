# EXP-015 — Dynamic Profit Taking Engine · Auditoría previa

## ID

**EXP-015** — EXP-014 ya está tomado (`etoro-multi-estrategia`, creado
el 2026-12-18 por decisión del usuario de consolidar el seguimiento de
trading en la cuenta demo de eToro — ver
`experiments/EXP-014-etoro-multi-estrategia/CIERRE-SISTEMAS-ANTERIORES.md`,
no tocado por esta auditoría). Siguiente ID libre: **EXP-015**.

## Lo que el programa pide, verificado contra el código real (no asumido)

Se revisaron las 3 estrategias de producción de `algo_trading_platform`
(`src/strategies/trend_following.py`, `momentum_breakout.py`,
`time_series_momentum.py`). **Confirmado: ninguna de las 3 tiene hoy
ningún mecanismo de take-profit** — la única salida es (a) el stop-loss
por ATR con trailing/ratchet, o (b) que la condición de entrada se
revierta (o `return_252d<=0` en `time_series_momentum`). No existe una
regla fija de "+9%" en ningún lado del código ni de los ADRs — es un
ejemplo ilustrativo del programa, no una regla real a sustituir. Esto
confirma limpiamente la premisa del programa: **hoy no hay nada
capturando ganancias al alza**, solo protegiendo pérdidas a la baja.

## Esto es el complemento directo de STR-007 (EXP-009), no una duplicación

STR-007 (`experiments/EXP-009-institutional-strategies-lab/
STR-007-stop-loss/`) ya aisló el mecanismo de **stop-loss** (protección
a la baja) de las 3 estrategias de producción, con un harness de
walk-forward de 5 ventanas (12m train/6m test) reusando el de EXP-003.
Resultado: ninguna de 4 variantes alternativas de stop superó al
mecanismo actual (trailing ATR con ratchet) con evidencia suficiente
(DSR<0.80 en los 12 casos). **Este programa pregunta lo contrario: no
cuándo cortar pérdidas, sino cuándo cortar ganancias** — es un estudio
hermano, reutiliza exactamente el mismo harness, universo, costos y
entradas, cambiando solo qué se agrega DESPUÉS del stop-loss ya
existente (el stop-loss no se toca ni se desactiva en ninguna variante).

**Reutilizable sin re-correr nada**: el control "sin take-profit" de
este estudio es matemáticamente el mismo backtest que STR-007 ya corrió
y publicó (`trailing_ratchet`, el mecanismo de producción actual) — se
cita el resultado ya medido, no se vuelve a correr:

| Estrategia | Calmar OOS (control) | Ventanas positivas | DSR |
|---|---|---|---|
| largo_plazo | 1.21 | 3/5 | 0.230 |
| mediano_plazo | 1.14 | 3/5 | 0.159 |
| riesgo_alto | 2.46 | 3/5 | 0.310 |

También, el mecanismo #2 que propone el programa ("Trailing Stop
dinámico... se adapta a la volatilidad") **es, en la práctica, el mismo
mecanismo que la producción ya usa hoy** (ATR trailing con ratchet,
variante `trailing_ratchet` de STR-007) — no es un mecanismo nuevo que
construir, es el mismo control.

## Infraestructura reutilizable (no reconstruir)

- RSI14, ATR14 y volumen relativo: ya calculados en 3 módulos distintos
  (`prl.reverse_winners.features`, `prl.short_pressure.features`,
  `algo_trading_platform/src/indicators/compute.py`) — se reutiliza el
  indicador ya validado de `algo_trading_platform` (es el que alimenta
  las estrategias de producción que este estudio reusa), no se
  recalcula con otra fórmula.
- Harness de walk-forward de 5 ventanas (`capa1_walkforward_rolling.py`,
  generalizado en STR-007 para aceptar el mecanismo de salida como
  parámetro) — se extiende para aceptar también un mecanismo de
  take-profit, en vez de escribir uno nuevo desde cero.
- `prl.stats.deflated_sharpe_ratio` — mismo módulo canónico, sin
  cambios.
- Universos, costos (0.05%+0.05% por lado), riesgo por operación
  (1%/1%/2%), benchmark SPY — todos iguales a STR-007/EXP-003, sin
  modificar.

## Qué falta construir de cero

Las 4 variantes de take-profit que el programa pide y que genuinamente
no existen en ningún repo: take-profit fijo total, take-profit
escalonado parcial, salida por agotamiento de momentum, y el híbrido
parcial+trailing. Ver `PREREGISTRATION.md` para la definición exacta de
cada una.

## Riesgo metodológico a declarar desde ahora

Igual que STR-007, cualquier variante que module el tamaño de posición
dinámicamente (ventas parciales) necesita que el harness de
walk-forward trackee fracciones de posición, no solo entra/sale binario
— STR-007 nunca necesitó esto (su stop siempre cierra el 100%). Es
extensión nueva del harness, no solo un parámetro más.
