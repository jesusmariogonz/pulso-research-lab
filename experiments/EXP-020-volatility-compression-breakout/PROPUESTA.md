# EXP-020 — Volatility Compression Breakout Engine

**Estado: PROPUESTA — registrada el 2026-12-22, sin auditar.** Este
texto es la propuesta original tal como la trajo el usuario; **no se
reescribe**.

**Nombre/número:** el usuario lo nombró "EXP-007" al pedirlo, pero
EXP-007 ya está asignado en este repo a eToro Pilot Ejecución. Siguiendo
la misma regla fija de este laboratorio (no fijar el número de
antemano, usar el siguiente libre en el repo), se guarda como
**EXP-020**.

---

## Texto original de la propuesta

Actúa como quantitative researcher especializado en volatility
modeling, momentum y systematic trading.

Desarrolla EXP-007 para Pulso de Mercado.

### 1. Repositorios de referencia

Analiza:

- https://github.com/dev-minimalism/us-bollinger-squeeze
- https://github.com/LOSGARDIOS/open-mythos-trading/blob/main/strategies/volatility_breakout.py
- https://github.com/PineGen-AI/volatility-squeeze-expansion-strategy
- https://github.com/zero-was-here/tradingbot/blob/main/docs/strategies.md

Identifica las diferentes metodologías de detección de compresión y
expansión.

### 2. Hipótesis

Determinar si los periodos de volatilidad excepcionalmente baja
anticipan movimientos direccionales suficientemente grandes para
generar una ventaja operable.

### 3. Factores

Implementa y compara: Bollinger Band Width, Bollinger Bands dentro de
Keltner Channels, ATR(14) relativo a ATR(50), Realized Volatility,
Historical Volatility Percentile, Donchian Channel, Relative Volume,
ADX, distancia a EMA20/EMA50/EMA200, volumen de ruptura. No asumas que
todos los indicadores mejoran la estrategia.

### 4. Variantes

- **A.** Squeeze + ruptura de Bollinger Bands.
- **B.** Squeeze + ruptura de máximos de 20 días.
- **C.** ATR comprimido + expansión de volumen.
- **D.** Squeeze + confirmación de tendencia.
- **E.** Ruptura inicial + retesteo de resistencia.
- **F.** Ruptura con filtro de volatilidad del mercado (VIX).

### 5. Evaluación de entradas

Determina si conviene entrar: en el primer cierre de ruptura, en la
siguiente apertura, después de un retesteo, después de una segunda
confirmación.

### 6. Evaluación de salidas

Compara: stop fijo, stop ATR, trailing stop ATR, salida por pérdida de
momentum, objetivos de beneficio parciales, salida temporal. Evalúa
especialmente la captura de movimientos de +5%, +9% y +15%.

### 7. Backtesting

Universo de acciones estadounidenses con filtros de liquidez. Mide
CAGR, Sharpe, Sortino, drawdown, win rate, profit factor, expectativa
matemática y exposición. Incluye comisiones, slippage y ejecución
realista. Walk-forward y pruebas fuera de muestra. Evita look-ahead y
survivorship bias.

### 8. Entregables

Implementación independiente, experimentos reproducibles, comparación
de variantes y reporte técnico. Determina si existe una ventaja
estadística real o si los resultados dependen de parámetros
optimizados. No realices operaciones reales. Solo investigación y paper
trading.

---

## Nota de auditoría preliminar (duplicación) — agregada al registrar, no parte de la propuesta

**Verdict: solapamiento parcial, no duplicado.**

- **Entrada (squeeze → ruptura):** `EXP-011-intraday-adaptive-trading-engine`
  ya tiene registrada **H-C "Volatility Breakout"** como una de sus 5
  hipótesis candidatas — mismo mecanismo central (contracción de
  volatilidad anticipa expansión explotable). Diferencias reales: EXP-011
  es intradía (barras de 15 min, decisión continua), esta propuesta es
  diaria, con 6 variantes de entrada/confirmación mucho más detalladas
  (retest, filtro VIX, Keltner, Donchian) que EXP-011 nunca especificó
  así. EXP-011 sigue `LOCKED` y H-C **no se ha corrido todavía** — no hay
  resultado que duplicar, solo una hipótesis parecida sin probar. Vale
  como experimento propio.
- **Salidas (sección 6):** `stop fijo`, `stop ATR`, `trailing stop ATR`,
  `salida por pérdida de momentum`, `objetivos parciales` es
  prácticamente el mismo menú que `EXP-015-dynamic-profit-taking-engine`
  ya corrió — y que terminó `REJECTED` (DSR máximo 0.467, ninguna
  variante mejoró nada en ningún bucket de las 3 estrategias de
  producción). No es el mismo experimento (aquí la salida va pegada a
  una entrada nueva, no a las estrategias existentes), pero es una señal
  de alerta real: ese mismo menú de salidas ya no aportó nada en ningún
  contexto probado hasta ahora en este laboratorio. Si se decide avanzar,
  vale la pena simplificar la sección de salidas o tratarla con
  escepticismo extra desde el pre-registro.
