# EXP-006 — Informe de calidad de datos (etapa 1)

Generado por `scripts/build_quality_report.py` sobre `data/raw/` (ver `data/manifest.json`). Nada se imputa; todo hueco se reporta.

## Mapa instrumentId → símbolo

- 404 ids con símbolo en `assets/history`; sin conflictos (mismo id con 2 símbolos): 0; símbolos con 2 ids: 0.
- Ids que en los datos congelados solo aparecen con símbolo en blanco: [2214, 8103, 8604, 8880, 9062, 9538, 9735]. Resueltos con `GET /api/v1/market-data/instruments` (suplemento transcrito): [2214, 8103, 8604, 8880, 9062, 9538, 9735]; sin resolver: [].
- Formato de símbolo no uniforme entre rutas (p. ej. `OGN.US` en `symbolFull` vs. el ticker usado en otras fuentes): el mapeo a series de precios externas es **pendiente** y debe validarse símbolo a símbolo.

## Estabilidad de la API (hallazgo)

- Dos descargas de `TheDividendFund/assets/history` con horas de diferencia dieron **valores numéricos idénticos** pero la primera traía símbolos en blanco (4 instrumentos, 278 filas-activo en 266 días) y la segunda ninguno. La resolución de `symbol` es inestable en el servidor, no los pesos.
- Implicación: los blancos se resuelven con un mapa id→símbolo (aquí sin conflictos) y/o re-descargando. **mick_repo lo confirma:** el 2026-12-02 una primera lectura dio ~89% de peso en blanco y una descarga posterior (misma ruta, horas después) dio 0%; por eso se reincorporó como sujeto ADICIONAL (ver `SUJETO_SUSTITUTO.md`).

## KeshavLohiya

**Historia (assets/history):** 1067 filas 2024-01-01 → 2026-12-02, sin huecos de calendario en el efectivo (1067 días con efectivo). Asignación por instrumento: 350 días desde 2025-12-02; huecos de asignación (fecha previa → siguiente): [('2025-12-03', '2025-12-14'), ('2026-04-03', '2026-04-05'), ('2026-04-15', '2026-04-17'), ('2026-06-21', '2026-06-23'), ('2026-07-10', '2026-07-12'), ('2026-09-06', '2026-09-08'), ('2026-09-20', '2026-09-22')]. Instrumentos distintos: 27; activos por día 7–12. Peso con símbolo en blanco: media 1.702%, máx 16.446%. Suma pesos+efectivo: 0.9861–1.0084 (días fuera de ±5%: 0).

**Serie de ganancia diaria:** 1066 puntos 2024-01-01 → 2026-12-01 (la última fecha es 1 día anterior a la historia), sin huecos; compuesta recalculada 1.117498 vs. reportada 1.117498; mín/máx diaria -0.0999/0.0478; días con retorno exactamente 0: 202 (¿fines de semana/feriados? no verificado); no finitos: 0.

**Cartera viva:** 40 posiciones (40 ids únicos), 11 instrumentos, 40 largas / 0 cortas, apalancamiento [1], aperturas 2025-11-24 → 2026-11-24, suma investmentPct 96.56%. Sin resolver: 0 posiciones (0.00% del peso) ids [].

## thomaspj

**Historia (assets/history):** 1067 filas 2024-01-01 → 2026-12-02, sin huecos de calendario en el efectivo (1067 días con efectivo). Asignación por instrumento: 350 días desde 2025-12-02; huecos de asignación (fecha previa → siguiente): [('2025-12-03', '2025-12-14'), ('2026-04-03', '2026-04-05'), ('2026-04-15', '2026-04-17'), ('2026-06-21', '2026-06-23'), ('2026-07-10', '2026-07-12'), ('2026-09-06', '2026-09-08'), ('2026-09-20', '2026-09-22')]. Instrumentos distintos: 41; activos por día 10–20. Peso con símbolo en blanco: media 3.480%, máx 14.816%. Suma pesos+efectivo: 0.9897–1.0033 (días fuera de ±5%: 0).

**Serie de ganancia diaria:** 1066 puntos 2024-01-01 → 2026-12-01 (la última fecha es 1 día anterior a la historia), sin huecos; compuesta recalculada 0.444730 vs. reportada 0.444730; mín/máx diaria -0.0855/0.0992; días con retorno exactamente 0: 225 (¿fines de semana/feriados? no verificado); no finitos: 0.

**Cartera viva:** 177 posiciones (177 ids únicos), 10 instrumentos, 177 largas / 0 cortas, apalancamiento [1], aperturas 2026-06-09 → 2026-11-30, suma investmentPct 100.00%. Sin resolver: 0 posiciones (0.00% del peso) ids [].

## Momentum-LS

