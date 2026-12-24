# EXP-021 — Overnight Alpha Engine

**Estado:** `LOCKED` — auditoría y pre-registro el 2026-12-24, siguiendo
el mismo proceso del resto del laboratorio (auditar → decidir → fijar
reglas → construir). El usuario confirmó avanzar con este experimento
(junto con EXP-023) como parte de Project Alpha Hunter.

## Pregunta de investigación

¿El retorno overnight (cierre de un día a la apertura del siguiente) de
una acción tiene capacidad predictiva propia sobre su retorno overnight
futuro, distinguible del retorno intradía (apertura a cierre) y
suficiente para generar una ventaja operable una vez descontados costos
reales?

No se asume que la anomalía existe — el programa original pide
comprobarlo, no asumirlo. **Mecanismo genuinamente nuevo para este
laboratorio** (confirmado en `PROPUESTA.md`): ningún experimento previo
descompone retorno overnight vs. intradía como señal propia.

## Hipótesis

- **H1 (Overnight Momentum)**: acciones con retorno overnight promedio
  alto en una ventana reciente (5/20/60/126 días) siguen teniendo
  retorno overnight superior en el periodo siguiente — mecanismo
  distinto del momentum tradicional (que usa el retorno total,
  cierre-a-cierre).
- **H0 (nula)**: ninguna regla de selección por momentum overnight,
  aplicada con datos y costos reales, genera ventaja distinguible del
  azar fuera de muestra, tras corregir por el número de variantes
  probadas.

## Universo (reutilizado, cero trabajo nuevo de datos)

**S&P 1500** ya congelado y usado en EXP-004/005/008/013
(`data/raw/*.parquet`, precios diarios OHLC vía yfinance, ya incluye
`open` y `close`, que es todo lo que este experimento necesita — no
requiere datos intradía de Massive). SPY como filtro de tendencia y
benchmark.

## Variables

- **Retorno overnight** = apertura(t) / cierre(t-1) − 1.
- **Retorno intradía** = cierre(t) / apertura(t) − 1.
- **Momentum overnight** (4 ventanas, cada una evaluada por separado,
  no combinadas): suma de retornos overnight de los últimos 5, 20, 60 y
  126 días — **4 variantes de la dimensión "ventana"**, no 1.
- Filtro de tendencia SPY (sobre/bajo EMA50) — **2 variantes** (con/sin
  filtro).
- Dirección: long-only vs. long-short (corto en el decil inferior de
  momentum overnight) — **2 variantes**.

**Grilla cerrada: 4 × 2 × 2 = 16 variantes.** Selección: top/bottom
decil (10%) por momentum overnight dentro del universo líquido del día
(mismo filtro de liquidez ya usado en EXP-004, para evitar micro-caps
no operables).

Día de la semana y VIX se registran como variables descriptivas para el
análisis por régimen (sección de robustez), no como una dimensión
adicional de la grilla — evita triplicar el tamaño de búsqueda sin una
razón nueva (mismo principio de "no lanzar todo el mismo día" ya
aplicado en EXP-011/012/013).

## Horizonte de tenencia (fijado, no explorado como dimensión de grilla)

**Una noche** (entrada al cierre, salida a la apertura siguiente) es el
horizonte primario — es la definición más pura de "overnight alpha".
Las ventanas de 2/5/10 sesiones que pedía el programa original quedan
como **pregunta secundaria, exploratoria**, solo si H1 a una noche
muestra evidencia que lo justifique — mismo criterio que EXP-011 usó
para diferir su pregunta de frecuencia.

## Periodo y split

Mismo estándar walk-forward del laboratorio. Cobertura real del S&P1500
congelado: 2019→2026 (confirmar fechas exactas por cobertura real antes
de correr, mismo proceso mecánico ya usado en EXP-011/013). Discovery
≈60%, validation ≈20%, locked-test ≈20% del periodo disponible,
fechas exactas a fijar como actualización de este documento antes de
correr el backtest final (no se inventan aquí sin confirmar cobertura
real).

## Ejecución realista (sección 6 del programa, tomada en serio)

**No se asume que el precio de cierre/apertura publicado es el precio
ejecutable** — limitación explícita, igual que ya se declaró en
EXP-012 para el continuo de futuros de Yahoo. yfinance reporta
OHLC de la sesión regular; no modela específicamente el precio de
subasta de cierre/apertura (auction price), que puede diferir del
último trade reportado. Esto se declara como limitación de v1, no se
finge resuelto.

## Costos

0.05% comisión + 0.05% slippage por lado (estándar `METHODOLOGY.md`).
Limitación declarada arriba: el slippage real en subastas de
apertura/cierre puede ser distinto al de operar en medio del día — no
modelado por separado en v1.

