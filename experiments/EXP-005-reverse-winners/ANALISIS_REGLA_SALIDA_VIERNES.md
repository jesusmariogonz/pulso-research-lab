# EXP-005 — Análisis exploratorio de la regla de salida del viernes (2026-12-04)

**Etiqueta: EXPLORATORIO.** Simulación sobre datos históricos, no un experimento
pre-registrado en el sentido de `METHODOLOGY.md`. Los criterios y las variantes se
fijaron en el chat **antes** de correr los resultados (abajo). No cambia la regla que
corre en la cartera.

## Qué se simuló
Cartera con las mismas reglas de EXP-005 (entradas diarias al cierre, efectivo
repartido en partes iguales entre las señales del día, mismo símbolo puede abrir
otra posición) y salida **solo** en el recálculo del viernes: se programa vender lo
que no califica, y la venta se ejecuta a la **apertura ajustada** de la siguiente
sesión. Capital inicial $1,000, sin stops. Variantes (3 nuevas + la regla actual):

| Variante | Vende si la acción no califica en… |
|---|---|
| N=1 (regla actual) | el viernes más reciente |
| N=2 / N=3 / N=4 | N viernes consecutivos (contador por símbolo; se reinicia si califica un viernes o si ya no está en cartera) |

Referencia: el modelo anterior (salida obligatoria a las 30 sesiones, al cierre).
Periodos: 2012-18, 2019-21 y 2022-26; 4 fechas de arranque por periodo (mediana);
costos 0% y 0.1% por lado. Total de pruebas: 5 reglas × 3 periodos × 2 costos × 4
arranques.

**Criterio fijado de antemano:** una variante supera a la base si mejora el
rendimiento (con costos) en al menos 2 de los 3 periodos sin empeorar la caída
máxima en el tercero.

## Resultados (rendimiento anual con costos de 0.1% por lado; caída máxima diaria)
| Regla | 2012-18 | 2019-21 | 2022-26 |
|---|---|---|---|
| N=1 (actual) | 21.0% / −37% | 21.1% / −74% | 8.9% / −48% |
| N=2 | 20.2% / −43% | 33.9% / −67% | 19.6% / −43% |
| N=3 | 16.4% / −53% | 37.9% / −66% | 21.6% / −42% |
| N=4 | 13.6% / −55% | 51.7% / −58% | 19.4% / −42% |
| 30 sesiones (anterior) | 14.1% / −51% | 53.9% / −60% | 16.5% / −39% |
| SPY | 12.4% / −19% | 25.9% / −34% | 10.8% / −25% |

(Sin costos los rendimientos son 3 a 5 puntos mayores en todas las filas.)

## Lectura
- **Ninguna variante cumple el criterio fijado:** N=2, 3 y 4 mejoran 2 periodos
  (2019-21 y 2022-26) pero empeoran el rendimiento Y la caída máxima en 2012-18.
- **El signo cambia según el periodo.** En 2012-18 la regla impaciente (N=1) es la
  mejor; en 2019-21 y 2022-26 la paciente (N=3-4) es mejor y se parece al modelo de
  30 sesiones. No hay una variante que domine; no se puede elegir una con esta
  evidencia sin apostar a cuál periodo se parecerá al futuro.
- **La rotación casi no baja:** ~1,700-2,400 operaciones al año en todas las
  variantes (vs ~280-400 del modelo de 30 sesiones). Esperar más viernes retrasa las
  ventas pero casi todo lo que deja de calificar se vende de todos modos, y cada
  venta financia nuevas compras. El costo de transacción pesa igual (~5 puntos al
  año con 0.1% por lado).
- Las caídas máximas (−37% a −74%) siguen siendo muy superiores a las del SPY.

## Limitaciones
Universo = acciones actuales del S&P 1500 (sesgo de supervivencia); se excluyeron
los tickers con saltos diarios >100% (errores de datos conocidos); el costo
asumido (0.1% por lado) puede ser bajo para acciones pequeñas; las entradas usan el
cierre del día de la señal, como el motor; sin rendimiento del efectivo; 4 arranques
por periodo no capturan todo el riesgo de camino. Los scripts viven en la sesión de
trabajo (no versionados): no es reproducible desde el repo.

## Decisión
Ninguna: la regla en vivo no se modificó. Cualquier cambio sería decisión del
usuario y, para ser más que exploratorio, necesitaría un pre-registro formal.
