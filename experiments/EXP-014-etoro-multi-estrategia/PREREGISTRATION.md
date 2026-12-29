# EXP-014 — Réplica multi-estrategia en eToro (cuenta demo)

**Estado: LOCKED** (bloqueado 2026-12-18). Decisión explícita del
usuario de operar, con fines de observación, tres piezas de
investigación con historiales muy distintos entre sí — una con
validación estadística real (EXP-008), una actualmente perdiendo en
su validación hacia adelante (EXP-005), y una que el propio proyecto
había marcado para nunca conectar a un bróker (Cortos). Este
documento existe para que esa decisión y sus riesgos queden por
escrito antes de colocar cualquier operación, no para justificarla
retroactivamente.

## Por qué existe

EXP-007 (piloto de ejecución en eToro) ya resolvió la pregunta de si
se puede operar en eToro de forma confiable (sí, vía conector OAuth —
ver su `LOG.md`, entrada 2026-12-18). Con ese bloqueo resuelto, el
usuario decidió usar la cuenta **demo** de eToro (no el Agent
Portfolio de EXP-007) para observar, en un bróker real, tres
estrategias concretas que hoy corren como papel/paralelo en
`algo_trading_platform` e IBKR:

1. **EXP-005** (`reverse-winners`) — bucket congelado de "Reverse
   Winners".
2. **Cortos** (`EXPLORATORIO-cortos-*`) — cohortes semanales de 3
   posiciones cortas.
3. **Mezcla EXP-008** (`grilla_011`) — la única configuración de todo
   el lab con etiqueta `VALIDATED` hasta ahora.

## Alcance y una aclaración importante de cuentas

**Esto NO usa el Agent Portfolio de EXP-007.** EXP-007 restringió
deliberadamente su conexión a rutas `/api/v2/agent-portfolios/...`
como barrera de seguridad, precisamente para no tocar la cuenta demo
del usuario. EXP-014 es la excepción explícita y consciente a esa
barrera: opera directamente contra la **cuenta demo** de eToro
($100,000 USD virtuales, cuenta nueva) usando `account: "demo"` en
`prepare-trade`/`place-trade`/`execute-write`. Las dos barreras
(Agent Portfolio para EXP-007, cuenta demo nueva para EXP-014) no se
mezclan: cada experimento sabe contra qué cuenta opera y por qué.

## Riesgos aceptados explícitamente por el usuario (2026-12-18)

- **EXP-005**: su validación hacia adelante del bucket congelado
  (`FORWARD_VALIDATION.md` de `pulso-research-lab`) está en **-36.43%
  acumulado** al 2026-12-14 (vs. Momentum simple -4.70%, Buy&Hold
  -2.42%), hit rate 12.68%. Sigue etiquetada 🟡 INCONCLUSA solo por
  insuficientes fechas de corte (<10), no porque el signo sea
  ambiguo.
- **Cortos**: cada documento de `EXPLORATORIO-cortos-*` dice
  textualmente *"EXPLORATORIO, solo papel (...) sin fundamento
  científico. No se abre ninguna posición real ni se conecta a ningún
  broker."* El usuario decidió explícitamente anular esa regla para
  este experimento. Además, el stop de 2.5×ATR(14) no fue diseño
  original de la cohorte 1 — se agregó como parche no calibrado un
  día después de abierta la posición (ver discrepancias abajo).
