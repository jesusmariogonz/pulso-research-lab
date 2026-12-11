# EXP-010 — Dividend Compounding Engine · Auditoría previa

## ID: el usuario pidió "EXP-006", ese ID ya está tomado (dos veces)

El programa se solicitó bajo el nombre "EXP-006 — Dividend Compounding
Engine", pero **ese ID ya está tomado por
[Strategy DNA](../EXP-006-strategy-dna/PROPUESTA.md)** (cerrado
2026-12-03, reverse-engineering de traders de eToro — nada que ver con
dividendos; la coincidencia es que uno de sus 5 sujetos se llamaba
"TheDividendFund", un investor de eToro, no una estrategia de
dividendos). Este es, además, el **segundo** programa que el usuario
pide bajo "EXP-006": el mismo choque ya ocurrió con lo que terminó
siendo EXP-009 (ver `EXP-009-institutional-strategies-lab/AUDITORIA.md`,
primera sección). Los IDs 007, 008 y 009 también están tomados
(Piloto eToro, Portfolio Architecture, Institutional Strategies Lab).

**El siguiente ID libre es EXP-010.** Este documento y todo lo que
sigue usa ese identificador hasta que el usuario confirme o pida otro.

## Qué se auditó

Los dos repositorios de código del proyecto (`pulso-research-lab`,
`jesus-site`) — `algo_trading_platform` no aplica aquí porque este
programa, como todos los de este laboratorio, es investigación aislada,
no un cambio a producción. Se revisó en concreto:

1. Cómo están registrados EXP-001 a EXP-005 (y EXP-006 a EXP-009):
   `PREREGISTRATION.md` bloqueado por commit antes de correr nada,
   `IMPLEMENTATION_SPEC.md` por módulo, `RESULTADOS.md`/`CIERRE.md` al
   terminar, `data/manifest.json` + `data/quality_report.md` para los
   datos congelados, `runs/<experimento>/<fecha>/results.json` +
   `llm_log.jsonl` por corrida — ver `METHODOLOGY.md` y `README.md`.
2. Cómo funciona el Research Lab público: `jesus-site` publica un
   experimento en `lib/research/experimentos.js` (slug, estado,
   pregunta, hallazgo) **solo cuando ya hay un hallazgo real que
   mostrar** — confirmado porque EXP-006 (cerrado desde el 3 de
   diciembre, con conclusión), EXP-007, EXP-008 y EXP-009 (los tres con
   resultados reales ya documentados en este repo) **tampoco están
   publicados ahí todavía**. El `README.md` de este repo (privado,
   técnico) sí lista un experimento desde que se pre-registra, con su
   estado real (`LOCKED`, etc.).
3. Cómo se ejecutan los análisis: `prl.data.build` descarga/valida/
   congela, cada experimento tiene su propio paquete bajo `src/prl/
   <experimento>/` con `features`/`grid`/`baselines`/`evaluation`/
   orquestador, corridos sobre datos ya congelados.
4. Cómo se integra DeepSeek: `src/prl/implement.py` (registro
   `MODULOS`) — cada módulo nuevo declara su contrato
   (`IMPLEMENTATION_SPEC.md`), DeepSeek escribe el código dentro de esa
   spec, corre contra los tests sin red/secretos, Claude revisa el PR.
   DeepSeek no calcula ni decide: solo escribe código y, al final,
   interpreta `results.json` ya calculado.
5. Publicación/versionamiento: PR vía `gh api` (GraphQL bloqueado en
   esta org), squash merge, nunca se sobrescribe un resultado publicado
   — se agrega una sección nueva con fecha.

**No se inventa nada de esto.** EXP-010 usa exactamente esta misma
arquitectura.

## Investigación previa identificada (para no repetir trabajo)

* **Nada específico sobre dividendos existe en este laboratorio.**
  `AGENDA-INVESTIGACION.md` no lista el tema. El único hit textual de
  "dividend" fuera de este programa es el ya mencionado
  "TheDividendFund" de EXP-006-strategy-dna (un trader de eToro, datos
  transcritos de su cartera en vivo — no aplica como insumo, es un
  dataset de otro experimento ya cerrado).
* **EXP-002 (Growth-Max Global, `REJECTED`)** construyó un
  `composite_score()` ponderado combinando varios factores (momentum +
  trend + breakout + reversión + overlay macro) sobre un universo de
  ETFs — el **patrón de diseño** (no el código, que es ETF/macro, no
  acciones individuales) es exactamente lo que necesitan DIV-03/05/06
  (scoring + rotación). Se reutiliza el patrón, no se duplica.
