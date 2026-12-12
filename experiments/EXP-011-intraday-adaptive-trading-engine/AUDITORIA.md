# EXP-011 — Intraday Adaptive Trading Engine · Auditoría previa

## ID: el usuario pidió "EXP-006" — tercera vez que colisiona

El programa se pidió como "EXP-006 — Intraday Adaptive Trading Engine".
Ese ID ya está tomado por [Strategy DNA](../EXP-006-strategy-dna/PROPUESTA.md)
(cerrado 2026-12-03) — y es la **tercera** vez que un programa nuevo se
pide bajo "EXP-006": las dos anteriores terminaron siendo EXP-009
(Institutional Strategies Lab) y EXP-010 (Dividend Compounding Engine).
Los IDs 007, 008, 009 y 010 también están tomados.

**El siguiente ID libre es EXP-011.** Este documento y todo lo que
siga usa ese identificador hasta que el usuario confirme o pida otro.

## Por qué este programa es genuinamente distinto a todo lo investigado hasta ahora

El usuario tiene razón en que esto es una línea de investigación nueva,
no una variación de las anteriores: **todos los experimentos EXP-001 a
EXP-010 trabajan con barras diarias.** Nada en este laboratorio ni en
`algo_trading_platform` opera, evalúa o tiene datos de ninguna
frecuencia intradía. Esto no es solo "otra estrategia" — es la primera
vez que este laboratorio necesitaría una infraestructura de datos
completamente nueva (velas de 15 minutos), con limitaciones de
disponibilidad distintas a todo lo anterior (ver sección de datos,
abajo, que es el hallazgo más importante de esta auditoría).

## Infraestructura y precedentes reutilizables (no reconstruir ni duplicar)

- **Mean Reversion ya tiene un precedente directo en producción**: el
  piloto aislado de Mean Reversion RSI(2) (`algo_trading_platform`,
  ADR 0044, $1,000 virtuales, operando desde el 2026-12-06) — pero es
  **diario** (un tick al día), no intradía. No es una duplicación del
  candidato B de este programa (que opera en velas de 15 min), pero
  comparte la misma familia de hipótesis (reversión a la media) y debe
  citarse, no ignorarse: el historial de ese piloto es el primer dato
  real que este laboratorio tendrá sobre si RSI(2)/mean-reversion
  sostiene algo fuera de muestra, aunque sea en otra frecuencia.
