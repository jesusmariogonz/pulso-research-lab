# Cortos simulados a 5 sesiones/días — documentación científica

> **Actualización 2026-12-06: la pata de Bitcoin se retiró a pedido
> explícito del usuario**, con la ventana todavía abierta (cerraba el
> 2026-12-09, no por su propio criterio de salida). No se borra el
> historial: su último estado registrado, justo antes de retirarla, queda
> en la sección 10. `BITCOIN_PREREGISTRO.md` sigue intacto como la fuente
> primaria de lo que se pre-registró; `scripts/seguimiento_cortos.py` ya no
> la descarga ni la calcula desde esa fecha. El resto de este documento
> (secciones 4 y 6) describe el diseño tal como estuvo vigente del
> 2026-12-04 al 2026-12-06 — se deja sin reescribir, con esta nota como
> única corrección, para no simular que Bitcoin nunca estuvo.

> **Continuación 2026-12-14:** el experimento siguió con una cohorte 2 (RH, FIS, FLG; 5,000 MXN de papel),
> documentada en `../EXPLORATORIO-cortos-cohorte-2/README.md`. Esta cohorte 1 quedó cerrada el 2026-12-10 y no se modifica.

**Etiqueta: EXPLORATORIO, solo papel.** No es un experimento pre-registrado
con el mismo rigor que EXP-001...EXP-008 de este repositorio (no hay grilla
de variantes, no hay corrección por múltiples pruebas, no hay DSR/placebo):
es una observación puntual, documentada aquí con el mismo estándar de
transparencia (qué se fijó, cuándo, y qué se agregó después) para que sus
limitaciones queden tan claras como sus resultados. Ningún dinero real ni
cuenta de broker está involucrado en ningún momento.

## 1. Motivación y pregunta

El 2026-12-04, antes de la apertura, el usuario preguntó: *¿acciones que
cumplen señales técnicas bajistas y que NO están ya en el bucket de EXP-005
(Reverse Winners) caen en 5 sesiones, y valdría la pena abrir cortos
reales?* Es una pregunta exploratoria, no una hipótesis de un experimento
formal — no hay grilla de parámetros, no hay universo histórico, no hay
corrección por multiplicidad. Más tarde el mismo día (18:58 UTC) el usuario
extendió la pregunta a Bitcoin con una intuición direccional explícita:
*"va a bajar"*.

**Relación con trabajo formal de este repositorio — importante no
confundirlos:**
- **EXP-004 (Short Pressure Reversal)** investigó, con metodología
  sistemática (grilla cerrada de 140 variantes, universo S&P 1500 completo,
  DSR, placebo), si una *presión de cortos elevada + agotamiento de precio*
  predice reversión. Resultado: `REJECTED` — vence a su baseline pero el DSR
  (0.27) no supera el umbral de rechazo y el placebo no distingue del azar
  (ver `experiments/EXP-004-short-pressure-reversal/RESULTADOS.md`). Es una
  señal de **reversión** (comprar después de la caída), no de continuación
  bajista — metodológicamente distinta de lo que se prueba aquí.
- El pre-registro de este exploratorio menciona además "los resultados
  previos del chat (el filtro bajista no predijo caídas en simulaciones
  históricas con sesgo de supervivencia)" como referencia. **Esa referencia
  es informal: una conclusión discutida en conversación, no un análisis
  commiteado ni reproducible en este repositorio.** Se reporta aquí tal cual
  para que quede registrado que existe, pero no debe tratarse como
  evidencia verificable — es una limitación de este documento, no un
  hallazgo citable.

Ninguno de los dos antecedentes usa el mismo filtro técnico discrecional
(tendencia bajista + momentum negativo vs. SPY + ruptura con volumen +
caídas crecientes) que se fijó aquí el 2026-12-04.

## 2. Cronología de decisiones (evidencia de que nada se fijó viendo el resultado)

Cada fila es un commit real, con su timestamp UTC — el orden cronológico
es la garantía de que la selección y las reglas se fijaron antes de conocer
los precios de la ventana que evalúan.

| Timestamp (UTC) | Commit | Qué se fijó |
|---|---|---|
| 2026-12-04 10:52:33 | `8b39430` | Pre-registro de 3 cortos en acciones (lista fijada **antes de la apertura** del 12-04) |
| 2026-12-04 18:58:28 | `59573ed` | Pre-registro del corto de Bitcoin (entrada = precio al momento exacto del registro) |
| 2026-12-04 19:02:12 | `3a88f3d` | Script de seguimiento diario (`scripts/seguimiento_cortos.py`) |
| 2026-12-05 00:00:41 | `d776f03` | **Adenda posterior a la entrada**: vista de cartera combinada + trailing stop simulado |
| 2026-12-05 00:04:18 | `0148ba1` | **Adenda posterior**: el trailing stop se recalibra a diario con ATR en vez de un % fijo |

