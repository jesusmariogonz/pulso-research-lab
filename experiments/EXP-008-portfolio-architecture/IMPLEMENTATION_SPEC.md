# EXP-008 — Contrato de implementación (lo que debe cumplir el código)

Igual convención que EXP-002/004/005: este documento crece un módulo a
la vez, en el mismo orden en que se implementan (`adapters` primero,
porque los demás 5 módulos consumen su salida). Cada sección nueva se
agrega cuando toca escribir ese módulo, no todas de antemano.

Reglas transversales (mismo estándar que el resto del proyecto):

* **Sin look-ahead:** ninguna función usa información posterior a la
  fecha que está calculando.
* Solo `pandas`, `numpy`, `typing`, `dataclasses`. Sin red, sin archivos,
  sin variables de entorno — toda E/S (leer los JSON de `data/`, escribir
  `results.json`) vive exclusivamente en el orquestador `exp008.py`, el
  único módulo que puede importar a los otros 5 y hacer E/S (mismo patrón
  que `prl.reverse_winners.exp005` frente a `features`/`grid`/
  `baselines`/`evaluation`).
* Funciones puras, con tipos y docstring breve.
* **Nunca rellenar en silencio:** si falta un dato, `NaN` o una
  excepción explícita — nunca `0`, `inf` ni el valor más reciente
  disponible.

## `prl.portfolio_architecture.adapters`

Convierte los datos ya congelados en `data/*.json` (leídos por el
orquestador, nunca por este módulo) en series comparables: retornos
diarios por candidata, y la combinación de varias a un peso arbitrario.
Es el único punto del pipeline donde se recombinan series a pesos
distintos de los originales con los que se simularon — todos los módulos
siguientes (`baseline`, `portfolios`, `backtest`, `evaluation`) trabajan
ya sobre retornos/equity, nunca vuelven a tocar el formato crudo del
JSON. Tests en
`tests/portfolio_architecture/test_portfolio_architecture_adapters.py`.

* `serie_a_dataframe(serie: list[dict]) -> pd.DataFrame`: `serie` es una
  lista de `{"date": "YYYY-MM-DD", "equity": float}` (formato exacto de
  la clave `"serie"` de los JSON de `data/`, ej.
  `baseline_p0_full_period.json["p0"]["serie"]`). Devuelve un
  `DataFrame` con columnas `["date", "equity"]`, `date` convertida con
  `pd.to_datetime` (cualquier dtype de fecha que produzca, sin fijar una
  resolución exacta — difiere entre versiones de pandas), ordenado ascendente por fecha,
  índice reseteado (`0..n-1`). Si `serie` está vacía, devuelve un
  `DataFrame` vacío con esas dos columnas (no lanza excepción).

* `retornos_diarios(curva: pd.DataFrame) -> pd.Series`: `curva` tiene
  columnas `["date", "equity"]` como las que produce
  `serie_a_dataframe` (ya ordenada ascendente — esta función NO
  reordena). Devuelve `curva.set_index("date")["equity"].pct_change()`
  tal cual (la primera fila queda `NaN`: no hay día anterior). El
  `Series` resultante tiene `name` igual a `None` y su índice se llama
  `"date"`.

* `combinar_portafolio(retornos: dict[str, pd.Series], pesos: dict[str, float]) -> pd.Series`:
  combina varias series de retorno diario (cada una con índice de
  fechas, formato de `retornos_diarios`) en una sola serie de retorno de
  portafolio con rebalanceo diario implícito —
  `retorno_portafolio(t) = sum(pesos[k] * retornos[k][t] for k in pesos)`
  — igual mecanismo que `benchmark_diversificado` de ADR 0039 y el
  propio `recortar_y_rebasar`/`benchmark_rebalanceado_diario` de
  `research/2026-12-exp008-baseline/build_baseline.py`. Reglas:
  - `ValueError` si alguna clave de `pesos` no está en `retornos`
    (`f"peso para '{clave}' sin serie de retornos correspondiente"`).
  - `ValueError` si `sum(pesos.values())` no está dentro de `1e-6` de
    `1.0` (`f"los pesos deben sumar 1.0 (suman {suma})"`) — los pesos NO
    se normalizan solos, es responsabilidad del llamador pasarlos ya
    normalizados.
  - El resultado se calcula **solo sobre la intersección de fechas**
    presentes en TODAS las series de `retornos` que tengan peso > 0 (un
    `reduce` de `index.intersection`, no unión ni `reindex` con
    relleno) — una fecha donde falte el dato de una sola candidata con
    peso > 0 se excluye por completo del resultado, nunca se asume
    `0%` para ella. Además se excluye cualquier fecha donde al menos
    una de esas series tenga `NaN` en esa fecha (ej. la primera fila de
    `pct_change`) — `dropna()` tras alinear, no antes (alinear primero
    evita descartar de más por desalineación de índices).
  - Si tras ese filtro no queda ninguna fecha en común, devuelve un
    `pd.Series` vacío (`dtype=float64`), no lanza excepción.
  - El índice del resultado se llama `"date"`, igual que las series de
    entrada.

* `equity_desde_retornos(retornos: pd.Series, capital_inicial: float) -> pd.DataFrame`:
  convierte una serie de retornos diarios (índice de fechas, sin `NaN`
  — si trae `NaN` el resultado desde ese punto en adelante es `NaN`,
  propagado por `cumprod`, no se filtra aquí) en una curva de equity:
  `equity = capital_inicial * (1 + retornos).cumprod()`. Devuelve un
  `DataFrame` con columnas `["date", "equity"]` (fecha tomada del índice
  de `retornos`, reseteado), mismo formato que `serie_a_dataframe`. Si
  `retornos` está vacío, devuelve un `DataFrame` vacío con esas
  columnas. `ValueError` si `capital_inicial <= 0`.

* `recortar_y_rebasar(curva: pd.DataFrame, inicio: pd.Timestamp, fin: pd.Timestamp, capital_inicial: float) -> pd.DataFrame`:
  `curva` formato de `serie_a_dataframe`/`equity_desde_retornos`. Filtra
  a las filas con `inicio <= date <= fin` (ambos extremos inclusive),
  conserva el orden original, resetea el índice, y **rebasa** la
  columna `equity` para que su primer valor sea exactamente
  `capital_inicial` (multiplica toda la columna por
  `capital_inicial / equity.iloc[0]`) — mismo mecanismo que ya usa
  `build_baseline.py` para comparar P0 contra los benchmarks en el
  mismo rango de fechas exacto. `ValueError` si, tras el filtro, el
  resultado queda vacío (`f"sin datos en el rango {inicio}..{fin}"`) —
  este es el único caso de esta familia de funciones donde una entrada
  "razonable" sí lanza excepción en vez de devolver vacío, porque
  silenciosamente rebasar una curva vacía ocultaría un error de rango
  de fechas mal especificado, no una ausencia de datos esperada.
