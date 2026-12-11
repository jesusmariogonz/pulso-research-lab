# EXP-010 — Dividend Compounding Engine

**Estado:** `LOCKED` (alcance H1/H2/H4) — el usuario confirmó el 2026-12-11
el ID (EXP-010) y el recorte de alcance: se procede con H1, H2 y H4
(y las partes técnicas, libres de fundamentales, de H5/H6/DIV-04/05/06).
**H3 y las partes de DIV-01/02/03/05/06 que dependen de Payout
Ratio/FCF/ROIC/Debt/Interest Coverage quedan bloqueadas** — se cotizó
el costo de desbloquearlas (EODHD $99.99/mes, Norgate+Tiingo ~$930/año,
Sharadar $29/mes — la única con point-in-time confirmado) y el usuario
no autorizó ningún gasto; la decisión de no gastar del 2026-12-10 sigue
vigente. Desde este commit, cualquier cambio a las reglas de H1/H2/H4
se registra en el *Registro de cambios* como nueva versión; lo decidido
después de ver resultados es exploratorio y no mueve la etiqueta final.

## Pregunta de investigación

¿Puede una estrategia sistemática de selección y reinversión de
dividendos generar un crecimiento compuesto del capital superior al de
una inversión pasiva en el mercado, manteniendo un riesgo razonable —
y específicamente, es más rentable seleccionar por crecimiento de
dividendos que por rendimiento elevado?

No se busca demostrar que los dividendos funcionan: se busca
descubrir bajo qué condiciones funcionan, cuándo dejan de funcionar, y
si la combinación con momentum/calidad/rotación aporta algo por encima
de un benchmark pasivo de dividendos (VIG/SCHD/DGRO), no solo por
encima de SPY.

## Hipótesis (cada una se evalúa de forma independiente, ninguna se asume cierta)

* **H1 — Dividend Growth**: las empresas que incrementan
  consistentemente sus dividendos generan mejores resultados ajustados
  por riesgo que las seleccionadas únicamente por Dividend Yield.
  **Ejecutable con datos gratuitos** (solo requiere historia de
  dividendos + precio).
* **H2 — Dividend Reinvestment**: la reinversión sistemática de
  dividendos mejora el crecimiento compuesto del capital frente a
  mantenerlos en efectivo. **Ejecutable** (mecánica de precio +
  dividendo, sin fundamentales).
* **H3 — Dividend Quality**: empresas con FCF suficiente, payout
  sostenible, rentabilidad operativa y estabilidad financiera tienen
  menor probabilidad de recortar su dividendo. **BLOQUEADA** — requiere
  estados financieros point-in-time que este laboratorio no tiene y que
  el usuario decidió (2026-12-10, EXP-009) no comprar. Sin esto, H3 no
  es evaluable de forma honesta; declarar un resultado de "calidad" sin
  esos datos sería inventar evidencia.
* **H4 — Dividend + Momentum**: combinar crecimiento de dividendos con
  momentum de precio mejora el rendimiento total y reduce exposición a
  empresas deterioradas. **Ejecutable** (momentum es 100% precio, igual
  infraestructura que EXP-004/005).
* **H5 — Dividend Rotation**: rotar sistemáticamente entre pagadores de
  dividendos, usando fundamentales + valoración + momentum, supera una
  estrategia estática de comprar y mantener. **Parcialmente ejecutable**
  — la parte de momentum/valoración-por-precio (ej. P/E usando precio y
  EPS trailing ya público vía Yahoo, sin ser point-in-time real) se
  puede intentar con la limitación declarada explícitamente; la parte
  de fundamentales profundos, no.
* **H6 — Dividend Income Growth**: es posible incrementar
  progresivamente el flujo de ingresos por dividendos de una cartera
  mediante selección y reinversión, sin depender de aportar más capital.
  **Ejecutable** (es aritmética de dividendos recibidos + reinvertidos,
  no requiere fundamentales).

## Variantes a investigar (DIV-01 a DIV-06) y su alcance real

