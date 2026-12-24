# Project Alpha Hunter — Thread A: Academic Literature Survey

Compilado mediante búsquedas web reales (motor de búsqueda, no memoria del
modelo) el 2026-12-24. Cada entrada cita una URL que apareció efectivamente
en los resultados de búsqueda. Cuando una afirmación proviene solo de un
resumen/snippet y no del texto completo verificado, se marca explícitamente
como "según resumen/snippet, no texto completo". Ningún paper, autor o
resultado numérico de este documento fue inventado — donde la búsqueda no
dio información suficiente (ej. frecuencia exacta de datos, journal final,
fecha exacta), se dice "no verificado" en vez de rellenar un valor plausible.

Cruce de duplicidad: ver `EXISTING_EXPERIMENT_AUDIT.md` (22
experimentos/sub-líneas, EXP-000 a EXP-022) para el detalle de qué ya corrió
este laboratorio.

---

## AP-01 — Anomalies and Market Efficiency (survey)
- **Título:** "Anomalies and Market Efficiency"
- **Fuente original:** NBER Working Paper 9277 (capítulo de handbook)
- **Autor(es):** G. William Schwert
- **Fecha de publicación:** 2002
- **URL:** https://www.nber.org/papers/w9277.pdf
- **Familia de estrategia:** Survey general de anomalías (no es una estrategia ejecutable por sí misma)
- **Hipótesis económica:** Muchas anomalías documentadas (tamaño, valor, fin de semana, dividend yield) se debilitan o desaparecen después de ser publicadas, consistente con que el mercado aprende y arbitra la ineficiencia, o con que eran artefactos de minería de datos.
- **CAGR/Sharpe/Drawdown reportado:** No reportado (survey, no backtest propio).
- **Evidencia out-of-sample:** Sí — es el antecedente directo de la literatura de "decaimiento post-publicación" (ver AP-18, AP-19). El propio abstract afirma que el efecto tamaño, valor, fin de semana y dividend yield parecen haberse debilitado o desaparecido tras ser destacados académicamente.
- **Código/datos disponibles:** No aplica (survey).
- **Limitaciones conocidas:** El propio autor aclara que no pretende ser un survey exhaustivo de toda la literatura de eficiencia de mercado.
- **Solapamiento con este laboratorio:** Transversal — es el marco conceptual detrás de por qué ninguna variación convencional de indicador (RSI/MACD/medias) debería funcionar hoy; no solapa con un experimento específico.
- **Nivel de evidencia:** A (paper académico citado ampliamente, mecanismo bien documentado, aunque es un survey y no una estrategia).

---

## AP-02 — "...and the Cross-Section of Expected Returns"
- **Título:** "…and the Cross-Section of Expected Returns"
- **Fuente original:** NBER Working Paper 20592 (2014); publicado en *Review of Financial Studies*, 2016, vol. 29, no. 1, pp. 5–68
- **Autor(es):** Campbell R. Harvey, Yan Liu, Heqing Zhu
- **Fecha de publicación:** Octubre 2014 (NBER); 2016 (RFS)
- **URL:** https://www.nber.org/papers/w20592 ; https://www.nber.org/papers/w20592.pdf
- **Familia de estrategia:** Cross-sectional asset pricing / metodología de validación estadística
- **Hipótesis económica:** No es una anomalía de rendimiento en sí, sino un marco de múltiples pruebas: con cientos de factores publicados, el umbral de significancia convencional (t≈2.0) es demasiado laxo; un factor nuevo debería exigir un t-ratio ≈3.0.
- **CAGR/Sharpe/Drawdown reportado:** No reportado (metodológico).
- **Evidencia out-of-sample:** El paper proyecta los umbrales de significancia 20 años hacia adelante asumiendo que el ritmo de "producción" de factores continúa.
- **Código/datos disponibles:** Los autores mantienen una lista de factores (hoja de cálculo en el sitio de Harvey en Duke, no verificada en esta búsqueda).
- **Limitaciones conocidas:** Es un marco estadístico, no reproduce ninguna anomalía específica; asume que la tasa de "minería" histórica es representativa del futuro.
- **Solapamiento con este laboratorio:** Directamente relevante a la regla de "no optimizar hasta encontrar artificialmente un 20% CAGR" — este paper es la justificación académica formal de por qué ese enfoque es estadísticamente inválido. No corresponde a ningún EXP específico, pero valida la metodología de DSR/bootstrap/placebo que ya usa el lab (EXP-003 a EXP-022).
- **Nivel de evidencia:** A.

---

## AP-03 — Factor Momentum and the Momentum Factor
- **Título:** "Factor Momentum and the Momentum Factor"
- **Fuente original:** NBER Working Paper 25551 (2019); publicado en *Journal of Finance*, 2022, vol. 77, no. 3, pp. 1877–1919
- **Autor(es):** Sina Ehsani, Juhani T. Linnainmaa
- **Fecha de publicación:** Febrero 2019 (NBER); 2022 (JoF)
- **URL:** https://www.nber.org/papers/w25551.pdf
- **Familia de estrategia:** Momentum de factores (no momentum de precio individual)
- **Hipótesis económica:** La mayoría de los factores de riesgo/estilo (value, size, profitability, etc.) tienen retornos positivamente autocorrelacionados mes a mes; el momentum de acciones individuales sería un subproducto de ese "factor momentum" agregado, no un factor de riesgo separado.
- **CAGR/Sharpe/Drawdown reportado:** No reportado en el resumen disponible (se requeriría el paper completo para las cifras exactas de Sharpe del factor momentum).
- **Evidencia out-of-sample:** Un paper de seguimiento en arXiv (2020, con un conjunto de factores distinto) encontró factor momentum presente, pero subsumido por el momentum de acciones individuales al excluir el último mes de retornos. Una tesis de maestría (J.W. Voorwinden, Erasmus) reportó que el factor momentum es robusto a la construcción de la estrategia, pero no encontró evidencia de que explique otras estrategias de momentum de acciones — contradiciendo a Ehsani-Linnainmaa.
- **Código/datos disponibles:** No verificado en esta búsqueda (no se confirmó repositorio público).
- **Limitaciones conocidas:** Evidencia mixta en réplicas independientes (ver arriba); el mecanismo exacto (qué explica a qué) está en disputa en la literatura post-2019.
- **Solapamiento con este laboratorio:** Relacionado pero DISTINTO de EXP-002/005/009-STR-004/011-A (momentum de precio de un activo). El lab nunca ha probado momentum de los factores de riesgo en sí — genuinamente nuevo.
- **Nivel de evidencia:** B (evidencia académica sólida pero con réplicas contradictorias documentadas).

---