Las dos últimas filas son deliberadamente adendas, no parte del diseño
original — ver sección 5.

## 3. Diseño — pata 1: acciones (DAN, BHF, WAFD + control + SPY)

**Universo y selección** (fijada el 12-04 antes de la apertura, con el
cierre del 12-03 como corte de datos — 1,476 acciones del S&P 1500 con
datos completos):

- Criterios técnicos (4 posibles): tendencia bajista, momentum negativo vs.
  SPY a 3 y 6 meses, ruptura a la baja con volumen en las últimas 5
  sesiones, caídas más grandes y frecuentes. **No se evaluaron señales
  fundamentales ni de comportamiento** (utilidades, deuda, insiders, interés
  corto, noticias) — no había datos disponibles para esas dimensiones en
  esta corrida puntual.
- Excluidas: las 60 posiciones ya en el bucket de EXP-005 y cualquier
  acción que ese mismo día pasara su propio filtro.
- **Regla de selección (fijada, no post-hoc):** las que cumplen 4 de 4
  criterios → DAN, BHF, WAFD, NBHC. Como hay 4 candidatas para 3 cupos, el
  desempate fijado de antemano fue *mayor debilidad relativa contra el SPY a
  6 meses* → selecciona **DAN, BHF, WAFD** (NBHC pasa al grupo de control).
- **Grupo de control:** las otras 39 acciones de la lista fijada
  (`lista_fijada_2026-12-04.csv`, con 3 de 4 criterios cada una), en corto
  igual-ponderado — sirve para distinguir si el filtro de 4/4 aporta algo
  por encima de un filtro técnico bajista más laxo. **Benchmark adicional:**
  SPY comprado (largo) desde la misma apertura, para distinguir señal de
  simple beta de mercado.

**Construcción de la operación:**
- Corto simulado de $1,000 de valor nominal por posición, sin apalancamiento.
- Entrada: apertura oficial del 2026-12-04 (la decisión se tomó con el
  cierre del 12-03; nunca se usa el cierre del día de la señal misma, para
  no mirar un precio posterior a la decisión).
- Ventana: cierres de 12-04, 12-07, 12-08, 12-09, 12-10. Salida en el cierre
  del 12-10 (5 sesiones), **sin stop en el diseño original**.
- Costos: 0.1% por lado (comisión + slippage) sobre el nominal.
  **Explícitamente NO modelado:** costo de pedir prestadas las acciones,
  disponibilidad real de préstamo, dividendos que un corto real debe pagar,
  ni liquidación forzada. Precios sin ajustar.
- Retorno de un corto = (precio de entrada − precio de salida) / precio de
  entrada.
- Se registra también el máximo movimiento adverso (mayor alza intradía
  contra la posición) y la mayor baja, para entender qué habría activado un
  stop hipotético — sin aplicar ninguno en el diseño original.

**Regla de lectura fijada desde el pre-registro:** con 3 acciones y 5
sesiones **no se puede concluir nada estadístico**. Ni un resultado
positivo ni uno negativo justifica abrir cortos reales — sirve únicamente
para observar la mecánica y el tamaño de los movimientos.

## 4. Diseño — pata 2: Bitcoin (BTC-USD)

Pre-registrado por separado (18:58 UTC del 12-04), motivado por una
intuición direccional explícita del usuario ("va a bajar") — se señala así
en el propio pre-registro: *"un resultado, sea cual sea, no demuestra ni
refuta que alguien pueda anticipar la dirección de Bitcoin"*.

- Instrumento: BTC-USD, barras de 1 hora (Yahoo Finance).
- **Prueba oficial (la única que cuenta):** entrada = 49,003 USD, cierre de
  la barra de las 18:00 UTC del 12-04, leída al momento del registro
  (18:58 UTC). Salida = cierre de la barra de las 18:00 UTC del 12-09 (120
  horas después; Bitcoin opera 24/7).
- Corto de $1,000 nominal, sin apalancamiento, sin stop en el diseño
  original. Costos: 0.1% por lado. No modelado: costo de financiamiento del
  corto, liquidación forzada, diferencias entre exchanges.
