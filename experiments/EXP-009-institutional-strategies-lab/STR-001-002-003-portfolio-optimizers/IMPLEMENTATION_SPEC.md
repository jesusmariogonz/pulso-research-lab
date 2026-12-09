# IMPLEMENTATION_SPEC — STR-001/002/003 (optimizadores de portafolio)

Contratos para el ciclo DeepSeek-TDD (`prl.implement`). Paquete nuevo:
`prl.portfolio_optimizers`. Ver `PREREGISTRATION.md` para el diseño
completo (universo, ventanas, benchmarks, criterio de éxito).

**Reuso obligatorio, no reimplementar**: `prl.portfolio_architecture.
backtest.dividir_train_oos`/`metricas_ventana` (división de ventanas y
métricas OOS), `prl.portfolio_architecture.baseline` (cagr, sharpe,
sortino, calmar, max_drawdown, cvar_historico, volatilidad_anualizada
— para métricas sobre la curva de equity completa de cada
optimizador), `prl.stats.deflated_sharpe_ratio` (DSR), `prl.growth_max.
evaluation.bootstrap_bloques_retornos` (bootstrap de bloques para Monte Carlo).

## Módulo 1 — `markowitz.py`

```python
def retornos_esperados(retornos: pd.DataFrame) -> pd.Series:
    """Media histórica anualizada (×252) de cada columna. Columnas =
    activos, índice = fechas, valores = retornos diarios simples."""

def matriz_covarianza(retornos: pd.DataFrame) -> pd.DataFrame:
    """Covarianza histórica anualizada (×252) de `retornos`."""

def frontera_eficiente(
    mu: pd.Series, cov: pd.DataFrame, n_puntos: int = 50, peso_maximo: float = 0.15
) -> list[dict]:
    """n_puntos portafolios de mínima varianza para n_puntos retornos
    objetivo igualmente espaciados entre el retorno del portafolio de
    mínima varianza global y el retorno del activo individual más alto
    de `mu`. Cada punto: {"retorno_objetivo": float, "pesos": dict[str,
    float], "volatilidad": float}. Restricciones en cada punto: pesos
    suman 1.0, cada peso en [0, peso_maximo], retorno del portafolio ==
    retorno_objetivo (restricción de igualdad). Si un retorno objetivo
    no es alcanzable bajo peso_maximo (todos los activos con retorno
    suficiente ya están al tope), omite ese punto de la lista en vez de
    fallar — la frontera puede tener menos de n_puntos puntos factibles,
    nunca lanza excepción por eso. Usa `scipy.optimize.minimize` (SLSQP)
    minimizando varianza del portafolio (w @ cov @ w) sujeto a las
    restricciones. Lanza `ValueError` si `mu`/`cov` no comparten el
    mismo conjunto de activos (índice de `mu` != columnas/índice de
    `cov`) o si `cov` no es cuadrada.

def portafolio_tangente(
    mu: pd.Series, cov: pd.DataFrame, peso_maximo: float = 0.15, tasa_libre_riesgo: float = 0.0
) -> dict:
    """Portafolio de máximo Sharpe ((retorno - tasa_libre_riesgo) /
    volatilidad) sobre la frontera eficiente factible (long-only, cada
    peso en [0, peso_maximo], pesos suman 1.0) — optimización directa
    (no necesita pasar por `frontera_eficiente` primero, aunque puede
    reusar su construcción de restricciones). Devuelve {"pesos":
    dict[str, float], "retorno_esperado": float, "volatilidad": float,
    "sharpe": float}. Mismas validaciones de entrada que
    `frontera_eficiente`.
```

## Módulo 2 — `monte_carlo.py`