## AP-04 — Pairs Trading: Performance of a Relative-Value Arbitrage Rule
- **Título:** "Pairs Trading: Performance of a Relative-Value Arbitrage Rule"
- **Fuente original:** NBER Working Paper 7032 (1999); publicado en *Review of Financial Studies*, 2006, vol. 19, no. 3, pp. 797–827
- **Autor(es):** Evan G. Gatev, William N. Goetzmann, K. Geert Rouwenhorst
- **Fecha de publicación:** 1999 (NBER, datos 1962-1997); 2006 (RFS, datos 1962-2002)
- **URL:** https://nber.org/papers/w7032 ; https://c.mql5.com/forextsd/forum/208/Pairs%20Trading%20-%20Performance%20of%20a%20Relative%20Value%20Arbitrage%20Rule.pdf
- **Familia de estrategia:** Arbitraje estadístico / pairs trading / cointegración por distancia
- **Hipótesis económica:** Acciones que son sustitutos cercanos (precios históricos normalizados con distancia mínima) sufren desviaciones temporales de precio relativo que se corrigen; comprar la pierna barata y vender la cara captura esa reversión de mispricing de corto plazo, no reversión de mercado genérica.
- **CAGR/Sharpe/Drawdown reportado:** Retornos excedentes anualizados promedio reportados de hasta ~11% (RFS) / ~12% (NBER working paper) para portafolios self-financing de pares. Sharpe no confirmado en el resumen disponible.
- **Evidencia out-of-sample:** El propio paper reconoce que parte de las ganancias podría deberse a efectos de microestructura de mercado, no a mispricing económico puro.
- **Código/datos disponibles:** No hay repositorio de código oficial de los autores verificado en esta búsqueda; existen múltiples implementaciones de terceros no verificadas (ej. resumen secundario de Alpha Architect con reglas operativas — top 20 pares mensuales, apertura a 2 desviaciones estándar — pero ese detalle NO proviene del abstract original y debe verificarse contra el texto completo).
- **Limitaciones conocidas:** Resultados de 1962-2002, régimen de mercado y costos de transacción muy distintos a hoy; la selección de pares por distancia es intensiva en datos point-in-time; el efecto puede estar contaminado por microestructura (bid-ask bounce).
- **Solapamiento con este laboratorio:** **NO cubierto por ningún experimento** — el audit confirma "cero experimentos" en stat arb/cointegración/pairs trading. Es la familia de estrategia más claramente nueva de todo este survey.
- **Nivel de evidencia:** A (paper fundacional, ampliamente citado, publicado en journal top), aunque con advertencia explícita de los propios autores sobre microestructura.

---

## AP-05 — Empirical Asset Pricing via Machine Learning
- **Título:** "Empirical Asset Pricing via Machine Learning"
- **Fuente original:** NBER Working Paper 25398 (2018); publicado en *Review of Financial Studies*, 2020, vol. 33, no. 5, pp. 2223–2273
- **Autor(es):** Shihao Gu, Bryan Kelly, Dacheng Xiu
- **Fecha de publicación:** 2018 (NBER); 2020 (RFS)
- **URL:** https://nber.org/papers/w25398 ; https://www.nber.org/papers/w25398.pdf
- **Familia de estrategia:** Machine learning para pricing de activos / selección de factores
- **Hipótesis económica:** Los retornos esperados dependen de interacciones no lineales entre características (momentum, liquidez, volatilidad) que los métodos lineales clásicos (regresiones Fama-MacBeth) no capturan; árboles de decisión y redes neuronales explotan esas interacciones.
- **CAGR/Sharpe/Drawdown reportado:** El resumen reporta ganancias económicas grandes para inversores que usan los pronósticos de ML, "en algunos casos duplicando" el desempeño de estrategias de regresión líder en la literatura — cifra cualitativa, no un CAGR/Sharpe exacto confirmado en el abstract disponible.
- **Evidencia out-of-sample:** El diseño del estudio es explícitamente out-of-sample (entrenamiento/prueba separados); árboles y redes neuronales son los métodos ganadores.
- **Código/datos disponibles:** No verificado en esta búsqueda si los autores liberaron código; existen implementaciones de terceros no verificadas.
- **Limitaciones conocidas:** Riesgo de sobreajuste con datos de alta dimensionalidad; requiere Compustat/CRSP point-in-time con decenas de características por acción — barrera de datos y cómputo no trivial para un inversor individual.
- **Solapamiento con este laboratorio:** El audit nota explícitamente que "ML para selección de factores... está fuera de alcance v1 en EXP-011/EXP-013 por el antecedente de sobreajuste de ADR 0033" — es decir, el lab decidió evitar esta familia, no que ya la haya probado y rechazado con evidencia. Vale la pena reabrir la discusión con un diseño anti-sobreajuste más estricto (ver recomendaciones).
- **Nivel de evidencia:** A (journal top, ampliamente replicado en la industria), con la salvedad de que reproducirlo íntegro requiere datos fundamentales que el lab ya documentó no tener gratis (mismo bloqueo que EXP-009 STR-005).

---

## AP-06 — Revisión sistemática: Deep Learning para gestión de portafolios
- **Título:** Revisión de literatura sobre deep learning en gestión de portafolios (incluye RL)
- **Fuente original:** Revisión sistemática 2023-24 (Novykov, Bilson, Gepp, Harris, Vanstone); journal exacto no confirmado en esta búsqueda
- **Autor(es):** Novykov, Bilson, Gepp, Harris, Vanstone (nombres completos no confirmados en el snippet)
- **Fecha de publicación:** 2023–2024
- **URL:** https://econpapers.repec.org/RePEc:eme:jalpps:jal-07-2023-0119 (coincide con journal Emerald, DOI JAL-07-2023-0119)
- **Familia de estrategia:** Deep reinforcement learning aplicado a construcción de portafolios
- **Hipótesis económica:** Un agente de RL puede aprender políticas de asignación de pesos directamente de datos de mercado sin especificar a mano un modelo de retornos esperados.
- **CAGR/Sharpe/Drawdown reportado:** No reportado (es meta-análisis de múltiples papers, no un backtest propio).
- **Evidencia out-of-sample:** Los propios autores señalan como problema abierto la falta de balance riesgo-retorno consistente y la variabilidad de elección de datos entre estudios — es decir, el campo tiene un problema reconocido de generalización.
- **Código/datos disponibles:** No aplica (revisión).
- **Limitaciones conocidas:** Dominancia de RL en el campo pero con "oportunidades de investigación futura" explícitamente abiertas (mejor balance riesgo-retorno, reducción de dimensionalidad, generación directa de pesos, elección de datos consistente) — es decir, los propios revisores dicen que el estado del arte no está resuelto.
- **Solapamiento con este laboratorio:** No cubierto — el lab nunca ha probado RL para asignación de portafolio (solo Markowitz/Monte Carlo/CVaR/Risk Parity clásicos en EXP-008/EXP-009).
- **Nivel de evidencia:** C (survey de un campo con admitida falta de rigor metodológico consistente entre estudios individuales; útil como mapa, no como evidencia de que algo funciona).

