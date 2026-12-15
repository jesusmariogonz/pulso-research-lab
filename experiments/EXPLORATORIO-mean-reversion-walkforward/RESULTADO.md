# Resultado — walk-forward de Mean Reversion RSI(2) con datos hasta 2026-12-15

**EXPLORATORIO, solo papel.** Reglas fijadas antes de correr: `PREREGISTRO.md` (commit `0c560f5`). Script: `scripts/mr_walkforward.py`.
Datos congelados en `datos_congelados.parquet` (SHA-256 de contenido `de2b86579fde85f1…`), 119 símbolos incl. SPY,
Yahoo `auto_adjust=False`. Costos 0.1% por lado. **Sesgo de supervivencia sin corregir** (universo de hoy): sobreestima todo.

## Veredicto según la regla fijada de antemano
La regla pedía Sharpe OOS rodante > 0.5, ≥ 70% de ventanas positivas **y** IC 95% por bloques de mes del retorno medio
por operación que excluya 0. **Ninguna variante la cumple, ni siquiera con el sesgo de supervivencia a su favor.** Conclusión:
**sin evidencia suficiente** de ventaja (no es lo mismo que "se demostró que no funciona").

| Variante / ejecución | Ops | Retorno medio neto por op | Ganadoras | Factor de ganancia | Peor op | IC 95% (bloques de mes) | Sharpe OOS rodante (32 ventanas) | Ventanas positivas | Peor ventana |
|---|---|---|---|---|---|---|---|---|---|
| A_orig / cierre | 2735 | 0.072% | 64.2% | 1.07 | -34.0% | [-0.16%, 0.28%] | 0.15 ± 1.18 | 46.9% | -27.2% |
| B / cierre | 4591 | 0.097% | 62.1% | 1.06 | -40.0% | [-0.14%, 0.33%] | 0.30 ± 1.25 | 50.0% | -38.0% |
| C / cierre | 6896 | -0.033% | 51.2% | 0.97 | -77.3% | [-0.18%, 0.11%] | -0.06 ± 1.23 | 50.0% | -30.9% |
| A_orig / apertura | 2872 | 0.036% | 63.8% | 1.04 | -34.2% | [-0.17%, 0.22%] | 0.02 ± 0.98 | 43.8% | -26.0% |
| B / apertura | 5190 | -0.089% | 60.4% | 0.95 | -42.9% | [-0.32%, 0.15%] | -0.28 ± 1.12 | 40.6% | -40.4% |
| C / apertura | 6589 | -0.092% | 50.7% | 0.92 | -86.5% | [-0.29%, 0.10%] | -0.35 ± 1.14 | 43.8% | -47.2% |

## ¿ADR 0026 o EXP-008?
Mis Sharpes en las **mismas 5 ventanas del ADR 0026** (réplica A_orig, ejecución al cierre):

| Sharpe OOS | v1 nov-24→may-25 | v2 mar-25→sep-25 | v3 jul-25→ene-26 | v4 nov-25→may-26 | v5 mar-26→sep-26 | promedio |
|---|---|---|---|---|---|---|
| ADR 0026 | +0.45 | +0.44 | −1.54 | +0.46 | +0.03 | **−0.03** |
| Esta réplica A_orig | +0.83 | −0.00 | −1.67 | +0.40 | −0.61 | **−0.21** |
| Variante B | +1.04 | +0.77 | −0.78 | −1.55 | −0.06 | −0.12 |
| Variante C | +0.91 | +0.40 | −1.12 | −1.31 | +1.71 | +0.12 |

- **La ventana 3 (jul-25→ene-26) sale mala en las dos** (−1.67 aquí, −1.54 en el ADR): ese patrón se reproduce.
- **El +0.85 de EXP-008 no se reproduce.** Esta réplica queda cerca de cero/negativa, más cerca del ADR 0026.
- **Advertencia importante:** no es una comparación idéntica. Mi simulación es un portafolio simple de 10 posiciones; el ADR 0026 y EXP-008
  usaron sus propios arneses y el ADR midió también el efecto sobre el portafolio completo. Además **no pude reproducir el
  conteo de operaciones del ADR 0026** (157 operaciones en 36 meses vs. 676 en el mismo periodo, 1-nov-2023→1-nov-2026, con esta réplica y sin límite de posiciones) y no pude aislar la causa (datos, universo o implementación). Con esto se puede decir que **mis datos de hoy
  respaldan el hallazgo del ADR 0026 (sin ventaja clara) y no el de EXP-008**, pero no que la contradicción esté zanjada.

## La variante C (salida clásica "cierre por encima de la SMA5")
En el histórico largo es la **peor** de las tres (en las 5 ventanas recientes su promedio es mejor por una sola ventana, la v5): 6896 operaciones, retorno medio **-0.033%** neto por operación,
factor de ganancia 0.97, y sin stop sufre en caídas fuertes (peor operación -77.3%, PENN en marzo de 2020).
Sí produce muchas más operaciones (que era el punto: llegar a una muestra rápido), pero con esta evidencia no hay ventaja neta de costos.

## Otros hallazgos
- **La ejecución importa:** si se compra a la apertura del día siguiente en vez de al cierre de la señal, B y C pasan a retorno medio negativo
  (B -0.089%, C -0.092%) y A_orig casi desaparece (+0.036%). La ventaja aparente depende de ejecutar al cierre.
- **Costos:** el retorno medio bruto por operación es de ~0.1–0.3%; los costos de ida y vuelta (0.2%) se lo comen casi todo.
- **Cola reciente (30-sep-26 → hoy):** A_orig +0.56% (1 operación), B -25.6%, C -20.6% mientras SPY -9.6%: la caída de este trimestre pegó fuerte a las variantes con entrada prioritaria.

## Limitaciones
Sesgo de supervivencia; universo con muchas acciones especulativas listadas recientemente (muestra corta de historia); portafolio simulado con peso
constante 1/10 por posición (aproximación del "10% del equity de entrada" del pre-registro); un solo juego de parámetros sin ajustar (no hay sobreajuste, pero tampoco
exploración); resultados por bloques de mes no eliminan la dependencia entre crisis (2020, 2022, 2025-26). Sin revisión independiente.
