# EXP-023 — Statistical Arbitrage / Pairs Trading (cointegración)

**Estado:** `LOCKED` — auditoría y pre-registro el 2026-12-24, parte de
Project Alpha Hunter (`research/alpha-hunter/RESEARCH_BACKLOG.md`,
candidato 2). El usuario confirmó avanzar.

## Pregunta de investigación

¿Existen pares de activos cuya relación de precio histórica
(cointegración) es lo bastante estable para generar una ventaja
operable al apostar a la reversión del spread cuando se desvía de su
media, una vez descontados costos reales?

**Mecanismo genuinamente nuevo para este laboratorio** (confirmado en
`EXISTING_EXPERIMENT_AUDIT.md`): cero experimentos previos en arbitraje
estadístico. No apuesta a la dirección de ningún activo individual —
apuesta a la relación entre dos. Referencia académica:
Gatev-Goetzmann-Rouwenhorst (2006, *Review of Financial Studies*),
"Pairs Trading: Performance of a Relative-Value Arbitrage Rule".

## Hipótesis

- **H1**: pares de activos con relación de precio cointegrada (prueba
  de Engle-Granger significativa en el periodo de discovery) revierten
  a su spread histórico lo bastante rápido y de forma lo bastante
  estable para generar retorno ajustado por riesgo superior al de
  mantener cada activo por separado.
- **H0 (nula)**: ninguna regla de entrada/salida sobre el spread,
  aplicada con datos y costos reales, genera ventaja distinguible del
  azar fuera de muestra, tras corregir por el número de pares y
  variantes probadas.

## Universo (acotado deliberadamente — v1 solo ETFs, no acciones individuales)

**Decisión de diseño explícita**: empezar con ETFs, no con la
combinatoria completa de pares de acciones individuales (1500×1499/2
pares sería una búsqueda masiva, con una corrección de multiplicidad
tan severa que ninguna señal real sobreviviría — mismo principio de
"empezar acotado" ya aplicado en EXP-008/011/013).

**Candidatos de pares** (relación económica declarada de antemano, no
elegidos por inspección visual de qué se ve cointegrado):
- Sectoriales: pares entre los 7 SPDR sectoriales ya en catálogo
  (XLE/XLF/XLI/XLK/XLP/XLV/XLY) — 21 pares posibles.
- Índice/réplica: SPY-VOO (mismo índice, distinto emisor),
  QQQ-XLK (solapamiento de exposición tech).
- Oro/materias primas si aplica: GLD vs. mineras si el catálogo las
  tiene (confirmar antes de incluir, no asumir).

**Filtro antes de operar cualquier par**: prueba de cointegración
Engle-Granger sobre el periodo de *discovery únicamente* — un par solo
entra a la grilla de validation/locked-test si pasa el umbral de
significancia fijado aquí (p<0.05) **en discovery**, nunca
re-verificado en validation/locked para "rescatar" un par que falló.

## Variables y grilla (cerrada)

- **Z-score de entrada**: 1.5 y 2.0 desviaciones estándar del spread
  (normalizado por su propia media/desviación móvil) — 2 variantes.
- **Ventana de cálculo de media/desviación móvil del spread**: 60 y 120
  días — 2 variantes.
- **Salida**: reversión a z=0 (variante única, no se agrega un segundo
  modo de salida en v1 para no triplicar la grilla sin razón).

**Grilla cerrada: 2 × 2 = 4 variantes por par cointegrado.** El
`n_trials` real para DSR = 4 × (número de pares que pasaron el filtro
de cointegración en discovery) — se reporta el número exacto una vez
corrido el filtro, no se asume de antemano.

## Riesgo conocido, declarado antes de correr nada

La relación de cointegración puede romperse (structural break) sin
previo aviso — un par que cointegra en discovery puede dejar de
hacerlo en validation/locked-test. El pre-registro exige reportar
explícitamente, por par, si la relación se sostiene en cada tramo —
"la cointegración se rompió en locked-test" es un resultado honesto a
declarar, no un fallo a ocultar ni una razón para excluir el par
retroactivamente.

## Periodo y split

Mismo estándar walk-forward del laboratorio, sobre los datos ya
congelados de ETFs (2007-2026 según instrumento, misma cobertura ya
usada en EXP-008/013). Fechas exactas de discovery/validation/
locked-test a fijar por cobertura real antes de correr el backtest
final.

## Costos

0.05% comisión + 0.05% slippage por lado y pata (una operación de pares
abre DOS posiciones simultáneas — el costo se cuenta por las dos
patas, no se subestima contando el spread como una sola operación).

## Benchmarks

Cada activo individual en buy & hold, SPY, efectivo, y — control
específico de esta familia — un "par aleatorio" de la misma categoría
(ej. dos sectoriales sin relación económica declarada) para confirmar
que la ventaja viene de la cointegración real y no de reversión a la
media genérica de cualquier spread.

## Validación

DSR sobre el `n_trials` real (pares × 4 variantes), bootstrap por
bloques, placebo con potencia verificada, walk-forward con
locked-test tocado una sola vez — mismo estándar del laboratorio.

## Criterios de éxito

`VALIDATED`: supera los benchmarks (incluido el control de par
aleatorio) en el locked-test, DSR > 0.95, placebo distingue, la
cointegración se sostiene en los 3 tramos. `REJECTED`: no supera
benchmarks, o DSR < 0.5, o la cointegración se rompe en
validation/locked-test. `INCONCLUSIVE`: cualquier otro caso, incluido
"ningún par pasó el filtro de cointegración en discovery" (resultado
legítimo, no un fallo del diseño).

## Restricciones

No modifica ningún motor de producción ni experimento existente. No se
amplía a acciones individuales en v1 sin resultado real de ETFs
primero. Referencia metodológica de `hudson-and-thames/arbitragelab`
(BSD-3) solo para estudiar el enfoque — código propio, no copiado.

## Fuera de alcance de v1

Pares de acciones individuales, Kalman filter para hedge ratio
dinámico (se usa hedge ratio estático de Engle-Granger en v1, más
simple y más fácil de auditar), copulas, pares cross-asset (acciones
vs. bonos, por ejemplo).

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-24 | Pre-registro inicial, parte de Project Alpha Hunter. Universo acotado a ETFs (21 pares sectoriales + 2 de índice), grilla cerrada a 4 variantes por par, filtro de cointegración en discovery únicamente. LOCK. | (este commit) |
