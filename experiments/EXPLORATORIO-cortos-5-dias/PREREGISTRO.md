# Experimento exploratorio — 3 cortos simulados a 5 sesiones

**Etiqueta: EXPLORATORIO, solo papel.** No se abre ninguna posición real ni se
conecta a ningún broker. Fijado el **2026-12-04 a las 05:5x ET (antes de la
apertura)**, antes de conocer ningún precio de la ventana evaluada. Pregunta del
usuario: ¿acciones que cumplen señales técnicas bajistas y NO están en EXP-005 caen
en 5 sesiones, y valdría la pena abrir cortos?

## Selección (fijada hoy)
- Universo: S&P 1500 con datos completos al cierre del 2026-12-03 (1,476 acciones).
- Criterios técnicos (definiciones en el chat del 2026-12-04): tendencia bajista,
  momentum negativo contra SPY a 3 y 6 meses, ruptura a la baja con volumen en las
  últimas 5 sesiones, caídas más grandes y frecuentes. Las señales fundamentales y de
  comportamiento (utilidades, deuda, insiders, interés corto, noticias) NO se evaluaron:
  no hay datos.
- Excluidas: las 60 posiciones de EXP-005 y las que hoy pasan su bucket.
- **Selección: las 3 con más criterios cumplidos** (4 de 4: DAN, BHF, WAFD, NBHC).
  Desempate fijado: mayor debilidad contra el SPY a 6 meses → **DAN, BHF, WAFD**.
- **Grupo de control:** las otras 39 acciones de la lista fijada
  (`lista_fijada_2026-12-04.csv`), en corto igual ponderado; y SPY.

## Operación simulada
- Corto de $1,000 de valor nominal por acción, sin apalancamiento.
- Entrada: **apertura oficial del 2026-12-04** (la decisión se tomó con el cierre del
  12-03; no se usa el cierre del día de la señal).
- Seguimiento: cierres de las sesiones 12-04, 12-07, 12-08, 12-09 y 12-10. Salida:
  **cierre del 2026-12-10** (5 sesiones), sin stops.
- Costos: 0.1% por lado (comisión + slippage) sobre el nominal. NO modelados: costo de
  préstamo de acciones, disponibilidad real para pedir prestado, dividendos que un
  corto debe pagar, ni liquidación forzada. Se usan precios sin ajustar.
- Retorno de un corto = (precio de entrada − precio de salida) / precio de entrada.
- Se registran también el mayor alza y la mayor baja de cada acción contra la entrada
  durante la ventana (máximo movimiento adverso), para entender qué habría hecho un
  stop; no se aplica ninguno.

## Qué se reportará (sin ajustar después)
Retorno de cada corto y del promedio, antes y después de costos; el del grupo de
control y el del SPY (para ver si la señal aporta algo vs. el simple movimiento del
mercado); cuántos de los 3 ganaron; el peor movimiento adverso.

## Regla de lectura (fijada)
Con 3 acciones y 5 sesiones **no se puede concluir nada estadístico**: un resultado
positivo o negativo no justifica abrir ni descartar cortos reales. Sirve para ver la
mecánica y el tamaño de los movimientos. Los resultados previos del chat (el filtro
bajista no predijo caídas en simulaciones históricas con sesgo de supervivencia)
siguen siendo la referencia.

## Adenda (2026-12-04, DESPUÉS de la entrada): cartera combinada y trailing stop
A pedido del usuario se agregó (a) una vista de cartera que suma el P&L no realizado de las
3 acciones y Bitcoin ($1,000 nominales cada una) y (b) un trailing stop de cortos simulado:
nivel = cierre más bajo desde la entrada × (1 + 6% en acciones, 10% en Bitcoin); solo baja;
se activa si el máximo de una barra posterior lo toca (llenado al nivel o a la apertura si hay
gap). **Esto no estaba en el pre-registro original ("sin stops") y se fijó con Bitcoin ya a la
baja**; los porcentajes son una elección no calibrada. El resultado sin stops se sigue
reportando. Implementación: `scripts/seguimiento_cortos.py` (`simular_stop`).

**Actualización 2026-12-05:** a pedido del usuario el stop se **recalibra a diario**: distancia =
2.5 × ATR(14) en % del precio (recalculado con cada cierre diario, sin mirar el futuro) en lugar de
6%/10% fijos. El nivel sigue siendo solo descendente. El multiplicador 2.5 es una elección mía, no
optimizada. Con la volatilidad actual las distancias son anchas (≈8%–16%).
