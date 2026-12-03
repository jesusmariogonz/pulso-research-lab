# EXP-006 — Strategy DNA · PRE-REGISTRO

**Fecha de bloqueo:** 2026-12-02 · **Estado:** BLOQUEADO con el commit que contiene este archivo. Todo cambio posterior es una **enmienda fechada** (sección 14); lo decidido después de ver resultados se etiqueta **EXPLORATORIO**.
**Alcance:** etapas 1–3 con los datos que existen hoy (efectivo diario, serie de ganancia diaria, asignación por instrumento desde 2025-12-02, cartera viva). **No se pre-registra ningún backtest de reglas reconstruidas** (etapa 4): ver sección 12.
**Datos citados:** `experiments/EXP-006-strategy-dna/data/manifest.json` (SHA-256 `f59282d4d9047004b37e8ed5810e530bd2e4ae79dabe4ad14df24aa3b075548b`), `data/manifest.json` de la raíz (SHA-256 `e98a2b9e83bc1371aff9697859898e6a58739063fb6fcf3700c31ca29affeb26`) y Release `data-2026-12-02` para precios de mercado.

## 1. Pregunta, H0 y H1

Pregunta central: `PROPUESTA.md`. Hipótesis operacionalizadas con estos datos:

* **H0:** el comportamiento observable de cada sujeto (gestión del efectivo en caídas, momento de entrada de sus posiciones abiertas) y su retorno diario no se distinguen de lo que produciría exposición a factores de mercado y entradas sin criterio de timing.
* **H1 (por sujeto, parcial):** al menos una de estas regularidades es detectable y estable: (A) el efectivo activo cambia de forma sistemática con el drawdown propio; (C) las entradas ocurren en percentiles no aleatorios de variables de precio previas (momentum, distancia a máximos/medias, volatilidad).
* H1 **no** es "las reglas del trader están identificadas": con estos datos eso no es contestable (sección 11). Un resultado negativo es válido y se publica igual.

## 2. Sujetos y cómo se eligieron (muestra de conveniencia)

| Sujeto | Tipo | Origen de la elección | Observación |
|---|---|---|---|
| KeshavLohiya | trader | el usuario, en `PROPUESTA.md` | selección retrospectiva no documentada |
| thomaspj | trader | el usuario, en `PROPUESTA.md` | ídem |
| Momentum-LS | Smart Portfolio (algorítmico) | el usuario, en `PROPUESTA.md` | no es un trader discrecional; 51 posiciones cortas en la cartera viva |
| TheDividendFund | trader | regla documentada en `SUJETO_SUSTITUTO.md` (popularidad, riesgo ≤4, estilo distinto; elección discrecional entre 4 candidatos) | sustituto de mick_repo |
| mick_repo | trader | el usuario, en `PROPUESTA.md` | **sujeto adicional**, reincorporado tras el hallazgo de símbolos inestables; resultados se reportan por separado |

Ninguno es muestra aleatoria ni representativa de eToro. Los resultados **no se extrapolan** más allá de cada sujeto. No se estudian traders fallidos: el sesgo de supervivencia entre traders no es corregible aquí.

## 3. Lo que ya se vio antes de este pre-registro (divulgación)

Se vieron: resúmenes de perfil de eToro (ganancia 2 años, drawdown pico-valle, win ratio, riesgo, copiadores); ganancia compuesta total de cada serie diaria; composición de las carteras vivas (instrumentos, fechas de apertura, tamaños) de los 5; las 8 mayores posiciones del último día de TheDividendFund y mick_repo; rangos de número de activos por día y de peso en blanco; los huecos de calendario. **No** se había calculado ninguna relación efectivo–drawdown, ninguna característica de precio en las entradas, ninguna regresión de factores ni correlación entre sujetos. Por eso los umbrales de la sección 5–8 no se calibran con resultados, pero **las prioridades direccionales de la sección 6 pueden estar influidas por lo ya visto de las carteras** y se declaran solo como contexto.

## 4. Periodos y datos