| Variante | Qué pide el programa | Alcance ejecutable hoy (gratis) | Bloqueado |
|---|---|---|---|
| **DIV-01** High Dividend Yield | Yield, sostenibilidad, Payout Ratio, FCF Payout, deuda, riesgo de recorte, retorno total | Dividend Yield (histórico real, gratis) + retorno total | Payout Ratio, FCF Payout, deuda — requieren fundamentales |
| **DIV-02** Dividend Growth | Crecimiento 3/5/10 años, consistencia, años consecutivos, Payout Ratio, FCF, rentabilidad | Crecimiento del dividendo en sí, consistencia, años consecutivos de incremento (todo calculable solo con la historia de dividendos) | Payout Ratio, FCF, rentabilidad del negocio |
| **DIV-03** Dividend Quality (scoring) | ROIC, ROE, FCF, Debt/Equity, Interest Coverage, margen, crecimiento de ingresos, estabilidad | Nada del scoring fundamental en forma rigurosa point-in-time | Prácticamente toda la variante — es la más afectada por el bloqueo |
| **DIV-04** Dividend Reinvestment | 3 escenarios (reinvertido / efectivo / reinvertido solo si cumple criterios) | Los 3 escenarios son ejecutables — es mecánica de precio+dividendo, el "criterio" del escenario C puede usar solo señales libres de fundamentales (ej. Dividend Growth, momentum) | Nada, si el criterio C no exige fundamentales |
| **DIV-05** Dividend Growth + Momentum | Dividend Growth + Dividend Quality + Relative Strength + Momentum + SMA + Drawdown | Dividend Growth + todo lo técnico (RS, momentum, SMA, drawdown) | El componente de Dividend Quality (fundamentales) |
| **DIV-06** Dividend Rotation | Rotación periódica por mejores características, rebalanceos mensual/trimestral/semestral/anual | Rotación usando Dividend Growth + técnico, en las 4 frecuencias | Rotación por fundamentales |

## Periodo y split (decidido por cobertura real, antes de correr nada)

Medido directo sobre la descarga real de dividendos (1,502 símbolos del
universo, 1,112 con al menos un pago, 0 fallidas —
`data/raw/dividends_manifest.json`): fracción del universo que ya
cumple `pagador_elegible(min_anios=5)` por año de corte:

| Año de corte | Elegibles | % del universo |
|---|---|---|
| 2012 | 588 | 39.1% |
| 2016 | 679 | 45.2% |
| 2018 | 757 | 50.4% |
| 2020 | 826 | 55.0% |
| 2022 | 814 | 54.2% |
| 2024 | 854 | 56.9% |
| 2026 | 897 | 59.7% |

Con esto, y verificando que el periodo final cubra el inicio real de
los 5 benchmarks (VIG 2006-04, SCHD 2011-10, **DGRO 2014-06 — el más
corto**, SPY/VOO desde antes de 2010):

* **Discovery**: 2010-01-01 → 2016-12-31 (7 años) — 588-679 nombres
  elegibles, suficiente para carteras de 20 holdings con margen amplio.
* **Validation**: 2017-01-01 → 2020-12-31 (4 años, incluye la caída y
  recuperación COVID — régimen distinto).
* **Locked test**: 2021-01-01 → 2026-12-10 (~5.9 años, incluye el bear
  market 2022 y el rally 2023-2026 — otro régimen distinto) — **cubierto
  por completo por los 5 benchmarks, incluido DGRO** (2014-06 < 2021-01).

Elegido por cobertura real verificada antes de correr nada, mismo
principio que EXP-005 con el S&P 1500 — no arbitrario, no elegido
buscando el mejor resultado.

## Universo

**Punto de partida: el S&P 1500 ya construido para EXP-004/EXP-005**
(`data/universes/sp1500_short_pressure.txt`, 1,501 símbolos, mismo
manifiesto de fuentes/hashes) — mismas limitaciones ya declaradas en
esos experimentos: constituyentes **actuales**, no point-in-time; no
elimina sesgo de supervivencia completo (empresa que quebró, fue
adquirida o salió del índice no aparece). **No se construye un universo
nuevo desde cero** — se filtra el ya existente por "pagó al menos un
dividendo en los últimos N años" una vez descargada la historia de
dividendos (ver Datos, abajo).

**No se incluyen** en v1, por el mismo motivo que bloquea H3/DIV-03:
REITs/Utilities/sectores específicos no se tratan distinto del resto
del universo salvo por su clasificación GICS aproximada ya usada en
EXP-005 (limitación ya declarada ahí: no hay clasificación GICS
rigurosa en este laboratorio). "Dividend Aristocrats"/"Dividend Kings"
como lista con track record de 25+ años **no se usa como filtro de
entrada** (requeriría point-in-time para no tener look-ahead sobre
quién mantuvo el estatus en cada fecha histórica) — se puede usar como
**referencia de validación cruzada al final** (¿el bucket descubierto
se parece al conjunto de Aristócratas de HOY?), nunca como insumo del
backtest.

