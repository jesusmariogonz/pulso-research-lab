# EXP-010 — IMPLEMENTATION_SPEC (alcance H1/H2/H4, ver PREREGISTRATION.md)

Contrato para el ciclo DeepSeek-TDD (`python -m prl.implement <modulo>`,
registro `MODULOS` en `src/prl/implement.py`). Reglas transversales
(aplican a los 6 módulos):

* Imports permitidos: `pandas`, `numpy`, `scipy`, `math`, `json`,
  `pathlib`, `itertools`, `datetime`, `typing`, `dataclasses`, y
  cualquier módulo de `prl` ya existente (en particular
  `prl.stats`, `prl.portfolio_architecture.baseline`,
  `prl.reverse_winners.features`).
* Sin look-ahead: cualquier cálculo "a la fecha T" usa solo datos con
  fecha ≤ T (dividendos, precios, elegibilidad). Se prueba
  explícitamente en los tests de `features.py`.
* Sin fundamentales: ningún módulo puede requerir Payout Ratio, FCF,
  ROIC, ROE, Debt/Equity, Interest Coverage, margen operativo ni
  crecimiento de ingresos — está fuera de alcance (ver
  `PREREGISTRATION.md`). Si el contrato de abajo pareciera necesitarlo
  en algún caso borde, usa `nan`/excluir el símbolo y decláralo, no
  inventes un sustituto.
* Formato de "curva de equity" estándar en todo el experimento — un
  `DataFrame` con AL MENOS las columnas `date` (datetime, ascendente) y
  `equity` (float, valor total de la cartera ese día) — para que
  `prl.portfolio_architecture.baseline.{cagr,max_drawdown,
  volatilidad_anualizada,sharpe,sortino,calmar}` se puedan llamar
  directo sobre el resultado de cualquier módulo de este experimento,
  sin adaptarlo.
* Dividendos: `prl.data.dividends.cargar_dividendos(symbol)` devuelve
  un DataFrame `['ex_date', 'monto']` (vacío, no excepción, si el
  símbolo no tiene pagos). `ex_date` es la fecha de reinversión
  (aproximación declarada por la fecha de pago real — ver
  `src/prl/data/dividends.py`).

## Módulo 1: `reinversion` → `src/prl/dividend_compounding/reinversion.py`

