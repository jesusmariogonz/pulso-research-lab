# Cortos exploratorios — cohorte 2 (semana 2026-12-14 → 2026-12-18)

**Etiqueta: EXPLORATORIO, solo papel.** No se abre ninguna posición real ni se conecta a ningún broker.
Fijado el **2026-12-14 antes de la apertura** (con datos hasta el cierre del 2026-12-11), antes de
conocer ningún precio de la ventana evaluada. Continúa el experimento `EXPLORATORIO-cortos-5-dias`
(resultado final en su `RESULTADO.md`) a pedido del usuario: seguir evaluando cortos.

## Capital
**5,000 MXN** de papel. Se convierte a **US$250 a 20.00 MXN/USD** (cierre del 2026-12-11: 19.9995,
redondeado) y se reparte en 3 cortos de **US$83.33 (≈1,666.67 MXN)** cada uno, sin apalancamiento.
El tipo de cambio queda FIJO: no se modela el movimiento peso/dólar. Las fracciones de acción se
permiten (es papel; en un broker real una posición tan chica quizá no sería viable).

## Selección (fijada hoy, filtro reconstruido)
- Script versionado: `scripts/seleccion_cortos.py`. **Los umbrales son una reconstrucción mía**: el filtro
  del 12-04 se definió en un chat y no quedó en código, así que esta cohorte no es comparable
  estrictamente con la anterior.
- Universo: S&P 1500 (`data/universes/sp1500_short_pressure.txt`), 1,423 acciones con datos completos al 12-11.
- Criterios (1 punto c/u): cierre < SMA50 < SMA200; rendimiento a 63 y 126 sesiones por debajo de SPY;
  ruptura (cierre bajo el mínimo de 20 sesiones) con volumen > 1.5× el promedio, en las últimas 5 sesiones;
  más días de caída ≤ −2% en las últimas 20 sesiones que en las 20 previas (y al menos 2).
  Fundamentales, interés corto, insiders y noticias NO se evaluaron.
- Excluidas: las posiciones abiertas de EXP-005, de los motores de paper y del motor en vivo, y **la cohorte
  anterior (DAN, BHF, WAFD)**: BHF se movió por un evento puntual (cancelación de la compra de Aquarian) y
  repetirla mezclaría eventos con la señal.
- 54 acciones cumplieron 4 de 4 (52 tras excluir BHF y WAFD; DAN ya no cumple, 2 de 4). **Selección: las 3 con peor
  rendimiento a 126 sesiones contra SPY: RH, FIS, FLG.** Grupo de control: las otras 49 con 4/4
  (`lista_fijada_2026-12-14.csv`), cortos igual ponderados; y SPY.

## Operación simulada
- Entrada: **apertura oficial del 2026-12-14**.
- Salida: **cierre del viernes 2026-12-18**, salvo que se active el stop antes.
- Stop: trailing de cortos, distancia = 2.5 × ATR(14) en % del precio, **recalculado a diario**, nivel
  solo descendente (el mismo de la cohorte anterior; ahora fijado ANTES de entrar). Se activa si el máximo de una
  barra posterior lo toca; llenado al nivel, o a la apertura si abre con gap por encima. Se reporta también el
  resultado sin stop.
- Costos: 0.1% por lado. NO modelados: préstamo de acciones, disponibilidad, dividendos, liquidación forzada.
- Retorno de un corto = (entrada − salida) / entrada.

## Regla de lectura (fijada)
3 acciones en 5 sesiones **no permiten concluir nada estadístico**. Se reporta retorno de cada corto y
del promedio (bruto/neto, con y sin stop), control y SPY, y el mayor movimiento adverso. La referencia previa
sigue siendo que el filtro bajista no mostró poder predictivo en pruebas históricas con sesgo de supervivencia.

## Adenda 2026-12-14 (ANTES de la apertura, a pedido del usuario): el capital es el efectivo final de la cohorte 1
El pre-registro original (commit `4c760d3`, se conserva en el historial) fijaba **5,000 MXN = US$250**. El usuario pidió que la
serie use como capital **lo que quedó en efectivo al final de la semana anterior**. La cohorte 1 se simuló con $1,000 por acción
($3,000 nominales) y terminó con **+13.38% neto (+$401.40)**; el usuario la había pensado en pesos (1,000 MXN por acción), y como el
retorno es el mismo en %, se re-expresa en pesos: 3,000 MXN × 1.1338 = **3,401.40 MXN ≈ US$170.07 a 20.00 MXN/USD**, repartidos en
3 cortos de ≈ US$56.69. Cambia SOLO el tamaño; la selección (RH, FIS, FLG), el filtro, el stop, los costos y las fechas no cambian.
Es una re-denominación (la cohorte 1 realmente se simuló en dólares), no una cifra observada en pesos.
