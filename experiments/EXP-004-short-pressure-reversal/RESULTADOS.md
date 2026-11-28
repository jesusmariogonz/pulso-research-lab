# EXP-004 — Resultados

## Veredicto: `REJECTED`

Corrida real completa sobre 1,501 de 1,502 símbolos del universo S&P
1500 (`CWEN-A` sin datos), 2019-02-01 a 2026-11-01, grid cerrado de 140
variantes. Parámetros exactamente los del pre-registro (`seed=0`,
`n_boot=10000`, `n_placebos=1000`, `n_particiones_pbo=10`). Reproducible
con `python -m prl.short_pressure.exp004` sobre los parámetros por
defecto; resultado completo en `run_real/results.json`.

**Dos criterios de rechazo se activan de forma independiente:**

1. **Deflated Sharpe Ratio = 0.27** (corregido por las 140 variantes
   probadas), muy por debajo del umbral de validación (0.95) y dentro
   del propio rango de rechazo pre-registrado (≤0.5).
2. **El placebo no distingue**: el retorno medio real cae en el
   percentil 85.7% de la distribución de 1,000 placebos aleatorios del
   mismo tamaño — mejor que la mayoría del azar, pero no lo
   suficiente para la barra pre-registrada.

## Variante ganadora

`sp75_pe20_confad` — short pressure ≥ percentil 75, price exhaustion ≤
percentil 20, confirmaciones A+D — seleccionada en validación por
mejor retorno medio a 10 días entre las 16 variantes que pasaron el
filtro de soporte en discovery (≥30 señales, ≤20% concentración).

## Métricas del locked test (2024-07-01 → 2026-11-01)

| Horizonte | Media | Mediana | % positivo |
|---|---|---|---|
| 5d | 0.83% | 1.82% | 57.1% |
| 10d | 3.87% | 4.37% | 64.3% |
| 20d | 3.84% | -2.24% | 42.9% |

- **21 señales locked**, concentración máxima 9.52% (`AMPH`) — dentro
  del límite de 20%.
- **Supera la mejor baseline en 2 de 3 horizontes** (`n_horizontes_superados
  = 2`) — el mínimo requerido para VALIDATED, pero no suficiente por sí
  solo dado el resto de criterios.
- Mejor baseline en el horizonte principal (10d): `baseline_caida_simple`.
- Bootstrap de bloques vs. esa baseline: el bucket supera la media en
  **64.6%** de 10,000 réplicas (umbral de validación: 80%) — señal
  positiva pero débil, no decisiva.

## Robustez

- **PBO = 0.27** (CSCV, 10 particiones, 15 variantes supervivientes
  del filtro de soporte): 1 de cada ~4 particiones IS/OOS invierte cuál
  variante habría sido la ganadora — riesgo de overfitting moderado,
  consistente con (no contradice) el DSR bajo.
- **Leave-one-ticker-out: nunca revierte el signo** (0 de 20 tickers
  con señales locked) — el resultado no depende de un solo nombre.
- **Sensibilidad a vecinos en la grilla: fragilidad real detectada.**
  Con las confirmaciones fijas (A+D), mover el umbral de price
  exhaustion de 0.20 a 0.15 sube el retorno medio a 4.61%, pero mover
  el umbral de short pressure de 0.75 a 0.80 lo **destruye más de
  50%** (cae a 1.59%, desde 3.87%) sin cambiar de signo. El resultado
  no es robusto a pequeños cambios de parámetros vecinos.

## Por qué se rechaza y no queda en INCONCLUSIVE

El pre-registro fija `REJECTED` si el DSR no supera 0.5 **o** si el
placebo no distingue — cualquiera de los dos basta, y aquí se dan
ambos a la vez. El bucket sí vence a su mejor baseline en bootstrap
(64.6%) y en 2 de 3 horizontes, pero esa ventaja no sobrevive la
corrección por las 140 variantes probadas (DSR) ni se distingue
claramente de construir el mismo tamaño de cartera al azar (placebo).
Sumado a la fragilidad encontrada en la sensibilidad a vecinos, la
evidencia apunta a una señal real pero débil, consistente con ruido
amplificado por haber probado 140 configuraciones — exactamente el
riesgo que DSR y placebo existen para detectar.

## Limitaciones declaradas (de `results.json["notes"]`)

- Sin análisis de MFE/MAE, drawdown post-señal ni tiempo-a-objetivo
  (fuera de alcance v1).
- Sin desglose por sector (sin clasificación GICS disponible).
- Sin análisis exploratorio por régimen bull/bear o de volatilidad
  (fuera de alcance v1 — candidato natural para una extensión futura,
  dado que `AGENDA-INVESTIGACION.md` ya incluye "Market Regimes" como
  tema propio).
- El baseline 5 (price exhaustion sin short pressure) es idéntico al
  baseline 3 por diseño del pre-registro; reportado una sola vez.

## Conclusión

Short Pressure Reversal, tal como está pre-registrado, **no muestra
evidencia suficiente de ventaja real** una vez corregido por el número
de variantes probadas y comparado contra el azar — no se descarta que
exista una señal débil (el bucket sí venció a sus baselines en la
mayoría de las métricas simples), pero no pasa la barra de rigor fijada
de antemano. No se recomienda avanzar a Paper Portfolio con esta
configuración exacta. Una variante futura con régimen de mercado como
filtro adicional (ver agenda de investigación) sería el camino natural
si se retoma esta línea.
