# Meta de riesgo/retorno del portafolio — PROPUESTA para revisión del autor

**Estado:** propuesta del 2026-12-08, **no es una decisión**. No cambia producción
ni pesos. Nace de la pregunta del autor: ¿se puede consolidar una estrategia con
al menos 5% mensual (≈60% anual)? La respuesta corta con la evidencia actual es no
(ver sección 2); esta propuesta reemplaza la meta de retorno por una meta de
riesgo/retorno que sí se puede verificar.

## 1. Primero, la aritmética de la meta original

- 5% mensual compuesto = **79.6% anual** (1.05¹² = 1.796). El 60% anual equivale a
  ≈4.0% mensual compuesto. Son metas distintas.
- Resultados de este repositorio (todos **descriptivos, en simulación**, 2022-09 a
  2026-12, `RESULTADOS_P0.md` y `RESULTADOS_GRILLA.md`):

| Portafolio | CAGR | Max DD | Sharpe | Calmar | DSR |
|---|---|---|---|---|---|
| P0 (producción 13/10/7, 3 buckets) | 21.3%–22.6% | 12.7%–13.1% | 1.37–1.50 | 1.78 | 0.67 |
| Mejor Calmar de la grilla (grilla_006: 0/30/20/50 A/B/C/D) | 24.1% | 8.0% | 1.83 | 3.01 | 0.87 |
| Mejor DSR de la grilla (grilla_011: 0/40/20/40) | 25.9% | 9.1% | 1.84 | 2.86 | 0.875 |
| SPY comprar y mantener | 17.7% | 19.0% | 1.09 | — | — |

- **Ninguna de las 148 configuraciones supera DSR 0.95**, el umbral que este
  proyecto exige para hablar de ventaja distinguible del azar (EXP-003/004/005).
  La grilla es "prometedora, no concluyente".

## 2. Qué haría falta para 60% anual (cuenta simple, aproximación lineal)

Escalar con apalancamiento multiplica retorno **y** caída por el mismo factor
(aproximación: ignora costo de financiamiento, que empeora el resultado).
Apalancamiento necesario ≈ 60% / CAGR:

| Base | CAGR | Apalancamiento para 60% | Max DD resultante (en la muestra) |
|---|---|---|---|
| P0 | 21.3% | ≈2.8× | ≈37% |
| grilla_006 | 24.1% | ≈2.5× | ≈20% |
| grilla_011 | 25.9% | ≈2.3× | ≈21% |

Y esos son los mejores casos *dentro de la muestra*. Si hacia adelante el
rendimiento real fuera la mitad (lo habitual cuando se pasa de simulación a vivo
tras probar 148 variantes; supuesto mío, no medido aquí), habría que **duplicar**
el apalancamiento para el mismo 60% y la caída esperada rondaría 40%–70%. Con los
buckets reales (riesgo_alto tuvo 26% de caída en simulación) puede ser peor.
**Conclusión: 60% anual no es una meta de diseño razonable con lo que está
validado; es una meta que exige un nivel de riesgo que el cliente no vería venir.**

## 3. Meta propuesta (a validar con el autor)

| Nivel | Retorno anual neto | Max DD | Sharpe | Calmar |
|---|---|---|---|---|
| **Meta base** | 12%–18% | ≤ 15% | ≥ 1.0 | ≥ 1.0 |
| **Meta ambiciosa** (solo si el vivo la confirma) | 20%–25% | ≤ 12% | ≥ 1.3 | ≥ 1.5 |
| **Límites duros** | — | revisión a 10%, reducir riesgo a 15%, detener a 20% | — | — |

Racional: la meta base es lo que la simulación sugiere **después de un descuento
fuerte** (sobreajuste, costos, supervivencia); la ambiciosa es lo que la simulación
mostró sin descuento. Se mide **neto de costos** y con el drawdown como restricción
primaria, no como adorno. Los números del nivel base son una propuesta mía; el autor
decide.

## 4. Cómo se llegaría (sin forzar un número de retorno)

1. **Repartir entre estrategias de baja correlación** con reglas fijadas antes de
   ver datos (el patrón de EXP-008: más peso a D baja el drawdown y sube el
   Calmar). Antes, resolver por qué Mean Reversion se revirtió en producción
   (ADR 0026/0027) y por qué el piloto actual (ADR 0044) entra poco (la salida
   pisa la entrada en el 88% de los días que cumplen la entrada).
2. **El tamaño de posición es el control de riesgo principal:** asignar solo una
   fracción del capital a las estrategias más volátiles (EXP-005: ~−40%/−49%
   de caída máxima diaria en simulación).
3. **Sin apalancamiento** hasta que el vivo cumpla la meta base durante
   un periodo largo.

## 5. Compuertas de validación hacia adelante (antes de subir capital)

| Compuerta | Condición mínima |
|---|---|
| Historia viva | ≥ 6 meses (preferible 12) con el portafolio candidato corriendo en paper |
| Rendimiento vivo | Sharpe ≥ 0.5 y Max DD ≤ 15% en ese periodo, neto de costos |
| No degradación | Sharpe vivo no menor a la mitad del Sharpe simulado (si lo es, se investiga antes de seguir) |
| Muestra de señales | ≥ 20–30 señales ejecutadas por estrategia (criterio de ADR 0044) |
| Estadística | Reportar DSR del conjunto con el número real de variantes probadas; no llamar "validado" por debajo de 0.95 |
| Costos reales | Comparar fricción real contra la supuesta (0.1% por lado) en el vivo |

Si se incumple una compuerta: no se sube capital y se documenta el motivo, igual que
un resultado negativo de cualquier experimento.

## 6. Qué NO se está proponiendo

- No se cambian pesos de producción ni se promueve ninguna estrategia (regla de
  `PROPUESTA.md`: "ningún resultado positivo promueve automáticamente una
  estrategia").
- No se prometen rendimientos: todo lo de arriba es simulación sobre ~4.2 años,
  con la limitación de que EXP-003 no encontró ventaja distinguible del azar en
  los 3 buckets de producción.

## 7. Decisiones que le tocan al autor

1. ¿Se adopta la meta base (12%–18% neto, Max DD ≤ 15%, Sharpe ≥ 1) o se prefiere
   otra combinación de retorno y caída máxima?
2. ¿Los límites duros de drawdown (10% / 15% / 20%) están bien, o se quiere más
   conservador?
3. ¿Se permite alguna vez apalancamiento? (Recomendación: no, hasta cumplir las
   compuertas.)
