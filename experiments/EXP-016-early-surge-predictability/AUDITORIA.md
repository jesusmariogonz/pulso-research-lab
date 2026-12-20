# EXP-016 — Early Surge Predictability · Auditoría previa

## Cierre (2026-12-20)

**El usuario, al ver que la pregunta central ya es en esencia EXP-005,
decidió no continuar**: "No pues si ya es exp005 así déjalo". No se
escribe `PREREGISTRATION.md`, no se investiga más a fondo ninguno de
los bloqueos pendientes (fuente de las alertas, proveedor de
catalizadores/noticias, float). EXP-016 queda cerrado en esta
auditoría, sin construirse — el camino correcto, si en el futuro se
quiere retomar la pregunta, es mejorar/extender EXP-005 directamente
(empezando por entender por qué va -36.43% en producción real, EXP-014)
en vez de abrir un experimento nuevo que la repita.

## ID

El programa se propuso como "EXP-015" — ese ID ya está tomado
([Dynamic Profit Taking Engine](../EXP-015-dynamic-profit-taking-engine/PREREGISTRATION.md),
cerrado 2026-12-19, `REJECTED`). Siguiente ID libre: **EXP-016**.

## El hallazgo central: esta pregunta ya se investigó, con el mismo diseño conceptual, y el resultado fue negativo-hasta-ahora

El propio programa dice, correctamente, "no necesitamos otro indicador
aislado ni otro portafolio experimental todavía" — pero no detectó que
**la pregunta que propone YA es, en lo esencial, [EXP-005 (Reverse
Winners)](../EXP-005-reverse-winners/PREREGISTRATION.md)**:

| | EXP-005 (ya corrido) | Lo que propone este documento |
|---|---|---|
| Pregunta | "¿Qué características medidas en T0 (antes de subir) distinguen a las acciones que se convertirán en las mayores ganadoras de 30 días?" | "¿Qué tenían en común las acciones que subieron 10-20%+, antes de que empezara el movimiento?" — **la misma pregunta** |
| Dimensiones | Momentum multi-horizonte, posición vs. medias móviles, volumen, RSI, volatilidad, fuerza relativa vs. SPY | Precio, Volumen, Volatilidad, Momentum, Mercado — **mismas 5 dimensiones, mismo universo conceptual de variables** |
| Universo | S&P 1500 completo (1,501 símbolos, reutilizado de EXP-004) | No especificado todavía (depende de la fuente de alertas, ver abajo) |
| Validación | Discovery→validation→locked-test, DSR+PBO+placebo, baseline obligatorio de momentum de un solo factor | Pide específicamente in-sample/out-of-sample — mismo principio |
| **Resultado real** | **`INCONCLUSIVE`** en backtest: el bucket descubierto supera a los 4 baselines (87.9% de bootstrap a favor) pero el DSR (0.534) no alcanza el umbral de validación (0.95) tras corregir por las 81 variantes probadas. **Y en producción real (EXP-014, cuenta demo eToro): -36.43% acumulado al 2026-12-14**, perdiendo contra Momentum simple (-4.70%) y Buy&Hold (-2.42%) — la validación hacia adelante va mal, no solo "sin conclusión" | — |

