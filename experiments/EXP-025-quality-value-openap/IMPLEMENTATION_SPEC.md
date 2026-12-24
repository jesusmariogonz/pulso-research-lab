# EXP-025 — Contrato de implementación

Fija el "cómo" concreto que `PREREGISTRATION.md` deja abierto (fórmulas
exactas, convención de costos, selección de ganador) — no modifica
ninguna hipótesis, grilla, split ni umbral de éxito del pre-registro,
ya `LOCKED`.

**Regla no negociable de esta sesión** (misma advertencia que
EXP-021/EXP-023): `prl.quality_value_openap.evaluation` debe importar y
usar literalmente `prl.stats.deflated_sharpe_ratio`,
`prl.stats.bootstrap_bloques`, `prl.stats.placebo_aleatorio`,
`prl.stats.percentil_real_vs_placebo` (nunca reimplementar la
fórmula). Un test de ese módulo debe hacer `monkeypatch` de cada una de
las 4 funciones y verificar que se invoca la función real con los
argumentos esperados, no solo que el número final "parezca" correcto.

## Datos de entrada (ya congelados, no se vuelven a descargar aquí)

- `data/raw_openap_exp025/predictor_ls_returns.parquet`: columna
  `date` (mensual, fin de mes) + 212 columnas de predictor, valores en
  **puntos porcentuales** (ej. `0.69` significa `0.69%` ese mes, NO
  `69%` — dividir entre 100 antes de componer capital).
- `data/raw/SPY.parquet`: diario, columna `adj_close`, se resamplea a
  fin de mes (`resample("ME").last()`) y se convierte a retorno
  (`pct_change()`), **en decimal** (no puntos porcentuales — no dividir
  de nuevo entre 100).

## Módulo 1 — `prl.quality_value_openap.grid` (puro, sin I/O)

Constantes:

- `PREDICTORES_GRID = ["BM", "GP", "PS", "AssetGrowth"]`
- `COSTO_MENSUAL = {"BM": 0.10/100/12*2, "GP": 0.10/100/12*2, "AssetGrowth": 0.10/100/12*2, "PS": 0.10/100*2}`
  — es decir: `BM`/`GP`/`AssetGrowth` (rebalanceo anual, `Portfolio
  Period=12`) pagan `0.20%/año` repartido en drag mensual constante
  (`0.20%/12`); `PS` (rebalanceo mensual, `Portfolio Period=1`) paga
  `0.20%` CADA mes. Todo en **decimal** (no puntos porcentuales).
- `GRID = {"value": ["BM"], "quality": ["GP", "PS"], "investment": ["AssetGrowth"], "quality_value_combinado": ["BM", "GP", "PS", "AssetGrowth"]}`
  — el orden de las claves es el orden de evaluación, pero no afecta
  el resultado (no hay dependencia secuencial entre variantes).
- `N_TRIALS = 4`

Funciones:

- `convertir_a_decimal_neto(df_pct: pd.DataFrame, predictores: list[str]) -> pd.DataFrame`:
  para cada columna en `predictores`, devuelve `(df_pct[col] / 100.0) - COSTO_MENSUAL[col]`.
  Columnas fuera de `predictores` se ignoran (no se incluyen en el resultado). Conserva el índice
  (debe ser la columna `date` ya puesta como índice por el llamador, o se indexa por posición — el
  llamador decide, esta función solo opera columna a columna, preservando el índice de entrada tal cual).
- `construir_variantes(df_neto: pd.DataFrame) -> pd.DataFrame`: una
  columna por clave de `GRID`, cada una el promedio simple
  (`df_neto[cols].mean(axis=1)`) de los predictores de esa variante.
  Si falta alguna columna de `GRID[variante]` en `df_neto`, levanta
  `KeyError` (no se silencia).

## Módulo 2 — `prl.quality_value_openap.evaluation`

Mismo patrón que `prl.overnight_alpha.evaluation`, adaptado a
frecuencia MENSUAL (no diaria):

- `sharpe_anualizado(ret_neto: pd.Series) -> float`: `media / std(ddof=1)
  * sqrt(12)` (12 periodos/año, no 252). `-inf` si <2 observaciones
  válidas o std nula/no finita o media no finita — idéntico criterio de
  borde que `prl.overnight_alpha.evaluation.sharpe_anualizado`.
- `cagr(ret_neto: pd.Series, periodos_por_anio: int = 12) -> float`:
  `(1+ret_neto.fillna(0)).prod() ** (periodos_por_anio/n) - 1`. `NaN`
  si `n==0`.