---

## AP-07 — A Tug of War: Overnight versus Intraday Expected Returns
- **Título:** "A Tug of War: Overnight Versus Intraday Expected Returns"
- **Fuente original:** Working paper 2015; publicado en *Journal of Financial Economics*, 2019, vol. 134, pp. 192–213
- **Autor(es):** Dong Lou, Christopher Polk, Spyros Skouras
- **Fecha de publicación:** 2015 (working paper); 2019 (JFE)
- **URL:** https://personal.lse.ac.uk/polk/research/TugOfWar.pdf ; https://researchonline.lse.ac.uk/id/eprint/119010
- **Familia de estrategia:** Descomposición overnight vs. intradía
- **Hipótesis económica:** Heterogeneidad entre tipos de inversores (ej. institucionales vs. minoristas, que operan en momentos distintos del día) hace que ciertas primas de riesgo/mispricing se concentren casi exclusivamente en el tramo overnight (cierre→apertura) y no en el tramo intradía.
- **CAGR/Sharpe/Drawdown reportado:** No reportado en cifras exactas en el resumen disponible; el hallazgo cualitativo es que "prácticamente todo el retorno anormal de estrategias de momentum ocurre overnight", mientras que otras estrategias de trading que consideran generan su retorno anormal intradía.
- **Evidencia out-of-sample:** No confirmado explícitamente en el resumen si el paper reporta una muestra de validación separada.
- **Código/datos disponibles:** No verificado.
- **Limitaciones conocidas:** El mecanismo propuesto (heterogeneidad de clientela) es una interpretación, no una prueba causal directa.
- **Solapamiento con este laboratorio:** **Coincide exactamente con EXP-021 (Overnight Alpha)**, que el audit clasifica como "Not tested — propuesta registrada, sin bloqueo de datos, lista para auditar". Este paper es la evidencia académica directa que EXP-021 necesitaba antes de correr — momentum específicamente parece ser el mecanismo con mejor evidencia overnight, lo cual conecta con el momentum ya estudiado por el lab (EXP-002/005/009/011-A) pero en un tramo horario nunca aislado.
- **Nivel de evidencia:** A (journal top, JFE), con la salvedad de que el mecanismo causal es interpretativo.

---

## AP-08 — The Day Destroys the Night, Night Extends the Day (clientele y prima de riesgo del mercado agregado)
- **Título:** "The Day Destroys the Night, Night Extends the Day: A Clientele Perspective on Equity Premium Variation"
- **Fuente original:** Working paper, versión 2022 y revisión FMG Discussion Paper 961 (2026)
- **Autor(es):** Dong Lou, Christopher Polk, Spyros Skouras (mismos autores que AP-07, extensión al mercado agregado)
- **Fecha de publicación:** 2022 (versión citada); revisión fechada 2026
- **URL:** https://www.fmg.ac.uk/sites/default/files/2026-07/DP961.pdf ; https://personal.lse.ac.uk/POLK/research/LPS_ClientelePerspectiveOnEquityPremium_20260603.pdf
- **Familia de estrategia:** Timing overnight/intradía del mercado agregado (no cross-sectional, es time-series sobre el índice)
- **Hipótesis económica:** Los retornos overnight suavizados del mercado predicen negativamente los retornos close-to-close posteriores, principalmente vía reversión intradía — y a la inversa, los retornos intradía predicen positivamente los retornos overnight posteriores. Interpretado como un efecto de clientelas de inversores distintas operando en cada tramo.
- **CAGR/Sharpe/Drawdown reportado:** R² trimestral reportado de más de 14% para la predicción de retornos close-to-close a partir de retornos overnight suavizados — cifra de poder predictivo, no de CAGR/Sharpe de una estrategia ejecutable.
- **Evidencia out-of-sample:** No confirmado en el resumen disponible si incluye una ventana de prueba separada explícita.
- **Código/datos disponibles:** No verificado.
- **Limitaciones conocidas:** Es un hallazgo de predictibilidad en retornos del ÍNDICE agregado (ej. SPY), no de una estrategia cross-sectional de selección de acciones — convertirlo en señal ejecutable (timing de exposición a SPY por tramo horario) es un paso adicional no resuelto por el paper.
- **Solapamiento con este laboratorio:** Relacionado con EXP-021 (Overnight Alpha, no corrido) y con EXP-001/EXP-013 (régimen macro/overlay), pero aplicado específicamente a la descomposición de tramo horario del benchmark SPY — ángulo no explorado por ningún experimento.
- **Nivel de evidencia:** B (mismos autores de alto nivel que AP-07, pero versión aún en discussion paper, no confirmada como publicada en journal arbitrado en esta búsqueda).

---

## AP-09 — Post-Earnings-Announcement Drift: Delayed Price Response or Risk Premium?
- **Título:** "Post-Earnings-Announcement Drift: Delayed Price Response or Risk Premium?"
- **Fuente original:** *Journal of Accounting Research*, 1989, vol. 27, pp. 1–36
- **Autor(es):** Victor L. Bernard, Jacob K. Thomas
- **Fecha de publicación:** 1989
- **URL:** https://econpapers.repec.org/RePEc:bla:joares:v:27:y:1989:i::p:1-36 (listado bibliográfico; no se encontró PDF de texto completo gratis en esta búsqueda)
- **Familia de estrategia:** Post-Earnings Announcement Drift (PEAD)
- **Hipótesis económica:** El mercado reacciona de forma incompleta a sorpresas de resultados (earnings surprises); el precio sigue derivando en la dirección de la sorpresa durante varias semanas/meses después del anuncio, consistente con una respuesta de precio retrasada más que (exclusivamente) con una prima de riesgo no modelada.
- **CAGR/Sharpe/Drawdown reportado:** No reportado en el resumen disponible (no se accedió al texto completo).
- **Evidencia out-of-sample:** El fenómeno fue documentado originalmente por Ball & Brown (1968) y examinado en detalle por Bernard & Thomas; una revisión de 2020 (Josef Fink, Universidad de Graz) cubre 215 papers publicados + 7 working papers sobre el tema, y un paper de 2021 (Charles Martineau, "Rest in Peace Post-Earnings-Announcement Drift") argumenta que el efecto se ha desvanecido en gran medida en mercados modernos — ver AP-10.
- **Código/datos disponibles:** No aplica / no verificado (paper de 1989, pre-datos abiertos).
- **Limitaciones conocidas:** No se pudo verificar el texto completo ni cifras exactas en esta búsqueda — el acceso requiere Wiley/biblioteca. El propio dato de que existe un debate de 35+ años (incluida la evidencia de desvanecimiento de AP-10) es la limitación más importante.
- **Solapamiento con este laboratorio:** Coincide con **EXP-019 (PEAD)**, clasificado por el audit como "Not tested — bloqueado, requiere estimaciones de analistas point-in-time gratis (no encontradas)". Nota importante: el PEAD clásico de Bernard-Thomas usa la SORPRESA DE RESULTADOS REALIZADA (reportado vs. expectativa estadística simple, ej. SUE — standardized unexpected earnings), no necesariamente estimaciones de analistas en tiempo real — esto podría destrabar parcialmente el bloqueo de datos de EXP-019 si se usa SUE en vez de consenso de analistas point-in-time.
- **Nivel de evidencia:** A (paper fundacional, journal arbitrado, décadas de replicación), con la salvedad fuerte de AP-10 sobre decaimiento reciente.