**Historia (assets/history):** 1067 filas 2024-01-01 → 2026-12-02, sin huecos de calendario en el efectivo (1067 días con efectivo). Asignación por instrumento: 349 días desde 2025-12-02; huecos de asignación (fecha previa → siguiente): [('2025-12-02', '2025-12-14'), ('2026-04-03', '2026-04-05'), ('2026-04-15', '2026-04-17'), ('2026-06-21', '2026-06-23'), ('2026-07-10', '2026-07-12'), ('2026-09-06', '2026-09-08'), ('2026-09-20', '2026-09-22')]. Instrumentos distintos: 289; activos por día 28–62. Peso con símbolo en blanco: media 0.665%, máx 3.479%. Suma pesos+efectivo: 0.9995–1.0007 (días fuera de ±5%: 0).

**Serie de ganancia diaria:** 1066 puntos 2024-01-01 → 2026-12-01 (la última fecha es 1 día anterior a la historia), sin huecos; compuesta recalculada 0.762032 vs. reportada 0.762032; mín/máx diaria -0.0675/0.0530; días con retorno exactamente 0: 329 (¿fines de semana/feriados? no verificado); no finitos: 0.

**Cartera viva:** 183 posiciones (183 ids únicos), 52 instrumentos, 132 largas / 51 cortas, apalancamiento [1], aperturas 2026-05-28 → 2026-12-01, suma investmentPct 96.13%. Sin resolver: 0 posiciones (0.00% del peso) ids [].

## TheDividendFund

**Historia (assets/history):** 1067 filas 2024-01-01 → 2026-12-02, sin huecos de calendario en el efectivo (1067 días con efectivo). Asignación por instrumento: 349 días desde 2025-12-02; huecos de asignación (fecha previa → siguiente): [('2025-12-02', '2025-12-14'), ('2026-04-03', '2026-04-05'), ('2026-04-15', '2026-04-17'), ('2026-06-21', '2026-06-23'), ('2026-07-10', '2026-07-12'), ('2026-09-06', '2026-09-08'), ('2026-09-20', '2026-09-22')]. Instrumentos distintos: 97; activos por día 20–39. Peso con símbolo en blanco: media 0.000%, máx 0.000%. Suma pesos+efectivo: 0.9884–1.0043 (días fuera de ±5%: 0).

**Serie de ganancia diaria:** 1066 puntos 2024-01-01 → 2026-12-01 (la última fecha es 1 día anterior a la historia), sin huecos; compuesta recalculada 0.537053 vs. reportada 0.537053; mín/máx diaria -0.0517/0.0554; días con retorno exactamente 0: 202 (¿fines de semana/feriados? no verificado); no finitos: 0.

**Cartera viva:** 131 posiciones (131 ids únicos), 31 instrumentos, 131 largas / 0 cortas, apalancamiento [1], aperturas 2026-05-12 → 2026-12-02, suma investmentPct 81.21%. Sin resolver: 0 posiciones (0.00% del peso) ids [].

## mick_repo (sujeto adicional)

**Historia (assets/history):** 1067 filas 2024-01-01 → 2026-12-02, sin huecos de calendario en el efectivo (1067 días con efectivo). Asignación por instrumento: 349 días desde 2025-12-02; huecos de asignación (fecha previa → siguiente): [('2025-12-02', '2025-12-14'), ('2026-04-03', '2026-04-05'), ('2026-04-15', '2026-04-17'), ('2026-06-21', '2026-06-23'), ('2026-07-10', '2026-07-12'), ('2026-09-06', '2026-09-08'), ('2026-09-20', '2026-09-22')]. Instrumentos distintos: 23; activos por día 12–16. Peso con símbolo en blanco: media 0.000%, máx 0.000%. Suma pesos+efectivo: 0.9773–1.0156 (días fuera de ±5%: 0).

**Serie de ganancia diaria:** 1066 puntos 2024-01-01 → 2026-12-01 (la última fecha es 1 día anterior a la historia), sin huecos; compuesta recalculada 1.164621 vs. reportada 1.164621; mín/máx diaria -0.0519/0.0738; días con retorno exactamente 0: 179 (¿fines de semana/feriados? no verificado); no finitos: 0.

**Cartera viva:** 122 posiciones (122 ids únicos), 14 instrumentos, 122 largas / 0 cortas, apalancamiento [1], aperturas 2024-10-04 → 2026-10-29, suma investmentPct 82.10%. Sin resolver: 0 posiciones (0.00% del peso) ids [].

## Procedencia y límites de los archivos

- `data/raw/*.json.gz`: respuestas byte a byte (hash en `manifest_raw.json`).
- `KeshavLohiya__portfolio_live.json`, `profile_summary_*` y el suplemento de instrumentos: la herramienta los devolvió en línea (no como archivo) y se **transcribieron a mano**; no son byte-idénticos. Verificación mínima de la cartera de Keshav: 40 posiciones, ids únicos, suma investmentPct 96.56% (+ ~3.4% de efectivo/crédito reportado). Re-descargar byte a byte queda pendiente si hay forma de guardar la salida.
- `fetched_utc` es la hora de modificación del archivo fuente (aprox. 2026-12-02 21:59–22:00 UTC).
- Los datos de la API pueden cambiar entre descargas (ver hallazgo de estabilidad): este congelado es una instantánea, no la verdad definitiva.