```python
def simular_cartera(
    precios: pd.DataFrame,       # index=date, columns=symbols, valores=adj_close SIN usar (ver nota) — usar 'close' crudo
    pesos_por_rebalanceo: dict[pd.Timestamp, dict[str, float]],  # fecha de rebalanceo -> {symbol: peso 0-1, suma<=1}
    dividendos: dict[str, pd.DataFrame],  # symbol -> ['ex_date','monto'], igual formato que cargar_dividendos
    fecha_inicio: pd.Timestamp,
    fecha_fin: pd.Timestamp,
    modo_reinversion: str,        # "total" | "efectivo" | "condicional"
    capital_inicial: float = 100_000.0,
    friccion_por_lado: float = 0.0005,  # 0.05%, igual METHODOLOGY.md (comisión Y slippage se aplican juntos como 0.001 total — ver abajo)
    criterio_condicional: Callable[[str, pd.Timestamp], bool] | None = None,  # requerido si modo=="condicional": True = reinvertir ese dividendo de ese symbol en esa fecha
) -> pd.DataFrame:
    """Simula una cartera con holdings discretos (número de acciones,
    no pesos continuos) y reinversión de dividendos en efectivo.

    IMPORTANTE — usar precio SIN ajustar (`close`, no `adj_close`) para
    toda la mecánica de acciones/efectivo: `adj_close` YA resta el
    dividendo del precio retroactivamente, así que usarlo aquí
    duplicaría el efecto del dividendo (una vez en el precio ajustado,
    otra vez en el flujo de caja simulado). `adj_close` se usa SOLO en
    benchmarks/baselines que no simulan el mecanismo discreto (ver
    `baselines.py`).

    Mecánica día por día entre `fecha_inicio` y `fecha_fin`:
    1. En cada fecha de `pesos_por_rebalanceo` (ordenadas ascendente):
       liquida TODO el holding actual al precio `close` de esa fecha
       (resta `friccion_por_lado` sobre el valor vendido), suma el
       efectivo acumulado disponible (ver modo "efectivo"), y compra
       el nuevo target (resta `friccion_por_lado` sobre el valor
       comprado) — fracciones de acción permitidas (no hay lote
       mínimo). Si un símbolo del target no tiene precio disponible
       esa fecha, se excluye y se re-normalizan los pesos restantes
       del target (no se inventa un precio).
    2. En cada fecha donde algún symbol HOLDED (actualmente en cartera)
       tiene una fila en `dividendos[symbol]` con `ex_date` == esa
       fecha: calcula `efectivo_recibido = acciones_holded * monto`.
       Según `modo_reinversion`:
       - `"total"`: compra inmediatamente más acciones del MISMO
         symbol al precio `close` de esa fecha (sin fricción — un DRIP
         real típicamente no cobra comisión; se declara como
         simplificación, no se oculta).
       - `"efectivo"`: se acumula en una cuenta de efectivo de la
         cartera (sin interés — limitación declarada), que se suma al
         `equity` total y se reinvierte recién en el siguiente
         rebalanceo (junto con el producto de la liquidación).
       - `"condicional"`: llama `criterio_condicional(symbol, fecha)`;
         si `True`, igual que `"total"`; si `False`, igual que
         `"efectivo"` para ESE pago puntual.
    3. `equity` de cada fecha = valor de mercado de las acciones
       holded (al `close` de esa fecha) + efectivo acumulado. Días sin
       rebalanceo ni dividendo: `equity` cambia solo por el precio de
       mercado de lo ya holded.

    Devuelve un DataFrame con columnas:
    `date`, `equity`, `efectivo`, `valor_posiciones`,
    `dividendos_recibidos_dia` (suma en efectivo ese día, 0 si ninguno),
    `n_holdings` (símbolos con >0 acciones ese día).

    Casos borde (deben tener test): `pesos_por_rebalanceo` vacío (cartera
    queda 100% efectivo, `equity` constante en `capital_inicial`);
    `modo_reinversion` no reconocido (`ValueError`); `criterio_condicional`
    ausente con `modo=="condicional"` (`ValueError`); un symbol en
    `dividendos` que nunca aparece holded (se ignora, no es error);
    precio faltante para un symbol holded en una fecha intermedia (usa
    el último precio disponible — forward-fill, documentado, NO se cae).
    """
```

## Módulo 2: `features` → `src/prl/dividend_compounding/features.py`

