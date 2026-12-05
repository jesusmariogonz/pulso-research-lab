# EXP-005 — Paper Portfolio (cartera virtual en vivo)

**Estado:** `LIVE` desde la primera corrida de
`.github/workflows/exp005-paper-portfolio.yml` (ver `run_paper_portfolio/
paper_portfolio.json` para el estado actual). No tiene veredicto — es
infraestructura de observación, no un experimento que se cierre con
`VALIDATED`/`REJECTED`.

Este documento existe para que nunca se confunda esto con la
validación forward (`FORWARD_VALIDATION.md`). Son dos cosas distintas
que comparten el mismo bucket congelado:

| | Forward Validation | Paper Portfolio (este documento) |
|---|---|---|
| Qué mide | Retorno agregado de 30 sesiones del bucket vs. 5 baselines, fecha por fecha | Una cartera con capital virtual: efectivo, posiciones, equity, drawdown |
| Cuándo puntúa una fecha | Solo cuando ya existe el retorno forward de 30 sesiones completo | En vivo, el mismo día de la fecha de corte — no espera a poder calificarla |
| Para qué sirve | Responder si el bucket sigue superando a los baselines fuera de la muestra original | Ver cómo se vería operar el bucket como cartera — capital, concentración, drawdown en el tiempo |
| Puede cerrarse con un veredicto | Sí (🟢/🟡/🔴, ver `FORWARD_VALIDATION.md`) | No — no es un experimento, es una vista operativa |

## 1. Lo que SÍ es el bucket ya validado (no cambia nada aquí)

Universo, elegibilidad, las 4 features, los umbrales exactos
(`vol_realizada_20d` alto P90, `drawdown_60d` bajo P90, `dist_max20`
bajo P90, `beta_60d` alto P75) y el horizonte de 30 sesiones son
**idénticos** a `FORWARD_VALIDATION.md` — mismo `BUCKET_CONGELADO`,
nunca reoptimizado (la cadencia de revisión de señales SÍ difiere,
ver sección 2 — eso es cartera, no bucket). La detección de señales (`paper_portfolio.
detectar_senales`) delega en las mismas funciones ya probadas
(`features.calcular_features_simbolo`, `features.
normalizar_percentil_cross_sectional`, `grid.aplicar_bucket`) que usa
`forward_runner` — no hay una segunda implementación del bucket que
pueda divergir por error de un lado y no del otro.

## 2. Lo que es NUEVO aquí — reglas de cartera, nunca probadas por EXP-005

La corrida original de EXP-005 midió el retorno agregado de las
señales (media, mediana, % positivo) — **nunca construyó una cartera
con capital**. Convertir eso en algo que se pueda "ver operar" exige
reglas de sizing y ejecución que la validación original no tenía ni
necesitaba. Se documentan aparte, explícitamente, para que nadie las
confunda con algo ya validado:

* **Capital inicial**: USD $1,000 virtuales — la misma unidad de
  referencia que usa el resto del sistema de trading de jesus-site,
  para que sea comparable.
* **Cadencia de revisión de señales: DIARIA, no el grid de 10 sesiones
  de la validación forward** (cambiado el 2026-11-26, a pedido
  explícito, para que se comporte como los buckets de trading
  algorítmico en vivo de jesus-site — revisión todos los días de
  mercado, no una vez cada 10 sesiones). `exp005.fechas_t0`/el grid
  de 10 sesiones sigue siendo la cadencia de `FORWARD_VALIDATION.md`
  sin cambios — esa separación de ventanas importa ahí porque
  alimenta pruebas estadísticas (bootstrap, DSR, PBO) que asumen
  observaciones no masivamente solapadas. Esta cartera no es una
  prueba estadística (no tiene veredicto, ver arriba), así que
  revisar a diario no compromete nada ya validado.
* **Tamaño de posición**: el efectivo disponible el día de una
  revisión se reparte en **partes iguales** entre las señales nuevas
  de ese día. Si ya no queda efectivo (cartera totalmente invertida),
  no se abren posiciones nuevas hasta que madure alguna.