- **Momentum y Short Pressure ya se investigaron a fondo, aunque en
  otra frecuencia**: EXP-004 (Short Pressure Reversal, horizonte de
  días, `REJECTED`) y EXP-005 (Reverse Winners/momentum, horizonte de
  30 días, `INCONCLUSIVE`) — y en producción, el filtro de momentum
  cross-sectional (ADR 0033, overlay #3) fue el mejor hallazgo
  individual sobre los 3 buckets diarios. Ninguno de los dos es
  intradía, así que no bloquean al candidato A (momentum intradía) ni
  al D (short pressure intradía) de este programa — pero sus
  conclusiones (momentum ayuda pero depende mucho del contexto; el
  edge bruto rara vez sobrevive DSR) son evidencia previa directamente
  relevante que el pre-registro de A y D debe citar explícitamente, no
  partir de cero como si nunca se hubiera probado algo parecido.
- **Regime Switching (candidato E) ya tiene DOS precedentes, ambos con
  lecciones claras**: EXP-002 (Growth-Max Global, rotación de régimen
  macro + apalancamiento, `REJECTED` — la variante "ganadora" de la
  grilla era indistinguible de ruido tras corregir por 17,280
  variantes) y ADR 0033 de `algo_trading_platform` (investigación de
  sizing/forecasting: un filtro de "trend efficiency" ayudó fuerte en
  un bucket y rompió otro — "contexto-dependiente, no universal" — y un
  meta-modelo de ML sobre ~51 trades mostró sobreajuste severo, AUC
  in-sample 0.93 → OOS 0.25). **Regime switching es exactamente donde
  este laboratorio ya se quemó dos veces** por sobreajustar un
  selector sobre pocos datos. El pre-registro de E debe fijar de
  antemano cuántas observaciones independientes por régimen se
  necesitan antes de confiar en el selector — no descubrirlo después.
- **Validación estadística** (`prl.stats`, EXP-009): DSR, bootstrap por
  bloques, placebo — reutilizable tal cual, sin cambios.
- **Dashboard/reporte** (`prl.portfolio_architecture.baseline`,
  componentes de `jesus-site` ya listados en auditorías previas):
  reutilizable para el reporte de EXP-011 una vez haya resultados.
- **Disciplina de aprobación de capital**: la síntesis retrospectiva
  recién escrita (`research/SINTESIS-RETROSPECTIVA-2026-12.md`)
  documenta, con evidencia (ADR 0019→0026→EXP-003, ADR 0025), que el
  patrón de fallo más caro de todo el programa es **aprobar capital
  real (o paper) con solo un backtest de muestra completa, antes de
  walk-forward+DSR+placebo**. Este programa, tal como el usuario lo
  describe (Fase 1 backtest → Fase 2 validación → Fase 3 paper trading
  → Fase 4 producción, "solo estrategias que superen los criterios"),
  **ya respeta esa lección explícitamente** — es la aplicación correcta
  de lo que la retrospectiva recomendó.

## El hallazgo central de esta auditoría: los datos de 15 minutos no son gratis más allá de 2 años

Se verificó (no de memoria, directo en la fuente oficial vigente):

- **Yahoo Finance / `yfinance`** (la única fuente que usa hoy este
  laboratorio): las velas intradía (incluye 15m) están limitadas a
  **los últimos 60 días**. Es un límite duro de la API de Yahoo, no
  un parámetro ajustable. Con 60 días no se puede hacer walk-forward
  con fases discovery/validation/locked-test que cubran "distintos
  regímenes de mercado" — una de las condiciones de éxito que el
  propio programa exige.
- **Massive (antes Polygon.io)** — verificado directo en
  `massive.com/stocks` (no en un agregador de terceros): el tier
  **"Stocks Basic" es genuinamente gratis ($0/mes, sin tarjeta, 5
  llamadas/min)** y **sí incluye Minute Aggregates con 2 años de
  historia** (dato end-of-day, no en vivo). Es decir: **hay una ruta
  gratuita real** para construir velas de 15 minutos (agregando barras
  de 1 minuto) de SPY/QQQ/IWM/TQQQ/GLD + acciones líquidas, pero
  **limitada a 2 años de historia** — bastante menos que los años
  multi-régimen que el programa original da por hecho. Planes de pago
  del mismo proveedor escalan la historia: Starter $29/mes (5 años,
  datos con 15 min de rezago — **inutilizable para pre-registrar
  entradas/salidas en tiempo real**, solo serviría para
  investigación histórica), Developer $79/mes (10 años), Advanced
  $199/mes (20+ años, tiempo real).
- **Ningún otro proveedor revisado en esta pasada** (DepthFeed,
  MarketParquet, BusinessQuant, FinzData, EODHD) confirma oficialmente
  multi-año gratis con la misma claridad que Massive — quedan como
  alternativas sin verificar, no como rutas confirmadas.

**Consecuencia directa para el diseño**: con la ruta 100% gratuita
(Massive Basic), el backtest/validación de este programa queda acotado
a **~2 años de historia real** (más los 60 días de Yahoo si se
necesita rellenar el tramo más reciente). Dos años cubre como mucho
1-2 regímenes de mercado distintos, no los "diferentes condiciones del
mercado" que el programa pide evaluar con rigor — es una limitación
real, no cosmética, que hay que declarar en el pre-registro y no
descubrir a medio camino (mismo error que ya pasó, por otra razón, con
Mean Reversion RSI2 en ADR 0019/0026).

## Riesgo de alcance: este programa, tal como está escrito, es más grande que cualquier cosa ya hecha en este laboratorio

5 estrategias candidatas × un selector de régimen × 3 "motores"
(Market Intelligence / Trading Engine / Risk & Capital Allocation) es
una superficie de diseño más grande que EXP-009 (9 estrategias, pero
sin meta-selector) y bastante más grande que EXP-010 (1 estrategia,
6 módulos, tardó el ciclo completo de una sesión larga). Construir los
5 candidatos + el selector + los 3 motores **a la vez**, antes de medir
si alguno de los 5 candidatos individuales sostiene algo fuera de
muestra, repite exactamente el error documentado en ADR 0023
("lanzar varios buckets el mismo día... complica aislar qué funciona y
qué no") — la propia retrospectiva lo señala como algo a evitar.

**Recomendación (pendiente de que el usuario decida, no una
decisión tomada aquí)**: pre-registrar y correr los 5 candidatos como
estudios aislados, comparables entre sí con el mismo universo/costos/
validación, ANTES de construir el selector de régimen (E) — igual que
EXP-009 ordenó STR-007 antes que STR-001/002/003 y dejó STR-008
(combinado) al final, "solo si los individuales dan evidencia que
valga la pena combinar". Los 3 "motores" (Market Intelligence/Trading
Engine/Risk & Capital Allocation) son una forma de organizar el código
del motor ganador, no algo que deba existir antes de saber si hay algún
candidato con ventaja real.

## Qué falta construir de cero (confirmado, nada parecido existe)

- Infraestructura de datos intradía (descarga + congelado + manifiesto,
  mismo patrón que el resto del catálogo, pero con el límite de 2 años
  declarado desde el inicio).
- Motor de backtest a nivel de vela de 15 minutos (todo lo existente en
  `prl` opera sobre barras diarias) — costos/slippage/spread por
  operación a esa frecuencia son un supuesto nuevo, no heredado.
- Los 5 motores de señal candidatos (momentum intradía, mean reversion
  intradía, volatility breakout, short pressure intradía, selector de
  régimen) — ninguno existe en ninguna frecuencia intradía hoy.
- Modelado de disponibilidad/costo de préstamo para cortos intradía
  (el programa mismo lo pide explícitamente) — no existe en ningún
  repo; EXP-004 asumió cortos sin restricción de disponibilidad,
  limitación ya declarada ahí, heredada aquí si no se resuelve.

## Decisiones resueltas con el usuario (2026-12-12)

1. **Presupuesto de datos**: se acepta la ruta 100% gratuita (Massive
   Stocks Basic, ~2 años de historia, EOD) — no se paga por más años.
   Limitación declarada: 2 años cubre pocos regímenes de mercado; el
   resultado final debe decir explícitamente cuántos regímenes
   distintos cayeron dentro de esa ventana, no asumir que fue
   suficiente.
2. **Construcción**: los 5 candidatos (A-E) se construyen en paralelo,
   no en secuencia — decisión explícita del usuario, contra la
   recomendación por defecto de esta auditoría. Mitigación de diseño
   (no cambia la decisión, la hace más segura): los 5 se construyen
   como estudios independientes y comparables (mismo universo, mismos
   datos, mismos costos, misma validación), cada uno con su propio
   pre-registro de criterios de éxito — nunca como un sistema
   entrelazado donde un bug en uno contamine la lectura de otro. El
   candidato E (selector de régimen) puede programarse en paralelo,
   pero su prueba real solo puede correr una vez que A-D ya produjeron
   señales reales sobre las que elegir — es una dependencia técnica de
   datos, no una preferencia de orden.
3. **Universo de acciones individuales**: se reutiliza el universo de
   1,502 símbolos ya construido en EXP-004 (`data/universes/
   sp1500_short_pressure.txt`). Regla de selección fijada aquí, antes
   de ver ningún resultado: **Top 20 por volumen en dólares promedio
   (precio de cierre × volumen) de los 60 días hábiles previos a la
   fecha de inicio real del backtest** (la fecha exacta se fija al
   construir los datos intradía, con el mismo criterio de "cobertura
   real medida" que usó EXP-005/010 — no una fecha arbitraria elegida
   hoy). Se calcula con los datos diarios YA existentes en
   `data/manifest.json` — no requiere datos intradía para esta
   selección. Universo final: SPY, QQQ, IWM, TQQQ, GLD + esos 20
   símbolos = 25 instrumentos.
4. **TQQQ**: se investiga en Fase 1 (backtest) y Fase 2 (validación)
   igual que el resto, pero **queda excluido por defecto de Fase 3
   (paper trading) y Fase 4 (producción)** — solo entra a esas fases si
   el usuario lo autoriza explícitamente después de ver su resultado en
   backtest/validación.