```python
def pagos_anuales(dividendos: pd.DataFrame, hasta: pd.Timestamp) -> pd.Series:
    """Suma de `monto` por año calendario, SOLO pagos con `ex_date <= hasta`
    (sin look-ahead). Index = año (int), ascendente. Serie vacía si no
    hay pagos elegibles."""

def dividend_growth_rate(dividendos: pd.DataFrame, fecha_corte: pd.Timestamp, anios: int) -> float:
    """CAGR del dividendo anual total entre el año `fin = fecha_corte.year - 1`
    (el último año calendario COMPLETO antes de fecha_corte — nunca el
    año en curso, que estaría incompleto y sesgaría a la baja) y el
    año `inicio = fin - anios` (ej. `anios=1` compara `fin` contra el
    año inmediatamente anterior — una tasa interanual de 1 año;
    `anios=5` compara `fin` contra 5 años antes). CAGR =
    `(pago[fin] / pago[inicio]) ** (1 / anios) - 1`. `nan` si no hay
    registro de pago en `inicio` o en `fin`, o si `pago[inicio] <= 0`."""

def anios_consecutivos_incremento(dividendos: pd.DataFrame, fecha_corte: pd.Timestamp) -> int:
    """Cuenta hacia atrás, en años calendario completos antes de
    fecha_corte, cuántos años consecutivos el pago anual total fue
    estrictamente mayor que el del año anterior. 0 si el año
    inmediatamente anterior ya no incrementó o no hay datos."""

def recorte_o_suspension(dividendos: pd.DataFrame, fecha_corte: pd.Timestamp, umbral: float = 0.20) -> bool:
    """True si el pago anual del último año calendario completo antes
    de fecha_corte cayó más de `umbral` (fracción, 0.20=20%) respecto
    al año anterior, o si no hubo ningún pago ese año habiendo pagado
    el anterior (suspensión total). False en cualquier otro caso,
    incluyendo si no hay suficiente historia."""

def dividend_yield_historico(dividendos: pd.DataFrame, precio_en_fecha: float, fecha_corte: pd.Timestamp) -> float:
    """Suma de pagos en los 365 días antes de fecha_corte (trailing
    12m, no el año calendario) dividida por `precio_en_fecha`. `nan`
    si `precio_en_fecha` <= 0 o no es finito."""

def pagador_elegible(dividendos: pd.DataFrame, fecha_corte: pd.Timestamp, min_anios: int = 5) -> bool:
    """True si hay al menos un pago registrado en CADA uno de los
    `min_anios` años calendario completos inmediatamente anteriores a
    fecha_corte (sin exigir incremento, solo que haya pagado) — este es
    el filtro de "pagador consistente" que decide qué símbolos pueden
    participar en una fecha de rebalanceo dada. Nunca mira pagos con
    `ex_date >= fecha_corte` (sin look-ahead): un símbolo que salió a
    bolsa o empezó a pagar dividendo hace menos de `min_anios` años NO
    es elegible en esa fecha, aunque SÍ lo sea más adelante — mismo
    principio que el filtro de ≥252 sesiones de EXP-005."""
```

Reusa literal, vía import, de `prl.reverse_winners.features`: `momentum`,
`distancia_sma`, `rsi`, `volatilidad_realizada`, `drawdown_previo`,
`fuerza_relativa` — no se reimplementan (todas devuelven `pd.Series`
alineadas al índice de `precio`; para un valor puntual en `fecha_corte`
usar `.asof(fecha_corte)`, que tolera que `fecha_corte` no sea
exactamente un día de trading).

```python
def calcular_features_dividendo_simbolo(
    dividendos: pd.DataFrame, precio_symbol: pd.Series, fecha_corte: pd.Timestamp, precio_spy: pd.Series,
) -> dict:
    """Combina las funciones de arriba en un dict con, AL MENOS, estas
    claves exactas: `"dividend_growth_rate_5y"` (=
    `dividend_growth_rate(dividendos, fecha_corte, anios=5)`),
    `"anios_consecutivos_incremento"`, `"pagador_elegible"` (bool,
    `min_anios=5`), `"dividend_yield_historico"` (usando
    `precio_symbol.asof(fecha_corte)`), `"recorte_o_suspension"` (bool),
    `"momentum_60"` (= `momentum(precio_symbol, 60).asof(fecha_corte)`),
    `"fuerza_relativa_60"` (= `fuerza_relativa(precio_symbol, precio_spy, 60).asof(fecha_corte)`)."""
```

## Módulo 3: `grid` → `src/prl/dividend_compounding/grid.py`

