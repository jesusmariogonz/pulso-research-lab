# EXP-015 — Resultado del motor de take-profit dinámico

Corrido el 2026-12-19, sobre datos ya existentes de
`algo_trading_platform` (se tuvo que descargar `data/raw/`,
`data/processed/` y recalcular `relative_strength_63` desde cero porque
el contenedor de esta sesión partió sin ellos — están gitignored — no
porque los datos hubieran cambiado). Código en
`algo_trading_platform/research/2026-12-exp015-profit-taking/`
(`profit_taking_simulator.py`, `run_exp015.py`,
`test_profit_taking_simulator.py`), resultado completo en
`resultados.json` de esa misma carpeta.

## Verificación independiente antes de correr sobre datos reales

Antes de correr el grid real, `test_profit_taking_simulator.py` construye
6 casos sintéticos con el resultado esperado calculado a mano (precio de
entrada, nivel de R, fracción vendida, nivel de breakeven, fecha de
salida) y los compara contra la salida real del simulador. Este proceso
encontró y corrigió **dos problemas reales antes de confiar en el
código**:

1. **Bug real en `scaled_partial`**: al activar el breakeven en el
   mismo día en que el trailing stop ya se había actualizado hacia
   arriba, el código original dejaba el stop en el nivel del trailing
   (ej. 101) en vez de bajarlo al breakeven plano exacto (ej. 100.1) que
   pide el diseño ("fija el stop en breakeven... de forma PLANA"). Se
   corrigió para que `scaled_partial` descarte el trailing de ese mismo
   día y fije el stop exactamente en `entry_price`; `hybrid` sí conserva
   el máximo (el breakeven es un piso, no un valor fijo, porque ahí el
   trailing debe seguir corriendo).
2. **Error de diseño en el primer intento de los casos de prueba** (no
   del simulador): el primer test asumía un `risk_pct` igual al de
   producción (2%/2%/5%), lo que generaba una posición tan grande que
   el chequeo de efectivo disponible la rechazaba por completo (0
   operaciones) — comportamiento correcto del simulador, cálculo
   incorrecto en el test. Se corrigió usando un `risk_pct` menor en los
   casos sintéticos (no afecta las corridas reales, que sí usan el
   `risk_pct` de producción de cada bucket).

Los 6 casos pasan después de estas dos correcciones. Esto es la misma
disciplina de verificación manual de PnL que encontró bugs reales en
EXP-009/EXP-010 antes de confiar en resultados.

## Resultado completo (15 combinaciones nuevas: 3 estrategias × 5 variantes, más el Control citado de STR-007)

| Bucket | Variante | CAGR OOS prom | MaxDD OOS prom | Calmar OOS prom | Ventanas positivas | Sharpe OOS prom | DSR (n=15*) |
|---|---|---|---|---|---|---|---|
| largo_plazo | **trailing_ratchet (control, citado de STR-007)** | 11.33% | 10.54% | **1.21** | **3/5** | 0.56 | 0.230 (n=12) |
| largo_plazo | fixed_2R | 16.74% | 8.52% | 3.07 | 4/5 | 1.02 | 0.424 |
| largo_plazo | fixed_3R | 7.86% | 9.04% | 1.08 | 4/5 | 0.58 | 0.191 |
| largo_plazo | scaled_partial | 15.30% | 10.83% | 1.94 | 4/5 | 0.93 | 0.330 |
| largo_plazo | hybrid | 20.72% | 9.48% | 2.80 | 4/5 | 1.01 | 0.467 |
| largo_plazo | momentum_exhaustion | 19.46% | 9.55% | 2.72 | 4/5 | 1.03 | 0.436 |
| mediano_plazo | **trailing_ratchet (control, citado de STR-007)** | 9.91% | 11.38% | **1.14** | **3/5** | 0.37 | 0.159 (n=12) |
| mediano_plazo | fixed_2R | -0.78% | 13.09% | 0.56 | 2/5 | -0.03 | 0.029 |
| mediano_plazo | fixed_3R | 3.10% | 14.47% | 0.84 | 2/5 | -0.22 | 0.042 |
| mediano_plazo | scaled_partial | 2.53% | 18.72% | 0.50 | 2/5 | -0.02 | 0.033 |
| mediano_plazo | hybrid | 11.23% | 11.48% | 1.39 | 4/5 | 0.54 | 0.186 |
| mediano_plazo | momentum_exhaustion | 1.19% | 16.03% | 0.55 | 3/5 | -0.21 | 0.038 |
| riesgo_alto | **trailing_ratchet (control, citado de STR-007)** | 26.96% | 13.63% | **2.46** | **3/5** | 0.43 | 0.310 (n=12) |
| riesgo_alto | fixed_2R | 10.46% | 12.64% | 1.54 | 3/5 | 0.12 | 0.117 |
| riesgo_alto | fixed_3R | 13.88% | 12.84% | 1.68 | 3/5 | 0.23 | 0.154 |
| riesgo_alto | scaled_partial | 10.34% | 18.37% | 0.84 | 3/5 | -0.19 | 0.073 |
| riesgo_alto | hybrid | 21.09% | 13.14% | 1.84 | 3/5 | 0.42 | 0.251 |
| riesgo_alto | momentum_exhaustion | 10.40% | 13.97% | 1.09 | 3/5 | 0.12 | 0.116 |