* **Serie de ganancia diaria** (`gain/daily`): 2024-01-01 → 2026-12-01 (1,066 puntos). Se usa como retorno diario del sujeto, **por fecha de calendario**; se retienen solo las fechas en que SPY cotiza (los fines de semana/feriados tienen retorno 0 y se descartan, y se reporta cuántos).
* **Efectivo** (`cashOfTotalEquityPct`, fracción del patrimonio): 2024-01-01 → 2026-12-02.
* **Asignación por instrumento:** 2025-12-02 → 2026-12-02 (349–350 días con huecos documentados en `data/quality_report.md`; **nunca se interpola**: cualquier métrica diaria usa solo pares de días consecutivos).
* **Cartera viva:** foto 2026-12-02; entradas con `openTimestamp` ≥ 2024-01-01 y con ≥ 504 observaciones diarias de precio previas (si no, se excluyen y se cuentan).
* **No hay muestra de entrenamiento/prueba**: no se ajusta ningún parámetro ni regla. Se divide la muestra a la mitad por fecha **solo** para verificar estabilidad de signo (sección 9).
* **Precios:** fuente primaria para instrumentos individuales = `GET /api/v1/market-data/instruments/history/closing-price` de eToro (misma fuente que `openRate`); fuente secundaria = parquet del Release `data-2026-12-02` para tickers de EE. UU. con cobertura. **No se probó aún ninguna de las dos para estos instrumentos:** antes de cualquier análisis C se reporta la cobertura por instrumento; los no cubiertos se excluyen y se informan, no se imputan. Se excluyen ventanas con saltos de un día >100% y la última barra con close NaN (errores conocidos de los parquet).
* **Factores y benchmarks** (solo series del catálogo del repo, ya congeladas): SPY (adj. close), IWM, VLUE, MTUM, QUAL, USMV, EFA, QQQ, DTB3 (tasa libre de riesgo, rezago 1 día), VIX.

## 5. Familia A — efectivo en drawdown (5 pruebas, una por sujeto)

* Equity `E_t = Π(1+g_s)`; drawdown `DD_t = E_t / max_{s≤t} E_s − 1` (solo información hasta t).
* Efectivo `c_t` = `cashOfTotalEquityPct` de la fecha t. **Cambio pasivo** si no se opera: `c_t* = c_{t−1}/(1+g_t)`. **Cambio activo** `a_t = c_t − c_t*`. (Supuestos: `gain` de la fecha t es el retorno del día t y el efectivo reportado es el mismo patrimonio; no verificados — declarado.)
* Resultado a 7 días calendario: `A_t = Σ_{s=t+1..t+7} a_s`.
* **Estadístico:** pendiente β de la regresión OLS de `A_t` sobre `DD_t` (todas las fechas disponibles). β<0 ⇒ "sube efectivo al profundizarse el drawdown"; β>0 ⇒ "despliega efectivo / promedia a la baja".
* Inferencia: bootstrap por bloques móviles de 28 días, B=5000, semilla 20261202; p bilateral = 2·min(P(β*≤0), P(β*≥0)) sobre la distribución bootstrap; IC 95% percentil.
* **Episodios:** un episodio de drawdown empieza cuando `DD_t ≤ −10%` y termina al recuperar `DD_t ≥ −5%`. Se reporta el número de episodios por sujeto. **Con <3 episodios la prueba se etiqueta INCONCLUSIVE sin importar el p.**

## 6. Familia C — momento de entrada de posiciones abiertas (36 pruebas)

Unidad: **grupo de entradas** = entradas del mismo sujeto y mismo instrumento con fechas a ≤5 días de calendario (cuenta como una; fecha = la primera). Día de entrada = fecha UTC de `openTimestamp`. Las variables se calculan **con datos hasta el cierre del día anterior** (t−1), sin look-ahead.

Variables (6): `r21` (retorno 21 d), `r63`, `r252m21` (retorno de t−252 a t−21, momentum 12-1), `dist52wHigh` (P/máx 252 d − 1), `distSMA200` (P/SMA200 − 1), `vol60` (desviación estándar de retornos diarios, 60 d).

**Estadístico:** `S = media sobre grupos de (percentil − 0.5)`, donde percentil = rango de la variable en t−1 dentro de los 252 valores diarios previos de **ese mismo instrumento**. Bajo "sin timing" S≈0. Inferencia: bootstrap de grupos con reemplazo (B=5000, semilla 20261202), p bilateral como en A. **Mínimo 10 grupos por sujeto-variable; si no, INCONCLUSIVE.** Se ignora la dependencia entre instrumentos el mismo día (declarado). Momentum-LS: largas y cortas por separado (6 pruebas extra; las cortas **solo** en esa cartera).

**Direcciones de partida (solo contexto; todas las pruebas son bilaterales y la consistencia con la prioridad se reporta aparte):** KeshavLohiya: `dist52wHigh` S<0 (compra lejos de máximos); thomaspj: `distSMA200` S>0 (tendencia); Momentum-LS: `r252m21` S>0 en largas y S<0 en cortas; mick_repo: `vol60` S<0 y `dist52wHigh` S<0; TheDividendFund: sin prioridad.

