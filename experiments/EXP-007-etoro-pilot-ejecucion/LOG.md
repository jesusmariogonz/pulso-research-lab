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

## 2026-12-18 — Desbloqueado vía OAuth, con riesgo de scope aceptado

El bloqueo original (aprobación de Anthropic para el nombre de header
`x-user-key` en conectores personalizados) seguía sin resolverse tras
varias rondas con Soporte de Anthropic. En una de esas rondas,
Soporte preguntó si eToro ofrecía algún método alternativo de un solo
header. Se investigó y se confirmó contra el propio servidor
(`mcp.public-api.etoro.com`): implementa el estándar de autorización
de MCP completo (descubrimiento RFC 9728 vía
`/.well-known/oauth-protected-resource`, apuntando al IdP OIDC real
de eToro en `www.etoro.com`, con registro dinámico de cliente) —
soporta `Authorization: Bearer` como alternativa completa al par
`x-api-key`/`x-user-key`, confirmado explícitamente por el propio
mensaje de error 401 del servidor.

Se creó el conector personalizado en modo OAuth (sin headers
manuales) — funcionó al primer intento: `get-my-profile-and-scopes`
confirma `authChannel: "bearer"`. Esto resuelve el bloqueo sin
necesitar la aprobación de `x-user-key` en absoluto.

**Hallazgo de riesgo, no previsto en el diseño original**: la
pantalla de consentimiento OAuth de eToro no ofreció selección fina
de scopes — la conexión quedó autorizada con 25 scopes, incluyendo
`etoro-public:trade.real:write` y `etoro-public:trade.demo:write`
(escritura sobre la cuenta real y la demo del usuario), no solo
`etoro-public:agent-portfolio:write` como pedía el diseño. Es decir,
la barrera de "la key nunca tiene acceso a cuentas reales" que
describía el pre-registro no se cumple a nivel de scope del token en
esta conexión.

**Decisión del usuario (2026-12-18)**: mantener la conexión OAuth tal
cual, en vez de revocarla y volver al flujo de key dedicada al Agent
Portfolio, aceptando el riesgo de scope ampliado. Mitigación —
disciplina operativa obligatoria, no técnica: **ninguna llamada de
escritura de este experimento debe usar rutas `trade.real` o
`trade.demo` bajo ninguna circunstancia**, únicamente rutas bajo
`/api/v2/agent-portfolios/...`. El scope real permitiría lo
contrario; la seguridad descansa en este punto en el comportamiento
del agente y la revisión del usuario en cada aprobación, no en una
restricción del token. Pendiente: decidir si vale la pena, más
adelante, sustituir esta conexión OAuth por la key dedicada al Agent
Portfolio (escopeada de verdad) una vez que exista tiempo para
retomarlo — no es bloqueante para arrancar el piloto.