- **Referencia retrospectiva, marcada explícitamente como inválida como
  prueba:** una entrada hipotética "en la mañana" (apertura US, 14:00 UTC,
  51,812 USD) que el usuario pidió evaluar *después* de ver que Bitcoin ya
  había caído — se reporta solo para comparar tamaños de movimiento, nunca
  para concluir nada, porque se fijó con el resultado ya conocido.

## 5. Adenda post-entrada: cartera combinada y trailing stop — por qué es una ruptura deliberada del diseño original

El 2026-12-05 (horas después de la entrada, con Bitcoin ya cayendo con
fuerza) el usuario pidió dos cosas que **no estaban en ninguno de los dos
pre-registros** (que decían explícitamente "sin stops"):

1. Una vista de cartera que suma el P&L no realizado de las 3 acciones +
   Bitcoin ($1,000 nominales cada posición).
2. Un trailing stop simulado de cortos: nivel = cierre más bajo desde la
   entrada × (1 + distancia%); solo baja, nunca sube; se activa si el
   máximo de una barra **posterior** lo toca (llenado al nivel, o a la
   apertura si hay gap por encima).

**Esto se documenta explícitamente como una desviación del pre-registro
original, no como un rediseño retroactivo del experimento** — el resultado
"sin stop" se sigue calculando y reportando en paralelo, precisamente para
que la adenda no pueda usarse para ocultar el escenario sin ella.

Los parámetros de la primera versión (6% en acciones, 10% en Bitcoin) eran
una elección **no calibrada**, fijada ya con Bitcoin a la baja — el propio
registro lo señala como una limitación, no un hallazgo. Horas más tarde
(2026-12-05 00:04 UTC) se recalibró a una distancia dinámica = 2.5 × ATR(14)
en % del precio, recalculada con cada cierre diario sin mirar el futuro. El
multiplicador 2.5 también es una elección del autor del código, **no
optimizada ni buscada en una grilla** — se declara así para que no se
confunda con un parámetro validado.

## 6. Estado interino (última corrida: 2026-12-05 22:32 UTC)

**No es un resultado final** — la ventana de acciones cierra el 2026-12-10
y la de Bitcoin el 2026-12-09; estas cifras son de una ventana en curso y
pueden revertirse por completo antes del cierre.

| Posición | Entrada | Último precio | Fecha último dato | Retorno bruto corto | Retorno neto (con costos) | Stop (ATR 2.5×14) activado? | PnL neto en $1,000 nominales |
|---|---|---|---|---|---|---|---|
| DAN (acción) | 20.99 | 20.51 | 2026-12-04 (cierre, día 1/5) | +2.29% | +2.09% | No — distancia actual 13.6% | +$20.90 |
| BHF (acción) | 44.84 | 43.78 | 2026-12-04 (cierre, día 1/5) | +2.36% | +2.16% | No — distancia actual 9.5% | +$21.60 |
| WAFD (acción) | 25.79 | 25.46 | 2026-12-04 (cierre, día 1/5) | +1.28% | +1.08% | No — distancia actual 7.5% | +$10.80 |
| BTC (Bitcoin) | 49,003 | 43,626 (2026-12-05 22:00 UTC) | — | +10.97% | +10.77% | No — distancia actual 14.9% | +$107.70 |
| **Cartera combinada (4 × $1,000 nominal)** | | | | | **+4.03%** | **0 de 4 activados** | **+$161.00** |

Contexto de los benchmarks al mismo corte (solo 1 sesión bursátil
transcurrida, 12-04): el grupo de control (39 acciones, 3/4 criterios)
promedió **+0.87%** de retorno de corto bruto ese día, y el SPY comprado
desde la misma apertura cayó **−0.82%** (es decir, un corto en SPY habría
ganado +0.82%). Con una sola sesión de datos para las acciones, esto no
permite todavía comparar la selección de 3/4 vs. control de forma
significativa — hace falta llegar al cierre del 12-10.

El motor del movimiento en Bitcoin: la caída ocurrió casi toda entre las
18:00 y las 00:00 UTC del 12-04/12-05 (de 49,003 a ~43,900), y se ha
mantenido deprimida desde entonces sin recuperar ese nivel — el máximo
movimiento adverso contra el corto en toda la ventana hasta ahora fue de
solo +1.25% (muy por debajo del nivel del stop, que nunca estuvo cerca de
activarse).

*(Nota de cobertura: las acciones solo tienen un cierre registrado porque
el 12-04 fue viernes y el 12-05/12-06 son fin de semana — la próxima
sesión hábil es el lunes 12-07; no es un error ni un dato faltante.)*