## Datos — qué ya existe y qué hay que construir

| Qué | Estado |
|---|---|
| Precios OHLCV + `adj_close` del universo S&P 1500 | **Ya existe** (EXP-004/005, `data/manifest.json`) |
| Historia de dividendos por acción (monto en efectivo + fecha ex-dividendo + fecha de pago) | **No existe** — nuevo módulo, mismo proveedor gratuito (`yfinance`, acción `.dividends`), sin costo. Necesario para H2/H6/DIV-04 (no basta con `adj_close`, que ya absorbe el ajuste y no permite reconstruir el flujo de caja real recibido) |
| Dividend Growth Rate (3/5/10 años), años consecutivos de incremento, recortes/suspensiones | **No existe** — se deriva de la serie de dividendos una vez descargada, sin dato adicional |
| Benchmarks (VOO, VIG, SCHD, DGRO) | **No existen en el catálogo** — se agregan igual que cualquier ETF (`source: yahoo`), sin costo. SPY ya está |
| Payout Ratio, FCF Payout, ROIC, ROE, Debt/Equity, Interest Coverage, margen operativo, crecimiento de ingresos (point-in-time) | **No existe y queda bloqueado** — ver `AUDITORIA.md`, decisión del usuario 2026-12-10 |
| Clasificación sectorial/GICS | **Limitación ya declarada en EXP-005** — se reutiliza la misma aproximación (ETFs sectoriales SPDR) si se justifica, mismo criterio |
| Constituyentes históricos de Dividend Aristocrats/Kings | **No existe, no se busca una ruta de pago** — se usa solo como referencia cualitativa ex-post, nunca como insumo del backtest (evita el look-ahead sin necesitar comprar el dato) |

## Metodología de backtesting

* **Splits** (mismo criterio que EXP-005: train/validation/locked test,
  decidido por cobertura real del universo una vez descargada la
  historia de dividendos — no arbitrario; se fija con números reales
  antes de correr nada, igual que EXP-005 hizo con el S&P 1500).
* **Walk-forward** con rebalanceos mensual/trimestral/semestral/anual
  como variantes de la grilla (DIV-06) — la grilla completa se enumera
  y congela antes de correr nada.
* **Retorno total correcto**: se usa `adj_close` (ya incorpora el
  ajuste de precio en la fecha ex-dividendo) para medir retorno total
  de precio+dividendo sin doble contabilización, **y por separado** la
  serie de dividendos en efectivo real para simular reinversión
  discreta (compra de acciones/fracciones con el dividendo recibido) —
  nunca se suman ambas cosas como si fueran independientes.
* **Costos**: 0.05% comisión + 0.05% slippage por lado, mismo estándar
  de `METHODOLOGY.md`. Impuestos: fuera de alcance de v1 (declarado,
  no modelado — variación legal por jurisdicción del inversionista).
* **Multiple testing**: registro de cada variante probada
  (`runs/EXP-010*/trials.json`), ajuste por DSR sobre el tamaño real de
  la grilla, mismo estándar que EXP-004/005/008/009.

## Benchmarks

SPY, VOO, VIG, SCHD, DGRO — retorno de precio y retorno total con
dividendos reinvertidos calculados con la misma metodología que las
variantes (nunca mezclando metodologías distintas entre estrategia y
benchmark).

## Métricas de evaluación

Rendimiento: CAGR, Total Return, Dividend Yield, Dividend Growth Rate,
Yield on Cost, Dividend Income Growth, Capital Appreciation (separado
de retorno por dividendo). Riesgo: Max Drawdown, Sharpe, Sortino,
Calmar, volatilidad, downside deviation — reutilizando
`prl.portfolio_architecture.baseline` (EXP-008) y `prl.stats` (EXP-009),
sin escribir una sexta copia. Eficiencia: turnover, costos de
transacción, número de holdings, concentración sectorial. Calidad del
dividendo: limitada a lo observable sin fundamentales (recortes,
suspensiones, años consecutivos de incremento) — Payout
Ratio/Coverage quedan fuera mientras H3 esté bloqueada.

## Análisis especial: interés compuesto (sección 9 del programa original)

Simular, sobre el motor de reinversión discreta nuevo: capital inicial
sin aportaciones, reinversión total, reinversión parcial, dividendos
como efectivo, aportaciones periódicas constantes. Calcular en qué
punto el dividendo reinvertido empieza a representar una fracción
significativa del crecimiento total, distinguiendo explícitamente
Yield on Cost (rendimiento sobre el costo original) de rendimiento real
de la cartera (sobre el valor de mercado actual) — el programa original
señala correctamente que confundir ambos es un error común.