- `sortino_anualizado(ret_neto: pd.Series) -> float`: media anualizada
  (`*12`) dividida entre la desviación estándar (ddof=1) SOLO de los
  retornos negativos, anualizada (`*sqrt(12)`). `-inf` si no hay
  retornos negativos (downside nulo) o <2 observaciones válidas —
  mismo criterio defensivo que `sharpe_anualizado`.
- `calmar(ret_neto: pd.Series) -> float`: `cagr(ret_neto) /
  abs(max_drawdown(ret_neto))`, donde `max_drawdown` se calcula sobre
  la curva de capital acumulado
  `(1+ret_neto.fillna(0)).cumprod()` como
  `(curva/curva.cummax() - 1).min()`. `-inf` si el drawdown máximo es
  `0` (sin caídas) o no finito.
- `dsr_variante(ret_neto: pd.Series, n_trials: int) -> float`:
  passthrough literal a `prl.stats.deflated_sharpe_ratio`.
- `bootstrap_comparacion(ret_neto_ganador: pd.Series,
  ret_neto_benchmark: pd.Series, tamano_bloque: int, n_replicas: int,
  seed: int) -> dict[str, Any]`: idéntico a
  `prl.overnight_alpha.evaluation.bootstrap_comparacion` (valida mismo
  índice, arma `DataFrame(["ganador","benchmark"])`, llama
  `prl.stats.bootstrap_bloques` literal, devuelve
  `{"frac_supera_bootstrap": float, "n_replicas": int}`).
- `control_placebo(pool_medias: pd.Series, n_senales: int,
  media_real_bruta: float, n_placebos: int = 1000, seed: int = 0) ->
  dict[str, Any]`: idéntico a
  `prl.overnight_alpha.evaluation.control_placebo` — `pool_medias` es
  una serie de **una media de retorno bruto por predictor** (un
  escalar por cada uno de los predictores que NO están en
  `grid.PREDICTORES_GRID`, calculada por el orquestador en el mismo
  tramo locked-test), llama literal a `prl.stats.placebo_aleatorio` y
  `prl.stats.percentil_real_vs_placebo`. Devuelve
  `{"n_placebos", "percentil_real", "potencia_confirmada",
  "placebo_distingue"}` con la misma lógica de bordes (potencia falsa
  si `std(placebos) <= 1e-8` → `placebo_distingue = None`; si no,
  `percentil_real >= 0.95`).
- `etiqueta(cagr_ganador: float, cagr_spy: float, cagr_cash: float,
  dsr: float, placebo_distingue: bool | None) -> tuple[str, str]`:
  mismo orden de reglas que
  `prl.overnight_alpha.evaluation.etiqueta`, adaptado a 2 benchmarks
  (SPY y efectivo, no SPY y momentum tradicional):
  1. `dsr` es `NaN` o `< 0.5` → `("REJECTED", "dsr_bajo_umbral_rechazo")`.
  2. `cagr_ganador <= cagr_spy or cagr_ganador <= cagr_cash` →
     `("REJECTED", "no_supera_benchmarks")`.
  3. `placebo_distingue is False` → `("REJECTED", "placebo_no_distingue")`.
  4. `dsr > 0.95 and placebo_distingue is True` →
     `("VALIDATED", "criterios_completos")`.
  5. si no, `("INCONCLUSIVE", "dsr_o_placebo_insuficiente")`.

## Módulo 3 — `prl.quality_value_openap.orchestrator`

Función `run(ruta_predictores: Path | str = RUTA_PREDICTORES_DEFECTO,
ruta_spy: Path | str = RUTA_SPY_DEFECTO, ventana_inicio: str =
"1993-01-31", ventana_fin: str = "2025-12-31", discovery_fin: str =
"2012-09-30", validation_fin: str = "2019-04-30") -> dict`. Los 5
parámetros con default son los valores reales del pre-registro — se
parametrizan únicamente para que los tests puedan inyectar una ventana
pequeña sintética sin tocar disco; una corrida real invocando
`run()` sin argumentos usa exactamente los valores de
`PREREGISTRATION.md`. `RUTA_PREDICTORES_DEFECTO` y `RUTA_SPY_DEFECTO`
son constantes del módulo que apuntan a
`data/raw_openap_exp025/predictor_ls_returns.parquet` y
`data/raw/SPY.parquet` respectivamente (resueltas desde la raíz del
repo, mismo patrón que `ROOT = Path(__file__).resolve().parents[N]` ya
usado en otros módulos de `prl`).

1. Carga `ruta_predictores`, pone `date` como índice `DatetimeIndex`.
2. Carga `ruta_spy`, resamplea `adj_close` a fin de mes
   (`resample("ME").last()`), calcula retorno decimal
   (`.pct_change()`).
