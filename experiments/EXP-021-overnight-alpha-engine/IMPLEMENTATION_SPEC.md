# EXP-021 — Contrato de implementación (lo que debe cumplir el código)

Mismo criterio que `EXP-011/IMPLEMENTATION_SPEC.md` y
`EXP-013/IMPLEMENTATION_SPEC.md`: fija el "cómo" concreto que
`PREREGISTRATION.md` deja abierto (fórmulas exactas, convención de
ejecución, selección de ganador) — no modifica ninguna hipótesis,
grilla, split ni umbral de éxito del pre-registro, ya `LOCKED`.
`rolling(..., min_periods=ventana)` / `.ewm(..., min_periods=ventana)`
en todo lo que requiera historia completa: antes de eso, `NaN`, nunca
un valor con menos datos de los que pide el parámetro.

**Regla no negociable de esta sesión** (ver advertencia de
TESTS_PASAN/EXP-011/EXP-017 en las instrucciones del laboratorio):
`prl.overnight_alpha.evaluation` debe importar y usar literalmente
`prl.stats.deflated_sharpe_ratio`, `prl.stats.bootstrap_bloques`,
`prl.stats.placebo_aleatorio`, `prl.stats.percentil_real_vs_placebo`
(nunca reimplementar la fórmula). Un test de ese módulo debe hacer
`monkeypatch` de cada una de las 4 funciones y verificar que se invoca
la función real con los argumentos esperados, no solo que el número
final "parezca" correcto.

## Decisiones de diseño fijadas aquí

1. **Ajuste por splits/dividendos**: `ajustar_ohlc(df)` — idéntica a
   `prl.reverse_winners.exp005.ajustar_ohlc` /
   `prl.short_pressure.exp004.ajustar_ohlc` (factor `adj_close /
   close`, `NaN` forzado donde `close` es `0`/`NaN`, aplicado a
   `open`/`high`/`low`/`close`→`adj_close`). Imprescindible aquí: sin
   esto, un split real produciría un "retorno overnight" de cientos de
   % en la fecha del split — no es un caso hipotético, es el motivo
   por el que EXP-004/005 ya lo hacen.
2. **Retorno overnight** (el que pide el pre-registro): `apertura(t) /
   cierre(t-1) − 1`, ambos YA ajustados por split/dividendo. Primer
   dato de la serie → `NaN` (no hay `cierre(t-1)`).
3. **Retorno intradía**: `cierre(t) / apertura(t) − 1`, ambos
   ajustados. `NaN` si `apertura(t)` es `0`/`NaN`.
4. **Retorno cierre-a-cierre** (para el benchmark de momentum
   tradicional): `cierre.pct_change()`, ajustado.
5. **Señal de momentum overnight** (4 ventanas de la grilla): suma
   rolling de `retorno_overnight` de los últimos `ventana` días
   (`5/20/60/126`), **incluyendo el día actual** —
   `retorno_overnight.rolling(ventana, min_periods=ventana).sum()`.
   Esto es válido sin look-ahead: `retorno_overnight(t) = apertura(t)/
   cierre(t-1)-1` ya es conocido al cierre del día `t` (el mercado ya
   abrió y cerró ese día), así que la señal calculada con datos hasta
   el cierre de `t` puede usarse para decidir la posición que se abre
   EN el cierre de `t` y se liquida en la apertura de `t+1`.
6. **Señal de momentum tradicional** (benchmark, no es dimensión de la
   grilla): misma fórmula de SUMA rolling, aplicada a
   `retorno_cierre_a_cierre` en vez de `retorno_overnight` — **a
   propósito la misma forma funcional**, para que la única diferencia
   entre la señal tradicional y la señal overnight sea QUÉ tramo de
   retorno se suma (el día completo vs. solo el tramo overnight), no
   la forma de la fórmula. No se usa `cierre/cierre.shift(ventana)-1`
   (la definición de momentum más común en la literatura) porque eso
   mezclaría dos diferencias a la vez (tramo Y fórmula) — decisión
   declarada aquí porque el pre-registro deja abierto "reusar
   EXP-002/005 o construir un equivalente simple": se construye el
   equivalente simple, declarado.
7. **EMA de tendencia**: `ema(precio, ventana) = precio.ewm(span=
   ventana, adjust=False, min_periods=ventana).mean()`. Fijo en
   `ventana=50` para el filtro SPY (no es parámetro de grilla — el
   pre-registro dice "EMA50" explícitamente).
8. **Filtro de tendencia SPY**: `filtro_tendencia_spy(spy_cierre_
   ajustado) = spy_cierre_ajustado > ema(spy_cierre_ajustado, 50)`
   (comparación estricta — el empate exacto cuenta como "no en
   tendencia alcista", mismo criterio de borde estricto que
   `rate_regime.clasificar_direccion`). `NaN`/`pd.NA` antes de
   completar la ventana (no hay EMA definida) — la variante que use
   el filtro trata esos días como "sin señal de tendencia confirmada",
   ver punto 11.
