# EXP-007 — Piloto de ejecución en eToro (Agent Portfolio)

**Estado: LOCKED** (bloqueado el 2026-11-30, revisado el 2026-12-01
tras descubrir el mecanismo real de ejecución — ver registro de
cambios). A diferencia de EXP-001/002/004/005, este no es un
experimento de *discovery* (no se busca una señal nueva): es un
**piloto de ejecución real** sobre una estrategia ya conocida
(`trend_following`, bucket Mediano Plazo de `algo_trading_platform`),
para ver si lo que predijo la investigación de factibilidad
(`algo_trading_platform/research/2026-11-feasibility-migracion-etoro/`)
se sostiene cuando se opera de verdad contra el libro de órdenes real
de eToro — no solo contra el spread promedio medido una vez.

## Por qué existe

La investigación de factibilidad (30-nov-2026) encontró, con datos
reales pero **estáticos** (spread medido en un instante, aplicado
uniformemente a un walk-forward ya corrido): el costo real de eToro
erosiona el edge de los 3 buckets, y en Mediano Plazo (Trend
Following) la erosión es la más moderada de las 3 (~38% en la ventana
más reciente, sin cambiar de signo). Antes de concluir nada sobre si
eToro es viable como bróker, hace falta observar ejecución real:
fills parciales, slippage más allá del spread cotizado, latencia,
símbolos que dejan de ser elegibles, etc. — nada de eso lo captura un
backtest con spread fijo.

## Hipótesis

- **H0:** el piloto en eToro no muestra ninguna fricción de ejecución
  adicional a la ya estimada (spread) — el costo real observado queda
  dentro de ±20% de lo ya medido en la investigación de factibilidad.
- **H1:** la ejecución real en eToro impone fricción adicional
  (slippage más allá del spread cotizado, fills parciales, rechazos)
  que la investigación de factibilidad no capturó.

Ninguna de las dos es "buena" o "mala" per se — el objetivo es medir,
no validar una estrategia nueva.

## Alcance (deliberadamente acotado)

- **Solo bucket Mediano Plazo (`trend_following`)** — es el que mejor
  sobrevivió el costo real en la investigación de factibilidad; no se
  pilotea Largo Plazo (ya cambia de signo con el costo asumido) ni
  Riesgo Alto (ya en alerta desde antes de este experimento) hasta no
  tener evidencia de ejecución limpia con el bucket más robusto.
- **Solo un "Agent Portfolio" de eToro** (`POST /api/v2/agent-portfolios`),
  no la cuenta demo ni la real del usuario. Es un portafolio con
  **balance virtual fijo** (10,000 USD, propio de este mecanismo, no
  prestado de ninguna cuenta real/demo) sobre el que el agente puede
  operar con su propio scope (`etoro-public:agent-portfolio:write`),
  sin tocar en ningún momento el dinero real ni demo del usuario. Esto
  reemplaza el diseño original de "cuenta demo" (ver registro de
  cambios) — es una barrera adicional, no solo una preferencia: aunque
  la key de escritura tuviera por error un scope más amplio, operar
  contra el Agent Portfolio nunca mueve saldo de una cuenta real.
- El usuario puede, **de forma completamente aparte y opcional**,
  "copiar" el desempeño de este Agent Portfolio hacia su cuenta real o
  demo invirtiendo un monto (`investmentAmountInUsd`, mecanismo de
  mirror/copy-trading de eToro) — pero eso es una decisión posterior,
  explícita, después de tener evidencia de este piloto. No ocurre
  automáticamente ni está en el alcance de este pre-registro.
- **Universo**: el subconjunto de `universe.txt` (Mediano Plazo) ya
  verificado contra eToro en `symbol_mapping.json` — se usa
  `etoro_instrument_id` de ese archivo, nunca el ticker como string
  (ver el hallazgo de colisiones de ticker con cripto en esa
  investigación).
- **Tamaño de posición**: el mismo esquema de riesgo por operación ya
  vigente en producción (ver ADR 0038 de `algo_trading_platform`),
  aplicado sobre el equity de la cuenta demo — no una cifra inventada
  para el piloto.

## Mecanismo de ejecución (quién hace qué)

- Las señales las genera el screener diario ya existente
  (`python -m src.screening.daily_signals --bucket mediano_plazo` de
  `algo_trading_platform`, **sin modificar** para este piloto —
  incluye el position sizing por 1% de riesgo ya vigente en
  producción).
- Cada operación se coloca vía el skill oficial de eToro
  (`mcp.public-api.etoro.com`), contra el `agentPortfolioId` creado
  para este experimento — nunca contra `account: "real"` ni
  `"demo"`.
