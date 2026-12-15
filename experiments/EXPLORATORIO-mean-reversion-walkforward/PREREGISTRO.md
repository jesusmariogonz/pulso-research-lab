# Walk-forward de Mean Reversion RSI(2) con datos hasta hoy — pre-registro

**EXPLORATORIO, solo papel.** Fijado el 2026-12-15 **antes de correr cualquier resultado** de este script. Responde a dos
preguntas del usuario: (1) ¿quién tenía razón, el ADR 0026 de `algo_trading_platform` (Sharpe OOS promedio −0.03) o
EXP-008 (≈ +0.85)? y (2) ¿cambia algo si la salida es "cierre por encima de la SMA5" (la versión clásica de Connors)?

## Datos
- Universo: `data/universes/trading_universe.txt`/`config/universe_mean_reversion.txt` de `algo_trading_platform`
  (123 símbolos, copiados a este directorio como `universo.txt`) + SPY de referencia.
- Yahoo Finance, barras diarias, `auto_adjust=False`, desde 2014-01-01 hasta el último cierre disponible. La descarga
  se **congela** (parquet en este directorio + SHA-256 en `RESULTADOS.json`) para que nadie vuelva a perder "los datos de entonces".
- **Sesgo de supervivencia declarado:** el universo es el de hoy (acciones que siguen listadas y que se eligieron
  recientemente); sobreestima el rendimiento histórico. Es la misma limitación del ADR 0019/0026 y de EXP-008.

## Reglas (fijas, sin parámetros ajustados; ninguna se optimiza)
Entrada común: RSI(2) < 10 (Wilder, sobre `Adj Close`) y `Close` > SMA200 (de `Close`). Señal al cierre del día t; se
ejecuta al **cierre de t** (igual que el backtest vectorbt del repo). Costos: 0.05% comisión + 0.05% slippage por lado.
- **A_orig** (réplica del backtest del repo): `signal=-1` si RSI(2) > 70 **o** `Close` < SMA5(t−1), y esa señal PISA a
  la de entrada el mismo día. Entra con `signal==1` estando fuera; sale con `signal==-1` estando dentro. Sin stop.
- **B** (piloto B): entrada con prioridad; sale por RSI(2) > 70, stop ATR(14)×2 (parte de `entrada − 2·ATR`, solo
  sube con `Close − 2·ATR`; se llena al nivel o a la apertura si hay gap por debajo) o 15 sesiones.
- **C** (versión clásica de Connors, la que pidió el usuario): entrada con prioridad; sale cuando `Close` > SMA5(t)
  o a las 15 sesiones. Sin stop (el clásico no lo tiene; el peor movimiento adverso se reporta).
No se puede reabrir un símbolo el mismo día en que sale.

## Portafolio simulado (para medir Sharpe/retorno por ventana)
10 posiciones máximo, cada una del 10% del equity del día de entrada; si hay más señales que huecos entra la de menor
RSI(2). Efectivo ocioso rinde 0. Equity marcado a mercado al cierre.

## Walk-forward
Sin optimización de parámetros, "walk-forward" = ventanas OOS consecutivas evaluadas por separado:
1. **Las 5 ventanas del ADR 0026** (6 meses, paso de 4): nov-2024→may-2025, mar-2025→sep-2025, jul-2025→ene-2026,
   nov-2025→may-2026, mar-2026→sep-2026, más la cola sep-2026→hoy. Para comparar con 0026 y EXP-008.
2. **Rodante largo**: ventanas de 6 meses con paso de 4 desde 2016-01-01 hasta hoy (≈ 30), para ver si el resultado es
   estable o depende de dos o tres ventanas.
Métricas por ventana: retorno del portafolio, Sharpe anualizado (retornos diarios, rf=0), retorno de SPY, nº de operaciones.
Agregado: Sharpe OOS promedio y desviación, % de ventanas positivas, peor ventana.
A nivel de operaciones: n, retorno neto medio, mediana, % ganadoras, factor de ganancia, mayor pérdida, y IC 95% del
retorno medio por **bootstrap por bloques de mes** (las operaciones se agrupan en caídas de mercado; el bootstrap simple
las trataría como independientes).

## Sensibilidad (declarada, no es una variante nueva)
Mismas reglas ejecutando a la **apertura del día siguiente** en vez del cierre de la señal (más realista).

## Regla de lectura (fijada)
Se dice que una variante "tiene evidencia a favor" solo si cumple las tres: Sharpe OOS promedio > 0.5 en las ventanas
rodantes, ≥ 70% de ventanas positivas, y el IC 95% por bloques del retorno medio por operación excluye 0 — con el
sesgo de supervivencia declarado arriba. Si no, la conclusión es "sin evidencia suficiente", no "no funciona". Un
resultado sin sesgo de supervivencia no se puede obtener con estos datos. Lo que se compare con el ADR 0026 y EXP-008
se reporta tal cual salga, incluso si no resuelve la contradicción.