## Benchmarks

SPY buy & hold, momentum tradicional (cierre-a-cierre, ya investigado
en EXP-002/005 — comparación directa para aislar si la ventaja viene
específicamente del tramo overnight), estrategia intradía equivalente
(mismo ranking pero manteniendo solo durante el día, no overnight) y
efectivo.

## Validación

DSR (n_trials=16, el tamaño real de la grilla), bootstrap por bloques,
placebo con potencia verificada, walk-forward con locked-test tocado
una sola vez — mismo estándar que EXP-004/005/008/011/013/017.

## Criterios de éxito

`VALIDATED`: supera SPY y momentum tradicional en el locked-test, DSR >
0.95, placebo distingue del azar. `REJECTED`: no supera benchmarks o
DSR < 0.5 o placebo no distingue. `INCONCLUSIVE`: cualquier otro caso.

## Restricciones

No modifica ningún motor de producción ni experimento existente. No se
construyen las ventanas de 2/5/10 sesiones en v1 sin resultado real de
la ventana de 1 noche.

## Fuera de alcance de v1

Ventanas de tenencia múltiples, día de la semana y VIX como dimensiones
activas de la grilla (quedan como análisis descriptivo), modelado
específico del precio de subasta.

## Fechas de split (fijadas el 2026-12-24, cobertura real, ninguna vista de resultados de por medio)

Mismo proceso mecánico que EXP-011/013: se confirma la cobertura real
del universo congelado antes de fijar fechas, no se inventan. De los
1,502 símbolos de `data/universes/sp1500_short_pressure.txt`
(reutilizado de EXP-004), 1,486 tienen archivo de datos en
`data/raw/*.parquet` (16 faltantes, se omiten igual que EXP-004/005 —
sin archivo, sin elegibilidad posible, nunca se inventa el dato).
Fecha de fin común: prácticamente todos los símbolos (incluyendo
`SPY`) tienen su última fila en `2026-12-23` (dato más reciente del
día de este pre-registro; el símbolo con el dato más atrasado termina
en `2026-12-08`, 11 sesiones antes — se descarta solo como universo
elegible ese tramo final, no bloquea la fecha de corte global).

Fecha de inicio: no se usa la intersección de inicio de los 1,486
símbolos (sería 1990-01-02, solo por los nombres más antiguos — exigir
eso dejaría el universo inicial con decenas de nombres, no miles).
Se usa el mismo criterio que ya fijó EXP-004 para este universo exacto:
**2019-01-02**, punto en el que 1,331 de 1,486 símbolos (89.6%) ya
tienen historia iniciada — suficiente amplitud para una selección por
decil (10%) con ~130-150 nombres elegibles por lado desde el arranque,
sin exigir cobertura total de 1990 que recortaría el universo a un
puñado de blue chips. Los símbolos que entran después de 2019-01-02
simplemente no son elegibles hasta cumplir `min_historia=252` sesiones
propias (ver `IMPLEMENTATION_SPEC.md`) — no se fuerza su inclusión
temprana.

**Ventana total: 2019-01-02 → 2026-12-23** (2,006 sesiones de `SPY`,
calendario maestro). Split walk-forward, bloques contiguos, el más
reciente = locked-test, tocado una sola vez (mismo criterio que
EXP-004/005/008/011/013):

* **Discovery**: 2019-01-02 → 2023-10-31 (1,217 sesiones, 60.7%) —
  incluye el ciclo alcista 2019, el crash COVID de marzo 2020, la
  recuperación 2020-2021 y el bear market de 2022: suficiente
  variación de régimen para elegir entre las 16 variantes sin verlas
  en validation/locked-test.
* **Validation**: 2023-11-01 → 2025-05-30 (395 sesiones, 19.7%) —
  tramo alcista distinto al de discovery, usado solo para elegir LA
  variante ganadora entre las 16 (nunca para derivar nada nuevo).
* **Locked-test**: 2025-06-02 → 2026-12-23 (394 sesiones, 19.6%,
  tocado una sola vez) — el periodo más reciente, nunca visto hasta la
  corrida final.

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-24 | Pre-registro inicial, parte de Project Alpha Hunter. Grilla cerrada a 16 variantes (4 ventanas × 2 filtro SPY × 2 dirección), horizonte de 1 noche como primario, resto diferido. LOCK. | (este commit) |
| 2026-12-24 | Fija fechas exactas de discovery/validation/locked-test a partir de la cobertura real confirmada del universo congelado (1,486/1,502 símbolos con datos, fin común 2026-12-23, inicio 2019-01-02 con 89.6% del universo ya iniciado — mismo criterio que EXP-004 para este universo). Decisión mecánica, no de juicio; ninguna vista de resultados de por medio. | (este commit) |
