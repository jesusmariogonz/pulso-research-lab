# EXP-017 — Short Squeeze Intelligence

**Estado:** `LOCKED`

Aprobado por el responsable del proyecto el 2026-12-20 y bloqueado con
el commit que añade esta línea. Desde este punto, cualquier cambio a
las reglas se registra en el *Registro de cambios* como nueva versión;
todo lo decidido después de ver resultados es **exploratorio** y no
puede mover la etiqueta final.

## Pregunta

¿Puede identificarse, en small/micro-cap, una combinación de presión
short elevada (escasez de oferta prestable, vía proxies de FINRA) +
un disparador de demanda (gap premarket real + volumen comprador
inesperado) con forward return significativamente superior a los
baselines, distinguible del azar y robusta fuera de muestra?

Es un experimento de **discovery**: no se asume la hipótesis. DATA →
FEATURES → EXPLORATION → CANDIDATE BUCKETS → VALIDATION → LOCKED TEST
→ ROBUSTNESS → CONCLUSION.

**Distinción explícita con EXP-004 (confirmada por el usuario, no es
duplicado)**: EXP-004 mide reversión *después* de una caída extrema
bajo presión short (`REJECTED`, DSR 0.27). EXP-017 no exige una caída
previa — busca la *ignición* de un squeeze, escasez de oferta
prestable encontrándose con demanda de recompra. Comparten datos de
entrada (FINRA), no la hipótesis.

## Hipótesis

* **H1**: existe una combinación de SHORT_PRESSURE_SCORE +
  DEMAND_TRIGGER, dentro de la grilla cerrada definida abajo, cuyo
  forward return en el locked test supera al mejor de los 4 baselines,
  distinguible del azar (bootstrap pareado) y consistente en ≥2 de 3
  horizontes primarios (5d/10d/20d).
* **H0**: ninguna combinación de la grilla supera a los baselines de
  forma distinguible del azar fuera de muestra.
* **H2 (anti-sobreajuste, obligatoria)**: la ventaja, si existe,
  sobrevive la corrección por selección múltiple (DSR sobre las 30
  variantes) y es robusta a perturbar el umbral ganador a su vecino
  inmediato en la grilla.

## Advertencia honesta, declarada ANTES de correr nada

Por decisión explícita del usuario, el gap premarket real (vía
Massive) es la señal de demanda **obligatoria**, no un proxy diario.
Eso obliga a dos recortes que reducen la potencia estadística
esperada:

1. **Universo acotado** a ~200 nombres (ver sección de universo) en vez
   de miles — necesario para que la descarga de velas de minuto en
   Massive (5 peticiones/min, mismo límite verificado en EXP-011) sea
   viable en días, no semanas.
2. **Ventana acotada a ~22 meses** (2025-02-01 → 2026-11-30), el mismo
   límite real de cobertura de Massive ya verificado empíricamente en
   EXP-011.

Con un universo de 200 nombres y 22 meses, el número de señales
independientes esperado es bajo. **Es razonablemente probable que el
resultado final sea `INCONCLUSIVE` por falta de soporte, no porque la
hipótesis sea falsa** — se declara aquí, igual que se declaró para el
piloto intradía de EXP-012, no como excusa después de ver el resultado.

## Universo

**Small/micro-cap, ~200 nombres, construido así (fuentes verificadas
con petición HTTP real hoy):**

1. Directorio completo de símbolos listados: `nasdaqtrader.com/dynamic/
   SymDir/nasdaqlisted.txt` (5,593 filas, NASDAQ) +
   `.../otherlisted.txt` (7,723 filas, NYSE/AMEX) — gratis, sin auth,
   confirmados accesibles hoy.
2. Excluir ETFs (columna `ETF`), test issues (columna `Test Issue`), y
   tipos no-acción-común por patrón en el nombre (Warrant, Right, Unit,
   Preferred, Depositary).
3. Filtrar a banda de market cap **$50M–$2B** (convención estándar
   small/micro-cap; piso de $50M para excluir shells/datos poco
   fiables) usando snapshot **actual** de market cap (mismo enfoque ya
   usado en este laboratorio).
4. Dentro de esa banda, ordenar por volumen promedio en dólares (20d) y
   tomar el **Top 200** — mismo criterio que el "Top 20 por volumen en
   dólares" de EXP-011, escalado para esta necesidad.

**Limitación declarada, igual que en EXP-004**: universo de HOY, no
point-in-time histórico — elimina selección manual con hindsight, no
elimina sesgo de supervivencia (una empresa que quebró/fue adquirida
en la ventana no aparece). Se declara, no se oculta ni se reconstruye
(fuera de alcance por costo).

## Datos y sus limitaciones conocidas

| Fuente | Qué da | Ventana real | Limitación |
|---|---|---|---|
| FINRA short volume diario (EXP-004, ya construida) | `short_volume_ratio` diario | 2019-01-02 → hoy | Actividad de trading en corto, no posición acumulada |
| FINRA short interest bi-mensual (EXP-004, ya construida) | `days_to_cover`, `change_pct` | 2019-02 → hoy (point-in-time, lag 7 días hábiles) | No da float — ya resuelto en EXP-004 con esta sustitución, se reutiliza igual aquí |
| Massive intradía (EXP-011, ya construida) | Gap premarket real, volumen intradía | **~2025-02-01 → hoy** (boundary empírico, verificado por bisección en EXP-011) | Free tier, 5 req/min — gobierna el tamaño del universo (sección arriba) |
| Precios/volumen diario (yfinance) | OHLCV, `rel_volume`, `ret_5d` | Según símbolo | Ya documentado en `catalog.yaml` |
| Borrow fee / disponibilidad de préstamo | — | **No disponible gratis, point-in-time** (Ortex/QuantRocket de pago, IBKR solo 10 días de historia) | **Omitida por decisión del usuario** — se sustituye por `days_to_cover`+`change_pct`+`short_volume_ratio`, igual que float en EXP-004 |

