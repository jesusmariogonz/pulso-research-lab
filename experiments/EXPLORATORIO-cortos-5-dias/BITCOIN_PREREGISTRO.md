> **Retirado el 2026-12-06**, a pedido explícito del usuario, antes de que
> la ventana cerrara (cerraba el 2026-12-09). Este documento NO se edita:
> queda como la fuente primaria de lo que se pre-registró. El último
> estado registrado antes de retirarlo está en la sección 10 de
> `README.md` de este mismo directorio.

# Experimento exploratorio — corto simulado de Bitcoin a 5 días

**Etiqueta: EXPLORATORIO, solo papel.** Sin dinero real ni broker. Fijado el
**2026-12-04 ~18:58 UTC (13:58 ET)**, antes de conocer ningún precio posterior.
Hipótesis del usuario: "va a bajar". Esto es UNA observación: un resultado, sea cual
sea, no demuestra ni refuta que alguien pueda anticipar la dirección de Bitcoin.

## Prueba oficial (la que cuenta)
- Instrumento: BTC-USD (Yahoo Finance, barras de 1 hora).
- **Entrada: precio al momento del registro = 49,003 USD** (cierre de la barra de
  las 18:00 UTC del 2026-12-04, leída a las 18:58 UTC).
- **Salida: 120 horas después**, cierre de la barra de las 18:00 UTC del
  **2026-12-09** (Bitcoin opera 24/7: 5 días corridos).
- Corto de $1,000 de valor nominal, sin apalancamiento, sin stops.
- Costos: 0.1% por lado sobre el nominal. NO modelados: costo de financiamiento o
  préstamo del corto, liquidación forzada, diferencias entre exchanges.
- Retorno del corto = (precio de entrada − precio de salida) / precio de entrada.
- Se registran también el precio más alto y el más bajo de la ventana (movimiento
  adverso máximo) con las barras de 1 hora.

## Referencia retrospectiva (NO cuenta como prueba)
Pedido del usuario: "como si lo hubiéramos comprado en la mañana". Entrada hipotética
en la apertura de la sesión de EE. UU. (14:00 UTC, **51,812 USD**). A las 18:58 UTC
ese corto ya iría ganando ≈ +5.4% — pero esa caída ya ocurrió cuando se escribe esto,
así que es una ganancia conocida de antemano, no una predicción. Se reporta al final
solo para comparar; no se usa para concluir nada.

## Lectura (fijada)
Una sola ventana de 5 días no permite concluir nada estadístico. Bitcoin puede
moverse ±10% en pocos días en cualquier dirección; en un corto real, un alza fuerte
puede generar pérdidas mayores a lo invertido o liquidar la posición.