## 7. Qué puede y qué NO puede concluir este ejercicio

- **Tamaño de muestra: 3 acciones + 1 posición en Bitcoin, una sola ventana
  de 5 sesiones/días.** No hay manera estadísticamente válida de separar
  señal de ruido con este n — está fijado así desde el pre-registro, no es
  una limitación descubierta después.
- No valida ni invalida el filtro técnico bajista como señal de trading
  real — ni siquiera direccionalmente, porque no hay grupo de comparación
  histórico ni corrección por múltiples intentos.
- No es evidencia a favor ni en contra de que Bitcoin vaya a seguir
  cayendo — es una observación de una ventana ya en curso.
- El trailing stop y su recalibración ATR son una exploración de mecánica
  de gestión de riesgo, no un resultado optimizado ni validado — sus
  parámetros se declaran explícitamente como elecciones no calibradas.
- No modela fricciones reales de un corto (préstamo, disponibilidad,
  dividendos, financiamiento, liquidación forzada) — el retorno reportado
  es un techo optimista, no un estimado conservador.

## 8. Calendario de cierre (automático, programado)

Dos scheduled tasks ya creadas van a escribir el resultado final y no
requieren intervención manual:

| Trigger | Dispara | Escribe |
|---|---|---|
| `trig_01SrzD1wpNSLi7WcJMuFKAvS` — "Evaluar experimento de 3 cortos simulados" | 2026-12-10 23:20 UTC (tras el cierre del 12-10) | `experiments/EXPLORATORIO-cortos-5-dias/RESULTADO.md` |

Además, `trig_01265tQ7YgpNUKWcyjcKnGu2` actualiza el reporte interino
diariamente a las 17:30 ET y lo publica en jesus-site
(`/pulso-mercado/research/exploratorio-cortos-5-dias`), hasta que la
ventana de acciones cierre, momento en el que esa tarea se desactiva sola.

El trigger que evaluaba Bitcoin el 2026-12-09
(`trig_01CxwDhwEfYyDpgVWn3PADaA`, "Evaluar corto simulado de Bitcoin") se
**eliminó el 2026-12-06**, junto con el retiro de esa pata — ver sección
10.

## 9. Reproducibilidad

```bash
python scripts/seguimiento_cortos.py <ruta_salida.json>
```

Recalcula todo desde cero contra Yahoo Finance en cada corrida (idempotente,
no acumula estado propio; ya no incluye Bitcoin desde el 2026-12-06).
Reglas completas y timestamps exactos del pre-registro: `PREREGISTRO.md` y
`BITCOIN_PREREGISTRO.md` en este mismo directorio — este documento los
resume e interpreta, pero esos dos son la fuente primaria de lo que se
fijó y cuándo.

## 10. Bitcoin — último estado antes de retirarlo (2026-12-06)

**Esta sección queda congelada**: no se actualiza más, porque la pata de
Bitcoin dejó de seguirse desde el 2026-12-06, a pedido explícito del
usuario. La ventana oficial no había cerrado (cerraba el 2026-12-09) —
este es el estado a medio camino, no un resultado final.

| Campo | Valor |
|---|---|
| Entrada | 49,003 USD (cierre barra 18:00 UTC del 2026-12-04) |
| Último precio registrado | 45,864 USD (barra 13:00 UTC del 2026-12-06) |
| Retorno del corto, bruto | +6.41% |
| Retorno del corto, neto de costos | +6.21% |
| Mayor movimiento adverso (alza contra el corto) | +1.25% — nunca cerca de activar el trailing stop |
| Mayor baja a favor del corto | −16.58% (el 2026-12-05, antes de recuperar parte del terreno) |
| Trailing stop (2.5× ATR14) | Abierto, nunca activado — distancia al stop 9.26% al momento del retiro |
| Ventana oficial | NO cerrada (cerraba el 2026-12-09 18:00 UTC) |

Para contexto: el corto llegó a estar +10.97% bruto el 2026-12-05 (la caída
más fuerte fue entre las 18:00 y las 00:00 UTC del 12-04/12-05, de 49,003 a
~43,900) y luego recuperó parte del terreno perdido hasta los 45,864 del
retiro. Como con cualquier observación de n=1 sin cerrar su ventana, este
número intermedio no es ni mejor ni peor evidencia que el que había un día
antes — es simplemente dónde estaba el precio cuando se dejó de seguir.
