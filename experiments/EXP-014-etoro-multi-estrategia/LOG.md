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