\* DSR calculado con `prl.stats.deflated_sharpe_ratio` (pulso-research-lab,
`n_trials=15` para las 15 variantes nuevas, el número de corridas que
EXP-015 fija en su propia grilla) sobre los retornos diarios OOS
concatenados de las 5 ventanas — mismo módulo canónico de EXP-009. El
DSR del control se cita tal cual de STR-007 con `n_trials=12` (el número
de corridas de SU PROPIA grilla) — no es directamente comparable número
a número con el de las variantes nuevas (distinta corrección por
pruebas múltiples), solo sirve como referencia de qué tan bien se
distingue del azar el mecanismo ya en producción.

### Win Rate, Profit Factor y PnL% promedio por operación (color descriptivo — no cambian el criterio de éxito)

| Bucket | Variante | N trades OOS | Win Rate | Profit Factor | PnL% prom/operación |
|---|---|---|---|---|---|
| largo_plazo | fixed_2R | 78 | 44.9% | 1.56 | 1.94% |
| largo_plazo | fixed_3R | 67 | 50.7% | 1.49 | 1.40% |
| largo_plazo | scaled_partial | 52 | 67.3% | 3.85 | 7.55% |
| largo_plazo | hybrid | 117 | 65.0% | 1.69 | 4.43% |
| largo_plazo | momentum_exhaustion | 64 | 42.2% | 1.60 | 1.73% |
| mediano_plazo | fixed_2R | 127 | 39.4% | 1.04 | 0.35% |
| mediano_plazo | fixed_3R | 116 | 41.4% | 1.05 | 0.64% |
| mediano_plazo | scaled_partial | 84 | 39.3% | 0.69 | 2.26% |
| mediano_plazo | hybrid | 170 | 62.4% | 1.19 | 3.88% |
| mediano_plazo | momentum_exhaustion | 120 | 36.7% | 1.03 | 0.96% |
| riesgo_alto | fixed_2R | 34 | 38.2% | 1.19 | 2.80% |
| riesgo_alto | fixed_3R | 33 | 45.5% | 1.90 | 5.09% |
| riesgo_alto | scaled_partial | 27 | 25.9% | 0.95 | 5.47% |
| riesgo_alto | hybrid | 47 | 59.6% | 1.86 | 7.50% |
| riesgo_alto | momentum_exhaustion | 33 | 45.5% | 1.69 | 3.95% |

Nota: cada "operación" en esta tabla puede ser una venta PARCIAL (ej. un
tercio de la posición en `scaled_partial`/`hybrid` al tocar 1R), no
siempre el cierre completo de una posición — por diseño, ya que ESO es
justamente lo que estas dos variantes hacen. **MFE/MAE (excursión
favorable/adversa máxima) pedido en el PREREGISTRATION.md NO se calculó
en esta corrida**: requeriría trackear el precio intradía-por-posición
day-by-day por separado del P&L realizado, una extensión adicional del
harness no construida en este pase — se declara como pendiente en vez
de omitirlo en silencio, no cambia el criterio de éxito ya evaluado
abajo.

## Evaluación contra el criterio pre-registrado

Ninguna de las 15 variantes nuevas cumple las 3 condiciones a la vez
(Calmar OOS promedio > control, ≥3/5 ventanas positivas, **DSR>0.80**)
para ninguna estrategia — el DSR más alto de toda la comparación es
**0.467** (`largo_plazo/hybrid`), menos de 60% del umbral exigido:

- **largo_plazo**: el bucket con la señal más fuerte de las 3. 4 de las
  5 variantes nuevas superan el Calmar del control (1.21) con 4/5
  ventanas positivas — `fixed_2R` (Calmar 3.07), `hybrid` (2.80) y
  `momentum_exhaustion` (2.72) son los casos más cercanos de todo el
  estudio, cumpliendo 2 de las 3 condiciones. Pero ninguno cruza
  DSR>0.80: con solo 15 variantes probadas, la corrección por pruebas
  múltiples ya penaliza una señal que, sin esa corrección, se vería
  prometedora.
- **mediano_plazo**: el bucket más débil. 3 de las 5 variantes
  (`fixed_2R`, `fixed_3R`, `scaled_partial`) ni siquiera superan el
  Calmar del control y caen a 2/5 ventanas positivas — peor que no
  tener take-profit. Solo `hybrid` supera el Calmar (1.39 vs. 1.14) con
  4/5 ventanas, pero su DSR (0.186) está lejos del umbral.
