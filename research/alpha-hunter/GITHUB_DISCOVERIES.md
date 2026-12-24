# Project Alpha Hunter — Thread C: Repositorios cuantitativos open-source

Todos los repos abajo fueron verificados en vivo (búsqueda web + fetch
directo de la página de GitHub) el 2026-12-24. Cada entrada indica qué
se verificó realmente vs. qué no se pudo confirmar desde esta sesión.
**Popularidad (stars/forks) no es evidencia de rentabilidad** — se
dice explícitamente dónde un repo es solo código/infraestructura sin
ningún backtest publicado.

Escala de evidencia usada en este documento (igual que el resto del
proyecto):
- **A** = evidencia académica sólida + código reproducible con
  resultados verificables.
- **B** = evidencia parcial interesante (metodología seria, algo de
  validación, pero no un paper revisado por pares con resultados
  reproducidos por un tercero).
- **C** = código open-source con potencial, pero sin evidencia
  suficiente de que genere alfa real (la mayoría de los repos sin
  backtest publicado caen aquí).
- **D** = afirmaciones comerciales o no verificables.

---

## R-C01 — AI4Finance-Foundation/FinRL

- **URL:** https://github.com/AI4Finance-Foundation/FinRL (verificado, página carga, pública)
- **Autor/org:** AI4Finance Foundation
- **Familia:** Reinforcement learning para trading (DRL)
- **Qué implementa (leído del README):** Framework de tres capas
  (entornos de mercado tipo gym, agentes DRL, aplicaciones
  financieras). El tutorial principal entrena 5 agentes DRL (A2C,
  DDPG, PPO, TD3, SAC vía Stable Baselines 3) sobre un pipeline
  train-test-trade con las 30 acciones del DJIA, indicadores técnicos,
  VIX e índice de turbulencia. Hay carpetas adicionales para cripto,
  asignación de portafolio y HFT. ~15 proveedores de datos soportados
  (Yahoo Finance, Alpaca, Binance, WRDS, fuentes de mercado chino).
- **Disponibilidad de código:** Corre de verdad — MIT license, 17.4k
  stars, 3.7k forks, 3,313 commits. El README dirige a usuarios de
  producción hacia un repo sucesor (FinRL-X / FinRL-Trading) que no
  verificamos por separado en esta sesión.
- **Disponibilidad de datos:** Gratis vía Yahoo Finance / Alpaca para
  el caso de uso básico.
- **Evaluación de reproducibilidad:** Alta para correr el pipeline
  tal cual; **el README NO publica resultados de backtest concretos**
  — explícitamente dice que el código se comparte "para propósitos
  académicos" y que "nada aquí constituye asesoría financiera o
  recomendación de operar con dinero real". No hay cifras de
  rentabilidad que evaluar ni que desconfiar — simplemente no las da.
- **Limitaciones conocidas:** DRL para trading es notoriamente
  sensible a overfitting en el entorno de simulación: el framework no
  resuelve esto por sí mismo, solo da la infraestructura. Sin
  resultados live-trading publicados de forma independiente.
- **Overlap con este lab:** Ninguno directo — el lab no ha corrido RL.
  Highest-risk, higher-effort: sería una familia nueva, no una
  variación de momentum/reversión ya probada.
- **Evidence tier:** **C** — infraestructura seria y mantenida, cero
  evidencia de rentabilidad publicada por los propios autores.

## R-C02 — microsoft/qlib

- **URL:** https://github.com/microsoft/qlib (verificado, pública, MIT)
- **Autor/org:** Microsoft Research (Yang, Liu, Zhou, Bian, Liu — paper arXiv:2009.11189)
- **Familia:** Plataforma completa de investigación cuantitativa
  (forecasting supervisado, régimen dinámico, RL para ejecución de
  órdenes)
- **Qué implementa:** Pipeline de datos → modelos (GBDT: XGBoost,
  LightGBM, CatBoost; redes: MLP, LSTM, GRU, ALSTM, GATs, TCN,
  TabNet; Transformers; TRA, HIST, DoubleEnsemble) → backtesting →
  serving online. Datasets propios Alpha158/Alpha360 (factores
  técnicos estándar). RD-Agent para automatizar minería de factores.
- **Disponibilidad de código:** `pip install pyqlib` o clonar; 51.4k
  stars, 2,071 commits, 319 issues abiertos, 240 PRs abiertos (señal
  de actividad real, aunque también de mantenimiento sobrecargado).