```python
def generar_escenarios(
    retornos: pd.DataFrame, n_escenarios: int = 1000, horizonte_dias: int = 126,
    tamano_bloque: int = 20, seed: int = 0,
) -> np.ndarray:
    """Llama a `prl.growth_max.evaluation.bootstrap_bloques_retornos(retornos,
    tamano_bloque, n_escenarios, seed)` y recorta cada réplica a los
    primeros `horizonte_dias` días (bootstrap_bloques_retornos ya genera
    réplicas de la misma longitud que `retornos`; si `horizonte_dias`
    es menor, recorta; si es mayor, lanza ValueError en vez de
    extrapolar). Devuelve el array tal cual (n_escenarios,
    horizonte_dias, n_activos)."""

def pesos_minima_varianza_por_escenario(
    escenarios: np.ndarray, activos: list[str], peso_maximo: float = 0.15
) -> np.ndarray:
    """Para cada uno de los n_escenarios, calcula covarianza anualizada
    de ese escenario y resuelve el portafolio de mínima varianza
    (long-only, peso_maximo) — reusa la misma optimización que
    `markowitz.frontera_eficiente` pero sin restricción de retorno
    objetivo. Devuelve array (n_escenarios, n_activos) con los pesos de
    cada escenario, en el mismo orden que `activos`. Si un escenario
    produce una matriz de covarianza singular/no invertible (puede
    pasar con bloques cortos), usa un optimizador numérico tolerante a
    eso (SLSQP no requiere invertir la matriz directamente) — no debe
    fallar por esto, pero si el optimizador no converge para un
    escenario, usa equal-weight para ESE escenario únicamente y regístralo
    (cuenta cuántos escenarios cayeron en este caso, para reportarlo).

def pesos_monte_carlo(
    escenarios: np.ndarray, activos: list[str], peso_maximo: float = 0.15
) -> dict:
    """Pesos finales = promedio simple de `pesos_minima_varianza_por_
    escenario` a través de los n_escenarios (renormalizado para sumar
    1.0 tras promediar, por seguridad numérica). Devuelve {"pesos":
    dict[str, float], "desviacion_por_activo": dict[str, float] (std de
    cada peso a través de los escenarios — la prueba de estabilidad que
    pide el pre-registro), "n_escenarios_equal_weight_fallback": int}."""
```

## Módulo 3 — `cvar.py`

```python
def cvar_escenarios(retornos_portafolio: np.ndarray, nivel: float = 0.95) -> float:
    """CVaR histórico/escenario: promedio del (1-nivel) peor tramo de
    `retornos_portafolio` (ej. nivel=0.95 -> promedio del 5% peor).
    Devuelve un número NEGATIVO (pérdida esperada en la cola, signo
    natural de un retorno negativo) — no lo conviertas a positivo.
    Lanza ValueError si `retornos_portafolio` tiene menos de
    1/(1-nivel) observaciones (no hay suficientes puntos para estimar
    la cola)."""

def portafolio_min_cvar(
    retornos: pd.DataFrame, retorno_minimo: float, peso_maximo: float = 0.15, nivel: float = 0.95,
) -> dict:
    """Minimiza CVaR histórico (sobre los retornos DIARIOS de la
    muestra `retornos`, aplicando los pesos candidato día por día para
    obtener la serie de retornos del portafolio, luego `cvar_escenarios`
    sobre esa serie) sujeto a: pesos suman 1.0, cada peso en [0,
    peso_maximo], retorno esperado anualizado del portafolio (media
    de `retornos @ pesos` × 252) >= `retorno_minimo`. Optimización
    numérica (SLSQP). Devuelve {"pesos": dict[str, float], "cvar":
    float, "retorno_esperado": float}. Si la restricción de retorno
    mínimo es infactible bajo peso_maximo (ningún portafolio long-only
    con ese tope alcanza `retorno_minimo`), lanza ValueError con un
    mensaje que lo diga explícitamente (no relaja la restricción
    silenciosamente)."""
```

## Módulo 4 — `backtest.py`