```python
def construir_grilla() -> list[dict]:
    """Grilla CERRADA y enumerada (no exploración libre): producto
    cartesiano de
      criterio_seleccion in ("dividend_growth", "yield_naive")   # H1
      x filtro_momentum in (True, False)                          # H4
      x frecuencia_rebalanceo in ("M", "Q", "S", "A")              # DIV-06
      x modo_reinversion in ("total", "efectivo", "condicional")  # H2/DIV-04
    = 2*2*4*3 = 48 variantes. Cada variante es un dict con esas 4
    claves más un `id` determinístico (ej. "dg_mom_M_total").
    Tamaño fijo, se verifica con un test (`len(construir_grilla()) == 48`)."""

def seleccionar_cartera(
    fecha: pd.Timestamp,
    universo: list[str],
    dividendos: dict[str, pd.DataFrame],
    precios: pd.DataFrame,
    variante: dict,
    n_holdings: int = 20,
    peso_maximo: float = 0.10,
) -> dict[str, float]:
    """Aplica `pagador_elegible` (min_anios=5) a `universo` en `fecha`
    (sin look-ahead); de los elegibles, rankea por
    `dividend_growth_rate(..., anios=5)` descendente si
    `variante["criterio_seleccion"]=="dividend_growth"`, o por
    `dividend_yield_historico` descendente si `=="yield_naive"`. Si
    `variante["filtro_momentum"]` es True, excluye del ranking a
    cualquier símbolo con `momentum(precio, 60) <= 0` en `fecha` ANTES
    de tomar el top N (no después). Toma el Top `n_holdings`, pesos
    iguales (`1/n_holdings` cada uno, o menos holdings si el universo
    elegible tiene menos de `n_holdings` nombres ese día — nunca
    inventa nombres). Excluye cualquier símbolo con `recorte_o_
    suspension(...) == True` en `fecha` del ranking, en ambos
    criterios (no se selecciona una empresa que recortó su dividendo
    en el último año completo, independientemente del criterio de
    selección — regla transversal). Devuelve `{}` si no hay ningún
    elegible (caso borde con test)."""

def fechas_rebalanceo(fecha_inicio: pd.Timestamp, fecha_fin: pd.Timestamp, frecuencia: str) -> list[pd.Timestamp]:
    """Fechas de rebalanceo según `frecuencia` ("M"=mensual,
    "Q"=trimestral, "S"=semestral, "A"=anual), último día hábil del
    periodo correspondiente dentro de [fecha_inicio, fecha_fin]."""
```

## Módulo 4: `baselines` → `src/prl/dividend_compounding/baselines.py`

```python
def curva_buy_and_hold_universo(
    universo_elegible_inicial: list[str], precios: pd.DataFrame,
    fecha_inicio: pd.Timestamp, fecha_fin: pd.Timestamp, capital_inicial: float = 100_000.0,
) -> pd.DataFrame:
    """Compra equal-weight de `universo_elegible_inicial` en
    `fecha_inicio` usando `adj_close` (retorno total correcto, SIN
    simular reinversión discreta — es un baseline de referencia, no
    una variante de la grilla), mantiene sin rebalancear. Devuelve
    curva `date`/`equity`."""

def curva_high_yield_naive(
    universo: list[str], dividendos: dict[str, pd.DataFrame], precios: pd.DataFrame,
    fecha_inicio: pd.Timestamp, fecha_fin: pd.Timestamp, n_holdings: int = 20, capital_inicial: float = 100_000.0,
) -> pd.DataFrame:
    """Rebalanceo MENSUAL fijo, Top `n_holdings` por
    `dividend_yield_historico` (sin crecimiento, sin momentum, sin
    excluir recortes) — EXACTAMENTE lo que el programa original dice
    que NO se debe asumir que funciona, como referencia de contraste
    honesta, no como variante a optimizar. Usa `reinversion.simular_
    cartera` con `modo_reinversion="total"` para que sea comparable en
    mecánica con las variantes de la grilla."""

def curva_benchmark_adj_close(adj_close: pd.Series, fecha_inicio: pd.Timestamp, fecha_fin: pd.Timestamp, capital_inicial: float = 100_000.0) -> pd.DataFrame:
    """VIG/SCHD/DGRO/SPY/VOO: compra-y-mantén usando `adj_close` (ya
    incorpora el ajuste por dividendo del propio ETF — retorno total
    correcto sin necesidad del motor de reinversión discreta, que es
    para acciones individuales). Recibe la serie `adj_close` YA
    CARGADA por el llamador (el orquestador lee `data/raw/<symbol>.
    parquet`; este módulo es puro, no toca el disco — mismo principio
    que `reinversion.simular_cartera`, que tampoco lee archivos).
    `nan` en las fechas de `[fecha_inicio, fecha_fin]` anteriores al
    primer índice real de `adj_close` (ej. DGRO desde 2014-06) — no se
    extrapola ni se rellena historia que no existe."""
```

