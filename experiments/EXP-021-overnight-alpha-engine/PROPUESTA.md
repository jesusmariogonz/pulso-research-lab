# EXP-021 — Overnight Alpha Engine

**Estado: PROPUESTA — registrada el 2026-12-22, sin auditar.** Este
texto es la propuesta original tal como la trajo el usuario; **no se
reescribe**.

**Nombre/número:** el usuario lo nombró "EXP-008" al pedirlo, pero
EXP-008 ya está asignado en este repo a Portfolio Architecture.
Siguiendo la misma regla fija de este laboratorio (no fijar el número
de antemano, usar el siguiente libre en el repo), se guarda como
**EXP-021**.

---

## Texto original de la propuesta

Actúa como quantitative researcher especializado en market
microstructure, overnight returns y equity systematic strategies.

Desarrolla EXP-008 para Pulso de Mercado.

### 1. Repositorios de referencia

Analiza:

- https://github.com/gmaiocc/overnight-strategy-itic
- https://github.com/skavvathas/Equities-quant-strategies
- https://github.com/microsoft/qlib

Estudia las implementaciones, hipótesis, metodología de selección,
ejecución y resultados.

### 2. Hipótesis

Determinar si existe una ventaja estadística diferenciada entre
Overnight Return (cierre anterior a apertura siguiente), Intraday
Return (apertura a cierre) y Close-to-Close Return (cierre a cierre).
Investiga si determinadas acciones presentan retornos overnight
sistemáticamente superiores a sus retornos intradía.

### 3. Factores predictivos

Analiza: momentum overnight de 5, 20, 60 y 126 días, momentum intradía,
volatilidad overnight, volatilidad intradía, gap histórico, relative
volume, beta, liquidez, capitalización bursátil, VIX, rendimiento de
SPY, día de la semana, noticias/anuncios corporativos fuera de horario
si los datos están disponibles.

### 4. Variantes

- **A.** Comprar al cierre y vender a la apertura siguiente.
- **B.** Seleccionar el 10% de acciones con mayor momentum overnight.
- **C.** Seleccionar acciones con momentum overnight positivo y momentum
  intradía negativo.
- **D.** Incorporar un filtro de tendencia SPY por encima o debajo de
  EMA50.
- **E.** Evaluar posiciones long-only y long-short.
- **F.** Comparar selección por momentum overnight contra selección por
  momentum tradicional.

### 5. Ventanas

Investiga: una noche, dos noches, cinco sesiones, diez sesiones.
Determina si la anomalía es más fuerte en determinados horizontes.

### 6. Ejecución realista

Considera: precios de subastas de cierre y apertura, spread, slippage,
comisiones, liquidez, acciones corporativas, días sin negociación, gaps
extremos. No asumas que el precio de cierre publicado es necesariamente
el precio ejecutable.

### 7. Backtesting

Compara contra: SPY Buy & Hold, momentum tradicional, long-only
overnight, long-short overnight, estrategia intradía equivalente.
Métricas: CAGR, Sharpe, Sortino, Maximum Drawdown, Win Rate, Profit
Factor, exposición y retorno por unidad de capital comprometido.
Walk-forward y validación fuera de muestra.

### 8. Entregables

1. Análisis de repositorios.
2. Documento de hipótesis.
3. Código Python independiente.
4. Backtest reproducible.
5. Comparación de variantes.
6. Reporte de costos y limitaciones.
7. Conclusión sobre la existencia de una anomalía operable.

No ejecutar operaciones reales. Mantener el experimento en paper
trading.

---

## Nota de auditoría preliminar (duplicación) — agregada al registrar, no parte de la propuesta

**Verdict: mecanismo nuevo, sin choque.** Se revisaron los experimentos
que ya tocan gap/premarket o intradía: `EXP-011` usa barras de 15 min
pero su objetivo es decisión continua intradía, no descomponer overnight
vs. intradía como señal propia; `EXP-004` no usa gap/premarket en
absoluto (solo diario + FINRA); `EXP-017` usa el gap premarket como un
disparador binario dentro de otra hipótesis (squeeze), no como anomalía
de retorno overnight en sí misma; `EXP-016` (cerrado) no toca overnight.
Ningún experimento de este laboratorio descompone retorno overnight vs.
intradía como ventaja operable propia — es territorio genuinamente
nuevo. Sin bloqueo de datos obvio: cierre/apertura/volumen diario ya se
descarga de forma rutinaria en este laboratorio (yfinance); lo único
nuevo sería el day-of-week y el filtro de VIX/SPY, ambos triviales de
obtener gratis.