* **EXP-004/EXP-005** construyeron y congelaron un universo de 1,501
  acciones (S&P 500+400+600 actuales, `prl.data.equity_universe`,
  `data/universes/sp1500_short_pressure.txt`) con precios OHLCV+
  `adj_close` desde 1990-2010 según el símbolo, y un patrón de
  features/grid/baselines/evaluation sobre ese universo. **Reutilizable
  directo como punto de partida del universo de EXP-010** (empresas
  pagadoras de dividendos ⊂ S&P 1500), en vez de construir un universo
  nuevo desde cero.
* **EXP-009 (Institutional Strategies Lab)** ya investigó a fondo
  proveedores de datos fundamentales point-in-time (STR-005) y el
  usuario **ya decidió explícitamente, el 2026-12-10, no contratar
  ninguno** ("no quiero gastar, saltemos todo lo que tenga costo"). Esa
  decisión es directamente relevante aquí — ver más abajo, es el hallazgo
  más importante de esta auditoría.
* `prl.stats` (escrito en EXP-009, forward-only, sin tocar los 4 módulos
  de evaluación más viejos) es el estándar de validación estadística más
  nuevo y defensivo del laboratorio (DSR, bootstrap por bloques,
  placebo) — se reutiliza para EXP-010 en vez de escribir una sexta
  copia.

## El bloqueo central: EXP-010 pide exactamente el dato que EXP-009 ya declaró bloqueado

Esto es lo más importante de esta auditoría y hay que decirlo con toda
claridad antes de diseñar nada más.

El programa pide, para H3 (Dividend Quality) y partes de
DIV-01/02/03/05/06: **Payout Ratio, Free Cash Flow Payout, ROIC, ROE,
Debt/Equity, Interest Coverage, margen operativo, crecimiento de
ingresos** — es decir, estados financieros (income statement, balance
sheet, cash flow) por empresa, idealmente point-in-time (como se
conocían en la fecha del filing, no revisados hacia atrás).

**Ningún catálogo de este laboratorio tiene esto.** `data/catalog.yaml`
solo tiene precios OHLCV (Yahoo) y series macro (FRED/ALFRED) — cero
fundamentales de empresas individuales, igual que constató EXP-009 para
STR-005. Y la investigación de proveedores de EXP-009 ya cubrió
exactamente este terreno:

| Proveedor | Fundamentales | Point-in-time confirmado | Precio oficial |
|---|---|---|---|
| EODHD | Sí | **No** (su doc no lo menciona para fundamentales de empresa) | $99.99/mes |
| Norgate + Tiingo | Sí (Tiingo) | Sí (Tiingo, "As-Reported") | ~$930/año + requiere Windows 24/7 |
| Sharadar | Sí | Sí (As-Reported ARQ/ARY/ART, confirmado en su FAQ) | $29/mes (bundle, licencia personal) |

**El 2026-12-10 el usuario decidió no contratar ninguno.** Esa decisión
no se reabre aquí por cuenta propia. En consecuencia:

* **H3 (Dividend Quality) queda bloqueada** en su forma pre-registrada
  (ROIC/ROE/FCF/Debt/Interest Coverage point-in-time) — mismo estado que
  STR-005 en EXP-009.
* **Las partes de DIV-01, DIV-02, DIV-03, DIV-05 y DIV-06 que dependen
  de Payout Ratio/FCF Payout/Debt/ROIC/margen operativo/crecimiento de
  ingresos quedan bloqueadas** por el mismo motivo — no hay ruta
  gratuita confirmada a esos datos para acciones individuales.

## Lo que SÍ es ejecutable hoy, sin gastar nada

No todo el programa depende de fundamentales. Hay una distinción real
que no estaba en la propuesta original y que esta auditoría aporta:

* **El dividendo en sí (monto en efectivo, fecha ex-dividendo, historia
  de incrementos/recortes/suspensiones) es gratuito** vía Yahoo Finance
  (`yfinance`, acciones/`dividends`, misma familia de fuente ya en
  `data/catalog.yaml` con `source: yahoo`) — es un dato de mercado, no
  un estado financiero. **No existe hoy en este laboratorio como serie
  separada** (el `adj_close` ya construido por `prl.data.build` absorbe
  el ajuste por dividendo dentro del precio, pero no guarda el monto en
  efectivo ni la fecha ex-dividendo por separado — necesarios para
  "dividendos recibidos como efectivo", Yield on Cost, reinversión
  discreta). Es infraestructura **nueva pero gratuita y de bajo costo**
  de construcción.
