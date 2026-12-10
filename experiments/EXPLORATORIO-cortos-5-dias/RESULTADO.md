# Resultado — 3 cortos simulados a 5 sesiones (DAN, BHF, WAFD)

**Evaluado el 2026-12-10 (cierre).** Reglas: `PREREGISTRO.md` (fijado el 2026-12-04 antes de la
apertura). Datos: Release `data-2026-12-10` (`data-raw.tar.gz`), precios SIN ajustar; última
barra 2026-12-10 en los 43 símbolos y ningún cierre NaN. Solo papel: ningún dinero ni broker.

**Operación simulada:** corto de $1,000 nominales por acción; entrada = apertura del 2026-12-04;
salida = cierre del 2026-12-10 (5 sesiones); sin stops; costos 0.1% por lado (0.2% ida y vuelta).
No modelados: costo de préstamo, disponibilidad de acciones para prestar, dividendos ni liquidación forzada.

## Resultado de cada corto (un número positivo = el precio bajó)

| Acción | Entrada (apertura 12-04) | Salida (cierre 12-10) | Antes de costos | Después de costos | Mayor alza contra la entrada | Mejor baja |
|---|---|---|---|---|---|---|
| DAN | $20.99 | $19.40 | +7.58% | +7.38% | +0.81% | −7.77% |
| BHF | $44.84 | $31.91 | +28.84% | +28.64% | +1.04% | −29.59% |
| WAFD | $25.79 | $24.67 | +4.32% | +4.12% | +0.31% | −5.23% |
| **Promedio de las 3** | | | **+13.58%** | **+13.38%** | | |

- **Cuántos de los 3 ganaron:** 3 de 3 (después de costos).
- **Peor movimiento adverso:** +1.04% (BHF, el máximo alza contra la entrada). Ningún corto estuvo cerca de un stop razonable.
- **Mejor baja durante la ventana:** −29.59% (BHF).

## Comparaciones fijadas de antemano

| | Después de costos |
|---|---|
| 3 acciones seleccionadas (promedio) | +13.38% |
| Grupo de control (otras 39 de la lista fijada, en corto, igual ponderadas) | +3.70% (antes de costos +3.90%) |
| SPY comprado en la misma ventana | −4.17% (después de costos −4.37%) |

- En el grupo de control, **31 de las 39** acciones también ganaron como corto: la ventana fue de mercado a la baja (SPY −4.17%), lo que favorece a cualquier corto. Su mediana fue +4.96% antes de costos y su mejor acción +21.36%.

## Qué NO se puede concluir

- **Con 3 acciones en una sola ventana de 5 sesiones no se puede concluir nada estadístico.** Que las 3 hayan ganado no justifica abrir cortos reales, y no los descarta (regla de lectura del pre-registro).
- **BHF explica la mayor parte del resultado y no vino de las señales técnicas.** El 2026-12-07 cayó 18.3% en un día porque Brighthouse canceló la compra de $4,100 millones por Aquarian Capital (el comprador no consiguió el financiamiento antes del 6 de diciembre). Es un evento corporativo, no una señal de precio; y habría tenido el signo contrario si el trato hubiera avanzado (un corto sobre una empresa con una oferta pendiente pierde cuando el trato se cierra).
- **Sin BHF**, el promedio de DAN y WAFD es **+5.75%** después de costos, contra +3.70% del control y una mediana de control de +4.96% (antes de costos): una diferencia pequeña, dentro del ruido de un grupo de 39 con un máximo de +21%.
- La ventana fue bajista para todo el mercado (SPY −4.17%): no se separa lo que aportó la señal de lo que aportó el mercado.
- Los 3 valores se eligieron por señales técnicas bajistas con datos hasta el 12-03; las señales fundamentales y de comportamiento no se evaluaron.

## Notas de registro (transparencia)

- Después de la entrada se agregaron (a pedido del autor, ver `PREREGISTRO.md`, adenda del 2026-12-04/05) una vista de cartera combinada y un trailing stop simulado recalibrado con ATR. **El stop nunca se activó**, así que el resultado coincide con el de la regla original sin stops. Bitcoin formó parte del seguimiento hasta el 2026-12-06 y se retiró a pedido del autor; no entra en este resultado.
- Los números coinciden con los del seguimiento diario (`scripts/seguimiento_cortos.py`, Yahoo Finance): +13.38% neto en la cartera de 3.