- **Disponibilidad de datos:** El README dice que **el dataset oficial
  está temporalmente deshabilitado** — apunta a una fuente comunitaria
  alternativa. Esto es una fricción real para reproducir cualquier
  resultado tal cual.
- **Resultados de backtest publicados (del propio README, un ejemplo
  con LightGBM + Alpha158):** retorno anualizado en exceso sin costos
  17.8%, information ratio 1.997, max drawdown -8.2%; con costos:
  retorno 12.9%, IR 1.444, max DD -9.1%. **Importante:** esto es un
  ejemplo ilustrativo de la propia documentación de Microsoft sobre el
  mercado chino (A-shares), no un resultado independiente ni sobre
  mercado US — no es comparable directamente al universo de este lab
  (S&P1500/ETFs US) sin re-correrlo.
- **Evaluación de reproducibilidad:** Media — el motor es real y
  corre, pero el dataset oficial inestable y la complejidad del
  framework (orientado a mercado chino en varios ejemplos) implica
  trabajo de adaptación no trivial para EE.UU.
- **Limitaciones:** Ejemplos rotos con pandas 2.0 según el propio
  README; cambio reciente que restringe carga de "recorders" por
  seguridad (requiere `trusted=True`).
- **Overlap con este lab:** La parte de "cross-sectional ML factor
  model" no está cubierta por ningún experimento corrido (EXP-009
  STR-005 quedó bloqueado por falta de datos fundamentales gratis,
  pero Alpha158/360 son técnicos, no fundamentales — podrían evadir
  ese bloqueo).
- **Evidence tier:** **B** — paper con autores identificables,
  benchmark numérico publicado (aunque en otro mercado), pero sin
  reproducción independiente verificada por esta sesión.

## R-C03 — stefan-jansen/machine-learning-for-trading

- **URL:** https://github.com/stefan-jansen/machine-learning-for-trading (verificado, pública, MIT)
- **Autor:** Stefan Jansen (libro "Machine Learning for Trading", 3ra ed.)
- **Familia:** ML cross-sectional para selección de acciones +
  metodología de validación (justo el tipo de rigor que ya usa este
  lab)
- **Qué implementa:** 27 capítulos / 9 casos de estudio (ETFs, cripto
  perpetuos, equities intradía, opciones, FX, futuros). Librerías
  propias publicadas en PyPI (`ml4t-data`, `ml4t-engineer`,
  `ml4t-diagnostic`, etc.).
- **Punto más relevante para este lab:** el README dice explícitamente
  que `ml4t-diagnostic` **"deflacta un Sharpe ratio por el número de
  configuraciones probadas"** (Deflated Sharpe Ratio, cubierto en
  capítulos 7 y 16) y que el libro **"usa walk-forward cross-validation
  en todo el libro"**. Es decir, usa la MISMA metodología estadística
  que `METHODOLOGY.md` de este laboratorio (DSR + walk-forward), por
  un autor independiente, con código y notebooks reproducibles vía
  Docker/`uv`, pinned dependencies y un script `verify_installation.py`
  + tests de notebooks corridos en CI.
- **Disponibilidad de código:** 22.7k stars, 1,193 commits, MIT. Un
  dataset (`daily_bars.parquet`) es propiedad de AlgoSeek y se
  redistribuye con permiso — ese dataset específico no es libremente
  redistribuible más allá de lo que el repo ya incluye.
- **Evaluación de reproducibilidad:** Alta — es el repo con mejor
  infraestructura de reproducibilidad de todo este catálogo (Docker
  pinneado, tests en CI).
- **Limitaciones:** Es material educativo, no un fondo ni una
  estrategia de producción — no publica un track record real de
  trading. El valor está en la metodología y los casos de estudio
  comparables, no en "copiar una estrategia ganadora".
- **Overlap con este lab:** Bajo en mecanismo, alto en metodología —
  vale la pena revisar cómo implementa DSR/walk-forward para contrastar
  contra el `METHODOLOGY.md` propio y detectar huecos.
- **Evidence tier:** **B** — sin un backtest de "la" estrategia del
  lab para comparar 1:1, pero la pieza más seria metodológicamente de
  este catálogo.

## R-C04 — QuantConnect/Lean

- **URL:** https://github.com/QuantConnect/Lean (verificado, pública, Apache-2.0)
- **Autor/org:** QuantConnect
- **Familia:** Motor de ejecución/backtesting multi-activo (no una
  estrategia en sí)
- **Qué implementa:** Motor event-driven en C#/Python, CLI vía
  `pip install lean` que corre backtests/optimización/live vía Docker,
  o build directo con .NET 10 SDK. Soporta forex y opciones entre
  otros (según topics del repo).
