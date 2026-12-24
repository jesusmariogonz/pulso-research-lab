# EXP-025 — Auditoría de datos: reabrir STR-005 (Quality & Value) vía Open Source Asset Pricing

**Fecha:** 2026-12-24. Parte de Project Alpha Hunter, Candidato 3 de
`research/alpha-hunter/RESEARCH_BACKLOG.md`. Reabre el bloqueo de
**STR-005** documentado en
`experiments/EXP-009-institutional-strategies-lab/AUDITORIA.md`
("Ninguna — bloqueo real de datos ... BLOQUEADO INDEFINIDAMENTE POR
DECISIÓN DEL USUARIO — no se gasta dinero; no hay ruta gratuita
conocida").

Esta auditoría hace lo que `research/alpha-hunter/OPEN_ASSET_PRICING.md`
dejó pendiente explícitamente: abrir `SignalDoc.csv` y el panel real de
datos de OpenAP (no solo las páginas del sitio/README), con fetch real
documentado paso a paso.

## 1. Qué se descargó de verdad (fetch real, con hashes verificables)

| Archivo | Fuente | Tamaño | Cómo se obtuvo |
|---|---|---|---|
| `SignalDoc.csv` | `raw.githubusercontent.com/OpenSourceAP/CrossSection/master/SignalDoc.csv` | 183,100 bytes | `curl` directo, sin cuenta, HTTP 200 |
| `README.md` del repo | mismo repo, rama `master` | 138 líneas | `curl` directo |
| Metadata del dataset HF | `huggingface.co/api/datasets/OpenSourceAP/CrossSection` | JSON, lista de 70 archivos | `curl` directo a la API pública, sin token |
| Esquema de `Firm Level Characteristics/Predictors.parquet` | HF (vía peticiones HTTP Range, sin descargar el archivo completo) | archivo real: 1,934,347,395 bytes | lectura remota del footer Parquet con `pyarrow` + un wrapper de `requests` con `Range` — **confirma la estructura real sin necesitar descargar 1.9 GB** |
| `Portfolios/Full Sets OP/PredictorLSretWide.parquet` | HF | 1,439,671 bytes | `curl` directo — **congelado en el repo**, ver `data/raw_openap_exp025/` |
| `Portfolios/Full Sets OP/PredictorPortsFull.parquet` | HF | 18,651,119 bytes | `curl` directo (descargado para inspección, no se usa en el backtest final) |
| `pypi.org/pypi/openassetpricing/json` | PyPI | — | `curl` directo, README completo del paquete |

Nota operativa: la primera ronda de descarga de los archivos grandes de
HF devolvió **HTTP 429** ("We had to rate limit your IP ... create a HF
account ... HF_TOKEN") — **esto se resolvió solo con reintento tras ~20
segundos de espera**, no requirió cuenta ni token. Se deja documentado
porque es el tipo exacto de cosa que el encargo pedía reportar si pasaba
("si requiere cuenta/API key, STOP") — en este caso no fue un bloqueo
real, fue rate-limiting transitorio de IP compartida.

## 2. Los 212 predictores — catálogo real, no supuesto

`SignalDoc.csv` tiene 331 filas: **212 `Predictor`**, 114 `Placebo`
(señales de control sin fundamento teórico, usadas por el propio
proyecto para medir falsos positivos — ver `Cat.Signal`), 5 `Drop`.
Confirma exactamente el número que ya reportaba `OPEN_ASSET_PRICING.md`.

Columna `Cat.Economic` de los 212 `Predictor` (categorías reales,
conteo exacto):

| Categoría | n | Relevante a STR-005 |
|---|---:|---|
| valuation | 17 | **Value** |
| profitability | 8 | **Quality/Profitability** |
| profitability alt | 3 | Quality/Profitability |
| investment | 8 | **Investment** |
| investment alt | 10 | Investment |
| accruals | 5 | Quality (accruals bajos = calidad) |
| composite accounting | 5 | **Quality compuesta** (incluye Piotroski F-score, Mohanram G-score) |
| momentum, liquidity, risk, volatility, etc. | resto | fuera del alcance de STR-005 |

Ejemplos reales extraídos (no inventados — acrónimo, año de muestra del
paper original, descripción):

- **Valuation**: `BM` (Stattman 1980, book-to-market original),
  `EBM` (componente "enterprise" de BM), `EP` (earnings-to-price),
  `cfp` (cash flow to price), `EntMult` (Enterprise Multiple).
- **Profitability**: `GP` (Novy-Marx, gross profits/assets), `OperProf`
  (operating profits/book equity), `RoE`, `roaq`.
- **Composite accounting (quality compuesta)**: `PS` (**Piotroski
  F-score**, Piotroski 2000), `MS` (Mohanram G-score), `FR` (pension
  funding status).
- **Investment**: `AssetGrowth` (Cooper-Gulen-Schill 2008), `ChEQ`
  (growth in book equity), `dNoa` (change in net operating assets).
- **Accruals**: `Accruals` (Sloan 1996), `AbnormalAccruals` (Xie 2001),
  `PctTotAcc`.

## 3. Hallazgo crítico #1 — `SampleStartYear`/`SampleEndYear` de `SignalDoc.csv` NO son la cobertura real del dato publicado

`OPEN_ASSET_PRICING.md` ya advertía que esto no estaba confirmado. Se
confirmó aquí, descargando el dato real
(`Portfolios/Full Sets OP/PredictorLSretWide.parquet`, retornos
long-short mensuales por predictor, en puntos porcentuales):

- `SignalDoc.csv` dice que `BM` tiene `SampleStartYear=1962,
  SampleEndYear=1976` — eso es la **ventana de muestra del paper
  original** de Stattman (1980), usada por OpenAP para calificar qué
  tan bien replican el resultado publicado (columna "Predictability in
  OP", "T-Stat", etc.), **no el rango de fechas del dato que
  realmente publican hoy**.
- El dato real de `BM` en el archivo descargado cubre **1951-07-31 →
  2025-12-31** (894 observaciones mensuales) — casi 50 años más de lo
  que sugeriría leer `SampleEndYear=1976` sin verificar.
- Mismo patrón confirmado en `GP`, `PS`, `AssetGrowth`, `RoE`, `EBM`
  (todas corren hasta diciembre 2025 en el archivo real).

**Conclusión:** la cobertura temporal real de cada predictor se debe
leer del dato descargado, nunca de `SignalDoc.csv` — exactamente el
tipo de verificación que esta auditoría (a diferencia de la sesión
anterior) sí pudo hacer con el dato en mano.

## 4. Hallazgo crítico #2 (el que realmente bloquea "seleccionar acciones del S&P1500 propio") — identificador PERMNO sin crosswalk gratis

Este es el hallazgo nuevo y más importante de esta auditoría, no
anticipado por la investigación previa.

- El panel firma-por-firma real (`Firm Level Characteristics/
  Predictors.parquet`, confirmado vía lectura remota de su esquema
  Parquet: **5,544,521 filas × 211 columnas**) tiene como identificador
  de fila **`permno` + `yyyymm`** — el identificador propietario de
  CRSP, no ticker ni CUSIP. Columnas confirmadas:
  `['permno', 'yyyymm', 'AM', 'AOP', 'AbnormalAccruals', ...]`.
- El propio paquete `openassetpricing` (PyPI, README oficial) describe
  la descarga firma-por-firma como "209 from OSAP + 3 from CRSP (Price,
  Size, STreversal)" — **sin mencionar ticker, CUSIP ni ninguna tabla
  de equivalencia** en ningún momento.
- Se buscó explícitamente una tabla de equivalencia PERMNO↔ticker
  gratuita (sin WRDS) — ninguna fuente real encontrada. Todas las
  "linking tables" documentadas (IBES-CRSP, FactSet-CRSP, TAQ-CRSP,
  CRSP-Compustat Merged) viven detrás de WRDS, el mismo portal de pago
  institucional que ya se descartó para el fundamento original de
  STR-005.
- **Consecuencia práctica:** no hay forma gratuita de tomar los 209
  predictores firma-por-firma de OpenAP y aplicarlos a los ~1,500
  tickers del universo ya congelado en `data/raw/` (que no tiene
  PERMNO, CUSIP ni ningún otro identificador CRSP — solo ticker de
  Yahoo Finance, ver `src/prl/data/equity_universe.py`). **Esto NO es
  un problema resuelto por usar datos "gratis" — es el mismo tipo
  exacto de barrera (WRDS/CRSP institucional) que ya bloqueaba STR-005,
  simplemente movida de "comprar fundamentales point-in-time" a
  "comprar el crosswalk de identificadores para poder usar los
  fundamentales gratis que sí existen".**

Esto significa que el diseño literal que pedía el backlog ("top-decile
por predictor X ... dentro del universo S&P1500 ya existente en
`data/raw/`") **no es ejecutable con datos 100% gratuitos** tal como se
imaginó originalmente. Se reporta esto explícitamente en vez de en
silencio, como pide la disciplina del laboratorio.

## 5. Qué SÍ es ejecutable con datos 100% gratuitos, verificado y descargado

OpenAP también publica, ya construidos, los **retornos mensuales
long-short (hedge) de cada predictor** —
`Portfolios/Full Sets OP/PredictorLSretWide.parquet`— calculados con la
metodología exacta del paper original de cada señal (columnas
`Portfolio Period`, `Stock Weight`, `LS Quantile` de `SignalDoc.csv`
documentan el método: ej. `BM` es decil (`LS Quantile=0.1`),
equal-weighted (`Stock Weight=EW`), holding de 12 meses
(`Portfolio Period=12`); `PS` es decil, value-weighted, holding de 1
mes). **Esto no requiere PERMNO, ticker ni ningún crosswalk** — es
directamente un retorno mensual por fecha, ya construido y publicado
por el proyecto, descargado y verificado en esta sesión (1,200 meses,
1926-01 → 2025-12, archivo de 1.4 MB, sin autenticación).

**Decisión de diseño que se deriva de este hallazgo** (ver
`PREREGISTRATION.md`): EXP-025 **no es una estrategia de selección de
acciones individuales** sobre `data/raw/` — es un backtest de
**exposición a los factores Quality/Value/Investment ya publicados por
OpenAP**, tratados como series de retorno mensual, comparados contra
los benchmarks ya existentes en `data/raw/` (SPY, efectivo). Esto
responde la pregunta real de STR-005 ("¿el factor Quality/Value tiene
ventaja operable, neta de costos?") sin fabricar ni aproximar datos que
no existen, pero **no es una estrategia desplegable sobre acciones
específicas del universo propio** — limitación declarada aquí y repetida
en `PREREGISTRATION.md` → Restricciones, no descubierta después.

## 6. Los 4 predictores elegidos para el grid (antes de ver ningún resultado)

Criterio de selección: los predictores **más canónicos y más citados**
de cada categoría que STR-005 pedía (Value, Quality/Profitability,
Composite quality, Investment) — no una búsqueda de cuál "funciona
mejor" (eso sería exactamente el riesgo de selección de ruido
post-publicación que `OPEN_ASSET_PRICING.md` §6 ya advertía, citando
Chen & Velikov 2018/2020).

| Variante | Predictor(es) OpenAP | Categoría real (`Cat.Economic`) | Referencia académica | Cobertura real confirmada |
|---|---|---|---|---|
| Value | `BM` | valuation | Stattman (1980) | 1951-07 → 2025-12 |
| Quality | promedio simple de `GP` + `PS` | profitability + composite accounting | Novy-Marx (2013); Piotroski (2000) | `GP` 1951-07→2025-12, `PS` 1972-01→2025-12 |
| Investment | `AssetGrowth` | investment | Cooper, Gulen & Schill (2008) | 1952-07 → 2025-12 |
| Quality & Value combinado | promedio simple de `BM`+`GP`+`PS`+`AssetGrowth` | las 4 anteriores | — | 1972-01 → 2025-12 (limitado por `PS`) |

Todas las series ya vienen con signo aplicado por OpenAP (columna
`Sign` de `SignalDoc.csv`: `BM`, `GP`, `PS` = +1; `AssetGrowth` = -1,
es decir, OpenAP ya construye el retorno long-short en la dirección
donde la literatura predice retorno positivo) — confirmado
empíricamente: la media histórica completa de los 4 es positiva
(`BM` +0.69%/mes, `GP` +0.44%/mes, `PS` +0.67%/mes, `AssetGrowth`
+0.87%/mes, en puntos porcentuales brutos, sin costos).

## 7. Qué NO se hizo (honesto, no se fabricó nada)

- No se intentó reconstruir el panel firma-por-firma vía WRDS (fuera de
  presupuesto, ya descartado por el usuario para STR-005 original).
- No se inventó ni aproximó un crosswalk PERMNO↔ticker con heurísticas
  propias (ej. matching por precio histórico) — se descartó
  explícitamente por el riesgo de introducir errores de identificación
  silenciosos en un experimento que exige point-in-time real.
- No se exploró `jkpfactors.com` / `bkelly-lab/ReplicationCrisis`
  (pista de `OPEN_ASSET_PRICING.md` §7) — mismo problema de
  identificador esperado (dataset también centrado en CRSP), no se
  investigó en esta sesión por estar fuera del alcance del encargo
  actual (reabrir STR-005 específicamente, no evaluar fuentes
  alternativas nuevas).
