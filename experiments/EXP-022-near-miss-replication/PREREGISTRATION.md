# EXP-022 — Replicación prospectiva de los "casi" del laboratorio

**Estado:** `LOCKED` — registrado el 2026-12-24 a petición explícita del
usuario, antes de observar ningún resultado nuevo.

## Corrección metodológica respecto a la propuesta original (importante, léase primero)

En la conversación que originó este experimento se propuso "recalcular
el DSR de los candidatos ganadores con un `n_trials` más bajo (4 en vez
de 81/300) para ver si cruzan el umbral". **Eso no es válido
estadísticamente y no se hace aquí**: P-α/P-β/P-γ (sección siguiente) se
eligieron precisamente DESPUÉS de buscar entre 300 combinaciones en
EXP-008, y la regla de EXP-005 se eligió después de buscar entre 81
variantes — el `n_trials` real que les corresponde es el tamaño de esa
búsqueda, no el número de candidatos que decidimos observar después.
Recalcular con `n_trials=4` sobre los MISMOS datos que ya produjeron
esos ganadores sería "lavar" el sesgo de selección (look-elsewhere
effect), exactamente lo que el DSR existe para impedir.

**Lo que SÍ es válido, y es lo que hace este experimento:** observar
estos 4 candidatos, ya fijos y sin tocar, sobre datos que no existían
cuando se eligieron — es decir, hacia adelante, en tiempo real, en la
cuenta demo de eToro (igual que ya hace EXP-014 con EXP-005/Cortos/
mezcla). No es un backtest nuevo; es una prueba prospectiva con
posiciones reales en un bróker real (capital virtual).

## Candidatos (fijos, no se buscan variantes nuevas — n=4)

| ID | Origen | Regla |
|---|---|---|
| **P-α** | EXP-008, mejor DSR (0.822/300) | Pesos fijos A/B/C/D = 0% / 40% / 20% / 40% |
| **P-β** | EXP-008, mejor Calmar (3.01) | Pesos fijos A/B/C/D = 0% / 30% / 20% / 50% |
| **P-γ** | EXP-008, intermedio | Pesos fijos A/B/C/D = 0% / 40% / 10% / 50% |
| **R-005** | EXP-005, bucket ganador (DSR 0.534, placebo 99.7%) | `vol_realizada_20d: alto (P90) \| drawdown_60d: bajo (P90) \| dist_max20: bajo (P90) \| beta_60d: alto (P75)` — selecciona acciones que cumplen las 4 condiciones hoy, posición a 30 días |

Ningún otro candidato se agrega después de ver resultados. Si se
quisiera probar una variante distinta de cualquiera de los 4, es un
experimento nuevo con su propio registro — no una extensión de este.

## Mecanismo de ejecución

- **Cuenta demo de eToro** (`account: "demo"`, conector ya usado por
  EXP-014, scopes `trade.demo:read/write` confirmados) — **nunca
  `account: "real"`**, misma barrera que EXP-014 ya se autoimpuso.
- **Ejecución desatendida desde el 2026-12-24** (ver Registro de
  cambios) — mismo criterio que el resto de EXP-014, NO el de EXP-007.
  La apertura inicial del 24-dic sí pasó por aprobación explícita del
  usuario (4 órdenes, una por una); a partir de la tarea programada
  diaria, entradas, salidas y ajustes de stop se ejecutan sin esperar
  confirmación por señal, igual que las demás patas de EXP-014.
- Capital asignado: **30,000 MXN**, convertido a USD al tipo de cambio
  del día de ejecución (≈19.9 MXN/USD al registrar esto, ≈$1,507 USD) —
  repartido en partes iguales entre los 4 candidatos (~$377 USD cada
  uno), salvo que el tamaño mínimo de posición de algún instrumento lo
  impida, lo cual se documenta en su momento, no se asume de antemano.
- Posiciones nuevas se registran en
  `experiments/EXP-022-near-miss-replication/estado_capital.json`
  (mismo patrón que `estado_capital_exp005.json` de EXP-014) para poder
  aislar el P&L de este experimento dentro de la cuenta demo compartida.

## Criterios de éxito (fijados antes de observar nada)

Evaluación a los **90 días naturales** desde la primera posición
abierta (no antes — una ventana corta no cambia ninguna conclusión de
fondo, solo genera ruido):

- **Por candidato**: retorno neto vs. Buy & Hold de SPY en la misma
  ventana, y vs. efectivo.
- Esto es observación, no un nuevo DSR/placebo — la muestra de 90 días
  es demasiado corta para esas pruebas. Se declara desde ahora que
  **ninguna conclusión fuerte ("funciona"/"no funciona") es válida con
  esta sola ventana** — es una primera lectura prospectiva, no una
  validación.
- Continuar más allá de 90 días requiere decisión explícita del
  usuario, igual que cualquier extensión de fase en este laboratorio.

## Restricciones

Mismas que EXP-007/EXP-014: no se toca la cuenta real, no se modifica
ningún motor de producción, no se reinterpreta ningún umbral ya fijado
en EXP-005/EXP-008 para forzar un resultado distinto al ya documentado
ahí (esos veredictos — `INCONCLUSIVE` ambos — no cambian por esto).

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-24 | Pre-registro inicial. Corrige el diseño original propuesto en conversación (recalcular DSR con n_trials menor sobre los mismos datos — inválido) por una prueba prospectiva real en cuenta demo. LOCK. | (este commit) |
| 2026-12-24 | A petición explícita del usuario, cambia el mecanismo de ejecución de "aprobación explícita por operación" (criterio EXP-007) a **desatendido** (criterio EXP-014) para la tarea programada diaria — no para la apertura inicial, que ya corrió con aprobación. | (este commit) |