- **Disponibilidad de código:** 23.2k stars, 5.6k forks, Apache-2.0 —
  sí es genuinamente corrible localmente, con dos rutas documentadas.
- **Datos:** El motor no trae datos propios de mercado US gratis de
  calidad institucional — típicamente se usa con datos propios o del
  marketplace de QuantConnect Cloud (de pago).
- **Reproducibilidad:** Alta para el motor en sí; cualquier backtest
  específico depende de qué datos se le alimenten.
- **Overlap con este lab:** Este lab ya tiene su propio motor de
  producción (`algo_trading_platform`, referenciado en EXP-003/009)
  — LEAN sería redundante como motor, salvo que se quiera usar
  específicamente para acceder a su marketplace de "Alpha Streams" o
  notebooks de investigación compartidos (no verificado en detalle en
  esta sesión).
- **Nota:** `mlfinlab` (Hudson & Thames) aparece mencionado en la
  documentación de QuantConnect como disponible solo en QuantConnect
  Cloud — ver R-C06.
- **Evidence tier:** **C** — infraestructura madura, no es por sí
  misma una fuente de alfa.

## R-C05 — polakowo/vectorbt (edición community/open-source)

- **URL:** https://github.com/polakowo/vectorbt (verificado, pública)
- **Autor:** Oleg Polakow
- **Familia:** Librería de backtesting vectorizado (herramienta, no
  estrategia)
- **Qué implementa:** Backtesting vectorizado sobre pandas/NumPy/Numba
  (+ motor Rust opcional), indicadores, análisis de portafolio,
  walk-forward optimization, visualización Plotly.
- **Licencia:** El propio README se describe como "fair-code
  distribuido bajo Apache 2.0 con Commons Clause" — es decir, código
  abierto y gratis para usar, pero **no se puede vender un
  producto/servicio cuyo negocio principal sea este software**. No es
  OSI-open-source en sentido estricto, pero sí libremente usable para
  investigación interna como la de este lab.
- **Disponibilidad:** 10.3k stars, 1.4k forks, `pip install -U vectorbt`.
- **Edición PRO:** La edición de pago (no verificada en detalle aquí)
  añade paralelización, más integraciones de datos, optimización de
  portafolio, reconocimiento de patrones, órdenes límite y
  apalancamiento. La edición gratuita es sustancial pero no
  feature-complete.
- **Overlap:** Herramienta de infraestructura — no reemplaza el motor
  propio del lab, pero podría acelerar grids de parámetros si se
  evalúa su integración.
- **Evidence tier:** **C** — herramienta, no estrategia.

## R-C06 — hudson-and-thames/mlfinlab y arbitragelab

- **mlfinlab URL:** repositorio con documentación pública, pero **el
  código fuente NO está disponible gratis** — confirmado: el mirror
  público dice explícitamente "houses our documentation and doesn't
  contain the source code"; el código se distribuye solo a clientes
  que pagan licencia comercial (research@hudsonthames.org). No es
  open-source utilizable por este lab sin pago.
- **arbitragelab URL:** https://github.com/hudson-and-thames/arbitragelab
  — este SÍ se verificó como repo **público**, con licencia
  **BSD-3-Clause** visible en la página (contradice un hilo de 2024 en
  r/quant donde un cofundador de Hudson & Thames hablaba de pivotar a
  un modelo "open-core" con partes cerradas — la situación pudo
  cambiar desde entonces; verificar el archivo LICENSE exacto en el
  repo antes de usarlo en cualquier publicación). Implementa
  estrategias de mean-reversion/pairs trading basadas en
  investigación académica: cointegración, cópulas, métricas de
  distancia.
- **Evidence tier:** mlfinlab = **D** (no verificable sin pagar,
  afirmaciones de marketing no contrastables). arbitragelab = **C**
  (código real y gratis según lo verificado hoy, pero sin ningún
  backtest de resultados publicado en el README que se haya leído en
  esta sesión — se leyó solo la descripción, no el detalle de cada
  módulo).

## R-C07 — nkaz001/hftbacktest

- **URL:** https://github.com/nkaz001/hftbacktest (verificado, pública, MIT)
- **Autor:** nkaz001
- **Familia:** Market microstructure — backtesting de HFT/market
  making con reconstrucción de libro de órdenes L2/L3