---

## AP-10 — Rest in Peace Post-Earnings Announcement Drift
- **Título:** "Rest in Peace Post-Earnings Announcement Drift"
- **Fuente original:** Paper 2021 (venue exacto no confirmado en esta búsqueda — citado como trabajo de Charles Martineau)
- **Autor(es):** Charles Martineau
- **Fecha de publicación:** 2021
- **URL:** No se obtuvo URL directa en esta búsqueda — mencionado en https://static.uni-graz.at/fileadmin/sowi/Working_Paper/2020-04_Fink.pdf como referencia relacionada; requiere búsqueda adicional para confirmar URL primaria.
- **Familia de estrategia:** Decaimiento post-publicación de PEAD
- **Hipótesis económica:** El PEAD, uno de los efectos más replicados de las finanzas, se habría arbitrado casi por completo en mercados modernos — ejemplo directo de la tesis de McLean-Pontiff (AP-18) aplicada a una anomalía específica.
- **CAGR/Sharpe/Drawdown reportado:** No reportado (no se verificó texto completo).
- **Evidencia out-of-sample:** Es en sí mismo un estudio de decaimiento out-of-sample/post-publicación.
- **Código/datos disponibles:** No verificado.
- **Limitaciones conocidas:** **No se pudo verificar la URL primaria ni el journal de publicación en esta búsqueda** — se reporta aquí solo como referencia de segunda mano encontrada en otro paper; debe confirmarse antes de citarlo con autoridad.
- **Solapamiento con este laboratorio:** Relevante como advertencia directa para EXP-019 — si el lab decide destrabar PEAD, debe testear la versión moderna, no asumir que las cifras de los años 80-90 siguen vigentes.
- **Nivel de evidencia:** D (referencia de segunda mano, no verificada directamente — se incluye solo por transparencia y como advertencia, no como pilar de ninguna recomendación).

---

## AP-11 — Variance Risk Premia
- **Título:** "Variance Risk Premia"
- **Fuente original:** *Review of Financial Studies*, 2009
- **Autor(es):** Peter Carr, Liuren Wu
- **Fecha de publicación:** 2009
- **URL:** https://engineering.nyu.edu/sites/default/files/2019-01/CarrReviewofFinStudiesMarch2009-a.pdf
- **Familia de estrategia:** Prima de riesgo de volatilidad (VRP) — varianza implícita vs. realizada
- **Hipótesis económica:** Los inversores pagan una prima por seguro contra sorpresas de volatilidad; la varianza implícita (swap rate sintético derivado de opciones) excede sistemáticamente la varianza realizada, generando una prima capturable vendiendo volatilidad (ej. short variance swap / short straddle).
- **CAGR/Sharpe/Drawdown reportado:** No reportado en cifras exactas en el resumen disponible.
- **Evidencia out-of-sample:** Construido sobre un dataset grande de opciones (5 índices bursátiles + 35 acciones individuales), pero el resumen no confirma una partición explícita in/out-of-sample.
- **Código/datos disponibles:** No verificado — requiere datos de opciones (OptionMetrics u equivalente), barrera de costo relevante para un inversor individual.
- **Limitaciones conocidas:** Vender volatilidad sistemáticamente expone a colas de pérdida extrema (crashes) — riesgo de cola asimétrico bien documentado en la literatura de volatilidad (no es gratis el "carry" de VRP).
- **Solapamiento con este laboratorio:** **No cubierto por ningún experimento** — el audit confirma "Volatility risk premium (implied vs. realized) — cero experimentos" y aclara que EXP-012 solo cubre momentum en futuros, no VRP ni carry.
- **Nivel de evidencia:** A (journal top, paper fundacional de la literatura de VRP).

---

## AP-12 — Expected Stock Returns and Variance Risk Premia
- **Título:** "Expected Stock Returns and Variance Risk Premia"
- **Fuente original:** CREATES working paper 2008 (RP08-48); publicado en *Review of Financial Studies*, 2009
- **Autor(es):** Tim Bollerslev, George Tauchen, Hao Zhou
- **Fecha de publicación:** 2008 (working paper); 2009 (RFS)
- **URL:** https://repec.econ.au.dk/repec/creates/rp/08/rp08_48.pdf
- **Familia de estrategia:** VRP aplicado a timing del mercado agregado (no cross-sectional)
- **Hipótesis económica:** La brecha entre varianza implícita (libre de modelo) y varianza realizada predice retornos futuros del mercado accionario — una estrategia de timing basada en la razón implícita/histórica mejora el Sharpe frente a exposición constante al S&P 500.
- **CAGR/Sharpe/Drawdown reportado:** La estrategia de timing basada en esta razón reportó, según el resumen disponible, aproximadamente duplicar el Sharpe ratio frente a exposición constante al S&P 500 — cifra cualitativa de un snippet, no confirmada contra el texto íntegro del paper.
- **Evidencia out-of-sample:** No confirmado explícitamente en el resumen disponible.
- **Código/datos disponibles:** Requiere datos de volatilidad implícita (VIX histórico, gratis) y varianza realizada (computable de precios diarios, gratis) — a diferencia de AP-11, esta versión del VRP es potencialmente accesible sin pagar por datos de opciones completos.
- **Limitaciones conocidas:** El resumen disponible no permite confirmar robustez fuera de muestra ni el período exacto de prueba.
- **Solapamiento con este laboratorio:** No cubierto — relacionado conceptualmente con EXP-001/EXP-013 (régimen macro/overlay) pero usando VIX/varianza realizada como señal de timing, ángulo nunca probado por el lab.
- **Nivel de evidencia:** B (journal top, pero cifra de desempeño verificada solo vía snippet, no texto completo).

---