9. **Elegibilidad / "universo líquido"**: se reutiliza EXACTAMENTE el
   mismo criterio que EXP-004 usa para este universo (confirmado
   leyendo `experiments/EXP-004-short-pressure-reversal/
   IMPLEMENTATION_SPEC.md`, paso 5 del `run()`: "un símbolo es
   elegible esa fecha si tiene `>= min_historia` filas de precio
   original con índice `<= fecha`") — EXP-004 **no** aplica ningún
   filtro adicional de precio mínimo ni de volumen en dólares; su
   único filtro de "liquidez" es historia mínima. Se declara aquí
   explícitamente para no inventar un filtro nuevo que el pre-registro
   no pidió: `elegible(cierre_ajustado, min_historia=252) =
   (cierre_ajustado.notna().cumsum() >= min_historia) &
   cierre_ajustado.notna()` (debe haber cotizado hoy Y tener ya
   `min_historia` filas de precio propias, contigüidad no exigida).
10. **Calendario maestro**: el índice de fechas de `SPY` (el universo
    completo de NYSE/NASDAQ comparte feriados con SPY casi
    exactamente; mismo criterio de "benchmark define el calendario"
    que EXP-005), recortado a `[discovery_start, locked_end]` del
    `PREREGISTRATION.md` (`2019-01-02` → `2026-12-23`). Cada símbolo
    se reindexa a este calendario (días sin dato propio ese símbolo →
    `NaN`, nunca se inventa un precio).
11. **Selección por decil dentro del universo elegible, por día**:
    `n = max(1, round(len(elegibles_con_señal) * 0.10))` si
    `len(elegibles_con_señal) > 0`, si no `0`. `top = nlargest(n)` de
    la señal entre elegibles con señal no-`NaN`; `bottom =
    nsmallest(n)` — empates resueltos por el orden de `nlargest`/
    `nsmallest` de pandas (determinista dado el orden fijo de columnas
    del panel, ver orquestador).
12. **Aplicación de una variante en una fecha** (`grid.aplicar_
    variante`): si `variant["filtro_spy"]` es `True` **y** el filtro
    de tendencia SPY esa fecha es `False` o `NaN` (ventana de EMA50
    sin completar) → **sin posiciones esa noche** (`long`/`short`
    vacíos, "noche en efectivo" — se declara así, no se inventa una
    posición). Si no: `top, bottom = seleccionar_decil(...)`;
    `long = top` siempre; `short = bottom` si `variant["direccion"]
    == "long_short"`, si no vacío.
13. **Retorno neto de una variante en una noche** (`portfolio.
    retorno_variante_noche`): con `retorno_fwd` = el
    `retorno_overnight` del día SIGUIENTE (`t+1`, ya que la posición
    se decide con la señal del cierre de `t` y se liquida en la
    apertura de `t+1`):
    * `media_long = retorno_fwd.loc[long].dropna().mean()` si `long`
      no vacío, si no `0.0` (sin posición larga esa noche, no `NaN`).
    * `media_short` análogo sobre `short`.
    * `peso_long = 0.5` y `peso_short = 0.5` si `direccion ==
      "long_short"`; si `direccion == "long_only"`, `peso_long = 1.0`
      y `peso_short = 0.0` (y `short` siempre vacío por el punto 12,
      así que `media_short` nunca se usa en ese caso, pero la función
      no asume eso — calcula igual, con peso 0).
    * `bruto = peso_long * media_long - peso_short * media_short` (el
      signo negativo en el short: ganar cuando `media_short` es
      negativa).
    * `exposicion_efectiva = (peso_long if len(long) > 0 else 0.0) +
      (peso_short if len(short) > 0 else 0.0)` — `0.0` en una noche en
      efectivo (ambas listas vacías).
    * `costo = 2 * costo_por_lado * exposicion_efectiva`
      (`costo_por_lado = 0.001`, `METHODOLOGY.md` — el `2` es por
      entrar en el cierre Y salir en la apertura, cada lado de ese
      viaje redondo paga comisión+slippage una vez).
    * `neto = bruto - costo`.
14. **Grilla cerrada de 16 variantes** (enumerada, fija):
    `ventana ∈ {5, 20, 60, 126}` (4) × `filtro_spy ∈ {True, False}`
    (2) × `direccion ∈ {"long_only", "long_short"}` (2) = **16**.
    `variant_id = f"w{ventana}_spy{int(filtro_spy)}_{direccion}"`.
15. **Selección de la variante ganadora** (el pre-registro no lo
    especifica — se fija aquí, mismo criterio que EXP-011/013): entre
    las 16, corre cada una en discovery+validation (nunca locked-test)
    y elige la de mayor **Sharpe anualizado** (`media(neto)/std(neto,
    ddof=1) * sqrt(252)`, `NaN` tratado como `-inf` — nunca gana una
    variante sin Sharpe definido, mismo criterio que EXP-011/013) del
    retorno neto en el tramo **validation únicamente** (discovery se
    usa solo para calentar las ventanas rolling más largas, 126
    sesiones, antes del inicio de validation — nunca para elegir).
    Empate exacto → primer `variant_id` en orden alfabético.
16. **Baseline SPY buy & hold**: `spy_cierre_ajustado.pct_change()`
    sobre el calendario maestro, SIN costos (buy & hold, no se
    rebalancea) — benchmark pasivo estándar del laboratorio.
17. **Baseline cash**: `0.0` cada día del calendario maestro — sin
    costos, sin riesgo, el piso trivial.
18. **Baseline momentum tradicional**: misma mecánica de selección
    (elegibilidad, decil, filtro SPY, dirección) que la variante
    GANADORA, pero con la señal de `momentum_tradicional` (punto 6) en
    vez de `momentum_overnight`, usando la MISMA `ventana` de la
    variante ganadora — mismo horizonte de tenencia (overnight,
    cierre→apertura) que la variante ganadora, para que la única
    diferencia sea la señal. Mismos costos.
19. **Baseline intradía equivalente**: usa la MISMA tabla de señal
    (`momentum_overnight`, misma `ventana`/`filtro_spy`/`direccion` de
    la variante ganadora) y la MISMA selección por día `t` que la
    variante ganadora — pero en vez de liquidar en la apertura de
    `t+1` (retorno overnight), la posición se abre en la apertura de
    `t+1` y se liquida en el cierre de `t+1` (retorno intradía de
    `t+1`, `retorno_intradia.shift(-1)` respecto a la fecha de la
    señal `t`). Aísla "¿la ventaja viene de operar de noche o de
    operar con esta señal en cualquier horario?" — mismos costos
    (2 lados, mismo `costo_por_lado`).
20. **DSR**: `n_trials = 16` (tamaño real de la grilla) para el
    veredicto de la variante ganadora, sobre su retorno neto en
    locked-test.
21. **Bootstrap de bloques**: `prl.stats.bootstrap_bloques` sobre el
    retorno neto de la ganadora en locked-test, `tamano_bloque = 10`
    (≈2 semanas de trading, mismo orden de magnitud que el resto del
    laboratorio para autocorrelación de corto plazo), `n_replicas =
    10000`, `seed = 0`. "Supera a un benchmark" (SPY/momentum
    tradicional) en el bootstrap = fracción de réplicas donde la MEDIA
    del retorno neto de la ganadora `>` la media del retorno
    correspondiente de ese benchmark en la MISMA réplica (misma fila
    de bloques, comparación pareada — construir un `DataFrame` de 2
    columnas `[neto_ganador, neto_benchmark]` y pasarlo junto a
    `bootstrap_bloques`, que preserva la relación fila a fila entre
    columnas, exactamente para esto).
22. **Placebo**: pool = `retorno_overnight` del día siguiente de TODOS
    los símbolos elegibles en locked-test (sin estructura de selección
    — cualquier nombre elegible cualquier noche), aplanado a 1D.
    `n_senales = ` número total de nombre-noches seleccionados por la
    ganadora en locked-test (`sum(len(long)+len(short))` sobre todas
    las fechas de locked-test). `prl.stats.placebo_aleatorio(pool,
    n_senales, n_placebos=1000, seed=0)` → cada réplica es la media de
    `n_senales` retornos overnight elegidos al azar sin estructura.
    `potencia_confirmada = std(placebos) > 1e-8` (mismo criterio que
    EXP-005). `percentil = prl.stats.percentil_real_vs_placebo(media(
    retorno neto SIN costos de la ganadora en locked-test), placebos)`
    — se compara el retorno BRUTO medio por nombre-noche (no el neto
    de portafolio con costos) porque el pool placebo tampoco tiene
    costos — comparación de señal pura, costos se evalúan aparte en
    `metricas_locked`. `placebo_distingue = (percentil >= 0.95) if
    potencia_confirmada else None`.
23. **Criterios de éxito** (del pre-registro, aplicados aquí sobre
    locked-test): `VALIDATED` si CAGR neto de la ganadora `>` CAGR de
    SPY buy&hold **y** `>` CAGR del benchmark momentum tradicional
    **y** `dsr > 0.95` **y** `placebo_distingue is True`. `REJECTED`
    si `dsr < 0.5` **o** `dsr` es `NaN` **o** no supera a alguno de los
    2 benchmarks en CAGR **o** `placebo_distingue is False`.
    `INCONCLUSIVE` en cualquier otro caso (incluye
    `placebo_distingue is None`, potencia insuficiente).

## `prl.overnight_alpha.features`

Tests en `tests/overnight_alpha/test_overnight_alpha_features.py`.
Solo `pandas`, `numpy`, `typing`. Funciones puras (sin red, sin
archivos). Reglas transversales: sin look-ahead
(`rolling(min_periods=ventana)`/`ewm(min_periods=ventana)` en todo),
`NaN` ante división entre cero o historia insuficiente, nunca `0`.

* `ajustar_ohlc(df: pd.DataFrame) -> pd.DataFrame` — ver decisión 1.
* `retorno_overnight(apertura: pd.Series, cierre: pd.Series) -> pd.Series` — decisión 2.
* `retorno_intradia(apertura: pd.Series, cierre: pd.Series) -> pd.Series` — decisión 3.
* `retorno_cierre_a_cierre(cierre: pd.Series) -> pd.Series` — decisión 4.
* `momentum_overnight(retorno_overnight: pd.Series, ventana: int) -> pd.Series` — decisión 5.
* `momentum_tradicional(retorno_cierre_a_cierre: pd.Series, ventana: int) -> pd.Series` — decisión 6.
* `ema(precio: pd.Series, ventana: int) -> pd.Series` — decisión 7.
* `filtro_tendencia_spy(spy_cierre: pd.Series, ventana: int = 50) -> pd.Series` — `bool` (dtype `"boolean"` nullable: `pd.NA` antes de completar la ventana, nunca `False` por defecto) — decisión 8.
* `elegible(cierre: pd.Series, min_historia: int = 252) -> pd.Series` — `bool` — decisión 9.

### Casos de prueba obligatorios

1. `ajustar_ohlc`: split sintético (factor 2x en una fecha), verificar
   que `open`/`high`/`low`/`close` quedan todos ajustados por el mismo
   factor que `adj_close/close` esa fila; `close==0` → `NaN` en las 4
   columnas esa fila.
2. `retorno_overnight`: 4-5 precios sintéticos, verificar a mano;
   primera fila `NaN`.
3. `retorno_intradia`: ídem; `apertura==0` → `NaN`.
4. `retorno_cierre_a_cierre`: igual que `pct_change()` estándar.
5. `momentum_overnight`: serie sintética de retornos overnight
   conocidos, ventana 3 y 5, verificar la suma rolling a mano; `NaN`
   antes de completar la ventana.
6. `momentum_tradicional`: igual pero sobre retornos cierre-a-cierre.
7. `ema`: serie sintética con valor conocido, verificar 2-3 puntos a
   mano con la fórmula de `ewm(adjust=False)`; `NaN` antes de
   `min_periods`.
8. `filtro_tendencia_spy`: precio por encima de su EMA50 (`True`),
   por debajo (`False`), exactamente igual (`False` — borde estricto);
   `pd.NA` antes de completar la ventana de 50.
9. `elegible`: símbolo con exactamente `min_historia` filas (elegible
   desde esa fila en adelante, no antes); hueco de NO cotización en
   medio de la historia (el conteo acumulado sigue avanzando solo en
   días con dato — verificar que un día sin dato ese símbolo no cuenta
   y tampoco es elegible ese día); `min_historia=1` caso trivial.

## `prl.overnight_alpha.grid`

Tests en `tests/overnight_alpha/test_overnight_alpha_grid.py`. Solo
`itertools`, `pandas`, `numpy`, `typing`.

* Constantes `VENTANAS = (5, 20, 60, 126)`, `FILTRO_SPY = (True,
  False)`, `DIRECCION = ("long_only", "long_short")`.
* `build_grid() -> list[dict]` — decisión 14. 16 elementos, cada uno
  `{"variant_id": str, "ventana": int, "filtro_spy": bool,
  "direccion": str}`. Todos los `variant_id` únicos.
* `seleccionar_decil(senal_del_dia: pd.Series, elegibles: pd.Series) -> tuple[pd.Index, pd.Index]`
  — decisión 11. `senal_del_dia` y `elegibles` comparten índice
  (símbolos). Si no hay elegibles con señal no-`NaN`: `(Index([]),
  Index([]))`.
* `aplicar_variante(variant: dict, senal_del_dia: pd.Series, elegibles: pd.Series, filtro_tendencia_hoy: bool | None) -> dict`
  — decisión 12. Devuelve `{"long": pd.Index, "short": pd.Index}`.
  `filtro_tendencia_hoy=None` (equivalente a `pd.NA`/ventana EMA sin
  completar) se trata igual que `False` cuando `variant["filtro_spy"]`
  es `True`.

### Casos de prueba obligatorios

1. Tamaño exacto (16); `variant_id` únicos; primer y último elemento
   de `build_grid()` verificados a mano (orden de `itertools.product`).
2. `seleccionar_decil`: 20 símbolos elegibles con señal sintética
   conocida → top/bottom de 2 (10% de 20); símbolo elegible con señal
   `NaN` se excluye; símbolo con señal pero NO elegible se excluye;
   caso con 3 elegibles con señal (`n = max(1, round(0.3)) = 1`);
   0 elegibles con señal → ambos vacíos.
3. `aplicar_variante`: `filtro_spy=True` y `filtro_tendencia_hoy=False`
   → ambos vacíos (noche en efectivo); `filtro_spy=True` y
   `filtro_tendencia_hoy=None` → igual, ambos vacíos;
   `filtro_spy=True` y `filtro_tendencia_hoy=True` → aplica decil
   normal; `filtro_spy=False` → aplica decil normal sin importar
   `filtro_tendencia_hoy`; `direccion="long_only"` → `short` siempre
   `Index([])`; `direccion="long_short"` → `short` = bottom decil.

## `prl.overnight_alpha.portfolio`

Tests en `tests/overnight_alpha/test_overnight_alpha_portfolio.py`.
Solo `pandas`, `numpy`, `typing`.

* `retorno_variante_noche(long: pd.Index, short: pd.Index, retorno_fwd: pd.Series, direccion: str, costo_por_lado: float = 0.001) -> float`
  — decisión 13. `ValueError` si `direccion` no está en
  `{"long_only", "long_short"}`.
* `retorno_variante_serie(seleccion_por_fecha: dict[pd.Timestamp, dict], retorno_fwd_por_fecha: pd.DataFrame, direccion: str, costo_por_lado: float = 0.001) -> pd.Series`
  aplica `retorno_variante_noche` fecha por fecha;
  `seleccion_por_fecha[fecha] = {"long": pd.Index, "short": pd.Index}`;
  `retorno_fwd_por_fecha` es el panel ancho (índice=fecha,
  columnas=símbolos) de retornos forward ya alineado (el llamador es
  responsable del `shift`, esta función no lo hace); el resultado usa
  las mismas fechas que `seleccion_por_fecha` (ordenadas), ignorando
  fechas de `retorno_fwd_por_fecha` no presentes en `seleccion_por_fecha`.

### Casos de prueba obligatorios

1. `retorno_variante_noche`: `long_only` con 2 símbolos (media simple,
   costo `2*costo_por_lado*1.0`); `long_short` con símbolos en ambas
   listas (verificar signo del short a mano); noche en efectivo (ambas
   listas vacías → `0.0` exacto, sin costo); `long` no vacío pero con
   NaN en `retorno_fwd` para uno de los símbolos (se excluye del
   promedio, no cuenta como `0`); `direccion` inválida → `ValueError`.
2. `retorno_variante_serie`: 3-4 fechas sintéticas, verificar la serie
   resultante contra llamadas manuales a `retorno_variante_noche`.

## `prl.overnight_alpha.baselines`

Tests en `tests/overnight_alpha/test_overnight_alpha_baselines.py`.
Solo `pandas`, `numpy`, `typing`. Importa
`prl.overnight_alpha.grid.seleccionar_decil`/`aplicar_variante` y
`prl.overnight_alpha.portfolio.retorno_variante_noche` (no reimplementa
la selección ni el cálculo de retorno neto).

* `baseline_spy_buy_hold(spy_cierre: pd.Series) -> pd.Series` — decisión 16.
* `baseline_cash(calendario: pd.DatetimeIndex) -> pd.Series` — decisión 17 (`0.0` en cada fecha de `calendario`).
* `baseline_momentum_tradicional_noche(long: pd.Index, short: pd.Index, retorno_fwd: pd.Series, direccion: str, costo_por_lado: float = 0.001) -> float`
  — passthrough literal a `portfolio.retorno_variante_noche` (misma
  firma): existe como nombre propio solo para que el orquestador deje
  explícito en el código cuál paso corresponde a qué benchmark;
  **no** reimplementa la fórmula.
* `baseline_intradia_noche(long: pd.Index, short: pd.Index, retorno_intradia_fwd: pd.Series, direccion: str, costo_por_lado: float = 0.001) -> float`
  — passthrough literal a `portfolio.retorno_variante_noche`, pasando
  `retorno_intradia_fwd` (retorno intradía del día siguiente a la
  señal, ver decisión 19) en vez del retorno overnight — decisión 19.

### Casos de prueba obligatorios

1. `baseline_spy_buy_hold`: igual a `pct_change()` verificado a mano.
2. `baseline_cash`: todo ceros, mismo índice que `calendario`.
3. `baseline_momentum_tradicional_noche`/`baseline_intradia_noche`:
   verificar con `monkeypatch` que llaman literalmente a
   `prl.overnight_alpha.portfolio.retorno_variante_noche` con los
   argumentos recibidos (no reimplementan el cálculo) — mismo
   principio de la regla no negociable, aplicado aquí porque esta
   función SÍ debe ser un passthrough puro.

## `prl.overnight_alpha.evaluation`

Tests en `tests/overnight_alpha/test_overnight_alpha_evaluation.py`.
Solo `pandas`, `numpy`, `typing`, y **literalmente**
`from prl.stats import deflated_sharpe_ratio, bootstrap_bloques, placebo_aleatorio, percentil_real_vs_placebo`
(import real).

* `sharpe_anualizado(ret_neto: pd.Series) -> float`: `media/std(ddof=1)
  * sqrt(252)`; `float("-inf")` si `std` es `0`/`NaN`/no finita o hay
  `< 2` observaciones válidas (nunca `NaN` propagado — así una
  variante sin Sharpe definido nunca puede "ganar" una comparación de
  máximo, decisión 15).
* `dsr_variante(ret_neto: pd.Series, n_trials: int) -> float`:
  `return deflated_sharpe_ratio(ret_neto, n_trials)` — passthrough
  literal.
* `bootstrap_comparacion(ret_neto_ganador: pd.Series, ret_neto_benchmark: pd.Series, tamano_bloque: int, n_replicas: int, seed: int) -> dict`:
  arma `df = pd.DataFrame({"ganador": ret_neto_ganador, "benchmark":
  ret_neto_benchmark})` (ya alineados por el llamador, mismo índice,
  `ValueError` si los índices difieren), llama
  `bootstrap_bloques(df, tamano_bloque, n_replicas, seed)` (array
  `(n_replicas, n, 2)`, columna 0 = ganador, columna 1 = benchmark).
  `frac_supera = media sobre réplicas de (media(columna 0 de la
  réplica) > media(columna 1 de la réplica))`. Devuelve
  `{"frac_supera_bootstrap": float, "n_replicas": n_replicas}`.
* `control_placebo(pool_retornos: pd.Series, n_senales: int, media_real_bruta: float, n_placebos: int = 1000, seed: int = 0) -> dict`:
  si `n_senales <= 0` o `len(pool_retornos.dropna()) < n_senales`:
  `{"n_placebos": 0, "percentil_real": float("nan"),
  "potencia_confirmada": False, "placebo_distingue": None}` (no
  aplicable, declarado explícitamente). Si no:
  `placebos = placebo_aleatorio(pool_retornos, n_senales, n_placebos,
  seed)` (literal); `potencia_confirmada = bool(np.std(placebos) >
  1e-8)`; `percentil = percentil_real_vs_placebo(media_real_bruta,
  placebos)` (literal); `placebo_distingue = bool(percentil >= 0.95)
  if potencia_confirmada else None`. Devuelve `{"n_placebos":
  n_placebos, "percentil_real": percentil, "potencia_confirmada":
  potencia_confirmada, "placebo_distingue": placebo_distingue}`.
* `cagr(ret_neto: pd.Series, dias_por_anio: int = 252) -> float`:
  `(1 + ret_neto.fillna(0.0)).prod() ** (dias_por_anio / len(ret_neto))
  - 1` si `len(ret_neto) > 0`, si no `float("nan")`.
* `etiqueta(cagr_ganador: float, cagr_spy: float, cagr_momentum_tradicional: float, dsr: float, placebo_distingue: bool | None) -> tuple[str, str]`:
  devuelve `(label, motivo)`. `REJECTED` si `dsr` es `NaN` o `dsr <
  0.5`, motivo `"dsr_bajo_umbral_rechazo"`; si no, `REJECTED` si
  `cagr_ganador <= cagr_spy` o `cagr_ganador <=
  cagr_momentum_tradicional`, motivo `"no_supera_benchmarks"`; si no,
  `REJECTED` si `placebo_distingue is False`, motivo
  `"placebo_no_distingue"`; si no, `VALIDATED` si `dsr > 0.95` y
  `placebo_distingue is True`, motivo `"criterios_completos"`; si no,
  `INCONCLUSIVE`, motivo `"dsr_o_placebo_insuficiente"` — decisión 23,
  evaluado en ese orden exacto (el `REJECTED` por DSR bajo manda sobre
  cualquier otra condición, mismo criterio que el resto del
  laboratorio).

### Casos de prueba obligatorios

1. `sharpe_anualizado`: serie conocida, verificar a mano; `std==0` →
   `-inf`; 1 sola observación → `-inf`.
2. `dsr_variante`: `monkeypatch.setattr("prl.overnight_alpha.
   evaluation.deflated_sharpe_ratio", ...)`, verificar que se llama con
   `(ret_neto, n_trials)` exactos y que el resultado es el que devolvió
   el mock (no un recálculo propio).
3. `bootstrap_comparacion`: `monkeypatch` de `bootstrap_bloques`
   devolviendo un array sintético de forma conocida `(n_replicas, n,
   2)` con signo conocido en algunas réplicas, verificar `frac_supera_
   bootstrap` a mano; índices distintos → `ValueError`.
4. `control_placebo`: `monkeypatch` de `placebo_aleatorio` y
   `percentil_real_vs_placebo`, verificar argumentos exactos
   (`pool_retornos`, `n_senales`, `n_placebos`, `seed`); caso
   `n_senales=0` → sin llamar a los mocks, resultado "no aplicable";
   caso potencia insuficiente (placebos sintéticos todos iguales) →
   `placebo_distingue is None` sin llamar `percentil_real_vs_placebo`
   necesariamente pero si se llama el resultado se descarta igual.
5. `cagr`: serie sintética de retornos constantes, verificar contra el
   cálculo a mano; serie vacía → `NaN`.
6. `etiqueta`: los 4 casos (`REJECTED` por DSR, `REJECTED` por
   benchmarks, `REJECTED` por placebo, `VALIDATED`, `INCONCLUSIVE` por
   DSR medio sin placebo que distinga) con valores concretos.

## `prl.overnight_alpha.orchestrator`

Mismo criterio que `prl.rate_regime.orchestrator` (EXP-013): el
orquestador recibe los datos YA CARGADOS en memoria (`dict` de
`DataFrame`/`Series`), nunca lee archivos ni red — la carga de los
`.parquet` reales de `data/raw/` para la corrida real vive en
`scripts/exp021_run.py`, escrito directamente por la sesión (no por el
ciclo DeepSeek-TDD, mismo precedente que `scripts/exp013_run.py`: es
infraestructura de datos/E-S, no lógica de estrategia). Esto hace que
`orchestrator` sea 100% probable con datos sintéticos en memoria, sin
tocar disco en los tests.

Tests en `tests/overnight_alpha/test_overnight_alpha_orchestrator.py`
(test de integración con datos sintéticos — paneles pequeños, 8-12
símbolos sintéticos, ~40-60 días, pasados directamente como `dict` de
`DataFrame`). Importa `features`, `grid`, `portfolio`, `baselines`,
`evaluation` (no reimplementa nada de eso).

### `construir_paneles(precios_por_simbolo: dict[str, pd.DataFrame], calendario: pd.DatetimeIndex) -> dict[str, pd.DataFrame]`

Cada `precios_por_simbolo[s]` es un DataFrame crudo (`open`, `high`,
`low`, `close`, `adj_close`, `volume`), ya con `features.ajustar_ohlc`
aplicado por el llamador o por esta función (se aplica aquí, una sola
vez). Reindexar cada símbolo a `calendario` (días sin dato → `NaN`).
Devuelve un `dict` de paneles anchos (índice=`calendario`,
columnas=símbolos, mismo orden que `precios_por_simbolo`):
`{"open": DataFrame, "close": DataFrame, "retorno_overnight":
DataFrame, "retorno_intradia": DataFrame, "retorno_cierre_a_cierre":
DataFrame, "elegible": DataFrame (bool)}`. Los 2 paneles de retorno y
`elegible` se calculan columna por columna llamando a
`features.retorno_overnight`/`retorno_intradia`/
`retorno_cierre_a_cierre`/`elegible` — nunca reimplementados aquí.

### `run(precios: dict[str, pd.DataFrame], spy: pd.DataFrame, run_dir, discovery_start="2019-01-02", discovery_end="2023-10-31", validation_end="2025-05-30", locked_end="2026-12-23", min_historia=252, costo_por_lado=0.001, n_trials_dsr=16, tamano_bloque_bootstrap=10, n_replicas_bootstrap=10000, n_placebos=1000, seed=0) -> dict`

`precios` y `spy` son `DataFrame` crudos (columnas `open`/`high`/`low`/
`close`/`adj_close`/`volume`, SIN ajustar — `run()` aplica
`features.ajustar_ohlc` él mismo). El llamador (`scripts/
exp021_run.py`) decide qué símbolos pasar (ya filtrados a los que
tienen archivo de datos real) y arma su propia nota de los omitidos
fuera de esta función — `orchestrator.run()` no sabe nada de archivos.
`run_dir: Path | None` — si no es `None`, escribe `run_dir/
results.json` (crea el directorio si no existe); si es `None`, no
escribe nada a disco (mismo criterio que `rate_regime.orchestrator`,
para que los tests de integración no toquen el filesystem salvo que
usen `tmp_path` explícitamente).

Pasos:

1. **Calendario y paneles**: el calendario maestro es el índice de
   `spy` recortado a `[discovery_start, locked_end]` (decisión 10).
   `construir_paneles(precios, calendario)` para TODOS los símbolos de
   `precios` (el filtrado de "sin archivo" ya ocurrió antes de llamar
   `run()`). `spy_cierre_ajustado = features.ajustar_ohlc(spy)["close"]`
   reindexado al calendario.
3. **Señales**: para cada `ventana` en `{5,20,60,126}`, panel ancho
   `momentum_overnight[ventana]` (columna por columna, vía
   `features.momentum_overnight`) y `momentum_tradicional[ventana]`
   (vía `features.momentum_tradicional` sobre
   `retorno_cierre_a_cierre`). `filtro_tendencia_spy_serie =
   features.filtro_tendencia_spy(spy_cierre_ajustado, 50)` (una sola
   serie, no por símbolo).
4. **Retorno forward** (decisión 13/19): `retorno_overnight_fwd =
   paneles["retorno_overnight"].shift(-1)` (fila `t` = retorno
   overnight de `t+1`, que es lo que realiza una posición decidida con
   la señal de `t`); `retorno_intradia_fwd =
   paneles["retorno_intradia"].shift(-1)` análogo, para el baseline
   intradía.
5. **Tramos**: `discovery` = fechas `<= discovery_end`; `validation` =
   `discovery_end < fecha <= validation_end`; `locked` = `validation_end
   < fecha <= locked_end` (límites inclusivos en el extremo superior,
   mismo criterio que EXP-004/013). La última fecha de cada tramo cuyo
   `retorno_*_fwd` cae fuera del tramo siguiente (NaN por `shift(-1)`
   en la última fecha del calendario completo) se conserva igual — solo
   la ÚLTIMA fecha del calendario completo queda sin retorno forward
   (`NaN`, esa fecha simplemente no genera señal evaluable, se excluye
   de las series de retorno neto).
6. **Grilla**: `grid.build_grid()` (16 variantes). Para cada una, en
   CADA fecha de `discovery ∪ validation` (nunca de `locked` en este
   paso): `elegibles_hoy = paneles["elegible"].loc[fecha]`,
   `senal_hoy = momentum_overnight[variant["ventana"]].loc[fecha]`,
   `filtro_hoy = filtro_tendencia_spy_serie.loc[fecha]` (puede ser
   `pd.NA`, tratado como `None` al llamar
   `grid.aplicar_variante`), `seleccion = grid.aplicar_variante(variant,
   senal_hoy, elegibles_hoy, filtro_hoy)`. Guarda `seleccion` por
   fecha; con `portfolio.retorno_variante_serie(...)` sobre
   `retorno_overnight_fwd` obtiene el retorno neto diario de la
   variante en `discovery ∪ validation`.
7. **Elección del ganador**: para cada variante, `evaluation.
   sharpe_anualizado(ret_neto en el sub-tramo VALIDATION únicamente)`
   (recortando la serie del paso 6 a las fechas de `validation`).
   Gana la de mayor Sharpe (empate → `variant_id` alfabético menor) —
   decisión 15.
8. **Corrida en locked-test, SOLO del ganador + baselines**: repite el
   paso 6 (selección + retorno neto) para la variante ganadora, pero
   ahora en `locked`. `baseline_momentum_tradicional`: misma mecánica,
   pero con `momentum_tradicional[ventana_ganadora]` como señal en vez
   de `momentum_overnight[ventana_ganadora]`, mismo `filtro_spy`/
   `direccion` del ganador, sobre `retorno_overnight_fwd` (decisión
   18). `baseline_intradia_equivalente`: misma selección POR FECHA que
   el ganador (reutiliza las mismas `seleccion` por fecha ya
   calculadas en este paso para el ganador, no recalcula la señal) pero
   aplicada sobre `retorno_intradia_fwd` en vez de
   `retorno_overnight_fwd` (decisión 19). `baseline_spy_buy_hold` y
   `baseline_cash` sobre el mismo tramo `locked` (recortando el
   calendario, sin selección).
9. **DSR**: `evaluation.dsr_variante(neto_ganador_locked, n_trials=16)`.
10. **Bootstrap**: `evaluation.bootstrap_comparacion(neto_ganador_
    locked, neto_spy_locked, tamano_bloque=10, n_replicas=10000,
    seed=0)` y lo mismo contra `neto_momentum_tradicional_locked`
    (2 comparaciones separadas, mismo bloque/réplicas/seed).
11. **Placebo**: pool = `retorno_overnight_fwd` de TODOS los símbolos
    elegibles en CUALQUIER fecha de `locked` (aplanado: para cada
    fecha de `locked`, todas las columnas donde `elegible` es `True`
    esa fecha, concatenadas; `dropna()`). `n_senales` = suma, sobre
    todas las fechas de `locked`, de `len(long)+len(short)` de la
    selección del ganador. `media_real_bruta` = media simple de todos
    los retornos overnight-forward REALMENTE seleccionados por el
    ganador en `locked` (long y short juntos, sin ponderar por
    dirección — señal pura, antes de costos/dirección de portafolio).
    `evaluation.control_placebo(pool, n_senales, media_real_bruta,
    n_placebos=1000, seed=0)`.
12. **CAGR y etiqueta**: `evaluation.cagr(...)` para ganador/SPY/
    momentum tradicional en `locked`. `evaluation.etiqueta(cagr_
    ganador, cagr_spy, cagr_momentum_tradicional, dsr, placebo[
    "placebo_distingue"])`.
13. **`results.json`** con claves: `experiment` (`"EXP-021"`),
    `n_simbolos_universo`, `n_simbolos_con_datos`, `calendario`
    (fechas min/max y conteo de discovery/validation/locked),
    `n_variantes_grid_total` (16), `sharpe_validation_por_variante`
    (`dict` `variant_id` → sharpe), `variant_id_ganador`,
    `metricas_locked` (ganador + 3 baselines, cada uno con `cagr`,
    `sharpe_anualizado`, `media_diaria`, `frac_dias_con_posicion`),
    `dsr`, `n_trials_dsr`, `bootstrap_vs_spy`, `bootstrap_vs_momentum_
    tradicional`, `placebo` (las 4 claves de `control_placebo`),
    `label`, `motivo`, `notes` (lista propia de `run()`: limitación de
    precio de subasta declarada en `PREREGISTRATION.md` repetida aquí,
    ventanas 2/5/10 sesiones fuera de alcance v1, día-de-semana/VIX no
    usados como dimensión de grilla — el llamador, `scripts/
    exp021_run.py`, agrega SUS PROPIAS notas de símbolos sin archivo
    al `results.json` ya escrito, por fuera de esta función).

### Casos de prueba obligatorios (integración, datos sintéticos)

1. Universo sintético de 10-12 símbolos con patrones de retorno
   overnight conocidos (algunos con momentum overnight positivo
   persistente, otros negativo, otros ruido puro), ~50-60 días de
   calendario sintético, split discovery/validation/locked arbitrario
   pero proporcional. Verificar que `run()` no lanza excepción y que
   `results.json` tiene las 16 entradas de `sharpe_validation_por_
   variante`.
2. Símbolo sintético cuya historia entera es `NaN` a partir de cierta
   fecha (deslistado a medio camino) → nunca es elegible después de
   eso (vía `features.elegible`), no rompe la corrida ni genera
   excepción.
3. Caso donde el filtro SPY excluye todas las posiciones varios días
   seguidos (SPY sintético siempre por debajo de su EMA50) → esas
   fechas dan retorno neto `0.0` exacto para las variantes con
   `filtro_spy=True`.
4. Verificar con `monkeypatch` que `evaluation.dsr_variante`,
   `evaluation.bootstrap_comparacion` y `evaluation.control_placebo`
   se llaman (no que el orquestador reimplementa sus fórmulas).
5. Caso sintético diseñado para dar `VALIDATED` (señal overnight con
   ventaja real y persistente, simulada) y caso para `REJECTED` (todo
   ruido) — verificar que el `label` resultante corresponde.