- **Qué implementa:** Motor Python/Rust que modela latencia de feed y
  de orden, y posición en cola para simular fills de forma realista.
  Tutoriales incluidos: grid trading de alta frecuencia, market making
  estilo GLFT, market making basado en cola para activos de tick
  grande, y **market making con señal de order book imbalance**
  (tutorial titulado así, pero el contenido del tutorial no se leyó
  en detalle — solo el título se confirmó).
- **Disponibilidad de código:** 5.3k stars, 1.0k forks, MIT,
  `pip install hftbacktest` (Python 3.11+). El ejemplo rápido embebido
  en el propio README **tiene errores** (usa variables `np`, `BUY`,
  `SELL`, `GTX`, `LIMIT` sin definirlas/importarlas) — no copiar y
  pegar sin revisar el ejemplo completo del repo.
- **Datos necesarios:** Feeds tick-level L2/L3 completos — el lab NO
  tiene actualmente una fuente gratis de esto (ver limitación #4 de
  `EXISTING_EXPERIMENT_AUDIT.md`: historia intradía gratis limitada a
  ~2 años). Esto bloquea de inicio cualquier intento de reproducir
  microstructure real con datos gratuitos.
- **Reproducibilidad:** El propio README argumenta que el backtest
  debería reproducir resultados live, pero **no presenta ninguna
  validación cuantitativa de que efectivamente lo haga** — es una
  afirmación de diseño, no un resultado medido.
- **Overlap con este lab:** Cero — microstructure es una familia no
  cubierta (confirmado en la auditoría). Pero el bloqueo de datos es
  el mismo tipo de problema que ya paralizó EXP-012 (futuros) y
  EXP-019 (PEAD): sin fuente de datos gratis point-in-time de calidad
  suficiente, este hilo de investigación se queda en "no testeable"
  igual que esos.
- **Evidence tier:** **C** — herramienta seria, pero el requisito de
  datos tick-level L2/L3 es la limitación dura más citable de este
  catálogo para un inversor individual.

## R-C08 — OpenSourceAP/CrossSection (Open Source Asset Pricing)

- **URL:** https://github.com/OpenSourceAP/CrossSection (verificado,
  pública, GPL-2.0, 1.1k stars)
- **Autor:** Andrew Chen y Tom Zimmermann (paper 2021/2022, Critical
  Finance Review; también FEDS 2021-037)
- **Nota de coordinación interna:** esta es la MISMA fuente que
  probablemente cubren los Hilos A/B de este proyecto (papers
  académicos / fuentes de datos) — **no duplicar el análisis
  completo aquí**, solo se deja constancia de que el repo de código
  existe, es real y reproduce casi todos los predictores de retorno
  cross-sectional de la literatura académica, según afirma el propio
  README del paper.
- **Qué implementa:** Pipeline en 3 partes — `Signals/pyCode/` (Python,
  construye señales desde datos crudos), `Portfolios/Code/` (R,
  construye portafolios desde esas señales), `Shipping/Code/`
  (preparación de release, no necesaria para la mayoría de usuarios).
- **Disponibilidad de datos — el bloqueo real:** Reconstruir desde
  datos crudos requiere **credenciales WRDS de pago** (CRSP/Compustat)
  + API key de FRED. Esto es el mismo tipo de bloqueo que ya detuvo
  EXP-009 STR-005 (quality/value) en este lab por falta de fuente
  gratis de fundamentales point-in-time.
- **Camino sin WRDS:** Datos ya construidos (no el código corriendo)
  están disponibles gratis vía openassetpricing.com, un dataset en
  Hugging Face, paquetes de descarga en Python/R
  (`mk0417/open-asset-pricing-download`, PyPI: `openassetpricing`) y
  un navegador de documentación de señales. **Esto es importante**: el
  lab podría usar los retornos de portafolio YA calculados (sin correr
  el pipeline, sin pagar WRDS) para comparar sus propios hallazgos
  contra decenas de anomalías publicadas, sin necesidad de reproducir
  el pipeline completo.
- **Evidence tier:** **A** para la investigación académica subyacente
  (paper revisado por pares, data pública derivada); **C** para
  "correrlo nosotros mismos" dado el bloqueo de WRDS.

## Repos mencionados en el encargo y su estado verificado