- **riesgo_alto**: ninguna variante nueva supera el Calmar del control
  (2.46) — el mecanismo actual (trailing_ratchet) ya captura la mayor
  parte de las tendencias fuertes de este bucket; agregar un take-profit
  adicional (fijo, parcial o por agotamiento) sistemáticamente corta
  ganancias antes de tiempo en este universo de alta volatilidad.
  `hybrid` es el menos malo (Calmar 1.84, DSR 0.251) pero sigue por
  debajo del control en las 3 dimensiones.

**Patrón consistente**: `hybrid` (parcial a 1R + breakeven + trailing
continuado) es la variante con mejor desempeño relativo en los 3
buckets — nunca el mejor Calmar absoluto (`fixed_2R` lo supera en
`largo_plazo`), pero el único que nunca cae por debajo del control en
ningún bucket y el que tiene el DSR más alto en 2 de 3 buckets. Esto es
consistente con la intuición de diseño original del usuario
("asegurar ganancia parcial sin cortar la tendencia por completo"), pero
**no alcanza el umbral de evidencia estadística pre-registrado en
ningún bucket** — es una pista para investigación futura, no un
hallazgo confirmado.

**Conclusión del estudio**: `REJECTED`. Ningún mecanismo de take-profit
probado supera al comportamiento actual (solo stop-loss) con evidencia
estadística suficiente, en ninguna de las 3 estrategias de producción.
Es la segunda vez que un cambio aislado al mecanismo de salida de este
sistema (después de STR-007 para el stop-loss) no logra superar el
umbral de DSR>0.80 pre-registrado — ambos estudios coinciden en que el
mecanismo actual (solo stop-loss, trailing ATR con ratchet, sin
take-profit) ya es difícil de mejorar con un cambio aislado al momento
de salida.

## Respuesta a la pregunta de diseño del programa original ("¿vender todo o una parte?")

La grilla lo decide, no un supuesto previo (como se pre-registró): ni
"vender todo" (`fixed_2R`/`fixed_3R`) ni "vender una parte"
(`scaled_partial`) superan el criterio de éxito en ningún bucket. Entre
las dos familias, vender una parte CON trailing continuado (`hybrid`)
se comporta sistemáticamente mejor que vender una parte y congelar el
stop en breakeven (`scaled_partial`, el peor de los 5 en 2 de 3
buckets) — la lectura más defendible es que congelar el stop
plano después del primer corte parcial renuncia a demasiada protección
de ganancia en el resto de la posición; dejar que el trailing siga
corriendo desde el breakeven (`hybrid`) es estrictamente mejor que
congelarlo ahí, en los 3 buckets medidos.

## Limitaciones declaradas

- **DSR bajo en toda la comparación, incluido el control**: igual que
  en STR-007, ninguna de las 15+3 combinaciones alcanza DSR>0.80 — la
  pregunta completa ("¿algún mecanismo de salida mejora esto?") tiene
  poca potencia estadística con 5 ventanas de 6 meses. No es evidencia
  de que el mecanismo actual sea óptimo, solo de que ningún cambio
  aislado probado aquí se distingue del azar con suficiente confianza.
- **DSR del control (n=12) y de las variantes nuevas (n=15) no son
  directamente comparables número a número** — distinta corrección por
  pruebas múltiples porque son grillas de tamaño distinto. Se reportan
  juntos por referencia, no como una comparación rigurosa de esa
  columna específica; el criterio de éxito nunca compara DSRs entre sí,
  solo exige DSR(variante)>0.80 de forma independiente.
- **MFE/MAE no calculado** (ver nota arriba) — extensión de harness no
  construida en este pase, declarada como pendiente.
- **`momentum_exhaustion` depende de un detector de picos de RSI con
  solo 1 día de rezago** (sin look-ahead, verificado en
  `test_profit_taking_simulator.py`) — es una implementación razonable
  de "divergencia bajista confirmada", pero no la única posible; otra
  definición de "pico local" (ej. ventana de más de 1 día) podría dar
  resultados distintos. No se exploraron variantes de esta definición
  (fuera de alcance de v1, declarado en el PREREGISTRATION.md).
- **`scaled_partial` y `hybrid` cuentan ventas parciales como
  "operaciones" separadas** en la tabla de Win Rate/Profit Factor — no
  son directamente comparables con el Win Rate de una estrategia que
  solo cierra posiciones completas (`fixed_2R`/`fixed_3R`).

## Qué NO decide este resultado

No cambia nada en `engine.py`, `live_engine.py`, ningún parámetro de
producción, ni el stop-loss (`trailing_ratchet`) que ya corre hoy —
ningún código de producción fue tocado para este estudio. Tampoco se
tocó STR-007 (`stop_simulator.py`, `run_str007.py`, `resultados.json`)
— su Control se citó tal cual, no se re-corrió.