**Sesgo conocido e inevitable:** solo se ven entradas de posiciones **aún abiertas** (supervivencia dentro de la muestra). Una regla inferida de ellas está sesgada hacia las que no se cerraron. Por eso el nivel de evidencia máximo para C es 🟠 (sección 10).

## 7. Familia D — descomposición por factores (5 primarias + 10 de robustez)

Retorno excedente `y_t = g_t − DTB3_{t−1}/100/252`. Factores (proxies ETF, **no** Fama-French): `MKT = SPY−rf`; `SIZE = IWM−SPY`; `VALUE = VLUE−SPY`; `MOM = MTUM−SPY`; `QUAL = QUAL−SPY`; `LOWVOL = USMV−SPY`; `INTL = EFA−SPY`.

* **M3 (primario):** `y_t = α + β1·MKT_t + β2·MKT_{t−1} + β3·SIZE + β4·VALUE + β5·MOM`. Beta de mercado = β1+β2 (corrección de Dimson de 1 rezago por holdings no estadounidenses con cotización no sincrónica).
* **M1 (robustez):** solo MKT con 1 rezago. **M4 (robustez):** M3 + QUAL + LOWVOL + INTL.
* Errores estándar Newey-West (5 rezagos), implementados en el paquete (sin statsmodels) y probados contra un caso con solución cerrada. α anualizado = 252·intercepto. **Prueba primaria:** α de M3 por sujeto, p bilateral con t de HAC; familia Holm propia de 5 pruebas.
* Potencia: con ≈ 2.9 años y volatilidad residual del orden de 10% anual, el error estándar de α anualizado es del orden de 6 puntos; solo alfas muy grandes serían detectables. **Se espera INCONCLUSIVE** y se declara aquí para no reinterpretarlo después.

## 8. Descriptivos sin hipótesis (no se usan para afirmar nada)

* **B — concentración/rotación** (2025-12-02→): HHI, N efectivo (1/HHI), peso top-5, altas/bajas de instrumentos (entra o sale del conjunto) y cambio L1 de `investedPct` entre días consecutivos. **Validación V1 previa (5 pruebas):** compara en 2026-12-02 el reparto por instrumento de la cartera viva (`investmentPct` normalizado) contra `investedPct` de la historia; si Spearman ≥ 0.90 y distancia L1/2 ≤ 0.10, `investedPct` se trata como peso a costo (útil para detectar operaciones); si no, la rotación se mide solo con presencia/ausencia de instrumentos.
* **R — regímenes** (20 celdas): α y β de M1 por régimen de tendencia (SPY_{t−1} sobre/bajo su SMA200_{t−1}) y de volatilidad (volatilidad realizada 60 d de SPY en t−1 sobre/bajo la mediana de todo el historial previo a t). Se reporta n de días por celda; <60 días se marca.
* **K — correlación** entre sujetos (10 pares × bruta y de residuos M3, 20 estimaciones) con IC por bootstrap de bloques.
* **Comparación con benchmarks simples:** retorno anualizado, volatilidad, Sharpe, Sortino, Calmar, máx. drawdown, beta y correlación contra SPY buy-and-hold, QQQ y la regla SPY>SMA200 (SPY si cierre_{t−1}>SMA200_{t−1}, si no DTB3; costo 0.05% comisión + 0.05% slippage por lado en cada cambio). Misma ventana de fechas para todos.

## 9. Registro de pruebas, corrección y criterios

* **Registro:** `runs/EXP-006-strategy-dna/trials.json`: **101** estimaciones planeadas (A 5, C 36, D 15, R 20, K 20, V1 5). Toda estimación adicional que se calcule se agrega ahí con `status: exploratory`. El informe final cita el total.
* **Corrección:** familia **Holm A+C (41 pruebas, α=0.05)** y familia **Holm D-primarias (5 pruebas, α=0.05)**. Se reporta también q de Benjamini-Hochberg como **exploratorio**. R, K, V1 y los benchmarks son descriptivos: se reportan con IC, no con "significancia".
* **"Detectado" (por sujeto)** exige: (i) pasar Holm; (ii) mismo signo en ambas mitades de la muestra (corte por fecha en el punto medio de los datos de esa prueba); (iii) cumplir los mínimos de episodios/grupos. Lo que falle (ii) o (iii) es **no replicable / INCONCLUSIVE**, no "casi".
* **"Descartada" una regla de timing de C** solo si el IC 95% de S queda contenido en [−0.10, +0.10] con ≥10 grupos (margen de equivalencia fijado a priori, arbitrario). Para A y D no se asigna "descartado": solo "sin evidencia".
* **Etiquetas del experimento:** `VALIDATED` **no es alcanzable** con estos datos (sin fuera de muestra, sin salidas, sin datos puntuales de fundamentales). Las etiquetas posibles son `INCONCLUSIVE` (por omisión), `EXPERIMENTAL` (hay detecciones por sujeto que pasan 9.i–iii) y `REJECTED` (reglas C descartadas por equivalencia). Se reportan junto a fecha, periodo y hash del manifiesto.