- **Ninguna orden se coloca sin aprobación explícita del usuario en el
  momento**, siguiendo el propio gate del skill (`prepare-trade` →
  mostrar la confirmación → "sí" explícito → `place-trade`) — nunca una
  instrucción permanente tipo "opera sin preguntarme". Esto es una
  decisión de este proyecto, no solo la recomendación del skill: el
  propio skill advierte que su gate es una instrucción al agente, no
  algo que el servidor exija.
- Cada señal generada (se ejecute o no, y por qué) se registra en
  `LOG.md` de este experimento — incluyendo las que el usuario decide
  no ejecutar, para no sesgar la muestra hacia "solo lo que sí se
  operó".

## Qué se mide

Por cada operación ejecutada:

| Campo | Qué captura |
|---|---|
| `spread_cotizado_al_momento_senal` | lo que `get-instruments-overview` mostraba al generarse la señal |
| `precio_ejecucion_real` | lo que realmente reporta la orden ejecutada |
| `slippage_real_vs_cotizado` | diferencia entre ambos — la fricción que el backtest estático no capturó |
| `fill_completo_o_parcial` | si la orden se llenó completa |
| `tiempo_entre_senal_y_confirmacion_usuario` | fricción humana, no del bróker — relevante para saber si el modelo "confirmación manual" es operable en la práctica diaria |
| `rechazos` | cualquier orden que `prepare-trade` rechace, y por qué |

## Duración y criterio de cierre

**Mínimo 20 señales ejecutadas** (no días de calendario — el bucket
Mediano Plazo no opera todos los días) antes de evaluar cualquier
conclusión; menos que eso es ruido, no evidencia (mismo criterio de
tamaño mínimo de muestra que ya usan EXP-004/005).

Etiqueta final (calculada, no narrada):

- 🟢 **Fricción dentro de lo esperado**: slippage real promedio dentro
  de ±20% del spread ya medido, sin rechazos sistemáticos.
- 🟡 **Fricción mayor a la esperada pero operable**: slippage real
  >20% por encima del estimado, pero sin rechazos ni fills parciales
  frecuentes — el modelo de costos de la investigación de factibilidad
  se queda corto, hay que corregirlo, pero eToro sigue siendo operable.
- 🔴 **Ejecución no viable**: rechazos frecuentes, fills parciales
  sistemáticos, o slippage que por sí solo ya revertiría el signo del
  edge medido en el walk-forward de Mediano Plazo.

## Lo que este experimento NO contesta

- No valida si Trend Following tiene ventaja real (eso ya lo
  intentó, y no lo resolvió del todo, EXP-003 — este piloto asume esa
  pregunta como ya hecha, no la repite).
- No es una decisión de migrar el motor completo — es evidencia de
  ejecución para una decisión futura, acotada a un solo bucket y a un
  balance virtual.
- No opera con dinero real ni demo del usuario bajo ninguna
  circunstancia dentro del alcance de este pre-registro.

## Registro de cambios

| Fecha | Cambio |
|---|---|
| 2026-11-30 | Pre-registro bloqueado con diseño original de "cuenta demo". |
| 2026-12-01 | Rediseñado hacia **Agent Portfolio** (balance virtual propio, scope `agent-portfolio:write`) al descubrir que eToro tiene este mecanismo dedicado para agentes de IA — más seguro que operar contra la cuenta demo del usuario, porque el balance nunca es prestado de una cuenta real/demo. Corregida también la referencia al generador de señales (`src/screening/daily_signals.py`, no `src/strategies/trend_following.py`). Pendiente: que el usuario conecte una key de escritura de eToro (generada en `etoro.com` → Settings → Trading → API Key Management, no en la app móvil ni en `api-portal.etoro.com` directamente) a esta sesión; aún sin confirmar si el scope `agent-portfolio:write` se obtiene por ese mismo flujo o requiere registrar una aplicación OAuth aparte. |
| 2026-12-18 | Conexión resuelta vía **conector OAuth** (`Authorization: Bearer`) en vez del par de headers `x-api-key`/`x-user-key` — evita por completo el bloqueo de aprobación de Anthropic para el nombre de header `x-user-key`. **Riesgo aceptado, no previsto originalmente**: el consentimiento OAuth de eToro otorgó 25 scopes, incluyendo `trade.real:write` y `trade.demo:write`, no solo `agent-portfolio:write` — la barrera "el token nunca puede tocar cuentas reales" ya no es cierta a nivel de scope. El usuario decidió mantener la conexión así, con disciplina operativa obligatoria: **ninguna llamada de este experimento usa rutas `trade.real`/`trade.demo`, solo rutas `/api/v2/agent-portfolios/...`**, reforzada por revisión humana en cada operación — ver detalle y justificación en `LOG.md` (entrada 2026-12-18). |