## Criterios de éxito (fijados antes de correr, no se ajustan después)

* **`VALIDATED`**: supera a VIG/SCHD/DGRO (no solo a SPY) en el locked
  test, con DSR sobre el tamaño real de la grilla por encima del umbral
  que se fije al cerrar la grilla (mismo criterio que EXP-005: >0.95
  salvo que se justifique otro), consistente fuera de muestra, sin
  depender de <20% de los holdings, con costos incluidos.
* **`REJECTED`**: no supera a los benchmarks pasivos de dividendos, o
  DSR bajo el umbral de rechazo, o el placebo no lo distingue del azar.
* **`INCONCLUSIVE`**: resultado mixto o evidencia insuficiente — mismo
  criterio que el resto del laboratorio, es un resultado legítimo.

## Restricciones (de la sección 14 del programa original, sin cambios)

No modifica Long/Short/Tactical en producción, no modifica EXP-005, no
conecta con IBKR, no opera capital real, no usa información futura, no
elimina ni duplica investigación previa, no optimiza hasta forzar el
mejor resultado, no declara `VALIDATED` sin evidencia fuera de muestra.

## Fuera de alcance de v1 (declarado explícitamente, no en silencio)

* H3 completa y las partes fundamentales-dependientes de
  DIV-01/02/03/05/06 — bloqueadas por la decisión de no gastar dinero
  del 2026-12-10 (ver `AUDITORIA.md`).
* Impuestos.
* Constituyentes point-in-time de Dividend Aristocrats/Kings y universo
  libre de sesgo de supervivencia para acciones individuales — mismo
  problema no resuelto que el resto del laboratorio (EXP-009).
* Horizontes de 15 años: depende de cuánta historia real de dividendos
  tenga el universo una vez descargada — se decide con el número real,
  no de antemano (mismo principio que EXP-005 con el periodo 2010-2026).

## Artefactos (mapeados a la convención real de este repo, no a nombres nuevos)

El programa original pidió `hypothesis.json`, `config.json`,
`data_manifest.json`, `results.json`, `diagnostics.json`,
`statistics.json`, `sensitivity.json`, `research.md`,
`llm_summary.json`. **Este repo no usa esa convención** — usa
`PREREGISTRATION.md` (hipótesis+config+protocolo, este documento),
`IMPLEMENTATION_SPEC.md` (contrato por módulo, uno por paso de la
sección "Plan de implementación" de `AUDITORIA.md`),
`data/manifest.json`+`data/quality_report.md` (manifiesto de datos +
calidad, equivalente a `data_manifest.json`),
`runs/EXP-010-.../<fecha>/results.json` (equivalente a
`results.json`+`statistics.json`+`sensitivity.json` juntos, como ya
hacen EXP-004/005/008/009), `runs/.../llm_log.jsonl` (equivalente a
`llm_summary.json`, con el prompt/modelo/respuesta completos, no solo
un resumen), `RESULTADOS.md` (equivalente a `research.md`). Se sigue
esta convención real en vez de introducir una paralela, por instrucción
explícita del propio programa ("no inventes una estructura nueva si ya
existe una convención").

## Research Lab (`jesus-site`) — no se publica todavía

Siguiendo la misma convención ya confirmada en la auditoría (EXP-006/
007/008/009 tampoco están en `lib/research/experimentos.js` a pesar de
tener resultados reales): **EXP-010 no se agrega al Research Lab
público en esta fase.** Se agregará cuando haya un hallazgo real que
mostrar, con su propia imagen (`public/research/exp-010.jpg`) y entrada
en el catálogo, igual que los demás.

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-11 | Pre-registro inicial (DRAFT), traduciendo la propuesta completa del usuario ("Dividend Compounding Engine") a la convención real del laboratorio, con el recorte de alcance que exige la decisión de no gastar dinero del 2026-12-10 hecho explícito. Pendiente de LOCK hasta que el usuario confirme el ID (EXP-010) y el recorte. | (commit anterior) |
| 2026-12-11 | **LOCK.** Usuario confirmó ID (EXP-010) y alcance: proceder con H1/H2/H4; H3 y las partes fundamentales-dependientes de DIV-01/02/03/05/06 quedan bloqueadas (se cotizó el desbloqueo — EODHD/Norgate+Tiingo/Sharadar — sin autorización de gasto). | (este commit) |
