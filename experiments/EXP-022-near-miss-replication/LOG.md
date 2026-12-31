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

## 2026-12-24 — Fills confirmados, stops y registro
Las 4 órdenes se ejecutaron en la madrugada del 24-dic (03:28-03:36 UTC): P-β U 51.20 ($48.32) y SHOP 179.62 ($58.95); P-γ U 51.30 ($24.21) y SHOP 179.63 ($29.48). Se registraron con exp022_ejecutar.py sembrar usando el monto invertido real. Estaban sin stop en eToro: se les puso el stop fijo de la señal (U 43.52, SHOP 153.53; PATCH 202), calculado sobre el precio esperado, no el fill. Los stops se ponen y se registran el mismo día del fill; el trailing de estas patas aún no tiene rutina de recálculo intradía.

## 2026-12-24 — P-γ descontinuado
A petición del usuario se deja solo P-β: con únicamente la pata C disparada, P-γ era una copia a mitad de tamaño de P-β y sus resultados no son evidencia independiente. Se enviaron las órdenes de cierre de U y SHOP de P-γ a las 19:04 UTC, con el mercado ya cerrado (cierre temprano de Nochebuena): quedaron waitingForMarket y ejecutan en la apertura del lunes 28-dic; mientras tanto conservan su stop. Pendiente: registrar con liquidar gamma. Desviación respecto al preregistro (n=4 candidatos): ahora son 3 candidatos observados (P-α, P-β, R-005); P-γ se reporta como retirado, no se borra del registro.

## 2026-12-24 — Ajuste diario P-β (cierre)
P-β: sin salidas ni compras (B y D sin señal). Stops subidos (PATCH 202): U 43.52→46.03, SHOP 153.53→157.22. P-γ no se procesó: está descontinuada (cierres de U y SHOP pendientes de ejecución el lun 28-dic; liquidar gamma al confirmarse). Efectivo P-β: B 225.90, C 41.33, D 376.50.

## 2026-12-28 — Ajuste diario P-β (cierre)
P-β: sin salidas ni compras. Stop subido (PATCH 202): U 46.04→46.25. P-γ: sus cierres de U (+0.93) y SHOP (−0.17) se ejecutaron el 28-dic de madrugada y ya están registrados con liquidar gamma; nada pendiente.

## 2026-12-29 — Ajuste diario P-β (cierre)
P-β compra XLE (leg B, trend following): $94.70 invertidos, fill 63.13, 1.500079 unidades, positionId 3661685820, stop inicial 60.10 (PATCH incluido en la orden). Comisión $0.14 + spread $0.18. Sin salidas ni cambios de stops. P-γ: nada pendiente (descontinuada).

## 2026-12-30 — Ajuste diario P-β (cierre)
P-β compra RTX (leg B, trend following; instrumentId 1033, símbolo eToro 'RTX' no resolvía por símbolo y se usó el id): $101.55 invertidos, fill 210.09, 0.483367 unidades, positionId 3662408113, stop 199.99, comisión $1. Sin salidas ni cambios de stops. Efectivo B de P-β actualizado por el script.

### 2026-12-31 — P-β (cierre)
Plan: sin cierres ni stops; compra CVX (Chevron) $26.65, stop ref 205.62, entry ref 215.87. Mercado cerrado: orden 403395162 PENDIENTE (waitingForMarket, stop 205.62 adjunto); se llena el lunes 4-ene.
ALERTA: el símbolo "CVX" en eToro resuelve a Convex Finance (cripto, ~$20), NO a Chevron. Chevron es instrumentId 1014 (símbolo CVX.US). Se detectó en prepare-trade (no se colocó); la orden se hizo con instrumentId=1014. Cualquier rutina que compre CVX debe usar instrumentId 1014.
Pendiente: al llenarse, `sembrar beta CVX.US B_mediano_plazo trend_following FILL POSITION_ID 26.65 205.62`. Cierres de gamma: ya registrados (liquidar gamma, 28-dic).