## Módulo 5: `evaluation` → `src/prl/dividend_compounding/evaluation.py`

```python
def metricas_curva(curva: pd.DataFrame) -> dict:
    """CAGR, Max Drawdown, Sharpe, Sortino, Calmar, volatilidad anualizada
    — llama directo a `prl.portfolio_architecture.baseline` sobre
    `curva` (que ya trae `date`/`equity`), no reimplementa fórmulas."""

def ingreso_por_dividendos(curva: pd.DataFrame) -> dict:
    """A partir de la columna `dividendos_recibidos_dia` de la curva
    (la que produce `reinversion.simular_cartera`): ingreso anual total
    por año calendario, ingreso mensual promedio equivalente, tasa de
    crecimiento del ingreso anual (CAGR del ingreso, mismo criterio de
    años calendario completos que `dividend_growth_rate`)."""

def yield_on_cost_vs_rendimiento_real(curva: pd.DataFrame, capital_inicial: float) -> dict:
    """Distingue EXPLÍCITAMENTE (son dos cifras separadas en el dict,
    nunca combinadas): `yield_on_cost` = ingreso por dividendos del
    último año calendario completo / `capital_inicial` (el costo
    ORIGINAL, nunca el valor de mercado actual); `yield_actual` =
    mismo ingreso / `curva['equity'].iloc[-1]` (sobre el valor de
    mercado HOY). Documentado en el docstring que confundir ambos es
    el error que el programa original pide evitar explícitamente."""

def dsr_variante(retornos_variante: pd.Series, n_variantes_grilla: int) -> float:
    """`prl.stats.deflated_sharpe_ratio(retornos_variante, n_trials=n_variantes_grilla)`
    — no reimplementa la fórmula."""

def bootstrap_comparacion(retornos_variante: pd.Series, retornos_benchmark: pd.Series, tamano_bloque: int = 20, n_replicas: int = 1000, seed: int = 0) -> dict:
    """Usa `prl.stats.bootstrap_bloques` sobre un DataFrame de 2
    columnas [variante, benchmark] alineadas por fecha; devuelve
    `{"fraccion_replicas_a_favor": float}` = fracción de réplicas
    donde la media de la columna variante > la media de la columna
    benchmark."""

def placebo_variante(retornos_pool: pd.Series, n_senales: int, valor_real: float, n_placebos: int = 1000, seed: int = 0) -> dict:
    """Usa `prl.stats.placebo_aleatorio` + `percentil_real_vs_placebo` —
    no reimplementa."""
```

## Módulo 6: `exp010` (orquestador) → `src/prl/dividend_compounding/exp010.py`

