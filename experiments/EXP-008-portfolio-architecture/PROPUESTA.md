# EXP-008 — Portfolio Architecture & Risk Efficiency

**Estado:** `IDEA, no iniciado` — propuesta guardada el 2026-12-02 a pedido
explícito, como **siguiente proyecto pendiente**. Nada de lo descrito aquí
se ha investigado, implementado ni corrido. No hay hipótesis pre-registrada
formalmente todavía: eso ocurre en el primer paso (ver "Para arrancar").

> **Número:** el autor lo nombró "EXP-006", pero EXP-006 ya existe (Strategy
> DNA) y EXP-007 también (piloto eToro). Se registra como **EXP-008**, el
> siguiente número libre. El nombre "Portfolio Architecture & Risk
> Efficiency" no cambia.

**Aislamiento total:** este experimento NO modifica producción, ni los
buckets productivos, ni sus reglas, ni la configuración de IBKR, ni el
dashboard productivo. Vive completamente aislado en este repositorio.

## Objetivo

Investigar si la combinación adecuada de estrategias cuantitativas
existentes puede mejorar la relación retorno/riesgo del portafolio actual.

## Contexto

El sistema actual de Trading Algorítmico tiene tres estrategias/buckets
productivos:

1. Time-Series Momentum + filtro Cross-Sectional Momentum
2. Trend Following
3. Momentum / Breakout

Estrategias/candidatas experimentales: Mean Reversion RSI(2), Donchian
Breakout, Risk Parity, el modelo de régimen/estrés multifactor de EXP-001,
y otras disponibles en Research Lab.

**El baseline oficial debe obtenerse directamente del código/resultados
canónicos del proyecto y NO escribirse manualmente.** No asumir ningún
número si existe una fuente canónica en el repositorio.

## Pregunta de investigación

¿Puede una asignación entre estrategias cuantitativas complementarias
mejorar el CAGR y/o el Calmar Ratio del portafolio actual, manteniendo el
Max Drawdown igual o inferior al baseline y sin leverage adicional?

## Hipótesis

- **H1:** una combinación de estrategias con baja correlación puede mejorar
  la eficiencia riesgo/retorno respecto al portafolio actual.
- **H0:** la combinación no mejora de manera robusta el portafolio actual
  una vez aplicadas las mismas fricciones, walk-forward y controles contra
  sobreajuste.

## Regla fundamental

**No optimizar pesos usando información del período OOS.** Toda decisión de
selección de pesos, parámetros o composición ocurre exclusivamente dentro
del período de entrenamiento. El OOS permanece completamente bloqueado. Si
existe cualquier riesgo de leakage, detener la ejecución y documentarlo.

## Estrategias a evaluar

Construir módulos/adaptadores para que todas produzcan una serie diaria
comparable de: equity, retorno diario, posición, exposición y drawdown.
Evaluar, cuando los datos estén disponibles:

- A. Time-Series Momentum
- B. Trend Following
- C. Momentum / Breakout
- D. Mean Reversion RSI(2)
- E. EXP-001 como overlay de régimen/riesgo (no necesariamente como
  estrategia independiente)
- F. Estrategia(s) de factores, únicamente si ya existe una implementación
  suficientemente madura en Research Lab

**No inventar una implementación** si no hay evidencia/código suficiente. Si
una estrategia no tiene una implementación limpia o comparable, NO
reconstruirla arbitrariamente: reportarla como "no disponible" y continuar
con las comparables.

## Portafolios a comparar (mínimo)

| ID | Portafolio |
|---|---|
| P0 | Baseline actual de producción |
| P1 | Equal Weight |
| P2 | Volatility Weight |
| P3 | Risk Contribution / Risk Parity |
| P4 | Calmar Optimization |
| P5 | Sharpe Optimization |
| P6 | Minimum Drawdown |
| P7 | Baseline + Regime Overlay |
| P8 | Mejor combinación restringida por robustez |

Los pesos se evalúan únicamente dentro del entrenamiento. No usar brute
force ilimitado: definir un presupuesto de búsqueda razonable y documentado.

## Restricciones

- Sin leverage adicional.
- Peso máximo por estrategia: **definirlo antes de ver los resultados**.
- Ninguna estrategia con peso 100%, salvo que el diseño lo justifique
  explícitamente.
- Evitar concentraciones artificiales y parámetros excesivamente
  específicos; penalizar complejidad.
- No escoger el ganador únicamente por CAGR.

## Walk-forward

Mismo estándar de validación que exige hoy Trading Algorítmico. Separación
estricta TRAIN → selección de pesos/parámetros; TEST/OOS → evaluación. Los
resultados OOS no retroalimentan la selección de pesos de ventanas
anteriores. Guardar los resultados de cada ventana y reportar: resultado
TRAIN, resultado OOS, diferencia TRAIN vs OOS, estabilidad de pesos y
estabilidad de ranking.

## Métricas obligatorias