* **Precio, momentum, medias móviles, volatilidad, drawdown, beta**:
  toda la infraestructura de features de EXP-004/EXP-005 aplica igual
  aquí, sin cambios.
* **Dividend Growth Rate** (crecimiento del dividendo en sí, a 3/5/10
  años) se calcula directo de la historia de dividendos — no requiere
  ningún estado financiero.
* **Benchmarks** (SPY, VOO, VIG, SCHD, DGRO): son ETFs, se agregan a
  `data/catalog.yaml` igual que cualquier otro (`source: yahoo`,
  `adj_close` para retorno total) — sin costo, sin bloqueo.

Esto significa que **H1 (Dividend Growth), H2 (Reinvestment) y H4
(Dividend Growth + Momentum) son completamente investigables con datos
gratuitos**, usando solo precio + historia real de dividendos (sin
fundamentales). H5 (Rotation) y H6 (Income Growth) son parcialmente
investigables (la parte que no depende de scoring fundamental). H3 no.

## Sesgo de supervivencia (mismo problema no resuelto que el resto del laboratorio)

"Dividend Aristocrats"/"Dividend Kings" como conjunto HISTÓRICO
(incluyendo quien perdió el estatus, recortó o fue adquirida/quebró)
requiere constituyentes point-in-time — **no resuelto en ningún repo**,
confirmado ya por EXP-009 como limitación transversal a toda estrategia
sobre acciones individuales. EXP-010 hereda esta misma limitación: el
universo inicial práctico es el S&P 1500 **actual** (reutilizando
EXP-004/005), lo que sesga a favor de supervivientes. Se declara, no se
oculta, siguiendo la misma convención que EXP-004/005/009.

## Qué falta construir de cero (confirmado, nada parecido existe)

* **Descarga de dividendos por acción** (monto + fecha ex-dividendo,
  historial completo) — nuevo módulo de datos, gratuito.
* **Lista de pagadores de dividendos elegibles** dentro del S&P 1500
  actual (filtrar por quién pagó dividendo consistentemente) — nuevo,
  gratuito, construido sobre el universo ya existente.
* **Motor de reinversión discreta** (comprar fracciones/acciones
  enteras con el dividendo recibido, en la fecha de pago, sin
  look-ahead) para H2/DIV-04 — no existe un motor de backtest con
  reinversión de dividendos en ningún experimento de este laboratorio
  hasta ahora (EXP-002/004/005/008/009 trabajan con `adj_close`, que
  evita la doble contabilización pero no modela el mecanismo de
  reinversión discreta que pide el programa — comprar cuántas acciones
  exactas, efectivo residual, etc.).
* **Benchmarks de retorno total con dividendos reinvertidos** separados
  de retorno de precio (igual lógica, nuevo).

## Plan de implementación propuesto (pendiente de confirmación del usuario)

1. Confirmar el ID (EXP-010) y el recorte de alcance de esta auditoría
   (H1/H2/H4 ejecutables ahora; H3 y las partes fundamentales-
   dependientes de DIV-01/02/03/05/06 bloqueadas por la decisión de no
   gastar del 2026-12-10, salvo que el usuario la reabra).
2. Construir infraestructura de dividendos (monto + ex-date) sobre el
   universo S&P 1500 ya existente — gratuito.
3. Pre-registrar protocolo completo (este documento ya lo deja
   diseñado en `PREREGISTRATION.md`, pendiente de LOCK una vez
   confirmado el punto 1).
4. Construir motor de reinversión discreta + benchmarks de retorno
   total.
5. Ejecutar DIV-01/02/04/05/06 (en su alcance libre de fundamentales) y
   H1/H2/H4/H5/H6 vía el ciclo DeepSeek-TDD ya establecido.
6. Documentar resultado (`RESULTADOS.md`), actualizar `README.md`.
   **No se agrega a `jesus-site` todavía** — mismo criterio que
   EXP-006/007/008/009, que tampoco están ahí: se publica cuando haya
   un hallazgo real, no en la etapa de pre-registro.