3. Recorta ambas series a `[ventana_inicio, ventana_fin]` (usa `.loc[]`
   con esas fechas exactas; si el índice de SPY no cae exactamente en
   fin de mes calendario, usa el último dato disponible de ese mes —
   comportamiento estándar de `resample("ME").last()`).
4. Construye `df_neto = grid.convertir_a_decimal_neto(df_predictores,
   grid.PREDICTORES_GRID)` y `df_variantes =
   grid.construir_variantes(df_neto)`.
5. Define los 3 tramos: `discovery = [:discovery_fin]`, `validation =
   (discovery_fin:validation_fin]`, `locked_test =
   (validation_fin:]` (límites por fecha, no por conteo de filas —
   usa los parámetros tal cual, sin recalcular fin de mes de nuevo).
6. Para cada variante de `df_variantes`, calcula
   `evaluation.sharpe_anualizado` en `validation`. La variante con
   mayor Sharpe en validation es la ganadora (empate → la primera en
   el orden de `grid.GRID`, que es determinista).
7. Sobre la ganadora, en `locked_test`: `cagr`, `sharpe_anualizado`,
   `sortino_anualizado`, `calmar`, `dsr_variante(n_trials=
   grid.N_TRIALS)`.
8. Benchmarks en `locked_test`: SPY (`cagr`/`sharpe_anualizado` del
   retorno de SPY) y efectivo (serie de `0.0` en el mismo índice que
   la ganadora — mismo criterio que
   `prl.overnight_alpha.baselines.baseline_cash`).
9. `bootstrap_comparacion` ganadora vs. SPY en `locked_test`
   (`tamano_bloque=6`, `n_replicas=1000`, `seed=0`).
10. Placebo: de las 212 columnas originales, excluye
    `grid.PREDICTORES_GRID` → las ~208 restantes. Para cada una,
    calcula su media de retorno BRUTO (`/100`, sin costo) en
    `locked_test`; esa serie de ~208 escalares es `pool_medias`.
    `media_real_bruta` = media de retorno BRUTO (sin costo) de la
    variante ganadora en `locked_test` (promedio simple de sus
    predictores sin restar `COSTO_MENSUAL`). `n_senales =
    len(grid.GRID[ganadora])`. Llama
    `evaluation.control_placebo(pool_medias, n_senales,
    media_real_bruta, n_placebos=1000, seed=0)`.
11. `etiqueta = evaluation.etiqueta(...)` con los valores del paso 7-10.
12. Devuelve un `dict` JSON-serializable (listo para
    `json.dumps`) con exactamente esta forma (claves de nivel superior):
    - `"variante_ganadora"`: `str` (una clave de `grid.GRID`).
    - `"sharpe_validation"`: `dict[str, float]`, una entrada por cada
      clave de `grid.GRID` (las 4), valor = `evaluation.
      sharpe_anualizado` de esa variante en `validation`.
    - `"cagr"`, `"sharpe"`, `"sortino"`, `"calmar"`, `"dsr"`: métricas
      de la variante ganadora en `locked_test` (paso 7), nivel
      superior, no anidadas.
    - `"benchmarks"`: `{"spy": {"cagr": float, "sharpe": float},
      "cash": {"cagr": float, "sharpe": float}}` — ambos en
      `locked_test` (paso 8). El efectivo es una serie de `0.0` en el
      mismo índice que la ganadora, así que `cash.cagr == 0.0` y
      `cash.sharpe == float("-inf")` (std nula, mismo criterio de
      borde de `sharpe_anualizado`).
    - `"bootstrap"`: el `dict` que devuelve `bootstrap_comparacion`
      (paso 9, ganadora vs. SPY).
    - `"placebo"`: el `dict` que devuelve `control_placebo` (paso 10).
    - `"etiqueta"`: `[estado, razon]` (lista de 2, no tupla — JSON no
      tiene tuplas).
    - `"discovery_range"`, `"validation_range"`, `"locked_test_range"`:
      cada uno `[inicio_iso, fin_iso]` (strings ISO), los rangos de
      fecha REALES usados en cada tramo (primer/último índice presente
      en `df_variantes` dentro de ese tramo, no los parámetros de
      entrada tal cual).

Nada de esto debe modificar ningún experimento ni motor de producción
existente. El script `python -m prl.quality_value_openap.orchestrator`
(si se agrega un `if __name__` al módulo) debe escribir el resultado a
`experiments/EXP-025-quality-value-openap/resultados_run.json` — este
paso de escritura a archivo lo hace el orquestador final armado en la
sesión, no es parte del contrato mínimo que deben cumplir los tests.
