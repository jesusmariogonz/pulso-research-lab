# EXP-017 — Short Squeeze Intelligence · Auditoría (sin código todavía)

El usuario pidió "arranca la auditoría de EXP-B primero" sobre una
propuesta más amplia de 7 ideas de estrategias poco comunes
("Alternative Market Inefficiencies"). De esas 7, el usuario mismo
apostó por **EXP-B (Short Squeeze Intelligence)** y yo coincidí en que
es la más viable con datos reales disponibles — ver conversación. Este
documento es esa auditoría. **No existe `PREREGISTRATION.md` todavía**
— viene después de que el usuario decida sobre las preguntas abiertas
de la sección 4.

## ID

**EXP-017** — siguiente libre (EXP-001 a EXP-016 ya existen; EXP-016
se cerró el 2026-12-20 sin construirse).

## 0. La pregunta del programa original

> No comprar acciones castigadas como Reverse Winners, sino identificar
> cuándo una posición corta puede convertirse en combustible para una
> subida. Variables: short interest, days to cover, borrow fee,
> disponibilidad de acciones para préstamo, volumen comprador
> inesperado, float disponible.

## 1. Matriz de investigaciones previas: qué se reutiliza, qué es nuevo, qué está bloqueado

| Pieza del programa | ¿Ya investigada? | Dónde | Reutilizable |
|---|---|---|---|
| Short interest + days_to_cover + change_pct (bi-mensual, FINRA) | **Sí, ya construida y corrida** | EXP-004 (`src/prl/data/finra.py`), datos congelados 2019→2026, 1,502 símbolos S&P 1500 | **Código y datos reutilizables tal cual, cero trabajo nuevo** |
| Short volume diario (Reg SHO) | **Sí, ya construida y corrida** | EXP-004, mismo módulo | **Reutilizable tal cual** |
| Mecanismo short interest → ¿qué pasa después? | **Sí, con resultado negativo — pero mecanismo distinto** | EXP-004: "después de una caída extrema bajo presión short elevada, ¿hay reversión?" → `REJECTED` (DSR 0.27, placebo percentil 85.7%) | **No es duplicado.** EXP-004 mide reversión *después* de una caída; EXP-017 busca la *ignición* del squeeze — escasez de oferta prestable vs. demanda de recompra, sin exigir una caída previa. Comparten datos de entrada, no la hipótesis. Esto se deja explícito para que no se lea como "EXP-004 otra vez" |
| Gap / premarket / volumen intradía inesperado | **Sí, ya construida** | EXP-011 (`src/prl/data/intraday.py`, Massive) | Reutilizable, con la misma limitación declarada en EXP-011: solo ~2 años reales de historia (boundary empírico ~2025-02-01 en adelante) |
| Universo de equities con precios/volumen diario | **Sí** | `build.py`, S&P 1500 completo, 2019→2026 | Reutilizable — con una tensión de diseño real, ver sección 3 |
| "No hay float histórico gratis point-in-time" | **Ya resuelto como precedente, no como bloqueo nuevo** | El propio módulo `finra.py` (comentario en el código, EXP-004) ya declara esta limitación y ya decidió la sustitución: `days_to_cover` + `change_pct` + short volume diario en vez de float | Se adopta el mismo criterio aquí — ver sección 2 |
| `prl.stats` (DSR, bootstrap, placebo) | Ya existe | EXP-009 | Reutilizable sin cambios |
| Patrón auditoría → decisiones → pre-registro → build | Ya establecido | Todo este laboratorio | Se sigue igual |

**Conclusión de esta sección**: la plomería de datos para short interest, short volume y gap/premarket **ya existe y ya corrió** — no hay que construir nada nuevo en esos tres frentes. El único bloqueo de datos real y no resuelto es **borrow fee** (sección 2). Float tiene el mismo problema que ya se resolvió en EXP-004 con una sustitución, no es territorio nuevo.

## 2. Borrow fee / disponibilidad de préstamo — bloqueo real, investigado hoy

Busqué específicamente una fuente **gratis, con historia point-in-time
de varios años** (no solo el valor de hoy) para borrow fee y acciones
disponibles para préstamo. Resultado:

- **Ortex, QuantRocket, Eulerpool**: tienen históricos de cost-to-borrow,
  los tres son de **pago** (QuantRocket cobra explícitamente por el
  archivo histórico desde 2018; Ortex requiere key/trial).
- **IBKR (fuente primaria de la mayoría de estos datos derivados)**:
  publica disponibilidad y fee **gratis**, vía su sitio público y un
  FTP sin password (usuario `shortstock`), pero la propia documentación
  de IBKR solo muestra historia de **los últimos 10 días** por símbolo
  — inservible para un backtest de varios años.
- No encontré ninguna fuente gratuita que resuelva esto de forma
  point-in-time histórica. Esto es un bloqueo real, no una limitación
  cosmética: es la variable que el programa original señala como la
  más directamente ligada al mecanismo ("demanda de recompra vs.
  liquidez disponible").

**Float** tiene el mismo problema (yfinance solo da un snapshot actual
de `floatShares`/`sharesOutstanding`, no serie histórica point-in-time
confiable — confirmado por reportes de usuarios de que estos campos a
veces quedan congelados años sin actualizarse en fuentes gratis
similares). Pero esto **ya se resolvió una vez** en este laboratorio:
el módulo de FINRA (EXP-004) ya sustituye float por
`days_to_cover`+`change_pct`, que sí son gratis y point-in-time. No
hace falta resolverlo de nuevo, solo adoptar la misma sustitución aquí.

## 3. Tensión de diseño no resuelta: el universo

El universo ya disponible (S&P 1500, reutilizado de EXP-004) son las
~1,500 empresas más grandes/líquidas de EE.UU. **Los squeezes más
conocidos y estudiados en la literatura (GameStop, AMC, y en general
los casos con short interest > 20-30% del float) tienden a concentrarse
en small/micro caps fuera de ese universo**, precisamente porque un
float pequeño es parte del mecanismo. Si nos quedamos en S&P 1500 por
reutilizar infraestructura sin trabajo nuevo, es posible que estemos
excluyendo por diseño a buena parte de los casos donde el fenómeno es
más fuerte. Esto no bloquea el experimento, pero sí cambia lo que
puede concluirse — se deja como pregunta abierta, no como decisión mía.

## 4. Preguntas abiertas para el usuario (antes de escribir PREREGISTRATION.md)

1. **Borrow fee**: sin fuente gratis point-in-time histórica, ¿seguimos
   con la variable omitida en el backtest (usando días-to-cover +
   change_pct + short volume como proxies de escasez, igual que ya
   hace EXP-004), o prefieres que investigue si vale la pena pagar por
   una fuente histórica (Ortex/QuantRocket) antes de pre-registrar?
2. **Universo**: ¿nos quedamos en S&P 1500 (cero trabajo nuevo, pero
   probablemente sub-representa el fenómeno) o construimos un universo
   más amplio hacia small/micro-cap (trabajo nuevo de datos, mayor
   riesgo de datos ilíquidos/ruidosos)?
3. **Gap/premarket como variable**: si la incluimos, la ventana de
   backtest se reduce a ~2 años (boundary real de Massive, el mismo
   límite que ya aceptaste para EXP-011). ¿La hacemos obligatoria
   (ventana corta) o secundaria/opcional (ventana completa 2019-2026
   con short interest, gap solo donde haya dato)?
4. **Ventana y rol de EXP-004**: ¿confirmas que no hay problema en que
   esto comparta datos de entrada con EXP-004 (ya `REJECTED`), dado que
   la hipótesis es distinta (ignición de squeeze, no reversión
   post-caída)?

Sources:
- [Cost To Borrow - QuantRocket](https://quantrocket.com/blog/borrow-fees-alpha)
- [Ortex CTB history](https://docs.ortex.com/reference/stock_short_ctb_retrieve)
- [IBKR Monitoring Stock Loan Availability](https://ibkb.interactivebrokers.com/article/2024)
- [IBKR Short-Securities Availability](https://www.interactivebrokers.com/en/trading/short-securities-availability.php)