```python
def rebalanceo_mensual(
    precios: pd.DataFrame,  # columnas=activos, índice=fechas (adj_close), ya sin NaN
    optimizador_fn,  # Callable[[pd.DataFrame], dict] — recibe la ventana de retornos diarios
                      # de los últimos `ventana_meses` y devuelve {"pesos": dict[str, float], ...}
    fecha_inicio: pd.Timestamp,
    fecha_fin: pd.Timestamp,
    ventana_meses: int = 36,
    capital_inicial: float = 100_000.0,
    friccion_por_lado: float = 0.001,
) -> pd.DataFrame:
    """Simula rebalanceo mensual (último día hábil de cada mes, según
    el índice de `precios`) desde `fecha_inicio` hasta `fecha_fin`.
    En cada rebalanceo: toma los retornos diarios de los `ventana_meses`
    anteriores a esa fecha (SOLO datos ya conocidos a esa fecha — nunca
    después), llama a `optimizador_fn(ventana_retornos)` para obtener
    los pesos nuevos, y mueve el portafolio del peso actual al peso
    nuevo aplicando `friccion_por_lado` sobre el valor nocional que
    cambia (la suma de |peso_nuevo - peso_viejo| × equity_actual, no
    sobre el valor total). Entre rebalanceos, el valor de cada posición
    flota con el precio (buy-and-hold hasta el próximo rebalanceo).
    Primer rebalanceo: en `fecha_inicio` mismo, desde cash puro (sin
    fricción de "deshacer" una posición previa, solo de entrar).
    Devuelve un DataFrame con columnas `date`, `equity` (una fila por
    día hábil, no solo por mes). Si `precios` tiene menos de
    `ventana_meses` de historia antes de `fecha_inicio`, lanza
    ValueError (no se puede estimar la primera ventana)."""
```

## Módulo 5 — `exp009_portfolios.py` (orquestador)

