# STR-007 — Resultado de la comparación de mecanismos de stop loss

Corrido el 2026-12-09, sobre datos ya existentes en `data/processed/`
de `algo_trading_platform` (sin volver a descargar nada). Código en
`algo_trading_platform/research/2026-12-str007-stop-loss/`
(`signal_variants.py`, `stop_simulator.py`, `run_str007.py`), resultado
completo en `resultados.json` de esa misma carpeta.

## Corrección de diseño #3, encontrada en implementación (documentada antes de reportar el resultado final)

El primer intento de este estudio calculaba CAGR/MaxDD/Sortino/Calmar
corriendo una sola simulación continua desde el `train_start` de la
ventana 1 hasta el `test_end` de la ventana 5 (~2.9 años), con un solo
pool de $10,000 de capital. Esto produjo un resultado degenerado para
`riesgo_alto/fijo_entrada`: **0 operaciones cerradas en todo el
período**, pese a que la curva de equity subía de $10,000 a más de
$50,000. La causa: con sizing por riesgo (5% del equity actual) y un
stop fijo que casi nunca se recalcula, la primera posición ganadora
(PLTR, entrada 2024-09-09) absorbió ~75% del capital inicial y nunca
volvió a tocar su stop (fijado muy por debajo del precio tras meses de
alza) — dejando muy poco efectivo disponible para abrir cualquier otra
posición durante años. Esto no es un error de la fórmula del stop: es
una propiedad real de correr una simulación de un solo pool de capital
pequeño durante un horizonte mucho más largo del que el walk-forward
de EXP-003 fue diseñado para medir (ventanas de 6 meses, no 2.9 años
continuos).

