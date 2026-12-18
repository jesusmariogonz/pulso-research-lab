# EXP-014 — Bitácora

## 2026-12-18 — Pre-registro bloqueado

Nace de una decisión del usuario, tomada después de revisar el estado
real de EXP-005, Cortos y EXP-008 (este último encontrado al refrescar
un clon desactualizado de `pulso-research-lab`, que originalmente
había ocultado 6 experimentos más recientes). El usuario decidió
operar las tres en la cuenta demo de eToro ($100,000 USD virtuales),
anulando explícitamente la regla propia de Cortos que prohibía
conectarlo a cualquier bróker.

Verificado antes de escribir el pre-registro:
- EXP-005: validación hacia adelante en -36.43% acumulado al
  2026-12-14 (empeoró desde una lectura anterior de -17.49%).
- Cortos: discrepancias entre las reglas dictadas de memoria y lo
  documentado — calendario lunes-viernes solo desde cohorte 2, stop
  de 2.5×ATR agregado como parche no calibrado un día después de la
  cohorte 1 (no diseño original).
- EXP-008: la única configuración `VALIDATED` del lab (grilla_011,
  DSR 0.875) es una mezcla de 3 estrategias (40% Mediano Plazo, 20%
  Riesgo Alto, 40% Mean Reversion RSI2), no una señal única — y el
  componente Mean Reversion ya había sido retirado de producción
  antes por causa (ADR 0026/0027).

**Bloqueante actual**: ninguna operación se coloca todavía. Falta:
1. Confirmar que la cuenta demo nueva de eToro ya existe con el
   balance de $100,000 USD.
2. Decidir cómo se reparte el capital de esta cuenta entre las tres
   patas (EXP-005, Cortos, mezcla EXP-008) — el pre-registro no fija
   todavía un monto por pata.
3. Verificar disponibilidad de símbolos del universo (S&P 1500 para
   EXP-005/Cortos, universos específicos por bucket para la mezcla
   EXP-008) contra el catálogo de instrumentos de eToro.

Cada entrada futura debe registrar, por señal y por pata: si se
ejecutó o no (y por qué si no), slippage real vs. cotizado, y
cualquier rechazo — mismo criterio que EXP-007.

## 2026-12-18 — Ejecución desatendida confirmada; IBKR cerrado

El usuario confirmó: EXP-014 corre desatendido (sin aprobación por
operación, a diferencia de EXP-007), con documentación exhaustiva como
contraparte — ver sección nueva en `PREREGISTRATION.md`.

Mismo día, se cerraron manualmente las 4 posiciones reales que
quedaban abiertas en el motor IBKR en vivo de `algo_trading_platform`,
ahora apagado: VNQ (largo_plazo, 3 acciones, +$1.68), DBC (largo_plazo,
9 acciones, +$2.97), BILL (riesgo_alto, 3 acciones, +$0.54), WOLF
(riesgo_alto, 4 acciones, +$5.80) — vía
`/admin/live/cerrar-posicion-manual`, verificado en cero contra
`/live/posiciones-reales` tras cada cierre. P&L total de cierre:
+$10.99.

**Pendiente**: construir la tarea programada diaria desatendida y la
integración con jgonzalez.app (nuevo motor/tablero para las 3 patas de
EXP-014, reemplazando lo que mostraban las rutinas ahora apagadas).

El estado final de los 5 sistemas retirados (motor IBKR en vivo, paper
trading simulado, los 3 pilotos de Mean Reversion, EXP-005 Paper
Portfolio y la serie de Cortos semanales) quedó documentado en
`CIERRE-SISTEMAS-ANTERIORES.md`, antes de quitarlos del sitio público.

## 2026-12-18 — Primera ejecución real: 14 compras de EXP-005 en eToro

Señal generada con `scripts/exp014_senal_exp005.py` (reusa
`detectar_senales`/`BUCKET_CONGELADO` de `prl.reverse_winners`, cartera
vacía por ser el primer día), fecha de datos 2026-12-17 (última sesión
cerrada), no es día de rebalanceo. 15 símbolos candidatos, repartidos
en partes iguales sobre la asignación de esta pata (US$498.25 / 15 ≈
US$33.22 cada uno), ejecutados vía `prepare-trade`/`place-trade` contra
la cuenta demo de eToro (misma cuenta demo existente del usuario, no
una nueva):

| Símbolo | Resultado | Unidades | Precio prom. | Invertido (USD) |
|---|---|---|---|---|
| ABR | ejecutada | 40.286199 | 0.8243 | 33.21 |
| AGNT | ejecutada | 14.443478 | 2.00 | 28.89 |
| COIN | ejecutada | 0.357511 | 92.89 | 33.21 |
| DCH | **rechazada** | — | — | — |
| DFH | ejecutada | 4.807525 | 6.89 | 33.12 |
| DY | ejecutada | 0.180288 | 184.22 | 33.21 |
| LEU | ejecutada | 0.437681 | 75.80 | 33.18 |
| MARA | ejecutada | 6.935281 | 4.76 | 33.01 |
| NVDA | ejecutada | 0.244139 | 136.03 | 33.21 |
| PLAB | ejecutada | 1.687150 | 19.65 | 33.15 |
| QDEL | ejecutada | 4.173366 | 7.95 | 33.18 |
| RH | ejecutada | 0.553574 | 59.97 | 33.20 |
| ROCK | ejecutada | 1.280154 | 25.91 | 33.17 |
| VRRM | ejecutada | 22.295302 | 1.46 | 32.55 |
| WHR | ejecutada | 1.485024 | 22.35 | 33.19 |

**DCH rechazada**: `prepare-trade` devolvió "instrument 'DCH' was not
found" — el símbolo no existe en el catálogo de eToro (posible
renombre/deslistado). No se reintentó con otro ticker; se registra
como señal no ejecutable, siguiendo la regla de EXP-007/014 de
registrar toda señal, se ejecute o no.

**Total invertido**: US$459.48 en posiciones + US$14.00 en comisiones
(14 × $1) = US$473.48 de los US$498.25 asignados a esta pata. Efectivo
restante: ≈US$24.77 (no se repartió a DCH al rechazarse).

**Incidente operativo**: el primer intento de colocar las 14 órdenes
en un solo lote de `place-trade` falló completo — los 14 tokens de
`prepare-trade` expiraron (ventana de ~2 minutos) antes de poder
usarse, porque procesar las 15 confirmaciones tomó demasiado. Nada se
envió (confirmado con el mensaje de error de cada token expirado). Se
resolvió repitiendo `prepare-trade`+`place-trade` en lotes de 4
símbolos, inmediatamente uno tras otro — así sí alcanzó el tiempo.
Relevante para la tarea programada diaria: debe colocar las órdenes en
lotes pequeños, no todas de una vez.

**Permiso permanente**: por pedido explícito del usuario, se agregó
`mcp__Etoro_MCP__prepare-trade` y `mcp__Etoro_MCP__place-trade` a
`~/.claude/settings.json` (permisos globales) para que no vuelvan a
pedir aprobación — consistente con la decisión de ejecución
desatendida de esta misma fecha.

**Pendiente**: Cortos y la mezcla EXP-008 no tuvieron señal ejecutable
hoy (Cortos: no es lunes de fijación; mezcla EXP-008: cero señales en
B/C/D). Falta construir la tarea programada que repita este proceso
automáticamente cada día de mercado.
