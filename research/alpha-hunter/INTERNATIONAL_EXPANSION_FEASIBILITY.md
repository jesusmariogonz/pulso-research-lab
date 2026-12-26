# Candidato #8 — Factibilidad de expansión internacional (JKP Global Factor Data)

Investigación de factibilidad únicamente. Ningún experimento construido,
pre-registrado, ni código de estrategia escrito. Verificado en vivo
contra `jkpfactors.com` el 2026-12-26 (no de memoria ni de una cita
secundaria).

## Veredicto

**Factible con datos 100% gratis, sin cuenta, sin WRDS.** A diferencia
de STR-005/EXP-025 (Open Source Asset Pricing), que solo tenía datos
firm-level bloqueados por falta de cruce PERMNO→ticker gratis, el
dataset de Jensen-Kelly-Pedersen distribuye **directamente los
retornos de portafolio del factor ya agregados por región/país**, sin
necesidad de ningún identificador de valor individual. No hay pared de
datos que sortear — es la misma clase de diseño que ya funcionó en
EXP-025 (backtestear retornos de factor pre-computados en vez de
seleccionar acciones), pero aplicado a geografía no-EE.UU. en vez de a
calidad/valor dentro de EE.UU.

## Qué se verificó, en vivo

1. **`jkpfactors.com/data`** confirma 3 niveles de datos:
   - **Factor Returns / Portfolio Returns / Industry Returns** (retornos
     de portafolio agregados, por región/país/capitalización/
     ponderación) — descarga directa, CSV o Parquet, **sin login visible
     en ninguna página del sitio**.
   - **Stock Returns and Firm Characteristics** (nivel firma/acción):
     la propia página dice textualmente *"Access requires a WRDS
     subscription through your institution"* — el mismo muro
     exacto que ya bloqueó STR-005 original y el diseño inicial de
     EXP-025. **No usar esta capa.**
2. **GitHub `bkelly-lab/jkp-data`** (README leído completo) confirma lo
   mismo por escrito de los propios autores: *"If you do not have a
   WRDS subscription, you can still access pre-computed factor
   portfolios at jkpfactors.com"* — el pipeline que requiere WRDS es
   solo para reconstruir los datos firm-level desde cero; los archivos
   de factor ya vienen pre-calculados y publicados.
3. **Descarga real verificada, sin autenticación**: el bucket público
   `jkpfactors.s3.amazonaws.com` es listable y descargable con `curl`
   plano, sin sesión ni CSRF ni credenciales. Se descargó y se abrió
   `public/[all_regions]_[momentum]_[monthly]_[ew].zip` (171 KB,
   HTTP 200 directo):
   - Columnas: `location, name, freq, weighting, n_countries, date, ret`.
   - `location` incluye **`world_ex_us`** (17-57 países, 1986-04-30→
     2024-12-31, 0 NaN) además de `developed`, `emerging`, `frontier`,
     `world`.
   - El mismo patrón de archivo existe para **decenas de factores
     temáticos a nivel región** sin necesitar ningún dato adicional:
     `momentum`, `quality`, `qmj` (Quality-Minus-Junk de AQR, literal),
     `be_me` (value), `investment`, `low_risk`, `short_term_reversal`,
     `profitability`, `seasonality`, etc. — listado completo
     confirmado vía el índice del bucket S3.

## Limitaciones reales, declaradas antes de proponer nada

- **Frecuencia mensual** — igual que OpenAP en EXP-025. Cualquier
  pre-registro debe asumir rebalanceo mensual desde el inicio, no
  diario (la lección de EXP-011 ya aprendida).
- **Corte de datos en 2024-12-31** — ~2 años de rezago respecto a hoy
  (2026-12-26). Esto es peor que el rezago de OpenAP en EXP-025. Un
  locked-test con esta fuente no puede cubrir 2025-2026 — justo el
  periodo donde este laboratorio ya perdió en vivo contra SPY. Hay que
  declarar la ventana real de locked-test ANTES de ver resultados, no
  ajustarla después.
- **Licencia de datos: CC BY-NC 4.0 (no comercial)**, código del
  repositorio en MIT. Uso de investigación personal/análisis
  probablemente cae dentro de "no comercial", pero si
  jgonzalez.app/Pulso de Mercado tiene cualquier forma de monetización
  (ads, afiliados, etc.) esto merece una decisión explícita del
  usuario, no una interpretación mía — señalado, no resuelto aquí.
- Los datos agregados por región mezclan empresas de muchos países con
  distinta liquidez/costos de transacción reales — cualquier resultado
  positivo tendría que probarse con costos conservadores (igual que
  EXP-021 encontró edge bruto real destruido por costos reales).

## Diseño concreto recomendado, si se autoriza avanzar

**No repetir el mecanismo "cross-sector/país vía ETFs"** (eso sería
básicamente EXP-009 STR-006 con otro empaque geográfico). En cambio:

Backtestear los **mismos factores ya probados y rechazados en este
laboratorio dentro de EE.UU. — momentum (EXP-002/005/021) y
calidad/valor (EXP-025)** — pero usando la serie `world_ex_us` (y
opcionalmente `emerging` por separado) de JKP, con el mismo marco de
evaluación (`prl.stats`: DSR, bootstrap de bloques, placebo). Esto
prueba directamente una pregunta nueva y no duplicada: **¿el mismo
mecanismo que perdió en el segmento más eficiente del mercado (EE.UU.
large-cap) se comporta distinto fuera de ese segmento?** — es
literalmente la pregunta central del paper de JKP (tasa de réplica de
factores fuera de EE.UU.), aplicada con el estándar de rigor propio de
este laboratorio en vez de aceptar la cifra bayesiana del paper.

Universo propuesto: 2-3 variantes por factor (momentum, quality/`qmj`,
value/`be_me`) × región (`world_ex_us`, `emerging`) = ~6 combinaciones,
split discovery/validation/locked-test dentro de 1986-2024 (sin
necesidad de ajustar ninguna fecha a "hoy" dado el rezago ya conocido).
Cero infraestructura de datos nueva más allá de descargar y congelar
los ~10 archivos ZIP relevantes (cada uno de pocos cientos de KB a
unos MB) con manifiesto SHA-256, mismo patrón que
`data/raw_openap_exp025/`.

## Qué NO se hizo

No se descargó el dataset completo (`all_factors`/`all_themes`, que
son más pesados). No se exploró la capa `analysis/`/`analysis_alpha/`
del bucket (parecen ser vistas por-factor para el sitio web, no el
dataset de descarga masiva). No se comparó contra el universo
EFA/EEM/EWJ/EWG ya congelado en `data/raw/` del laboratorio (esa es
una alternativa de respaldo más simple pero más duplicativa de
EXP-009, mencionada aquí solo como fallback si JKP se descarta por la
licencia no-comercial). No se tocó ningún archivo de código ni se creó
ningún ID de experimento.
