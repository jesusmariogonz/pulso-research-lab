# EXP-006 — Cobertura de precios y elegibilidad de entradas (familia C)

Generado por `scripts/price_coverage.py`. **No se calculó ningún estadístico de la familia C**; solo conteos de cobertura.

- Fuente: velas diarias eToro (`/candles/desc/OneDay/1000`), 110 instrumentos (los de las carteras vivas de los 5 sujetos). Barras con fecha ≥ 2026-12-03 (día de la descarga, parcial) excluidas.
- Historia por instrumento: mín 275 / mediana 999 / máx 1000 cierres; primera fecha más temprana 2022-07-10, más tardía 2025-10-16; última fecha 2026-12-02–2026-12-02.
- Anomalías: duplicados 0; cierres NaN/≤0 0; barras parciales descartadas 48; instrumentos con saltos diarios >100%: 0 (total 0); con huecos >5 días: 8.
- Ajuste: las velas parecen ajustadas por splits (NVDA 2022 ≈ 14) pero **no está verificado** si incluyen dividendos; sin verificar tampoco la hora de corte por bolsa.

## Instrumentos con anomalías

| instrumentId | symbol | n | first | last | dup | bad_close | partial_bars_dropped | gaps_gt5d | jumps_gt100pct | max_abs_ret |
|---|---|---|---|---|---|---|---|---|---|---|
| 14427 | UUUU | 275 | 2025-10-16 | 2026-12-02 | 0 | 0 | 0 | 0 | 0 | 0.20046124232219886 |
| 8829 | VG | 454 | 2025-01-24 | 2026-12-02 | 0 | 0 | 0 | 0 | 0 | 0.3625567120362957 |
| 11230 | GKP.L | 623 | 2024-05-11 | 2026-12-02 | 0 | 0 | 0 | 1 | 0 | 0.14571052480970637 |
| 2122 | HBR.L | 781 | 2022-07-10 | 2026-12-02 | 0 | 0 | 0 | 2 | 0 | 0.35084741593486335 |
| 2115 | MNG.L | 798 | 2022-07-19 | 2026-12-02 | 0 | 0 | 0 | 1 | 0 | 0.07928642220019821 |
| 2551 | VNA.DE | 1000 | 2022-11-23 | 2026-12-02 | 0 | 0 | 0 | 2 | 0 | 0.12037413582757217 |
| 2260 | NOVO-B.CO | 1000 | 2022-10-31 | 2026-12-02 | 0 | 0 | 0 | 7 | 0 | 0.22379426944296132 |
| 1288 | ISP.MI | 1000 | 2022-11-18 | 2026-12-02 | 0 | 0 | 0 | 2 | 0 | 0.08524885460312492 |
| 2587 | RHM.DE | 1000 | 2022-11-23 | 2026-12-02 | 0 | 0 | 0 | 2 | 0 | 0.19213041993854552 |
| 2586 | PUM.DE | 1000 | 2022-11-23 | 2026-12-02 | 0 | 0 | 0 | 2 | 0 | 0.22240842710079023 |

## Elegibilidad de entradas (≥2024-01-01 y ≥504 cierres previos)

| subject | side | positions | since_2024 | eligible_positions | clusters |
|---|---|---|---|---|---|
| KeshavLohiya | long | 40 | 40 | 28 | 18 |
| Momentum-LS | long | 132 | 132 | 132 | 37 |
| Momentum-LS | short | 51 | 51 | 49 | 31 |
| TheDividendFund | long | 131 | 131 | 131 | 43 |
| mick_repo | long | 122 | 122 | 113 | 46 |
| thomaspj | long | 177 | 177 | 177 | 46 |

Grupos = entradas del mismo sujeto/instrumento/lado a ≤5 días de la primera fecha del grupo. Mínimo preregistrado: 10 grupos por prueba.

## Grupos con percentil calculable por variable (conteo de no-NaN)

| index | r21 | r63 | r252m21 | dist52wHigh | distSMA200 | vol60 |
|---|---|---|---|---|---|---|
| KeshavLohiya|long | 18 | 18 | 18 | 18 | 18 | 18 |
| Momentum-LS|long | 37 | 37 | 37 | 37 | 37 | 37 |
| Momentum-LS|short | 31 | 31 | 31 | 31 | 31 | 31 |
| TheDividendFund|long | 43 | 43 | 43 | 43 | 43 | 43 |
| mick_repo|long | 46 | 46 | 46 | 46 | 46 | 46 |
| thomaspj|long | 46 | 46 | 46 | 46 | 46 | 46 |