- **Retorno:** CAGR, retorno anualizado, mejor año, peor año, tasa de
  aciertos mensual.
- **Riesgo:** Max Drawdown, drawdown promedio, duración del drawdown,
  volatilidad anualizada, VaR, CVaR.
- **Ajustadas por riesgo:** Sharpe, Sortino, Calmar.
- **Robustez:** número de operaciones, % de meses positivos, % de años
  positivos, correlación entre estrategias, correlación dinámica,
  desempeño por régimen, en crisis, en mercados alcistas y en bajistas.

**Métrica primaria:** `Calmar = CAGR / |Max Drawdown|`, pero nunca sola. La
decisión considera conjuntamente CAGR, Max DD, Sharpe, Calmar, estabilidad
OOS, estabilidad de pesos, sensibilidad a parámetros y correlación entre
estrategias.

## Umbrales de investigación (referencias, no objetivos garantizados)

| Nivel | CAGR | Max DD | Sharpe | Calmar |
|---|---|---|---|---|
| Bueno | ≥ 15% | ≤ 15% | ≥ 1.0 | ≥ 1.0 |
| Excelente | ≥ 20% | ≤ 12% | ≥ 1.2 | ≥ 1.5 |
| Excepcional | ≥ 25% | ≤ 10% | ≥ 1.5 | ≥ 2.0 |

No seleccionar automáticamente el resultado que cumpla el nivel más alto:
primero debe demostrar robustez OOS.

## Benchmarks (obligatorios)

Portafolio actual de Pulso, SPY Buy & Hold, QQQ Buy & Hold, 60/40 y el
benchmark diversificado actual del proyecto si existe una definición
canónica. Usar exactamente los benchmarks ya definidos por el proyecto
cuando existan.

## Pruebas de robustez (después del backtest principal)

1. Sensibilidad de parámetros
2. Sensibilidad de pesos
3. Walk-forward
4. Bootstrap
5. Análisis por subperiodos
6. Análisis de crisis
7. Estabilidad de la correlación
8. Monte Carlo de secuencia de retornos, si la infraestructura existente lo
   permite

El resultado NO es válido si depende de una zona extremadamente estrecha de
parámetros o pesos.

## Criterio de rechazo

Rechazar si: la mejora desaparece OOS; los pesos óptimos son extremadamente
inestables; depende de un único período; hay una mejora pequeña con un
incremento material de complejidad; depende de leverage; depende de un
único activo; o la mejora frente al baseline no es estadística/robustamente
defendible. **Un resultado negativo es válido. No forzar un ganador.**

## Entregables

1. Pre-registro  2. Contrato de implementación  3. Código reproducible
4. Tests  5. Datos/metadatos necesarios  6. `results.json`  7. Reporte
técnico  8. Appendix reproducible  9. Tabla comparativa de todos los
portafolios  10. Gráfica de equity curves  11. Gráfica de drawdowns
12. Frontera CAGR vs Max Drawdown  13. Heatmap de correlaciones
14. Evolución temporal de pesos  15. Resultado por ventana walk-forward

## Preguntas que el reporte final debe responder

1. ¿El portafolio actual sigue siendo la mejor combinación?
2. ¿Existe una combinación con mejor Calmar?
3. ¿Existe una combinación con mayor CAGR sin aumentar el Max DD?
4. ¿Qué estrategia aporta realmente diversificación?
5. ¿Qué estrategia parece redundante?
6. ¿Qué estrategia empeora el portafolio aunque individualmente gane dinero?
7. ¿La mejora sobrevive OOS?
8. ¿Los pesos son estables?
9. ¿Hay evidencia suficiente para considerar una nueva arquitectura?
10. ¿Debe ser `REJECTED`, `INCONCLUSIVE` o `VALIDATED`?

**No promover ninguna estrategia a producción automáticamente.** Si el
resultado es positivo, dejar solo una propuesta documentada para una futura
revisión humana.

**Prioridad:** ROBUSTEZ > REPRODUCIBILIDAD > CONTROL DE DRAWDOWN > CALMAR >
CAGR MÁXIMO.

## Para arrancar (pendiente, antes de tocar datos)

Notas de registro, no decisiones. El primer paso es convertir esta propuesta
en `PREREGISTRATION.md` + contrato de implementación, fijando antes de ver
resultados:

- Fuente canónica del baseline P0 y de los benchmarks (EXP-003 valida los
  3 buckets de producción; revisar si ahí o en `algo_trading_platform` está
  la serie diaria canónica).
- Peso máximo por estrategia, presupuesto de búsqueda (número total de
  pesos/parámetros probados, para corregir el DSR por intentos reales),
  ventanas train/OOS y fricciones.
- Inventario de qué estrategias (A–F) tienen implementación comparable;
  las que no, se reportan como "no disponible".
- Los umbrales "bueno/excelente/excepcional" (Max DD ≤ 10%-15%) son
  referencias; antes de correr nada, comparar con el Max DD histórico real
  del baseline para saber si son alcanzables sin leverage.