## 10. Niveles de evidencia máximos (techo, no promesa)

| Conclusión | Techo | Razón |
|---|---|---|
| Betas de factores | 🟡 | ≈2.9 años, proxies ETF, una sola ventana |
| Alfa tras factores | 🟠 | potencia baja, proxies, retorno de plataforma no auditado |
| Efectivo en drawdown | 🟡 si ≥3 episodios y pasa 9; si no 🟠 | pocos episodios independientes |
| Timing de entradas (C) | 🟠 | sesgo de supervivencia dentro de la muestra |
| Descriptivos de estilo/concentración | 🟠 | ≈1 año de asignación |
| Cualquier afirmación sobre valuación, fundamentales, tesis o salidas | 🔴 | no evaluable (sección 11) |

## 11. Lo que NO se puede contestar (y no se rellenará)

* ¿Salidas por precio o por tesis? ¿Adiciones y reducciones? Sin operaciones cerradas ni precios de ejecución, no.
* Valor/fundamentales (P/E, FCF yield, calidad contable): no hay datos puntuales sin look-ahead gratuitos en el repo; las hipótesis de "value" (KeshavLohiya, mick_repo) **no se prueban**. Solo se usan proxies de precio (`dist52wHigh`, `vol60`, VLUE), que **no** equivalen a valuación.
* Macro/tasas como insumo de timing (thomaspj): fuera de alcance; solo SPY, VIX (descriptivo) y DTB3.
* Holdings antes de 2025-12-02: no reconstruibles; el desempeño anterior solo se analiza a nivel de serie de ganancia y efectivo.
* Cartera de Momentum-LS (Smart Portfolio): sus "entradas" son decisiones de un algoritmo de eToro, no de un trader.
* **Una declaración de ausencia de datos nunca se convierte en explicación.** Las clasificaciones de estilo (Value, Momentum, etc. de `PROPUESTA.md`) no se asignan con probabilidades porque no hay base para ello.

## 12. Etapa 4 (backtest) fuera de este pre-registro

No se reconstruyen ni se simulan reglas de trading con este documento. Si un resultado detectado justifica una regla candidata, se redacta una **enmienda/pre-registro nuevo** (`PREREGISTRATION_v2.md`) **antes** de simularla, con muestra de entrenamiento/prueba y walk-forward, costos 0.05% + 0.05% por lado, benchmarks buy-and-hold y SMA200, ablación y robustez de parámetros, y registro de pruebas. Sin eso, ninguna "regla reconstruida" se presenta como resultado.

## 13. Reglas de ejecución y reporte

* Todo el código vive en `src/prl/strategy_dna/`, autocontenido, con pruebas; no importa de otros experimentos. Semilla fija 20261202. Toda cifra del informe sale de un `results.json` producido por el código; un LLM no calcula ni "recuerda" cifras (`METHODOLOGY.md` §5).
* Ningún dato se imputa en silencio; los huecos, exclusiones y fallas de fuente se cuentan en el informe.
* Cada descarga futura de la API pasa por el mapa id→símbolo y el informe de calidad (símbolos inestables); los pesos numéricos se consideran estables, los símbolos no.
* Se separan siempre correlación, coincidencia temporal, evidencia de una regla, hipótesis plausible y regla comprobada. Un resultado negativo o "evidencia insuficiente" es válido y preferible a una explicación inventada.
* No hay recolección programada ni foto diaria; solo estos datos congelados.

## 14. Enmiendas

(ninguna al momento del bloqueo) — formato: fecha · qué cambia · por qué · si se hizo antes o después de ver resultados.

* **2026-12-03 · aclaración, no cambio de diseño (antes de ver resultados):** en §6, "entradas a ≤5 días de calendario" se implementa comparando cada entrada con la **primera** fecha del grupo (sin encadenar). Ver `IMPLEMENTATION_SPEC.md`, `entry_clusters`. Motivo: la redacción original era ambigua; se fija antes de calcular cualquier estadístico.