| Repo | Estado verificado | Nota |
|---|---|---|
| QuantConnect/LEAN | Real, público, corrible (R-C04) | Ver arriba |
| Numerai | No es un repo de estrategia — es una plataforma de torneo; ver `QUANT_COMPETITIONS.md` | — |
| Open Source Asset Pricing (código propio) | Real, público (R-C08) | Posible duplicado de Hilo A/B — no profundizar más aquí |
| AI4Finance-Foundation/FinRL | Real, público, corrible (R-C01) | — |
| mlfinlab | Real como *documentación* pública; **código NO es gratis** (R-C06) | Confirmado: "no contiene el código fuente" |
| vectorbt | Real, público, "fair-code" no 100% OSI-open (R-C05) | — |
| backtrader (mementum) | Real, público, 24.0k stars, GPL-3.0 | **No se pudo confirmar fecha del último commit** desde el fetch — una página de PyPI de un fork (`backtrader2`) dice explícitamente que el repo original "se volvió inaccesible para fixes y mejoras", lo cual es evidencia indirecta (de un tercero, no del propio repo) de que está des-mantenido. No se encontró un banner oficial de "archived" en el repo mismo. |
| Microsoft/qlib | Real, público, activamente mantenido (R-C02) | 319 issues / 240 PRs abiertos — señal de carga de mantenimiento alta, no de abandono |
| Zipline (quantopian/zipline) | Real, público, **sin banner de archivado visible en el fetch**, pero el propio README admite que el equipo "puede no atender tu PR/issue en meses o incluso años" y la sección de instalación solo lista Python 2.7/3.5/3.6 (documentación claramente desactualizada) | El fork activo recomendado por la comunidad es `stefan-jansen/zipline-reloaded` (no verificado en detalle aquí — se encontró solo por referencia en búsqueda, no por fetch directo) |

## Repos independientes interesantes encontrados vía búsqueda (no verificados por fetch directo — señalar como tal)

- **initial-d/ml-quant-trading** — PyTorch, ML multi-factor con 213
  factores, bias correction, optimización de portafolio y backtesting
  vectorizado. MIT, ~54 stars (bajo). Tiene paper en arXiv
  (2507.07107). **No se hizo fetch directo del repo ni del paper en
  esta sesión** — solo se confirmó su existencia vía snippet de
  búsqueda. Evidence tier: **C**, pendiente de verificación más
  profunda si se decide seguir esta pista.
- **hidden-regime** (PyPI/GitHub, `github.com/hidden-regime/hidden-regime`)
  — paquete de detección de régimen con HMM (2-5 estados,
  Baum-Welch/Viterbi), MIT. **No verificado por fetch directo.**
  Evidence tier: **C**.
- **Sakeeb91/market-regime-detection** — HMM + scikit-learn/ruptures,
  el propio README (según snippet) dice ser **"solo para fines
  educativos"**. **No verificado por fetch directo.** Evidence tier: **C**.
- **PyPortfolioOpt (robertmartin8 / ahora bajo org PyPortfolio)** —
  librería de optimización de portafolio (mean-variance, Black-Litterman,
  Hierarchical Risk Parity), MIT, paper revisado en JOSS (Martin 2021).
  Relevante porque el lab ya probó Markowitz/Monte Carlo/CVaR en EXP-009
  STR-001/003 (ambos rechazados) — esta librería no cambiaría el
  resultado de fondo (el problema de EXP-009 no fue la implementación
  del optimizador sino que el CAGR resultante no superó a Equal Weight),
  pero sí podría simplificar la adición de Hierarchical Risk Parity,
  que el lab no probó explícitamente. Evidence tier: **B** (paper
  revisado, sin backtest propio de rentabilidad — es una herramienta).

## Conclusión del Hilo C (resumen honesto)

De los repos mencionados explícitamente en el encargo, **se verificaron
en vivo 8 de ellos por fetch directo de GitHub** (FinRL, qlib,
zipline, backtrader, vectorbt, LEAN, arbitragelab, CrossSection) más
2 adicionales encontrados por búsqueda (hftbacktest,
machine-learning-for-trading) y 1 confirmado como no-gratuito
(mlfinlab). Ninguno de los repos de infraestructura/ML genérica
(FinRL, qlib, vectorbt, LEAN, backtrader, zipline) publica un backtest
de estrategia específica con resultados verificables que compita
contra SPY — son **herramientas**, no estrategias. Los dos hallazgos
con mecanismo de alfa potencialmente nuevo para este lab son:
**arbitragelab/ArbitrageLab** (pairs trading/cointegración — familia
cero-experimentos confirmada) y **hftbacktest** (microstructure —
también familia cero-experimentos, pero bloqueada de inicio por falta
de datos tick-level gratis, igual que ya bloqueó EXP-012/EXP-019).
`machine-learning-for-trading` de Stefan Jansen no es una estrategia
sino la referencia metodológica más alineada con el propio
`METHODOLOGY.md` del lab que se encontró en esta búsqueda.