**Por la propia regla del programa de METHODOLOGY.md** ("si una
investigación previa fue inconclusa, identifica qué faltó para
validarla antes de repetirla"): antes de construir un EXP-016 que
reinvestigue esencialmente lo mismo, hay que decir con claridad qué le
falta a EXP-005 (más datos point-in-time para corregir sesgo de
supervivencia; más años de historia para más eventos independientes;
las variables nuevas de esta propuesta — float, short interest,
catalizadores, premarket/gap) y si EXP-016 existe para **resolver esas
faltas de EXP-005**, o para repetir el mismo experimento con un nombre
distinto. Esta auditoría recomienda lo primero: tratar esto como una
**extensión de EXP-005** con variables y diseño genuinamente nuevos, no
como un experimento aislado que ignora que ya existe un intento
reciente con resultado real (y malo en producción).

## Lo que SÍ es genuinamente nuevo (no duplicado)

1. **Diseño de caso-control pareado** (ganadoras vs. controles con
   alerta similar que no subieron) — EXP-005 usó un umbral de
   percentil cross-sectional (Top 10% de retorno a 30 días), no un
   diseño de casos y controles pareados. Es una diferencia
   metodológica real, no cosmética: el diseño de controles pareados
   puede reducir sesgo de selección de forma distinta al umbral de
   percentil. Vale la pena como extensión.
2. **Float y short interest**: no estaban en EXP-005. **Short
   interest/short volume SÍ existen ya en este laboratorio** —
   descargados por FINRA para EXP-004 (`prl.data.finra`, gratis, sin
   autenticación, desde 2019). **Float no existe en ningún catálogo**
   — es un dato de "acciones disponibles para negociar", normalmente
   parte de fundamentales/perfil de la empresa — mismo tipo de dato
   bloqueado por costo que ya se investigó a fondo en EXP-009/010
   (EODHD, Norgate, Sharadar) — se hereda ese bloqueo, no se vuelve a
   investigar desde cero.
3. **Catalizadores (earnings, noticias, guidance)**: genuinamente
   nuevo y no trivial — requiere una fuente de noticias históricas
   con fecha de publicación real (point-in-time), no solo el titular
   de hoy. No hay ninguna fuente de esto en ningún catálogo de este
   laboratorio. Es, potencialmente, un bloqueo de datos tan grande
   como el de fundamentales en EXP-009.
4. **Gap y premarket**: requiere datos intradía — **ya resuelto en
   parte por la infraestructura de EXP-011** (Massive Stocks Basic,
   ~2 años de historia gratis, velas de 1 min) — reutilizable, no
   hay que re-investigar el proveedor.
5. **Modelos de Machine Learning** (Logistic Regression, Random
   Forest, XGBoost): no se usaron en EXP-005 (que usó buckets/reglas
   simples, no clasificadores entrenados). Esto es genuinamente nuevo
   — y es exactamente el terreno donde este laboratorio **ya se quemó
   una vez**: ADR 0033 de `algo_trading_platform` entrenó un
   meta-modelo de ML con ~51 operaciones históricas y obtuvo
   sobreajuste severo (AUC in-sample 0.93 → OOS 0.25, peor que el
   azar). Cualquier modelo de ML en EXP-016 debe fijar, antes de
   entrenar nada, un número mínimo de observaciones independientes por
   variable/parámetro del modelo (regla de pulgar común: ~10-20
   observaciones por parámetro) y debe superar, en validación OOS real,
   a los mismos baselines simples que EXP-005 ya define (momentum de un
   solo factor) — si no los supera, el modelo complejo no se justifica,
   como el propio programa reconoce en su punto 4 ("no empezaría con
   redes neuronales").

## La pregunta bloqueante real: ¿de dónde vienen las "alertas"?

El programa mismo lo pregunta y no tiene respuesta todavía. Es la
pregunta más importante de todo el diseño, porque determina si la fase
1 ("Data Collection") es siquiera posible:

- **Si las alertas vienen de un sistema propio de este proyecto**
  (jgonzalez.app / Pulso de Mercado): se revisó `jesus-site` buscando
  cualquier generador de alertas de "subida fuerte" — **no se encontró
  ninguno**. Los componentes de notificación existentes (`lib/db.js`,
  `lib/resend.js`) no generan ni registran alertas de este tipo.
- **Si vienen de una app/bróker/screener de terceros** (lo más
  probable, dado que no hay nada así en este repo): es casi seguro que
  **no existe un historial exportable** de esas notificaciones pasadas
  — la mayoría de apps de alertas de precio no guardan un log
  descargable de notificaciones ya enviadas. Si es así, la
  "Data Collection" de la Fase 1 del programa **no es viable tal como
  está planteada**, y el estudio tendría que construirse igual que
  EXP-005 (definir "ganadora" con un umbral aplicado retroactivamente
  sobre el universo histórico, no con un log real de alertas pasadas).

**No se puede diseñar el resto de este programa sin esta respuesta.**
Se le pregunta directamente al usuario, no se asume.

## Infraestructura reutilizable (no reconstruir)

- Universo S&P 1500 + precios OHLCV (EXP-004/005).
- Short interest/short volume FINRA (EXP-004), gratis.
- Infraestructura de datos intradía Massive (EXP-011), gratis hasta
  ~2 años, para la parte de gap/premarket.
- `prl.stats` (DSR, bootstrap, placebo).
- El propio resultado de EXP-005 como punto de partida y como
  advertencia de producción real (-36.43%), no solo como "backtest
  antiguo".

## Qué falta construir de cero (confirmado)

- Diseño de caso-control pareado (nuevo, aunque reutiliza datos ya
  existentes).
- Pipeline de clasificadores de ML con control de sobreajuste explícito
  (nuevo).
- Fuente de catalizadores/noticias con fecha real de publicación
  (nuevo, probablemente bloqueado por costo — no investigado a fondo
  todavía, pendiente de que el usuario confirme si vale la pena
  investigar proveedores antes de decidir el resto del alcance).
- Fuente y formato real de las "alertas" (bloqueante, ver arriba).
