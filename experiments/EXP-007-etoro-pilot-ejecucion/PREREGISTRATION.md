# EXP-007 — Piloto de ejecución en eToro (cuenta demo)

**Estado: LOCKED** (bloqueado el 2026-11-30, antes de colocar ninguna
operación). A diferencia de EXP-001/002/004/005, este no es un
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
- **Solo cuenta demo de eToro.** Nunca cuenta real durante este
  experimento — decisión explícita, no un detalle técnico. Pasar a
  real requeriría un experimento nuevo, con su propio pre-registro,
  después de que este cierre con evidencia.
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

- Las señales las genera el motor ya existente
  (`src/strategies/trend_following.py` de `algo_trading_platform`,
  **sin modificar** para este piloto).
- Cada operación se coloca vía el skill oficial de eToro
  (`mcp.public-api.etoro.com`), con `account: "demo"` siempre explícito
  (nunca el default).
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
  ejecución para una decisión futura, acotada a un solo bucket y a
  cuenta demo.
- No opera con dinero real bajo ninguna circunstancia dentro del
  alcance de este pre-registro.

## Registro de cambios

| Fecha | Cambio |
|---|---|
| 2026-11-30 | Pre-registro bloqueado. Pendiente: que el usuario conecte el skill de escritura de eToro con una API key escopeada **solo a demo** antes de que pueda colocarse la primera señal. |