## AP-13 — Carry
- **Título:** "Carry"
- **Fuente original:** NBER Working Paper 19325 (2013); publicado en *Journal of Financial Economics*, 2018, vol. 127, issue 2, pp. 197–225
- **Autor(es):** Ralph S.J. Koijen, Tobias J. Moskowitz, Lasse Heje Pedersen, Evert B. Vrugt
- **Fecha de publicación:** 2013 (NBER); 2018 (JFE)
- **URL:** https://www.nber.org/papers/w19325 ; https://www.nber.org/papers/w19325.pdf
- **Familia de estrategia:** Carry (commodities, divisas, renta fija, índices accionarios, bonos)
- **Hipótesis económica:** El "carry" (retorno de mantener una posición de futuros si el precio no cambia) es observable ex ante sin necesidad de un modelo de pricing de activos, a diferencia de la apreciación esperada del precio; comprar activos de carry alto y vender los de carry bajo captura una prima consistente a través de clases de activo.
- **CAGR/Sharpe/Drawdown reportado:** No confirmado en cifras exactas en el resumen disponible.
- **Evidencia out-of-sample:** El paper testea explícitamente si el retorno de carry es explicado por otros factores globales conocidos (value, momentum, time-series momentum) — diseño que busca distinguir carry genuino de exposición disfrazada a factores ya conocidos.
- **Código/datos disponibles:** Requiere datos de futuros multi-clase de activo (índices, commodities, FX, tasas) — la misma barrera de infraestructura que el audit documenta para EXP-012 ("Futures Alpha", LOCKED por infraestructura de datos sin construir).
- **Limitaciones conocidas:** Necesita curva de futuros completa (no solo el contrato front-month) para calcular carry correctamente — dato más difícil de conseguir gratis que solo precios spot/front-month.
- **Solapamiento con este laboratorio:** **No cubierto** — el audit es explícito: "Futures carry / term structure (roll yield, contango/backwardation) — cero experimentos (EXP-012 solo cubre momentum en futuros, no carry)". Si el lab decide invertir en infraestructura de datos de futuros para destrabar EXP-012, carry debería añadirse al mismo esfuerzo de datos en vez de ser un proyecto aparte.
- **Nivel de evidencia:** A (journal top, autores de primer nivel, ampliamente citado).

---

