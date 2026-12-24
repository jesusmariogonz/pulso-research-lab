# EXP-013 — Interest Rate & Macro Regime Engine

**Estado:** `LOCKED` — el usuario confirmó el 2026-12-14 las 4 decisiones
de `AUDITORIA.md`: empezar por el **Modelo B** (solo tasas, no el C
completo), incluir **México desde Fase 1**, aceptar que varias
categorías de régimen salgan `INCONCLUSIVE` por falta de datos (en vez
de forzar 10 categorías desde el inicio), y refrescar `LEADING` antes de
decidir — **confirmado que `USSLIND` fue descontinuada por la Fed de
St. Louis en 2020-02** (verificado en vivo contra el CSV público de
FRED, no era un archivo local viejo) — **se excluye de este experimento**.

## Pregunta de investigación (Modelo B, alcance de Fase 1)

¿Los regímenes de tasas de interés (nivel y dirección, en EE.UU. y su
diferencial con México) tienen capacidad explicativa real sobre el
desempeño relativo de VOO/QQQ/BND/GLD/efectivo, y usar esa información
mejora una estrategia de asignación frente a una que no la usa?

No se asume que el nivel de tasas importa más que la dirección, ni que
el diferencial México-EE.UU. es relevante para activos en dólares — el
programa original pide explícitamente comprobarlo, no asumirlo.

## Clasificación de régimen — Fase 1 simplificada (decisión de esta auditoría + confirmación del usuario)

El programa original pide cruzar 4 dimensiones (nivel × dirección ×
velocidad × sorpresa). **Se empieza solo con 2 dimensiones** (nivel +
dirección), dejando velocidad y sorpresa de política monetaria para una
iteración posterior, **solo si la clasificación de 2 dimensiones ya
muestra algo real** — mismo principio de "no lanzar todo el mismo día"
ya aplicado en EXP-011/012, y la razón directa por la que se evita
repetir el sobreajuste de ADR 0033 (ver `AUDITORIA.md`, sección 1).

* **Nivel**: terciles históricos de `DGS10` (bajo/medio/alto),
  recalculados de forma expansiva (solo con datos hasta la fecha de
  corte, sin look-ahead) — no un umbral fijo elegido por el nivel
  actual.
* **Dirección**: signo del cambio de `DGS10` en una ventana móvil de 6
  meses (subiendo/bajando/estable, con una banda muerta alrededor de
  cero para "estable" — el ancho de la banda se fija antes de ver
  resultados, no se ajusta después).
* **6 celdas** (3 niveles × 3 direcciones) en vez de las 10 categorías
  macro completas del programa — se declara desde ahora que algunas
  celdas (ej. "nivel alto + bajando rápido", poco frecuente
  históricamente) pueden no tener observaciones independientes
  suficientes, y que un resultado `INCONCLUSIVE` para esa celda es
  honesto, no un fallo.

## Variables de tasas (fijadas, con su tratamiento correcto declarado)

| Variable | Fuente | Tratamiento | Cobertura real |
|---|---|---|---|
| `DGS10`, `DGS2`, `T10Y2Y` | FRED, ya en catálogo | Yield de mercado — **sin vintage**, correcto así (no se revisan después) | 1962/1976 → hoy |
| `DFII10` (tasa real), `T10YIE` (breakeven inflación) | FRED, **nuevos, agregados hoy a `catalog.yaml`** | Yield de mercado — sin vintage | 2003-01-02 → hoy (confirmado en vivo) |
| `FEDFUNDS` | FRED, ya en catálogo (`fred_vintage`) | **Point-in-time real** (vintages ALFRED, ya construido en EXP-002) | 1954-07 → hoy |
| Tasa objetivo Banxico (`SF61745`) | Banxico SIE API, **descargada y congelada** | Yield/tasa de mercado — sin vintage | **2008-01-21 → hoy, 6,807 filas (diaria)** |
| CETES 28d (`SF60633`) | Banxico SIE API, **descargada y congelada** | Tasa de mercado (subasta semanal) — sin vintage | **2006-09-19 → hoy, 1,056 filas** |
| INPC México (`SP1`) | Banxico SIE API, **descargada y congelada** | Estadística con rezago, **sin tratamiento point-in-time** (Banxico no tiene un servicio de vintages equivalente a ALFRED confirmado) — limitación declarada, igual categoría que CPI/UNEMP de EE.UU. pero sin el vintage que esas sí tienen | **1990-01-01 → hoy, 443 filas (mensual)** |
| `USSLIND` | — | **Excluida — serie descontinuada en 2020-02, confirmado en vivo** | N/A |