```python
UNIVERSO: list[str]  # los 65 tickers de prl.growth_max.exp002.UNIVERSO, copiados
                      # aquí tal cual (import directo si no genera dependencia circular,
                      # si no, copia literal con comentario que diga de dónde sale)

def cargar_precios(data_dir: Path, universo: list[str], fecha_inicio: str, fecha_fin: str) -> pd.DataFrame:
    """Lee `data_dir/{ticker}.parquet` para cada ticker de `universo`,
    extrae la columna `adj_close`, recorta a [fecha_inicio, fecha_fin],
    y devuelve un DataFrame ancho (columnas=tickers, índice=fechas)
    alineado por fecha (inner join — solo fechas donde los 65 tienen
    dato). Lanza ValueError si algún ticker falta el archivo o no tiene
    ningún dato en el rango."""

def ventanas_walkforward(
    fecha_inicio: pd.Timestamp, fecha_fin: pd.Timestamp,
    train_meses: int = 36, test_meses: int = 6, paso_meses: int = 6,
) -> list[dict]:
    """Ventanas hacia ADELANTE desde fecha_inicio+train_meses hasta
    fecha_fin (a diferencia de STR-007, que ancla hacia atrás desde
    end_date — aquí se ancla hacia adelante desde el inicio de los
    datos, porque el universo tiene un inicio común fijo, no una fecha
    de corte única). Cada ventana: {"window": int, "train_start":
    Timestamp, "test_start": Timestamp, "test_end": Timestamp}. La
    última ventana se recorta a `fecha_fin` si no completa los
    `test_meses`; si el tramo recortado tiene menos de 20 días hábiles,
    se descarta (ventana demasiado corta para medir Sharpe con
    sentido)."""

def run(data_dir: Path, run_dir: Path) -> dict:
    """Orquesta todo: carga precios (rango amplio; el rango común real
    lo determina el inner-join de `cargar_precios`), genera ventanas, y
    para cada ventana corre los 3 optimizadores (Markowitz, Monte
    Carlo, CVaR) más Equal Weight y Growth60 (60% equal-weight
    {SPY,EFA,EEM} + 40% equal-weight {TLT,IEF,LQD}) vía
    `backtest.rebalanceo_mensual`.

    CORRECCIÓN DE DISEÑO (encontrada al implementar la referencia, antes
    de correr nada): `rebalanceo_mensual` exige `ventana_meses` de
    historia ANTES de su propio `fecha_inicio` para poder resolver el
    primer rebalanceo — llamarla con `fecha_inicio=train_start` (como
    decía una versión anterior de este contrato) SIEMPRE falla, porque
    `train_start` es, por construcción, el borde inicial de los datos
    disponibles para la ventana 1 (y solo `paso_meses` de historia
    previa para las ventanas siguientes, nunca `ventana_meses`
    completos). La llamada correcta es
    `rebalanceo_mensual(precios, optimizador_fn, fecha_inicio=test_start,
    fecha_fin=test_end, ventana_meses=36, ...)`: así la función mira
    hacia atrás exactamente `[train_start, test_start)` para el primer
    rebalanceo de cada ventana, sin necesitar "sembrar" posiciones
    antes de test_start. La curva devuelta ya cubre únicamente
    `test_start..test_end` — sus retornos diarios SON directamente la
    serie OOS; no hace falta `dividir_train_oos` encima.

    Calcula Calmar OOS por ventana como `(retorno_pct anualizado a 12
    meses desde el retorno observado de la ventana) / max_dd_pct` (si
    max_dd_pct es 0, Calmar es None, no infinito). Promedia
    Calmar/Sharpe a través de las ventanas por candidato. DSR con
    `prl.stats.deflated_sharpe_ratio` sobre los retornos diarios OOS
    concatenados de todas las ventanas (reusa la MISMA serie ya
    calculada para las métricas por ventana — no vuelvas a correr
    `rebalanceo_mensual` una segunda vez solo para el DSR, es
    exactamente el mismo resultado y duplicarlo es puro desperdicio de
    cómputo), `n_trials=3` (solo los 3 optimizadores nuevos cuentan
    como intentos; Equal Weight/Growth60 no llevan DSR ni
    `cumple_criterio_exito`, son benchmarks fijos). Escribe
    `run_dir/resultados.json` con la forma exacta:
    `{"n_trials": 3, "ventanas": [{"window","train_start","test_start",
    "test_end"}, ...], "candidatos": {"markowitz": {...}, "monte_carlo":
    {...}, "cvar": {...}, "equal_weight": {...}, "growth60": {...}}}`,
    donde cada candidato trae `pesos_ultimo_rebalanceo` (dict activo→peso,
    recalculado sobre la ventana de retornos `[test_end_global - 36m,
    test_end_global)` de la ÚLTIMA ventana walk-forward — no es un
    valor que `rebalanceo_mensual` expone, se recalcula llamando de
    nuevo al mismo `optimizador_fn` con esa ventana exacta), 
    `metricas_ventanas` (lista de `{"window","cagr","max_dd_pct",
    "sharpe","calmar","n_observaciones"}`) y `metricas_promedio`
    (`{"cagr","max_dd_pct","sharpe","calmar"}`, promedio simple
    ignorando `None`); los 3 optimizadores además traen `"dsr"` (float
    o None) y `"cumple_criterio_exito"` (bool: Calmar promedio mayor
    que el de `equal_weight`, ≥65% de ventanas con Sharpe>0, y DSR>0.80
    — las 3 condiciones de PREREGISTRATION.md a la vez).

    `UNIVERSO` (los 65 tickers) y `MC_N_ESCENARIOS` (1000, usado dentro
    de la llamada a Monte Carlo) deben ser constantes de MÓDULO
    (atributos de nivel de módulo, no valores cerrados dentro de una
    función) para que un test pueda sobrescribirlas con
    `monkeypatch.setattr` — es la única forma de probar `run()` de
    principio a fin sin exigir los 65 tickers reales ni 1000 escenarios
    Monte Carlo por rebalanceo en cada corrida de pytest. `PESO_MAXIMO`
    (0.15) también debe ser constante de módulo por la misma razón
    (nota: con un universo de prueba más chico que 1/0.15≈6.67 activos,
    0.15 es infactible — cualquier test que reduzca el universo necesita
    al menos 7 activos, o monkeypatchear también `PESO_MAXIMO`).

    Determinista: misma entrada, mismo resultado exacto (semilla fija
    en la generación de escenarios Monte Carlo, mismo valor cada vez
    que se llama `run()` con los mismos datos de entrada)."""
```

## Qué NO implementar aquí

- No reimplementes `cagr`/`sharpe`/`sortino`/`calmar`/`max_drawdown`/
  `cvar_historico` de curva completa — ya existen en
  `prl.portfolio_architecture.baseline`, impórtalos.
- No reimplementes `bootstrap_bloques_retornos` — ya existe en
  `prl.growth_max.evaluation`, impórtalo (nota: esa versión consume el
  RNG en un loop por réplica, no vectorizado — si el volumen de
  escenarios resulta lento en la práctica, es una limitación de
  rendimiento a declarar en RESULTADOS.md, no una razón para escribir
  una segunda versión del bootstrap con RNG distinto).
- No reimplementes `deflated_sharpe_ratio` — usa `prl.stats`.