**Corrección**: se abandonó la simulación continua de periodo completo.
CAGR/MaxDD/Sortino/Calmar se calculan ahora **por ventana** (sobre el
mismo tramo `test_start..test_end` de la misma simulación que ya se
usa para el Sharpe de `window_metrics`, con capital fresco de $10,000
en cada ventana — exactamente la metodología de
`harness.run_walkforward`/EXP-003 Capa 1) y se promedian las 5 ventanas
para el número que el PREREGISTRATION.md pide ("Calmar Ratio OOS
promedio"). Los números de abajo son los corregidos; el intento inicial
con la simulación continua se descartó por completo, no se reporta.

## Resultado completo (15 combinaciones: 3 estrategias × 5 variantes)

| Bucket | Variante | CAGR OOS prom | MaxDD OOS prom | Calmar OOS prom | Ventanas positivas | Sharpe OOS prom | DSR (n=12) |
|---|---|---|---|---|---|---|---|
| largo_plazo | sin_stop | 10.98% | 19.60% | 1.39 | 2/5 | 0.39 | 0.103 |
| largo_plazo | fijo_entrada | 11.36% | 18.88% | 1.36 | 2/5 | 0.36 | 0.106 |
| largo_plazo | atr_sin_ratchet | 10.98% | 19.60% | 1.39 | 2/5 | 0.39 | 0.103 |
| largo_plazo | **trailing_ratchet (control)** | 11.33% | 10.54% | **1.21** | **3/5** | 0.56 | **0.230** |
| largo_plazo | chandelier | 0.20% | 10.91% | 0.30 | 3/5 | 0.08 | 0.054 |
| mediano_plazo | sin_stop | -18.20% | 16.83% | -0.92 | 1/5 | -1.12 | 0.001 |
| mediano_plazo | fijo_entrada | 13.68% | 16.36% | 0.91 | 4/5 | 0.57 | 0.200 |
| mediano_plazo | atr_sin_ratchet | 24.96% | 15.65% | 2.96 | 5/5 | 1.04 | 0.405 |
| mediano_plazo | **trailing_ratchet (control)** | 9.91% | 11.38% | **1.14** | **3/5** | 0.37 | **0.159** |
| mediano_plazo | chandelier | 5.56% | 14.32% | 0.77 | 2/5 | 0.21 | 0.097 |
| riesgo_alto | sin_stop | 3.94% | 12.40% | 1.29 | 2/5 | -0.40 | 0.038 |
| riesgo_alto | fijo_entrada | 46.44% | 35.23% | 1.11 | 2/5 | -0.18 | 0.098 |
| riesgo_alto | atr_sin_ratchet | 42.95% | 42.82% | 0.95 | 3/5 | 0.17 | 0.133 |
| riesgo_alto | **trailing_ratchet (control)** | 26.96% | 13.63% | **2.46** | **3/5** | 0.43 | **0.310** |
| riesgo_alto | chandelier | 59.64% | 15.83% | 4.46 | 3/5 | 0.67 | 0.535 |

DSR calculado con `prl.stats.deflated_sharpe_ratio` (pulso-research-lab,
`n_trials=12`) sobre los retornos diarios OOS concatenados de las 5
ventanas — mismo módulo canónico de EXP-009, no una fórmula distinta.

## Evaluación contra el criterio pre-registrado

Ninguna de las 12 variantes nuevas cumple las 3 condiciones a la vez
(Calmar OOS promedio > control, ≥3/5 ventanas positivas, DSR>0.80) para
ninguna estrategia:

- **largo_plazo**: ninguna variante nueva supera el Calmar del control
  (1.21) con ≥3/5 ventanas — `sin_stop`/`fijo_entrada`/`atr_sin_ratchet`
  tienen Calmar ligeramente mayor (1.36-1.39) pero caen a 2/5 ventanas
  positivas; `chandelier` falla ambas.
- **mediano_plazo**: `atr_sin_ratchet` es el caso más cercano a ganar —
  Calmar 2.96 (vs. 1.14 del control) y 5/5 ventanas positivas, **pero
  DSR=0.405**, muy por debajo del umbral de 0.80. Con solo 12
  variantes probadas la corrección por múltiples pruebas ya penaliza
  bastante, y la señal no alcanza para llamarla distinguible del azar.
- **riesgo_alto**: `chandelier` es el caso más cercano de los 15 —
  Calmar 4.46 (vs. 2.46 del control), 3/5 ventanas positivas, y el
  **DSR más alto de toda la comparación (0.535)**, pero igual por
  debajo de 0.80.

**Conclusión del estudio**: el mecanismo de stop actual (trailing ATR
con ratchet) ya es razonable — ningún mecanismo alternativo lo supera
con suficiente evidencia estadística como para recomendar un cambio.
Dos patrones quedan como pistas para investigación futura, no como
hallazgos confirmados: Chandelier Exit en `riesgo_alto` y ATR sin
ratchet en `mediano_plazo` muestran el DSR más alto de sus respectivos
grupos, consistentemente por encima del control, aunque ninguno cruza
el umbral de 0.80.

## Limitaciones declaradas

- **DSR bajo en TODA la comparación, incluido el control**: ninguna de
  las 15 combinaciones (ni siquiera `trailing_ratchet`, que es lo que
  ya corre en producción) alcanza DSR>0.80. Esto no es solo "los
  mecanismos nuevos no ganan" — es que la pregunta completa
  "¿qué tan bien funciona cualquier mecanismo de stop aquí?" tiene poca
  potencia estadística con 5 ventanas de 6 meses y la corrección por
  12 pruebas. Un resultado futuro con más ventanas o más historia
  tendría más poder para distinguir.
- **Variantes con muy pocas operaciones cerradas dentro de la ventana
  de prueba** (`atr_sin_ratchet` en mediano_plazo y riesgo_alto
  muestran 0 operaciones cerradas DENTRO de las ventanas de test en
  las 5 ventanas combinadas, aunque sí hay operaciones abiertas desde
  el entrenamiento cuyo P&L no realizado mueve la curva de equity —
  mismo criterio que ya usa `window_metrics` del harness original).
  Esto significa que el Sharpe/Calmar de esas 2 filas está mucho menos
  respaldado por eventos independientes que las demás — es una lectura
  más frágil, aunque el DSR ya lo penaliza en algo.
- **Datos de `riesgo_alto` parcialmente desactualizados**: algunos
  símbolos de ese universo tienen su último dato el 2026-11-09 (vs.
  2026-12-04 del resto) — una minoría, no se volvió a descargar nada
  por instrucción explícita de no hacerlo sin que se pida.
- **Sizing de la variante "sin stop de precio"**: no estaba
  especificado en el PREREGISTRATION.md. Se definió como riesgo
  nocional por acción = `atr_stop_multiple × ATR14` (el mismo múltiplo
  que usa el stop de producción), solo para calcular el tamaño de la
  posición — nunca para decidir si cerrarla. Se declara aquí en vez de
  dejarlo implícito.

## Comparación de contexto (requisito "Modelo B" de EXP-009)

No se tuvo acceso, dentro del alcance de esta corrida, a un snapshot
ya exportado del motor Paper simulado ni del motor IBKR en vivo para
el mismo período exacto de prueba — no se inventa ese número. Como
ninguna variante nueva cumplió el criterio de "ganar" sobre el
mecanismo actual, tampoco hay una variante "candidata" que valga la
pena comparar contra esos dos motores en este momento; el mecanismo de
producción (trailing ATR con ratchet) sigue siendo la referencia
vigente sin cambios.

## Qué NO decide este resultado

No cambia nada en `engine.py`, `live_engine.py` ni ningún parámetro de
producción — ningún código de producción fue tocado para este estudio
(ver PREREGISTRATION.md, "Qué NO decide este estudio").