**Resuelto**: el token de Banxico ya se agregó (`Bmx-Token`, Network
secrets) y las 3 series de México se descargaron y congelaron
(`data/raw_mexico/`, manifiesto `manifest_mexico.json`, módulo
`prl.data.banxico`). **INEGI ya no es necesario** — Banxico redistribuye
su propio INPC (serie `SP1`), confirmado con una descarga real.

## Universo de activos — Fase 1 (narrow, decisión de esta auditoría)

**VOO, QQQ, BND, GLD + efectivo** (serie de tasa de efectivo ya en
catálogo, `BIL`/`DTB3`) — los 4 ETFs con cobertura más larga ya
confirmada (QQQ desde 1999, GLD desde 2004, BND desde 2007, VOO desde
2010). **VT y VWO se agregan hoy a `catalog.yaml` pero NO entran a la
grilla de Fase 1** — quedan para una fase posterior si el Modelo B
muestra algo real con el universo narrow.

**Split walk-forward**: el periodo común más largo que permiten los 4
activos a la vez es **2010-09 → hoy** (acotado por VOO) — se declara
esto explícitamente en vez de descubrirlo a medio camino. Se evaluará
también cada activo por separado contra su propia historia completa de
tasas (QQQ/GLD/BND tienen más años disponibles que VOO) como análisis
secundario, no como la corrida principal.

## Metodología

Mismo estándar que el resto del laboratorio: pre-registro bloqueado,
walk-forward discovery→validation→locked-test con fechas fijadas por
cobertura real una vez descargados los datos de México, costos de
comisión+slippage por lado, DSR sobre el tamaño real de la grilla,
bootstrap por bloques, placebo con potencia verificada (`prl.stats`,
sin cambios). Control explícito contra "reducir exposición simplemente
parece mejor" (sección 12 del programa): toda variante adaptativa se
compara también contra una reducción de exposición aleatoria de tamaño
equivalente, no solo contra 100% invertido.

## Modelo A (baseline) y Modelo B (rate adaptive) — los dos de esta fase

* **Modelo A**: Buy & Hold de cada activo + asignación estática 25/25/25/25
  (VOO/QQQ/BND/GLD) — sin ninguna información de tasas.
* **Modelo B**: la misma asignación, pero con pesos ajustados según la
  celda de régimen de tasas (nivel×dirección) vigente en cada fecha de
  rebalanceo — las reglas de ajuste (qué activo se favorece en qué
  celda) se derivan del tramo de *discovery*, nunca se fijan a mano de
  antemano ni se ajustan después de ver el locked-test.
* **Modelo C (macro completo)**: **diferido explícitamente** — solo se
  diseña si el Modelo B muestra evidencia real que justifique agregar
  más variables (inflación, crecimiento, liquidez, crédito, dólar,
  volatilidad).

## Costos y capital

Comisión + slippage por lado igual que `METHODOLOGY.md` (0.05%+0.05%).
Rebalanceo mensual en v1 (frecuencia a revisar en sensibilidad, no se
optimiza buscando la mejor). No se usa apalancamiento.

## Sistema de clasificación y criterios de éxito

`REJECTED` / `RESEARCH` / `BACKTEST VALIDATED` / `PAPER TRADING` /
`PRODUCTION CANDIDATE` / `PRODUCTION` (solo con autorización expresa) —
adoptado tal cual del programa original. Por celda de régimen:
`VALIDATED` solo con DSR>0.95 y placebo que distingue del azar;
`REJECTED` si no supera el Modelo A o DSR<0.5; `INCONCLUSIVE` en
cualquier otro caso, **incluyendo explícitamente "observaciones
independientes insuficientes en esta celda"** como motivo legítimo, no
un fallo a ocultar.

## Restricciones

No modifica ningún motor de producción ni experimento existente. No se
construye el Modelo C ni el motor de régimen completo de la sección 18
del programa original sin resultado real del Modelo B primero. No se
confunde el retorno sobre margen de EXP-012 (futuros) con el retorno
sobre capital nocional de este experimento si en el futuro se comparan
(declarado como riesgo en `AUDITORIA.md`, sección 5).