* **Señales repetidas del mismo símbolo**: si un símbolo vuelve a dar
  señal en un día posterior mientras sigue abierta una posición
  previa, se abre una posición **nueva e independiente** — no se
  deduplica. Esto es fiel a cómo la validación original cuenta
  señales (cada `(fecha, ticker)` es una observación independiente),
  pero en una cartera real esto puede concentrar capital en los
  nombres más persistentes (ver limitaciones) — con revisión diaria
  en vez de cada 10 sesiones, este efecto es más fuerte que antes.
* **Salida**: exactamente al cumplirse 30 sesiones desde la entrada,
  al precio de cierre ajustado de ese día. Sin stop-loss ni control de
  riesgo por posición — la validación original tampoco midió ninguno
  (retorno crudo a 30 sesiones), así que agregar uno aquí sería una
  regla que nunca se probó.
* **Costos de transacción**: no se aplican — misma decisión y mismo
  motivo que `FORWARD_VALIDATION.md` (comparar manzanas con manzanas
  contra la corrida original, que tampoco los aplicó).

## 3. Cadencia y arranque

Corre diario, de lunes a viernes (igual que `data-build.yml`, del
que depende), y bajo demanda — revisa señales nuevas cada sesión de
mercado, no cada 10 sesiones (ver sección 2), igual que el motor de
producción de jesus-site.

**Primera corrida: sin backtest retroactivo.** La cartera arranca con
`fecha_inicio` = la última fecha disponible en el calendario el día
de esa primera corrida — no se simula hacia atrás. Es la misma lógica
que ya se usó para el Motor IBKR de jesus-site (arrancó con historial
corto el día que se prendió, nunca maquillado con un backtest). El
historial que se acumule después es 100% forward, igual de honesto
que la validación forward.

## 4. Limitaciones declaradas

* **Fragmentación**: en una fecha de corte típica pueden calificar
  decenas de símbolos a la vez (ej. 53 el 2026-11-11, verificado
  contra datos reales) — con $1,000 repartidos en partes iguales,
  cada posición puede valer unos pocos dólares. Es virtual, así que no
  hay problema de tamaño mínimo de operación, pero el número no debe
  leerse como "cuánto se invertiría realmente en cada nombre" si esto
  pasara a producción.
* **Concentración por persistencia**: un símbolo que califica varias
  fechas de corte seguidas puede terminar con varias posiciones
  abiertas simultáneas — la corrida original ya reportó baja
  concentración máxima por ticker (1.76%, `CLSK`) en su medición
  agregada, pero esta cartera no tiene ese mismo chequeo incorporado
  todavía; se puede agregar si el historial real lo amerita.
* **Precio faltante**: si a un símbolo le falta el precio de cierre
  justo el día que le toca entrar o salir, se usa el último precio
  conocido (marcado como `exit_price_estimado` en el registro interno)
  en vez de fallar o inventar un precio nuevo.
* **No sustituye la validación forward**: un resultado positivo o
  negativo de esta cartera no mueve el veredicto de
  `FORWARD_VALIDATION.md` — esa sigue siendo la fuente de verdad
  estadística. Esta cartera es la pieza que le faltaba al "Paper Lab"
  de Strategy Lab (jesus-site): ver el bucket operar con capital, no
  solo como estadística agregada.

> Plan para una posible versión productiva (ciclos de 60 sesiones, porcentaje de la cartera): ver `PLAN_PRODUCTIVO.md`.

## Cambio de regla de salida (2026-12-04) — modelo vigente

Decisión del usuario: **se elimina la salida obligatoria a las 30 sesiones**.
Sin trailing stop ni stop de ningún tipo. La selección de acciones (bucket
congelado, universo S&P 1500, entradas diarias con el efectivo disponible
repartido en partes iguales) **no cambia**. El estado no se reinició: las 60
posiciones abiertas desde el 2026-11-27 y el equity acumulado (cierre del
2026-12-03: $1,108.72, +10.87%) continúan tal cual; la curva de equity sigue
siendo una sola serie continua.

Nueva regla de salida, la única:

1. **Cada viernes** (último día de mercado de la semana; el jueves si el
   viernes es festivo de la NYSE), al cierre y con datos definitivos, se
   recalcula la selección. Una posición que **ya no califica** se programa para
   venderse; una que sigue calificando se mantiene sin importar su antigüedad
   ni su ganancia.
2. La venta programada se ejecuta **a la apertura de la siguiente sesión**
   (apertura ajustada de los datos), no al cierre del viernes: la decisión se
   toma conociendo ese cierre. Si ese día no hay precio de apertura, la salida
   queda pendiente (nunca se inventa un precio).
3. Cada rebalanceo queda registrado en `estado.json` (`rebalanceos`: cuántas
   calificaban, cuáles se mantienen, cuáles se programan) y cada cierre guarda
   `exit_tipo`, motivo, fecha de decisión, precio de referencia y la diferencia
   contra el precio ejecutado.

Qué NO cambia y qué conviene saber:
- Las entradas siguen al cierre del día de la señal, como antes; solo las
  salidas usan la apertura de la siguiente sesión.
- (Superado el 2026-12-05: ver la sección final sobre costos de transacción.)
- **Ojo con el efecto de la regla:** como el bucket selecciona acciones muy
  alejadas de su máximo, una acción que rebota deja de calificar y sale; la
  composición puede rotar bastante cada semana (en simulaciones, solo entre
  14% y 15% de la cartera se repetía entre ciclos de 60 sesiones). Sin costos
  esto no se ve en el equity de esta cartera, pero en operación real cada
  vuelta cuesta (a rotación semanal, 0.5%-1% por vuelta ya iguala al SPY).
- No hay límite de pérdida por posición: una acción puede perder mucho entre
  dos viernes.

## Cambios del 2026-12-05: venta al cierre del viernes y costos de transacción

Decisión del usuario. Sustituye dos puntos del modelo del 2026-12-04; todo lo demás
(bucket congelado, universo, entradas diarias, sin stop, recálculo de los viernes)
sigue igual.

1. **La venta se ejecuta el mismo viernes, al precio de cierre**, en vez de
   programarse para la apertura del lunes. Lo que ya no califica en el recálculo del
   viernes se vende ese día, `exit_tipo = rebalanceo_viernes_cierre`. El efectivo
   liberado queda disponible para las señales de la siguiente sesión (igual que antes).
   - **Sesgo declarado:** la señal se calcula con ese mismo cierre, así que el precio
     de venta no sería alcanzable exactamente en la práctica (habría que decidir un
     poco antes del cierre y mandar una orden al cierre). Frente a vender a la
     apertura del lunes, que era el modelo anterior, el P&L de estas ventas es, en el
     margen, optimista. La diferencia no se mide aquí.
   - **Migración única:** las 30 salidas decididas el 2026-12-04 y todavía no
     ejecutadas se convirtieron en ventas al precio de referencia (cierre del
     2026-12-04), con `migrada_de_apertura_siguiente: true`. El equity de ese día no
     cambió ($1,050.54): el valor pasó de posiciones a efectivo ($548.83).
2. **Costos de transacción, contabilizados aparte:** 0.05% de comisión + 0.05% de
   slippage por lado (0.10% por lado, 0.20% por vuelta completa), el mismo modelo que
   asume el motor de paper trading del sitio. No reducen el capital invertido: el
   `equity` y el `pnl` del estado siguen siendo **brutos**, y el snapshot agrega el
   neto (`costos`, `equity_neto`, `pnl_neto`, `pnl_neto_si_vendiera_hoy_usd`). Así no
   se reescribe el historial. Simplificación: el costo no se reinvierte.
   - Los costos se aplican a TODAS las operaciones, incluidas las compras anteriores
     a esta fecha (se calcularon sobre los dólares invertidos de cada posición).
   - **Ojo con la comparación con un bróker real:** las comisiones reales suelen tener
     mínimos por orden. Con posiciones de ~$17, un mínimo de $1 por orden pesaría
     alrededor de 6% por lado, muy por encima del 0.05%. Este modelo es el del motor
     del sitio, no el esquema de comisiones de un bróker concreto.

