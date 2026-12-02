# EXP-005 — Plan para una posible versión productiva

**Estado:** idea anotada el 2026-12-02, **sin decisión tomada**. No es un
experimento ni cambia el paper portfolio (ver `PAPER_PORTFOLIO.md`): es el
registro de qué se quiere hacer si el paper portfolio sale bien, y con qué
evidencia se tomaría la decisión.

## Qué se quiere (palabras del autor)

Esperar a que el paper portfolio cumpla sus primeros 30 días (las primeras
posiciones del 2026-11-27 vencen alrededor del **2027-01-12**, 30 sesiones
de mercado después) y entonces decidir si pasarlo a productivo. Si se pasa:

1. Asignar **un porcentaje de la cartera** a la estrategia (no todo).
2. Ciclos de **60 días (sesiones)**: comprar las señales, mantener.
3. Al cierre del ciclo, **vender y tomar ganancias**.
4. **Reevaluar** (recalcular señales) y **volver a comprar**.

La expectativa del autor es un buen rendimiento; esa expectativa no está
garantizada (ver abajo).

## Qué dice el análisis del 2026-12-02 (simulación, no operación real)

Universo: S&P 1500 actual (sesgo de supervivencia), sin comisiones reales
salvo donde se indica. Ciclos de 60 sesiones, costo de 0.5% por ciclo de
ida y vuelta, salvo que se diga otra cosa.

- **Rendimiento esperado:** ~15% a 21% **anual** (no por ciclo). Por ciclo
  de 60 sesiones, el retorno medio histórico fue de +5% a +7%. Con 4 ciclos
  al año eso son ~20% al año, no 80%. Sin costos: 20% (2012-18) y 23%
  (2022-26). SPY: 12.3% y 10.7% en esos mismos periodos.
- **Parte de eso es mercado:** el universo equiponderado dio 17.2% (2012-18)
  y 12.7% (2022-26) con los mismos ciclos. La ventaja del bucket sobre eso
  fue ~+3 pp en 2012-18 y ~+10 pp en 2022-26.
- **Ciclo de 60 sesiones vs. más corto:** el rendimiento por sesión es casi
  plano entre horizontes; lo que cambia es el costo. Con ciclos de 15
  sesiones, un costo de ida y vuelta de ~0.5%-1% ya deja al bucket igual o
  peor que el SPY; a 60 sesiones aguanta hasta ~2%-3%.
- **Conservar lo que sigue calificando en vez de vender todo** ahorra poco
  (solo 14%-15% de la cartera se repite entre ciclos de 60 sesiones; <1 pp
  anual).
- **Drawdown (lo que el cliente va a ver):** caída máxima diaria mediana de
  **−40% (2022-26)** y **−49% (2012-18)**, contra −24.5% y −19.3% del SPY;
  −49% en 2020; **−76% (peor caso −87%) en 2007-10** (con sesgo de
  supervivencia). Recuperación típica: 6 a 9 meses. Es un bucket de beta
  ~2.8: rebote de acciones muy golpeadas, no momentum (ver corrección del
  2026-12-02 en `RESULTADOS.md`).
- **Trailing stop por acción:** no sirve. Los stops apretados (10%-15%)
  bajan la caída (−26% a −29%) pero dejan el rendimiento en ~0%-6%; los
  anchos (25%-30%) casi no protegen. Con 20% se obtiene el rendimiento del
  SPY con más caída que el SPY.
- **Filtro de mercado (SPY sobre su media de 200 días):** ayuda contra caídas
  largas (2008: −76% → ~−30%) pero casi no ayuda en años normales (−49% →
  −43%) y baja el rendimiento (2022-26: 20.4% → 5.0%). Sin probar en vivo.
- **Costos reales:** no modelados. En acciones chicas y baratas (ABR, AGNT,
  CLSK...) pueden ser mayores al 0.5% supuesto.

## Opciones de protección, si se pasa a productivo

1. **Tamaño de posición** (la más confiable): la caída escala casi en
   proporción al porcentaje asignado. Con 25% del capital, una caída de −50%
   de la estrategia es ~−12% del total.
2. Filtro de mercado de salida diaria (versión paralela en paper, no
   implementada).
3. No usar trailing stop por acción (ver arriba).

## Qué mirar antes de decidir (~2027-01-12)

- Retorno de las primeras posiciones ya vencidas (30 sesiones) contra el SPY
  y contra el universo equiponderado en el mismo periodo, no solo en
  términos absolutos: 30 días de una sola cohorte siguen siendo una muestra
  muy pequeña.
- Drawdown observado en vivo (hoy 0% con solo 3 días de historia).
- Cobertura de precios: que la corrida diaria haya procesado todas las
  fechas con datos completos (protección del 2026-12-02 en
  `exp005_paper_portfolio.py`).
- Cuánto capital real se asignaría, con el peor caso (−40% a −50% en un año
  normal, hasta −75% en una crisis) como referencia y no el promedio.
- Con 60 posiciones, el monto mínimo para que cada una sea operable de
  verdad (hoy $16.67 cada una en el paper).

Esto no es una recomendación de inversión: es el registro de una simulación
con las limitaciones declaradas arriba.
