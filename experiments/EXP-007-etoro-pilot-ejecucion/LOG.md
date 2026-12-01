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

## 2026-12-01 — Rediseño hacia Agent Portfolio, sigue bloqueado

Mientras el usuario intentaba generar la API key, encontró por
casualidad en la documentación de eToro un mecanismo que no sabíamos
que existía: **"Agent Portfolio"** (`POST /api/v2/agent-portfolios`)
— un portafolio con balance virtual fijo (10,000 USD) diseñado
específicamente para que un agente de IA opere, con su propio scope
(`etoro-public:agent-portfolio:write`), separado de las cuentas real y
demo del usuario. Se rediseñó el pre-registro para usar esto en vez de
la cuenta demo original — es estrictamente más seguro (el balance
nunca es prestado de una cuenta real/demo, así que ni un error de
scope podría mover dinero del usuario).

También se corrigió una referencia equivocada en el pre-registro: el
generador de señales a reusar es `src/screening/daily_signals.py
--bucket mediano_plazo` (el screener diario ya en producción, con
sizing por 1% de riesgo incluido), no `src/strategies/trend_following.py`
directamente.

Verificado el estado actual de la conexión eToro de esta sesión
(`get-my-profile-and-scopes`): sigue siendo la misma conexión de solo
lectura de antes, sin ningún scope `:write`. **Sigue bloqueado** en
espera de que el usuario:
1. Genere una key de escritura en `etoro.com` (Settings → Trading →
   API Key Management) — confirmado que NO está en la app móvil ni
   directamente en `api-portal.etoro.com`.
2. La conecte como un conector MCP nuevo a esta sesión.

Pendiente de confirmar empíricamente (no documentado en ningún lado
que se haya encontrado): si el flujo simple de creación de key
(permiso Read/Write + ambiente Demo/Real) incluye automáticamente el
scope `agent-portfolio:write`, o si ese scope requiere registrar una
aplicación OAuth aparte. Se confirmará en cuanto la nueva conexión
exista, leyendo sus scopes reales.