## Features

Normalización por percentil cross-sectional dentro del universo de 200
nombres, el mismo día — misma convención que EXP-004.

### SHORT_PRESSURE_SCORE (idéntico a EXP-004, reutilizado tal cual)

`short_volume_ratio`, `short_volume_ratio_zscore_20d`, `days_to_cover`,
`short_interest_change_pct` — percentil cross-sectional promedio,
pesos iguales.

### DEMAND_TRIGGER (nuevo — reglas binarias evaluadas el día T)

* **A** — `gap_premarket_pct_T ≥ 2%` (gap de apertura vs. cierre
  previo, dato real de Massive, no proxy diario)
* **B** — `rel_volume_T ≥ 1.5` (volumen del día vs. promedio 20d —
  proxy de "volumen comprador inesperado", no hay datos de volumen por
  lado comprador/vendedor)
* **C** — `(close_T - low_T)/(high_T - low_T) ≥ 0.75 AND close_T >
  close_{T-1}` (cierre fuerte, compra hacia el cierre)
* **D** — `ret_5d_T > 0` (tendencia reciente ya positiva — filtra
  "cuchillos cayendo", no exige una caída previa como EXP-004)

## Grilla completa (30 variantes — cerrada, ninguna más)

| Dimensión | Valores | n |
|---|---|---|
| Umbral SHORT_PRESSURE_SCORE | P75, P80, P85, P90, P95 | 5 |
| Configuración DEMAND_TRIGGER | ninguna, A, A+B, A+C, A+B+C, A+B+C+D | 6 |

**Total: 5 × 6 = 30 variantes.**

## Periodo y split

Acotado por el boundary real de Massive (2025-02-01):

* **Discovery**: 2025-02-01 → 2025-09-30 (8 meses) — filtro de soporte
  mínimo.
* **Validation**: 2025-10-01 → 2026-03-31 (6 meses) — selección de la
  variante ganadora.
* **Locked test**: 2026-04-01 → 2026-11-30 (8 meses) — nunca se mira
  hasta la corrida final.

## Selección de la variante

1. Filtro de soporte mínimo (discovery): descartar si <20 señales
   independientes en todo el universo×discovery, o si un ticker aporta
   >20% de las señales (umbral más bajo que EXP-004 — universo y
   ventana son más chicos, se ajusta el piso, no el criterio).
2. Ranking (validation): forward return medio a 10 días.
3. La de mejor ranking se congela antes de tocar el locked test.

## Targets

Forward return 1/3/5/10/20d; MFE; MAE; máximo drawdown post-entrada;
tiempo hasta +5%/+10%/+15%/+20% (el rango 10-30% en pocos días
mencionado en la propuesta original se mide, no se asume); probabilidad
de terminar positivo por horizonte.

## Baselines

1. **Buy & Hold** equal-weight de los 200 nombres del universo.
2. **Solo SHORT_PRESSURE** (`≥P90`, sin demand trigger).
3. **Solo DEMAND_TRIGGER** (`A+B+C`, sin presión short) — aísla el
   valor de los datos de FINRA sobre "cualquier acción que gapee con
   volumen".
4. **Combo ingenuo sin búsqueda** (`P90` fijo + `A+B` fijo, sin grilla)
   — aísla el valor del proceso de búsqueda de los 30 intentos.

## Costos

0.05% comisión + 0.05% slippage por lado — estándar del laboratorio.

## Validación

Mismo estándar que EXP-004: sin look-ahead (short interest point-in-
time con lag real de 7 días hábiles), walk-forward
discovery→validation→locked test, DSR (n_trials=30), bootstrap pareado
(bloques de 20 días, ≥80% réplicas a favor), placebo con potencia
verificada, sensibilidad a vecinos inmediatos en la grilla.

## Criterios de éxito (fijados antes de correr)

* **`VALIDATED`**: supera al mejor de los 4 baselines en ≥2/3
  horizontes primarios, bootstrap ≥80%, DSR > 0.95, ningún vecino
  revierte el signo o destruye >50% del efecto, ≥20 señales
  independientes en locked test, ningún ticker aporta >20%.
* **`REJECTED`**: no supera ningún baseline, o DSR ≤ 0.5, o el placebo
  no lo distingue del azar.
* **`INCONCLUSIVE`**: cualquier otro caso, **incluyendo soporte
  insuficiente de señales** (ver advertencia honesta arriba — caso
  esperado con probabilidad no trivial dado el tamaño del universo y
  la ventana).

## Fuera de alcance

No toca ningún sistema de producción (EXP-014/eToro). Solo si resulta
`VALIDATED` se propondría una fase aparte, con su propio pre-registro,
para evaluar implementación operativa.

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-20 | Pre-registro inicial (v1), tras auditoría (AUDITORIA.md) y 5 decisiones del usuario: borrow fee omitido (proxies de EXP-004), universo ampliado a small/micro-cap (~200 nombres por restricción de descarga de Massive), gap premarket obligatorio (acota universo y ventana), confirmación de no-duplicado con EXP-004 | (este commit) |
