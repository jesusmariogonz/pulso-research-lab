# EXP-007 — Bitácora

## 2026-11-30 — Pre-registro bloqueado

Nace directamente de `algo_trading_platform/research/2026-11-feasibility-migracion-etoro/`
(investigación de factibilidad con spread estático medido una vez).
El usuario pidió abrir este piloto para observar ejecución real, con
dos decisiones explícitas tomadas de antemano: (1) ejecución vía el
skill oficial de eToro con confirmación manual del usuario en cada
operación (no automatización desatendida), (2) vive en
`pulso-research-lab` como EXP-007, no en `algo_trading_platform`.

**Bloqueante actual**: el usuario todavía no conecta el skill de
escritura de eToro (`mcp.public-api.etoro.com`) a la sesión — requiere
generar una API key propia en `Settings → Trading → API Key
Management` de eToro, escopeada **solo a `demo`**, nunca a `real`.
Hasta que eso exista, no se puede colocar ninguna señal; el
pre-registro queda fijo en espera de esa conexión.

Cada entrada futura de esta bitácora debe incluir, por señal: si se
ejecutó o no (y por qué si no), el slippage real vs. el cotizado, y
cualquier rechazo — ver tabla de "Qué se mide" en `PREREGISTRATION.md`.