```python
def cobertura_real_dividendos(dividendos: dict[str, pd.DataFrame], universo: list[str]) -> dict:
    """Antes de fijar ningún split de fechas: cuenta, por año desde
    2010, qué fracción de `universo` ya tiene >=5 años de historia de
    dividendos (pagador_elegible). Devuelve el dict de cobertura por
    año — el orquestador usa este número REAL (no un periodo fijado de
    antemano) para decidir discovery/validation/locked-test, igual
    principio que EXP-005 con el S&P 1500, y lo documenta en una
    actualización de PREREGISTRATION.md ANTES de llamar a `run()`."""

def run(
    universo: list[str],
    precios: pd.DataFrame,                      # index=date, columns=symbols, columna 'close' por symbol (sin ajustar)
    dividendos: dict[str, pd.DataFrame],         # symbol -> ['ex_date','monto']
    benchmarks_adj_close: dict[str, pd.Series],  # "SPY"/"VOO"/"VIG"/"SCHD"/"DGRO" -> adj_close
    fecha_inicio: pd.Timestamp,
    fecha_discovery_fin: pd.Timestamp,
    fecha_validation_fin: pd.Timestamp,
    fecha_fin: pd.Timestamp,
    n_holdings: int = 20,
    friccion_por_lado: float = 0.0005,
    capital_inicial: float = 100_000.0,
    seed: int = 0,
    run_dir: Path | None = None,
) -> dict:
    """Orquestador PURO — recibe todos los datos ya cargados por el
    llamador (igual principio que `reinversion.simular_cartera` y
    `baselines.curva_benchmark_adj_close`: este módulo no toca el
    disco salvo para escribir `results.json` en `run_dir`, que es el
    único efecto secundario permitido). La carga real desde
    `data/universes/sp1500_short_pressure.txt`,
    `data/raw/<symbol>.parquet` (columnas `close`/`adj_close`) y
    `prl.data.dividends.cargar_dividendos` vive en un `main()`/CLI
    separado en el mismo archivo, que arma estos argumentos y llama a
    `run()` — así `run()` se puede probar con datos sintéticos
    pequeños sin red ni archivos reales, mismo patrón que el resto del
    laboratorio. Si `run_dir` es `None`, usa
    `runs/EXP-010-dividend-compounding-engine/<timestamp UTC>/` (nunca
    sobrescribe una corrida anterior). Corre las 48
    variantes de `grid.construir_grilla()` vía `reinversion.simular_
    cartera` + `grid.seleccionar_cartera` en cada fecha de `grid.
    fechas_rebalanceo` dentro de [fecha_inicio, fecha_discovery_fin]
    (ventana de discovery — aquí NO se elige el ganador, solo se
    descarta cualquier variante con <5 señales de rebalanceo
    independientes). Sobre las que sobreviven, corre
    [fecha_discovery_fin, fecha_validation_fin] (validation) y elige
    la variante ganadora por Calmar. Corre la variante ganadora UNA
    SOLA VEZ sobre [fecha_validation_fin, fecha_fin] (locked test,
    nunca antes). Calcula métricas + DSR (n_trials=48) + bootstrap +
    placebo de la variante ganadora en el locked test contra los 2
    baselines + 5 benchmarks (VIG/SCHD/DGRO/SPY/VOO). Aplica los
    criterios de éxito de `PREREGISTRATION.md` (sección "Criterios de
    éxito") y asigna la etiqueta final. Devuelve (y guarda tal cual en
    `results.json`) un dict con, AL MENOS, estas claves exactas:
    `"variantes_discovery"` (lista de las variantes que sobrevivieron
    discovery, cada una con su `id` y sus métricas — longitud <= 48),
    `"variante_ganadora"` (el dict de la variante elegida en
    validation, el mismo formato que devuelve `grid.construir_grilla`),
    `"metricas_locked_test"` (dict: métricas de la variante ganadora en
    el locked test, más las de los 2 baselines y los 5 benchmarks, para
    poder comparar todo en una sola tabla), `"dsr"`, `"bootstrap"`,
    `"placebo"` (resultados de `evaluation` sobre la variante ganadora
    en locked test), `"etiqueta"` (`"VALIDATED"`/`"REJECTED"`/
    `"INCONCLUSIVE"`), `"cobertura_real"` (el dict de
    `cobertura_real_dividendos`). Escribe este mismo dict, como JSON,
    en `<run_dir>/results.json` (creando `run_dir` si no existe); si
    `run_dir` es `None`, usa
    `runs/EXP-010-dividend-compounding-engine/<timestamp UTC>/`. Nunca
    sobrescribe un `results.json` de una corrida anterior — cada
    corrida con su propio `run_dir`/timestamp."""
```

## Orden de implementación (cada uno depende del anterior)

`reinversion` → `features` → `grid` (depende de `features` y
`reinversion`) → `baselines` (depende de `reinversion`) →
`evaluation` (depende de `prl.stats`, no de los anteriores) →
`exp010` (depende de todos).