- **Mezcla EXP-008**: es la única configuración `VALIDATED` (DSR
  0.875) de todo el lab, pero la validación es sobre **retornos
  diarios combinados de 4 estrategias candidatas en backtest**, no
  sobre operar las 3 con peso>0 simultáneamente en un bróker real.
  Además, el componente D (`mean_reversion_rsi2`, 40% de la mezcla)
  ya había sido **retirado de producción antes por causa** (ADR 0026:
  *"alerta, no sostiene walk-forward"*; ADR 0027: *"elimina mean
  reversion, restaura 3 buckets"*) — su inclusión aquí revive algo que
  ya falló en vivo una vez, dentro de una mezcla que en conjunto sí
  pasó la validación histórica.
- **Conexión eToro**: hereda el riesgo de scope ya documentado en
  `EXP-007/LOG.md` (conector OAuth con 25 scopes, incluye
  `trade.real:write`) — la disciplina de EXP-007 de nunca usar rutas
  `trade.real`/`trade.demo` **no aplica a EXP-014**, que sí opera
  `trade.demo` por diseño. El riesgo real a vigilar es que ninguna
  llamada use por error `account: "real"`.

## Mecanismo de ejecución — tres piezas independientes

### 1. EXP-005 — reglas vigentes desde el 4-dic-2026

- **Selección**: bucket congelado por percentiles ya fijados (no se
  recalculan): Beta 60d ≥ percentil 75, Volatilidad realizada 20d ≥
  percentil 90, Caída 60d ≤ percentil 90 (más bajo), Distancia al
  máximo de 20d ≤ percentil 90 (más bajo). Busca acciones muy
  volátiles y muy castigadas ("Reverse Winners").
- **Entradas**: diarias, al cierre, con todo el efectivo disponible
  repartido en partes iguales entre las señales del día. Se permiten
  duplicados (histórico: 81 posiciones sobre 60 símbolos).
- **Salidas**: solo el viernes (o jueves si el viernes es feriado
  NYSE) — ese día se recalcula la selección y se vende al cierre del
  mismo día lo que ya no califica. Entre semana no se vende nada salvo
  que el stop se active (ver siguiente punto): sin salida por tiempo.
- **Stop (regla nueva, 2026-12-18, reemplaza "sin stop" de forma
  permanente)**: trailing basado en ATR(14), multiplicador **2**,
  recalculado cada día de mercado — no es el `stopLossType: "trailing"`
  nativo de eToro (ese fija la distancia del día de entrada y no
  vuelve a calcular el ATR). Mecánica: `stop_hoy = max(stop_ayer,
  máximo_precio_desde_entrada × (1 − 2×ATR14_hoy / precio))` — el stop
  nunca retrocede, solo sube. Se actualiza vía `PATCH
  /api/v2/trading/demo/positions/{positionId}` con `stopLossType:
  "fixed"` (fijo hasta la siguiente actualización manual/diaria, nunca
  el trailing nativo). Decisión del usuario tras ver que un stop por
  % fijo ya había dañado el rendimiento de este bucket antes (ver
  propuesta original en `docs/propuestas/exp005-motor-de-produccion.md`
  de `algo_trading_platform`) y que 2.5×ATR daba distancias de 12-32%
  (demasiado ancho); 2×ATR da 9-27%, el punto elegido. **Recalculado
  3 veces por día de mercado** (decisión del usuario, 2026-12-18):
  apertura (9:47am ET), mediodía (12:23pm ET) y antes del cierre
  (3:52pm ET), vía tareas programadas que corren
  `scripts/exp014_recalcular_stops_exp005.py` (ATR diario + máximo
  precio intradía actualizado en cada chequeo) y suben el stop por
  `execute-write` cuando corresponde. El ATR en sí no cambia 3 veces al
  día (viene de datos diarios); lo que gana con más frecuencia es
  capturar un nuevo máximo de precio intradía antes de que termine la
  sesión. Sigue sujeto al límite de aprobación humana por llamada de
  escritura (ver Bitácora, 2026-12-18) hasta que se resuelva el par de
  llaves de eToro.
- **Compra diaria y venta de rebalanceo (automatizada desde
  2026-12-18)**: tarea programada diaria (17:19 ET) que refresca los
  datos del día, corre `scripts/exp014_ejecutar_exp005.py` y ejecuta de
  verdad contra eToro lo que decida (compras nuevas con el efectivo de
  la pata repartido en partes iguales; ventas de rebalanceo solo
  viernes). El efectivo de la pata se lleva en
  `estado_capital_exp005.json` (ledger propio de EXP-014 — el balance
  real de la cuenta demo es enorme e irrelevante para esta disciplina
  de capital auto-impuesta). Reemplaza la ejecución manual del primer
  día. Sigue sujeta al mismo límite de aprobación humana por escritura.
- **Costos**: 0.05% comisión + 0.05% slippage por lado, reportados
  aparte (equity/P&L bruto vs. neto).
- **Datos**: no se procesa un día antes de las 16:30 ET, ni una fecha
  con menos del 95% del universo con cierre.
- **Nota de discrepancia** (ver verificación 2026-12-18): el estado
  real dice "60 posiciones abiertas desde el 2026-11-27", no el
  13-nov-2026 que se mencionó de memoria — se usa la fecha
  verificada en el código como referencia, no la recordada.

### 2. Cortos — reglas vigentes, con la regla de "no bróker" anulada

- **Calendario**: lunes 12:13 UTC se fija la cohorte (commit del
  pre-registro antes de la apertura, solo datos hasta el cierre
  previo); entrada a la apertura del lunes (o siguiente sesión si es
  feriado); salida al cierre del viernes (o jueves si es feriado),
  salvo que el stop se active antes; seguimiento de lunes a viernes a
  las 22:07 UTC.
- **Capital**: cada cohorte entra con todo el efectivo con que terminó
  la anterior (capital + P&L neto con stop), repartido en partes
  iguales entre 3 posiciones, fracciones de acción permitidas. Si la
  cohorte previa no está cerrada, no se abre otra.
- **Universo y exclusiones**: S&P 1500 con datos completos; se
  excluyen posiciones abiertas en EXP-005, en los motores paper/vivo
  y en los pilotos de `algo_trading_platform`, y las 3 elegidas de la
  cohorte anterior.
- **4 filtros mecánicos, se exigen los 4**:
  1. Tendencia bajista: cierre < SMA50 < SMA200.
  2. Momentum negativo: retorno a 63 y 126 sesiones, ambos por debajo
     de SPY.
  3. Ruptura con volumen: cierre bajo el mínimo de 20 sesiones en las
     últimas 5, con volumen > 1.5× su promedio de 20.
  4. Caídas crecientes: más días de -2% o más en los últimos 20 que
     en los 20 anteriores, al menos 2.
  Elección: las 3 con peor retorno a 126 sesiones vs. SPY entre las
  que cumplen los 4. Si ninguna cumple, esa semana no hay cohorte.
- **Stop trailing**: 2.5×ATR(14) en % del precio, recalculado cada
  cierre; nivel = cierre más bajo desde la entrada × (1 + distancia);
  solo baja, nunca sube. Activación si el máximo de una barra
  posterior toca el nivel; fill en el nivel, o a la apertura si abre
  con gap por encima.
- **Costos**: 0.1% por lado. No modelado: costo/disponibilidad de
  préstamo de acciones, dividendos, liquidación forzada, movimiento
  del peso (aquí no aplica: eToro opera todo en USD).
- **Discrepancias encontradas (2026-12-18) frente a lo dictado de
  memoria** — se documentan, no se ocultan:
  - El calendario lunes-apertura/viernes-cierre aplica **solo desde
    la cohorte 2**. La cohorte 1 corrió jueves a miércoles (5
    sesiones corridas, no lunes-viernes) y **no tuvo stop en su
    diseño original**.
  - El stop de 2.5×ATR **no fue diseño original de la cohorte 1** —
    se agregó un día después de abierta, primero como 6%/10% fijo sin
    calibrar (puesto después de que Bitcoin ya se había movido en
    contra), recalibrado a 2.5×ATR al día siguiente. Los propios
    documentos lo marcan explícitamente "no calibrado". Para EXP-014
    se adopta el stop de 2.5×ATR desde la primera cohorte que se
    opere aquí — no se replica el período sin stop.
  - La exclusión de "pilotos" la agregó el usuario de memoria; no
    está confirmada de forma independiente en los documentos de
    Cortos — se adopta igual como regla operativa de EXP-014, por
    ser más conservadora, no menos.

### 3. Mezcla EXP-008 (`grilla_011`) — tres sub-estrategias simultáneas

La mezcla no es una señal única: reparte capital fijo entre 3 de las
4 estrategias candidatas de EXP-008, corriendo cada una con sus
propias reglas de entrada/salida/sizing ya vigentes en producción,
combinadas solo a nivel de asignación de capital:

| Candidata | Peso | Qué es | Reglas |
|---|---|---|---|
| A — Time Series Momentum (Largo Plazo) | **0%** | fuera de esta mezcla | — |
| B — Trend Following (Mediano Plazo) | **40%** | bucket de producción vigente | universo `config/universe.txt`, `risk_pct` 2%, señales de `daily_signals.py --bucket mediano_plazo` |
| C — Momentum Breakout (Riesgo Alto) | **20%** | bucket de producción vigente | universo `config/universe_riesgo_alto.txt`, `risk_pct` 5% (ADR 0038), fricción amplia (ADR 0011) |
| D — Mean Reversion RSI(2) | **40%** | **retirada de producción antes por causa** (ADR 0026/0027) | universo `config/universe_mean_reversion.txt`, `risk_pct` 2%, señales de `src/strategies/mean_reversion_rsi2.py` |

Operar esta mezcla en eToro significa: trader las señales diarias de
B y C exactamente igual que haría el motor de producción de
`algo_trading_platform` (mismo sizing por riesgo, mismo universo), más
las señales de D con su propia lógica, con el **capital total de esta
pata de EXP-014 repartido 40/20/40 entre las tres** (nunca 100% a
cada una por separado). Largo Plazo (A) no se opera en absoluto aquí.

## Ejecución desatendida (decisión 2026-12-18)

A diferencia de EXP-007 (aprobación explícita del usuario en cada
operación), el usuario decidió que EXP-014 corra **desatendido**:
ninguna señal espera confirmación humana antes de colocarse. La
contraparte de esa decisión es documentación exhaustiva, no
aprobación previa — cada tick debe dejar un rastro completo y
verificable (señal generada, orden colocada o no y por qué,
resultado real, estado de cada pata) en esta carpeta y en
jgonzalez.app, de forma que cualquier operación pueda auditarse
después de ocurrida aunque nadie la haya aprobado antes.

Mecanismo: una tarea programada diaria (espejo de las que ya existían
para IBKR/paper/EXP-005/Cortos, desactivadas el 2026-12-18 al migrar
todo hacia este experimento) corre sin pedir nada al usuario, coloca
las operaciones de las tres patas vía el conector eToro de esta
sesión, y actualiza `LOG.md` de este experimento además de los
archivos de datos que lee jgonzalez.app — en cada corrida, no de
forma diferida.

## Qué se mide

Para las tres piezas, igual que EXP-007: señal generada (ejecutada o
no, y por qué), precio cotizado al momento de la señal vs. precio real
de ejecución, slippage, fills parciales, rechazos. Para Cortos y
EXP-005 específicamente, además: equity bruto vs. neto de costos, por
pata, para poder comparar contra sus propias referencias en
`algo_trading_platform`/`pulso-research-lab`.

## Duración y criterio de cierre

No hay un umbral único de "ganar/perder" — este experimento es de
**observación de ejecución real multi-estrategia**, no de validación
de ninguna de las tres piezas (EXP-005 y EXP-008 ya tienen sus propios
procesos de validación en sus repos; Cortos es deliberadamente
EXPLORATORIO). Se revisa cada 20 señales ejecutadas por pata, o cada 4
semanas, lo que ocurra primero, con un resumen de equity neto de las
tres patas contra sus referencias de papel/IBKR.

## Lo que este experimento NO contesta

- No valida ni invalida EXP-005, Cortos ni la mezcla EXP-008 como
  estrategias — esas conclusiones (o su ausencia) viven en sus
  propios experimentos.
- No es una recomendación de operar con dinero real. Sigue siendo
  cuenta demo.
- No sustituye la disciplina de EXP-007 (Agent Portfolio) — son dos
  experimentos separados, con cuentas y objetivos distintos.

## Registro de cambios

| Fecha | Cambio |
|---|---|
| 2026-12-18 | Pre-registro creado. Usuario confirma explícitamente anular la regla propia de Cortos ("no se conecta a ningún broker") para este experimento. Documentadas discrepancias entre reglas dictadas de memoria y lo realmente escrito en `EXPLORATORIO-cortos-*` y `EXP-005`. |
| 2026-12-19 | (1) Comisión corregida: eToro cobra ~0.15% por operación (p.ej. $0.05 sobre $33, verificado con `prepare-trade`), no $1 fijo; scripts y libro de efectivo actualizados (EXP-005: cash $24.77 → $38.08). (2) EXP-005 pasa a revisar salidas **miércoles y viernes** (o jueves si el viernes es feriado) en vez de solo viernes, por decisión del usuario tras la comparación histórica 2024-2026 (`EXP-005-reverse-winners/comparacion_salidas/`: mié+vie +71.0% / Sharpe 0.62 vs viernes +58.4% / 0.57 vs diaria +39.1% / 0.47, costos 0.1% por lado; una sola ventana, sin separar train/test — evidencia débil, se mantiene bajo observación). |
| 2026-12-21 | Corrección de la entrada del 19-dic: la comisión real de acciones largas en eToro es **$1 por compra** (verificada en 5 fills), no 0.15%; se revierte en EXP-005 y mezcla (Cortos sí paga ~0.15%). Las comparaciones de salida y el backtest 2026 usaron 0.1–0.15% por lado y subestiman el costo de las patas con muchas posiciones pequeñas. |
| 2026-12-22 | EXP-005 vuelve a revisar salidas **solo el viernes** (jueves si el viernes es feriado). La revisión de los miércoles (19-dic) se revierte por decisión del usuario: con $1 de comisión por compra y posiciones de ~$33, vender a media semana no es viable; además la comparación histórica que la apoyaba usaba costos de 0.1% y era evidencia débil. |

### 2026-12-29 — EXP-005: compra parcial cuando el efectivo no alcanza (decisión del usuario)
Antes: si el efectivo no alcanzaba para TODAS las señales del día con al menos $10 netos cada una (tras la comisión de $1), no se compraba nada. Resultado observado: 26 señales de compra con $265.95 de efectivo no se compraron durante ~8 días.
Ahora: se compran solo las señales que caben (N = piso de efectivo / $11), con el efectivo repartido en partes iguales entre ellas. La estrategia no define un ranking entre señales, así que la selección es pseudoaleatoria y reproducible: orden por SHA-256 de 'fecha:símbolo', primeras N. Las omitidas se listan en 'omitidas_por_efectivo' del resultado. Es una desviación del diseño original de comprar todas las señales con partes iguales; afecta la diversificación (24 de 26 hoy) y no cambia los filtros de señal. Implementado en scripts/exp014_ejecutar_exp005.py.
