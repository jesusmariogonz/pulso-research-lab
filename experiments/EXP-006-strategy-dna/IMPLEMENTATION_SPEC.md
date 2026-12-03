# EXP-006 — Contrato de implementación (módulos de análisis)

Pre-registro: `PREREGISTRATION.md` (manda sobre este contrato). Todos los módulos viven en `src/prl/strategy_dna/`,
no importan de otros experimentos, usan solo numpy/pandas/scipy/math y NO leen red, archivos ni variables de entorno.
Sin look-ahead: ninguna función usa datos posteriores a la fecha que se evalúa. Sin imputación silenciosa: datos
faltantes → NaN o ValueError, nunca relleno. Todo aleatorio usa `numpy.random.default_rng(seed)`.

## Módulo `regression`
* `ols_hac(y, X, lags=5, add_const=True) -> dict`. `y` (n,), `X` (n,k) arrays. Si `add_const`, se antepone una columna de unos
  y el intercepto es el coeficiente 0. Devuelve `{'coef','se','t','p','cov','nobs'}` (arrays de longitud k(+1); `cov` matriz).
  Coeficientes por OLS. Covarianza Newey-West (Bartlett): `S = G0 + Σ_{l=1..lags} w_l (G_l + G_l')`, `w_l = 1 − l/(lags+1)`,
  `G_l = Σ_{t=l..n-1} (x_t u_t)(x_{t-l} u_{t-l})'`, `cov = (X'X)^-1 S (X'X)^-1`, SIN corrección de muestra pequeña.
  `se = sqrt(diag(cov))`, `t = coef/se`, `p = 2·(1 − Φ(|t|))` (normal estándar). `lags=0` equivale a White HC0.
  `ValueError` si hay NaN/inf, si `nobs <= k`, o si las longitudes no coinciden.
* `linear_combination(res, weights) -> dict` con `{'value','se','t','p'}`: `value = w·coef`, `se = sqrt(w' cov w)`, p normal bilateral.
  (Sirve para la beta de mercado con Dimson: suma de dos coeficientes.)

## Módulo `bootstrap`
* `block_indices(n, block, rng) -> ndarray[int]` de longitud n: bootstrap por bloques móviles; se sortean `ceil(n/block)`
  inicios uniformes enteros en `[0, n−block]`, se concatenan los tramos `[s, s+block)` y se trunca a n. `ValueError` si `block<1` o `block>n`.
* `bootstrap_slope(x, y, block=28, B=5000, seed=20261202) -> dict`: pendiente OLS (con intercepto) de y sobre x en la muestra
  original (`beta`); B réplicas remuestreando pares con los mismos índices de `block_indices`; devuelve
  `{'beta','ci':(p2.5,p97.5 de beta*),'p','n','B'}` con `p = min(1, 2·min(mean(beta*<=0), mean(beta*>=0)))`.
  `ValueError` si x es constante o n<3. Réplicas con x* constante se descartan y se cuentan en `'dropped'`.
* `cluster_bootstrap_mean(values, B=5000, seed=20261202) -> dict`: media con remuestreo iid con reemplazo;
  `{'mean','ci','p','n','B'}` con el mismo `p`. `ValueError` si n<2 o hay NaN.

## Módulo `entry_features`
Entrada `close`: `pd.Series` de cierres con `DatetimeIndex` ascendente y sin duplicados (`ValueError` si no).
* `FEATURES = ('r21','r63','r252m21','dist52wHigh','distSMA200','vol60')`.
* `feature_frame(close) -> DataFrame` (columnas FEATURES, mismo índice): valores en la fecha t usando cierres hasta t inclusive:
  `r21 = c_t/c_{t-21} − 1`; `r63` análogo; `r252m21 = c_{t-21}/c_{t-252} − 1`; `dist52wHigh = c_t / max(c_{t-251..t}) − 1`;
  `distSMA200 = c_t / mean(c_{t-199..t}) − 1`; `vol60` = desv. estándar muestral (ddof=1) de los 60 retornos simples diarios
  que terminan en t. NaN donde falte historia (rezagos en filas, no en días de calendario).
* `percentile_rank(series, t, window=252) -> float`: percentil de `series[t]` entre los `window` valores que terminan en t
  (inclusive): `(#{<x} + 0.5·#{==x}) / window`. NaN si no hay `window` valores no-NaN.
* `has_history(close, entry_date, min_obs=504) -> bool`: ¿hay al menos `min_obs` cierres estrictamente antes de `entry_date`?
* `entry_percentiles(close, entry_date, window=252) -> dict[str,float]`: usa como t el último día de negociación **estrictamente anterior**
  a `entry_date` (nunca la propia fecha de entrada) y devuelve el percentil de cada feature en FEATURES (NaN si falta historia).
* `entry_clusters(entries, gap_days=5) -> DataFrame`: `entries` con columnas `subject, instrument, side, date` (datetime). Dentro de
  cada (subject, instrument, side), ordenado por fecha, una entrada pertenece al grupo actual si su fecha está a ≤ `gap_days` días de
  calendario de la **primera** fecha del grupo; si no, abre un grupo nuevo (sin encadenar). Devuelve una fila por grupo con
  `subject, instrument, side, date` (primera fecha) y `n_entries`, ordenado por (subject, instrument, side, date).

## Módulo `cash_drawdown`
Series `pd.Series` con `DatetimeIndex` diario ascendente. `gains` = retorno diario (fracción); `cash` = efectivo/patrimonio (fracción).
* `equity_curve(gains)`: `E_t = Π_{s<=t}(1+g_s)`. `drawdown(gains)`: `E_t / max_{s<=t} E_s − 1`.
* `active_cash_change(cash, gains) -> Series`: sobre las fechas comunes (intersección); `a_t = c_t − c_{t−1}/(1+g_t)`;
  NaN en la primera fecha y donde la fecha previa no sea exactamente 1 día de calendario antes (sin interpolar).
* `forward_sum(a, h=7) -> Series`: `A_t = Σ_{s=t+1..t+h} a_s`; NaN si faltan o no son consecutivos (diarios) los h días siguientes.
* `episodes(dd, enter=-0.10, exit_=-0.05) -> list[tuple[Timestamp, Timestamp|None]]`: un episodio empieza en la primera fecha con
  `dd <= enter` (si no hay episodio abierto) y termina en la primera fecha posterior con `dd >= exit_`; si no termina, el fin es `None`.
