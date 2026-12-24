# EXP-022 — LOG

## 2026-12-24 — Apertura inicial de P-β y P-γ

Capital: 30,000 MXN (~$1,507 USD al tipo de cambio del día, 19.91592
MXN/USD) repartido mitad y mitad entre P-β y P-γ ($753 USD cada uno).
P-α y R-005 no reciben capital nuevo aquí — ya corren en vivo dentro de
EXP-014 desde ~14-dic-2026 (patas "mezcla EXP-008" y "EXP-005").

Datos de `algo_trading_platform` refrescados antes de generar la señal
(estaban desactualizados al 18-dic; se corrió `src.data.download` para
los 3 universos relevantes + `src.indicators.compute` +
`src.indicators.relative_strength`, quedando al 23-dic real).

Señal del 22-dic-2026 (B y D sin señales en ninguno de los dos
candidatos; solo C — Riesgo Alto/trend following — disparó):

| Candidato | Symbol | Monto | Leg |
|---|---|---|---|
| P-β | U (Unity) | $48.60 | C_riesgo_alto |
| P-β | SHOP (Shopify) | $58.96 | C_riesgo_alto |
| P-γ | U (Unity) | $24.30 | C_riesgo_alto |
| P-γ | SHOP (Shopify) | $29.48 | C_riesgo_alto |

Las 4 órdenes se colocaron en cuenta **demo** vía
`mcp__Etoro_MCP__prepare-trade`/`place-trade`, con aprobación explícita
del usuario mostrando la vista previa completa de cada una (mismo
criterio que EXP-007, a diferencia del resto de EXP-014 que corre
desatendido). Las 4 quedaron `pending`/`WaitingForMarket` (mercado
cerrado al momento de colocarlas, 03:20 UTC) — no rechazadas. Pendiente
confirmar el fill real y registrar con `scripts/exp022_ejecutar.py
sembrar` (ver `estado_capital.json` → `ordenes_pendientes_primera_apertura`
para los comandos exactos).

Advertencia de eToro en las 4: instrumentos requieren W-8BEN en archivo
— riesgo de rechazo si no está, informativo únicamente en demo.
