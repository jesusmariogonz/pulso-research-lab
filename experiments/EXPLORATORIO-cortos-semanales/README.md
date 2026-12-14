# Serie semanal de cortos exploratorios — registro de reglas y cambios

**EXPLORATORIO, solo papel, sin fundamento científico** (ver `../EXPLORATORIO-cortos-cohorte-2/README.md`).

## Cambio de regla 2026-12-14: capital compuesto
- **Antes (decidido 2026-12-14 04:35 UTC):** cada cohorte semanal entraba con 5,000 MXN independientes.
- **Ahora (a pedido del usuario, 2026-12-14, ANTES de que existiera ninguna cohorte posterior a la 2):** cada cohorte entra con
  **todo el efectivo con que terminó la anterior**, es decir, capital previo + P&L neto (con stop y costos 0.1%/lado) una vez
  vendidas las posiciones. La cohorte 2 arranca con 5,000 MXN = US$250 (20.00 MXN/USD) y no cambia.
- La simulación es en USD. Los MXN son solo referencia al tipo de cambio de cada cohorte; el movimiento del peso no es parte del P&L.
- Si la cohorte previa no está cerrada al fijar la nueva, el script aborta (no inventa el capital).
- Efecto: las pérdidas reducen y las ganancias aumentan el tamaño de la siguiente semana, así que el acumulado compone.
  Con 1 observación por semana sigue sin haber significancia estadística. Posiciones cada vez más chicas (o más grandes) no son comparables entre semanas en dólares: comparar por %.