## AP-14 — Dangers of Data Mining: The Case of Calendar Effects in Stock Returns
- **Título:** "Dangers of Data Mining: The Case of Calendar Effects in Stock Returns"
- **Fuente original:** *Journal of Econometrics*, 2001 (según referencia secundaria en Wikipedia, no verificado contra el journal directamente en esta búsqueda)
- **Autor(es):** Ryan Sullivan, Allan Timmermann, Halbert White
- **Fecha de publicación:** 2001
- **URL:** No se obtuvo URL primaria directa en esta búsqueda (referencia encontrada vía https://Www.Wikipedia.org/wiki/Calendar_effect) — **requiere verificación adicional antes de citar con autoridad**.
- **Familia de estrategia:** Efectos de calendario (día de la semana, fin de mes, enero, etc.)
- **Hipótesis económica:** La mayoría de los patrones de calendario documentados en la literatura NO son estadísticamente significativos una vez que se corrige por el hecho de que fueron descubiertos probando cientos de reglas de calendario posibles ("data snooping").
- **CAGR/Sharpe/Drawdown reportado:** No reportado.
- **Evidencia out-of-sample:** Es, en esencia, un estudio de robustez estadística contraria a la mayoría de los papers de efectos de calendario previos — contraargumento directo contra Hansen & Lunde (2003), quienes en 10 países reportaron que los efectos siguen siendo significativos tras controlar por data mining.
- **Código/datos disponibles:** No verificado.
- **Limitaciones conocidas:** **No se verificó la URL primaria del journal en esta búsqueda** — la evidencia de calendario en general es mixta y depende fuertemente de la muestra/método, como reconoce la propia literatura secundaria encontrada.
- **Solapamiento con este laboratorio:** El lab menciona explícitamente que "no quiere continuar generando variaciones de RSI/MACD/medias convencionales" — los efectos de calendario caen en una categoría similar de baja probabilidad de alfa genuino hoy, dado el consenso mixto-a-escéptico de la literatura. Se incluye aquí por completitud del encargo, pero con evidencia tier C.
- **Nivel de evidencia:** C (evidencia académica contradictoria entre papers, y la fuente primaria de esta entrada no fue verificada directamente).

---

## AP-15 — The Price Impact of Institutional Herding
- **Título:** "The Price Impact of Institutional Herding"
- **Fuente original:** *Review of Financial Studies*, 2011, vol. 24, no. 3, pp. 892–925
- **Autor(es):** Amil Dasgupta, Andrea Prat, Mila Verardo
- **Fecha de publicación:** 2011
- **URL:** https://personal.lse.ac.uk/VERARDOM/papers/PriceImpactHerding_RFS11.pdf
- **Familia de estrategia:** Comportamiento de inversores institucionales / herding
- **Hipótesis económica:** Gestores de fondos con preocupación de carrera profesional imitan las operaciones pasadas de otros; intermediarios con poder de mercado explotan esa imitación, lo que predice retornos de CORTO plazo más altos pero retornos de LARGO plazo más bajos en las acciones con herding institucional alto.
- **CAGR/Sharpe/Drawdown reportado:** No reportado (el hallazgo es de predictibilidad de signo, no de una estrategia con métricas de riesgo-retorno reportadas en el resumen).
- **Evidencia out-of-sample:** No confirmado en el resumen disponible.
- **Código/datos disponibles:** Requiere datos de holdings institucionales (13F u equivalente) — dato disponible públicamente con rezago trimestral en EE.UU. (SEC 13F), pero con las limitaciones habituales de point-in-time que el audit ya documenta como fricción en otros experimentos.
- **Limitaciones conocidas:** El modelo es teórico-empírico (predicciones testables ligadas a un modelo de microestructura con intermediarios con poder de mercado) — convertirlo en señal ejecutable requiere datos de holdings 13F procesados.
- **Solapamiento con este laboratorio:** No cubierto directamente — el lab tiene EXP-006 (reconstrucción de 5 traders de eToro individuales, CERRADO sin alfa), que es conceptualmente adyacente pero a escala individual/retail, no institucional. Este paper apunta a una fuente de datos distinta (13F) nunca explorada.
- **Nivel de evidencia:** B (journal top, pero convertir el hallazgo en señal ejecutable requiere trabajo adicional de datos no provisto por el paper mismo).

---

## AP-16 — Illiquidity and Stock Returns: Cross-Section and Time-Series Effects
- **Título:** "Illiquidity and Stock Returns: Cross-Section and Time-Series Effects"
- **Fuente original:** *Journal of Financial Markets*, 2002
- **Autor(es):** Yakov Amihud
- **Fecha de publicación:** 2002
- **URL:** https://www.cis.upenn.edu/~mkearns/finread/amihud.pdf
- **Familia de estrategia:** Prima de liquidez (illiquidity premium)
- **Hipótesis económica:** Acciones menos líquidas (medidas por el ratio |retorno diario|/volumen en dólares, "ILLIQ") exigen un retorno esperado mayor como compensación por el costo de entrar/salir de la posición; además, la iliquidez esperada agregada del mercado predice retornos excedentes del mercado en el tiempo.
- **CAGR/Sharpe/Drawdown reportado:** No reportado en cifras exactas; se reporta que ILLIQ tiene un efecto positivo y altamente significativo sobre los retornos en acciones NYSE 1964-1997.
- **Evidencia out-of-sample:** Un follow-up del propio Amihud (2019, *Critical Finance Review*, "Illiquidity and Stock Returns: A Revisit") encuentra que la prima de iliquidez se mantiene positiva y significativa a lo largo de 63 años de muestra, aunque MÁS BAJA en el período posterior al paper original de 2002 — evidencia directa, del propio autor, de decaimiento post-publicación.
- **Código/datos disponibles:** ILLIQ es computable con datos diarios estándar de precio y volumen (gratis, ej. Yahoo/Polygon) — baja barrera de datos comparado con otras anomalías de este survey.
- **Limitaciones conocidas:** El propio autor documenta la caída post-2002 de la magnitud del efecto — señal de alpha decay reconocida en la literatura original, no solo por terceros.
- **Solapamiento con este laboratorio:** No cubierto directamente, aunque tangente a universos de small/micro-cap ya tocados en EXP-004/EXP-017 (ambos REJECTED) — la diferencia es que estos experimentos usaron presión short/float, no iliquidez de volumen en dólares.
- **Nivel de evidencia:** A (journal fundacional, con decaimiento post-publicación reconocido por el propio autor — tier A con descuento esperado de magnitud).

---

## AP-17 — What Happened to the Quants in August 2007?
- **Título:** "What Happened to the Quants in August 2007?"
- **Fuente original:** NBER Working Paper 14465, noviembre 2008
- **Autor(es):** Amir E. Khandani, Andrew W. Lo
- **Fecha de publicación:** 2008
- **URL:** https://nber.org/system/files/working_papers/w14465/w14465.pdf
- **Familia de estrategia:** Crowding de factores / riesgo sistémico de estrategias cuantitativas
- **Hipótesis económica:** El colapso de agosto de 2007 en fondos long/short cuantitativos se originó por el desenrollado (unwind) forzado de posiciones apalancadas y "crowded" (compartidas por muchos fondos con estrategias similares, ej. contrarian), generando impacto de precio en cascada — no fue causado por un cambio fundamental en los activos subyacentes.
- **CAGR/Sharpe/Drawdown reportado:** El paper usa retornos simulados de una estrategia contrarian de equities para ilustrar el patrón de pérdida/recuperación; no reporta un CAGR de estrategia recomendada (es un estudio forense de un evento, no una propuesta de alfa).
- **Evidencia out-of-sample:** N/A (estudio de evento histórico).
- **Código/datos disponibles:** No aplica.
- **Limitaciones conocidas:** Es diagnóstico de riesgo, no una fuente de alfa — relevante para este lab como ADVERTENCIA de gestión de riesgo (correlación oculta entre estrategias "distintas" que en realidad comparten el mismo factor subyacente), no como candidato de estrategia nueva.
- **Solapamiento con este laboratorio:** Relevante transversalmente a EXP-008/EXP-022 (combinación de portafolio de varias estrategias) — si el lab combina estrategias que comparten exposición factorial oculta, el riesgo de "crowding interno" aplica aunque sea un portafolio de un solo laboratorio, no de todo el mercado.
- **Nivel de evidencia:** A (paper NBER de referencia estándar en la industria sobre el evento), pero se clasifica como insumo de gestión de riesgo, no de descubrimiento de alfa.

---

## AP-18 — Does Academic Research Destroy Stock Return Predictability?
- **Título:** "Does Academic Research Destroy Stock Return Predictability?"
- **Fuente original:** *Journal of Finance*, febrero 2016, vol. 71, no. 1, pp. 5–32. DOI 10.1111/jofi.12365
- **Autor(es):** R. David McLean, Jeffrey Pontiff
- **Fecha de publicación:** 2016
- **URL:** https://Www.Gwern.net/doc/economics/2016-mclean.pdf ; https://econpapers.repec.org/RePEc:bla:jfinan:v:71:y:2016:i:1:p:5-32
- **Familia de estrategia:** Meta-estudio de decaimiento de anomalías (97 variables de predictibilidad de retornos)
- **Hipótesis económica:** La predictibilidad de retornos para variables publicadas académicamente decae tras la publicación (los inversores aprenden del paper y arbitran la ineficiencia), pero NO desaparece por completo — la predictibilidad decae pero sigue siendo positiva en promedio.
- **CAGR/Sharpe/Drawdown reportado:** No reportado en CAGR/Sharpe; la métrica central es decaimiento porcentual de retornos de predictibilidad: ~26% más bajo out-of-sample (antes de publicación pero después del período de muestra del paper original) y ~58% más bajo post-publicación, con un límite inferior estimado del efecto de publicación puro de ~32%.
- **Evidencia out-of-sample:** Es, por diseño, un estudio de evidencia out-of-sample y post-publicación — el hallazgo central ES la evidencia out-of-sample.
- **Código/datos disponibles:** No verificado si los autores liberaron el código/dataset de las 97 variables en esta búsqueda.
- **Limitaciones conocidas:** Los predictores más costosos de arbitrar (ej. small/micro-cap, alta iliquidez) muestran decaimiento post-publicación más débil — es decir, el "edge" que sobrevive tiende a concentrarse en activos con fricciones de ejecución reales, que son precisamente los más caros de operar para un inversor individual.
- **Solapamiento con este laboratorio:** **Es LA respuesta directa a la pregunta 18 del encargo** — confirma que publicar un paper no mata la anomalía por completo, pero sí la reduce sustancialmente; cualquier estrategia de este survey basada en un paper de hace 10-30 años debe asumirse con un "haircut" de al menos ~30-60% sobre las cifras originales reportadas, antes de siquiera considerar costos de transacción reales.
- **Nivel de evidencia:** A (journal top #1 en finanzas, ganador del premio Amundi Smith Breeden 2016 al mejor paper publicado en el Journal of Finance ese año).

---

## AP-19 — Is There a Replication Crisis in Finance?
- **Título:** "Is There a Replication Crisis in Finance?"
- **Fuente original:** NBER Working Paper 28432 (2021); publicado en *Journal of Finance*, 2023, vol. 78, no. 5, pp. 2465–2518. DOI 10.1111/jofi.13249
- **Autor(es):** Theis Ingerslev Jensen, Bryan T. Kelly, Lasse Heje Pedersen
- **Fecha de publicación:** 2021 (NBER); 2023 (JoF)
- **URL:** https://nber.org/system/files/working_papers/w28432/w28432.pdf ; https://www.nber.org/papers/w28432
- **Familia de estrategia:** Meta-estudio bayesiano de replicabilidad de 153 factores en 93 países (dataset JKP, directamente relacionado al Thread B de este survey)
- **Hipótesis económica:** Contrario a estudios previos más pesimistas (ej. Hou-Xue-Zhang 2020, que reportó ~35% de tasa de réplica), un modelo bayesiano que pondera correctamente la evidencia de múltiples factores correlacionados encuentra que la mayoría de los factores de asset pricing SÍ se replican, se agrupan en 13 temas económicos coherentes, y funcionan out-of-sample en un dataset global nuevo de 93 países.
- **CAGR/Sharpe/Drawdown reportado:** No reportado en CAGR/Sharpe directo; la métrica central es tasa de réplica bayesiana (82.4% según comentario secundario de Alpha Architect, no confirmado contra el texto íntegro del paper).
- **Evidencia out-of-sample:** Sí — el dataset de 93 países construido por los autores (jkpfactors.com) es explícitamente una prueba out-of-sample geográfica de factores documentados originalmente en EE.UU.
- **Código/datos disponibles:** **Público** — código y datos en jkpfactors.com y en GitHub (bkelly-lab/ReplicationCrisis), según lo reportado en la búsqueda. Esto lo hace directamente accionable para el lab.
- **Limitaciones conocidas:** Un comentario crítico (blog de Andrew Gelman/Columbia) cuestiona si una tasa de réplica del 82-85% es plausible para un campo observacional, y nota que definiciones distintas (ej. exclusión de micro-caps, ponderación) explican parte de la brecha con estudios más pesimistas — es decir, hay desacuerdo metodológico activo sobre cómo de optimista es la cifra correcta.
- **Solapamiento con este laboratorio:** Directamente relevante al Thread B — el dataset JKP (153 factores, 93 países) es una alternativa/complemento al dataset de Open Source Asset Pricing (ver OPEN_ASSET_PRICING.md) y nunca ha sido explorado por este lab.
- **Nivel de evidencia:** A (journal top, dataset público verificable), con debate metodológico activo documentado explícitamente.

---

## AP-20 — Zeroing in on the Expected Returns of Anomalies
- **Título:** "Zeroing in on the Expected Returns of Anomalies"
- **Fuente original:** Federal Reserve Board FEDS Working Paper 2020-039 (versión 2018 también encontrada: FEDS 2018-033)
- **Autor(es):** Andrew Y. Chen, Mihail Velikov (nombres no confirmados letra por letra en el snippet — requiere verificación del PDF para confirmar iniciales exactas)
- **Fecha de publicación:** 2018 (borrador), 2020 (FEDS)
- **URL:** https://www.federalreserve.gov/econres/feds/files/2020039pap.pdf ; https://www.federalreserve.gov/econres/feds/files/2018033pap.pdf
- **Familia de estrategia:** Meta-estudio de decaimiento/sesgo de publicación sobre retornos netos de anomalías publicadas
- **Hipótesis económica:** Gran parte de la dispersión observada en retornos netos promedio entre anomalías publicadas, tanto en datos post-publicación como post-2005, se debe a SUERTE (ruido estadístico) más que a una diferencia económica real de calidad entre anomalías.
- **CAGR/Sharpe/Drawdown reportado:** No reportado en CAGR directo; cifra reportada: retornos ajustados por sesgo de publicación son solo ~12% más bajos que los retornos in-sample (versión 2018) — un "haircut" más moderado que el de McLean-Pontiff (AP-18).
- **Evidencia out-of-sample:** Sí, es por diseño un estudio post-publicación y post-2005.
- **Código/datos disponibles:** No verificado en esta búsqueda.
- **Limitaciones conocidas:** El hallazgo de que "la dispersión es principalmente suerte" es una ADVERTENCIA METODOLÓGICA directa: elegir la "mejor" anomalía de una lista de muchas después de observar sus resultados post-publicación puede estar seleccionando ruido, no señal — exactamente el riesgo que este survey debe evitar al rankear las "10 mejores oportunidades" en la Fase 5 del encargo.
- **Solapamiento con este laboratorio:** Refuerza la disciplina estadística que el lab ya aplica (DSR, bootstrap, placebo) — es evidencia académica externa de que esa disciplina es necesaria, no opcional.
- **Nivel de evidencia:** B (FEDS es revisión interna de la Fed, no un journal arbitrado externo, pero de autores reconocidos en la literatura de replicación).

---

## AP-21 — Residual Momentum
- **Título:** "Residual Momentum"
- **Fuente original:** *Journal of Empirical Finance*, 2011, vol. 18, issue 3, pp. 506–521. DOI 10.1016/j.jempfin.2011.01.003
- **Autor(es):** David Blitz, Joop Huij, Martin Martens
- **Fecha de publicación:** 2011
- **URL:** https://repub.eur.nl/pub/22252 ; https://core.ac.uk/download/18511704.pdf
- **Familia de estrategia:** Momentum residual (momentum de los retornos residuales tras remover exposición a factores Fama-French, no del retorno total)
- **Hipótesis económica:** El momentum de precio convencional carga exposiciones grandes y cambiantes a los factores Fama-French; rankear acciones por su retorno RESIDUAL (después de remover esas exposiciones) reduce ese ruido factorial y produce una señal de momentum más limpia y estable.
- **CAGR/Sharpe/Drawdown reportado:** Los autores reportan que el momentum residual genera ganancias ajustadas por riesgo aproximadamente el DOBLE de grandes que el momentum de retorno total, con volatilidad más baja y más consistencia en el tiempo — cifras cualitativas del resumen, no confirmadas línea por línea contra el paper íntegro.
- **Evidencia out-of-sample:** Un follow-up (Ehsani & Linnainmaa 2022) encuentra que una versión beta-neutral del momentum residual (iRMOM) domina en eficiencia media-varianza a la versión original (RMOM); otro follow-up (Huij & Lansdorp 2017) revisita los papers de 2011 y 2013 de los mismos autores.
- **Código/datos disponibles:** No verificado; requiere calcular residuales de un modelo factorial (Fama-French), ejecutable con datos de precios y factores públicos (Ken French data library, gratis).
- **Limitaciones conocidas:** Depende de la especificación correcta del modelo factorial usado para calcular el residual — un modelo mal especificado puede inflar o destruir la señal.
- **Solapamiento con este laboratorio:** Relacionado con momentum ya cubierto (EXP-002/005/009-STR-004/011-A) pero con una variante metodológica (residualización factorial) **nunca probada por el lab** — el lab solo ha probado momentum de precio total, no momentum residual.
- **Nivel de evidencia:** B (journal arbitrado, pero cifras de desempeño verificadas solo vía snippet, con follow-ups que matizan el hallazgo original).

---

## AP-22 — Mispricing Factors
- **Título:** "Mispricing Factors"
- **Fuente original:** NBER Working Paper 21533 (2015); publicado en *Review of Financial Studies*, 2017, vol. 30, no. 4, pp. 1270–1315. DOI 10.1093/rfs/hhw107
- **Autor(es):** Robert F. Stambaugh, Yu Yuan
- **Fecha de publicación:** 2015 (NBER); 2017 (RFS)
- **URL:** https://nber.org/system/files/working_papers/w21533/w21533.pdf ; https://econpapers.repec.org/RePEc:oup:rfinst:v:30:y:2017:i:4:p:1270-1315.
- **Familia de estrategia:** Factores de mispricing compuestos (agregación de múltiples anomalías en 2 factores de "mispricing")
- **Hipótesis económica:** En vez de modelar cada anomalía por separado, agrupar 11 anomalías prominentes en dos clústeres según su co-movimiento de retornos y promediar los rankings dentro de cada clúster produce dos factores de "mispricing" que, junto con mercado y tamaño, explican un conjunto más amplio de anomalías que modelos de 4-5 factores alternativos (ej. Fama-French de 5 factores).
- **CAGR/Sharpe/Drawdown reportado:** No reportado en cifras exactas en el resumen disponible.
- **Evidencia out-of-sample:** Un follow-up directo, Lu, Stambaugh & Yuan (2017) "Anomalies Abroad: Beyond Data Mining", extiende el enfoque a mercados internacionales (9 de las 11 anomalías originales, por limitaciones de datos) — evidencia de robustez fuera de la muestra geográfica original (EE.UU.).
- **Código/datos disponibles:** El factor de mispricing agregado (y uno de sus componentes, PERF) se usa también en Liu, Moskowitz & Stambaugh "Pricing Without Mispricing" — sugiere que las series de factores están disponibles o replicables, aunque no se confirmó un repositorio público directo en esta búsqueda.
- **Limitaciones conocidas:** Es un modelo de pricing/explicación de por qué otras anomalías existen (usa la sentimentalidad del inversor como predictor adicional, especialmente para la pata corta) más que una estrategia de trading lista para usar.
- **Solapamiento con este laboratorio:** Directamente relevante al Thread B — el "mispricing composite" de Stambaugh-Yuan es exactamente la categoría de predictor que el dataset de Open Source Asset Pricing también documenta (ver OPEN_ASSET_PRICING.md); el lab nunca ha combinado múltiples anomalías en un factor compuesto de esta manera (EXP-008/EXP-009 combinan ESTRATEGIAS completas vía optimización de portafolio, no anomalías individuales vía ranking compuesto).
- **Nivel de evidencia:** A (journal top, con extensión internacional publicada como evidencia adicional).

---

## Resumen de cobertura de este documento

| # | Tema asignado (encargo) | Papers verificados | Estado |
|---|---|---|---|
| 1 | Anomalías financieras (survey) | AP-01 | Verificado |
| 2 | Cross-sectional asset pricing | AP-02 | Verificado |
| 3 | Factor momentum | AP-03 | Verificado, con réplicas contradictorias documentadas |
| 4 | Stat arb / pairs trading / cointegración | AP-04 | Verificado |
| 5 | Deep learning para portafolios | AP-05, AP-06 | Verificado |
| 6 | Market microstructure (order book / closing auction) | — | **No se logró verificar un paper individual con autores confirmados al nivel de confianza del resto de este documento** (ver nota abajo) |
| 7 | Overnight returns | AP-07, AP-08 | Verificado |
| 8 | PEAD | AP-09, AP-10 | AP-09 verificado; AP-10 solo referencia secundaria |
| 9 | Volatility risk premium | AP-11, AP-12 | Verificado |
| 10 | Futures carry | AP-13 | Verificado |
| 11 | Efectos de calendario | AP-14 | Fuente primaria no verificada directamente — tier C |
| 12 | Reversión de corto plazo | — | **No se pudo verificar el texto/venue original de Jegadeesh (1990) en esta búsqueda** (ver nota abajo) |
| 13 | Comportamiento de inversores institucionales | AP-15 | Verificado |
| 14 | Prima de liquidez | AP-16 | Verificado |
| 15 | Factor crowding | AP-17 | Verificado |
| 16 | Anomalías dependientes de régimen | — | Se encontró "Momentum Crashes" (Daniel & Moskowitz) solo vía snippets de borradores NBER/Columbia/NYU sin confirmar la versión final publicada en journal — **no incluido como entrada numerada por no alcanzar el estándar de verificación del resto del documento; mencionar como pista para profundizar, no como hallazgo cerrado** |
| 17 | Datos alternativos en finanzas | — | Múltiples papers encontrados (satélite, tarjetas de crédito) pero ninguno alcanzó verificación de texto completo — tier C/D, no se numeran individualmente para no inflar el conteo con entradas débiles |
| 18 | "¿Mueren las anomalías al publicarse?" | AP-18, AP-19, AP-20 | Verificado — McLean & Pontiff confirmado como JoF 2016 |
| Extra (Thread B) | Residual momentum, mispricing composites | AP-21, AP-22 | Verificado, cruzado con Thread B |

**Total de papers con Research ID numerado: 22.** De esos, 18 alcanzan tier A/B con fuente primaria verificada (journal o NBER working paper confirmado vía búsqueda real); 2 (AP-10, AP-14) se incluyen con advertencia explícita de verificación incompleta; 2 (AP-06, AP-20) son revisiones/FEDS internos, tier B/C por naturaleza del venue.

**Temas del encargo donde NO se alcanzó el estándar de verificación para una entrada numerada:** microstructure (order book imbalance / closing auction) a nivel de un paper individual con autores confiables, reversión de corto plazo (paper original de Jegadeesh 1990), anomalías dependientes de régimen (versión final publicada de "Momentum Crashes"), y datos alternativos (ningún paper individual con texto completo confirmado). Esto no significa que la evidencia académica no exista — existe y es citada ampliamente en la literatura secundaria encontrada — sino que esta búsqueda en particular no llegó al texto primario con la confianza necesaria para un Research ID formal. Se recomienda una sesión de investigación dedicada a cada uno de estos cuatro temas antes de diseñar un experimento sobre ellos.