## Fuera de alcance de v1 (declarado)

Modelo C completo, velocidad/sorpresa de política monetaria como
dimensiones adicionales de régimen, VT/VWO en la grilla activa, futuros
(EXP-012) como clase de activo comparada directamente, Hidden Markov
Models/clustering/ML para clasificación de régimen (se evalúa la
clasificación simple de reglas primero — el programa mismo pide no usar
ML sofisticado sin que supere antes a un modelo sencillo).

## Research Lab (`jesus-site`) — no se publica todavía

Mismo criterio que EXP-006 a EXP-012.

## Fechas de split (fijadas el 2026-12-24, cobertura real, ninguna vista de resultados de por medio)

Series descargadas y congeladas hoy mismo: `BND` (Yahoo, desde
2007-04-10), `DFII10`/`T10YIE` (FRED, desde 2003-01-02) — ver Registro
de cambios. Con los 4 ETFs del universo narrow y `DGS10` ya congelados,
la ventana común real (acotada por el instrumento más corto en cada
extremo) es:

* `VOO`: 2010-09-09 → 2026-12-11 (acota el inicio)
* `QQQ`: 1999-03-10 → 2026-12-11
* `BND`: 2007-04-10 → 2026-12-23
* `GLD`: 2004-11-18 → 2026-12-11
* `DGS10`: 1962-01-02 → 2026-12-10 (acota el final — un día antes que
  los ETFs)

**Ventana común: 2010-09-09 → 2026-12-10** (~16.25 años). Split
walk-forward, proporciones similares a las ya usadas en EXP-004/011
(bloques contiguos, el más reciente = locked-test, tocado una sola
vez):

* **Discovery**: 2010-09-09 → 2019-12-31 (≈9.3 años) — incluye ZIRP
  2010-2015, el "taper tantrum" de 2013 y el ciclo completo de alzas
  2015-2018 + recortes de 2019: suficiente variación de nivel×dirección
  para derivar la regla del Modelo B por celda.
* **Validation**: 2020-01-01 → 2022-12-31 (3 años) — incluye el shock
  COVID (tasas a mínimos históricos) y el ciclo de alzas más rápido en
  décadas (2022): régimen muy distinto al de discovery, útil para
  elegir entre las variantes de la grilla sin verlas en locked-test.
* **Locked-test**: 2023-01-01 → 2026-12-10 (≈4 años, se toca una sola
  vez) — "tasas altas por más tiempo" seguido de recortes 2024-2026,
  un tercer régimen no visto en discovery.

Retorno de efectivo (`DTB3`, FRED, cobertura 1954→hoy) se usa de forma
uniforme en la corrida principal Y en el análisis secundario
por-activo (en vez de alternar con `BIL`, que solo cubre desde
2007-05) — una sola definición de "efectivo" en todo el experimento,
sin artefactos de cambiar de fuente a medio camino.

**Nota de aritmética en la sección de clasificación de régimen**: el
texto de arriba dice "6 celdas (3 niveles × 3 direcciones)" — 3×3 da
matemáticamente 9, no 6. Se deja la redacción original sin tocar (el
pre-registro está bloqueado), pero la implementación usa el cruce
completo de 3×3 = **9 celdas** (consistente con "3 niveles × 3
direcciones" tal como está escrito) y lo reporta así en
`RESULTADOS.md`, señalando la discrepancia en vez de ocultarla. No es
un cambio de hipótesis, grilla ni criterio de éxito — es una
corrección aritmética de una errata de redacción.

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-14 | Pre-registro inicial, Modelo A+B con régimen simplificado (nivel×dirección), universo narrow (VOO/QQQ/BND/GLD), México incluido (pendiente token de Banxico), `USSLIND` excluida (confirmada descontinuada). LOCK. | (este commit) |
| 2026-12-24 | Descarga/congela `BND`, `DFII10`, `T10YIE` (ya declaradas en `catalog.yaml`). Fija fechas exactas de discovery/validation/locked-test a partir de la cobertura real confirmada de los 4 ETFs + `DGS10` (decisión mecánica, no de juicio). Fija que el retorno de efectivo use `DTB3` de forma uniforme (corrida principal y secundaria). Señala la errata aritmética "6 celdas" vs. el cruce real de 3×3=9 sin corregir la redacción del pre-registro. Ninguna vista de resultados de por medio. | (este commit) |
