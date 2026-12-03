# EXP-006 — Resultados (familias A, C, D y descriptivos)

**Etiqueta del experimento: EXPERIMENTAL** (hay detecciones que pasan el criterio pre-registrado §9; ver reservas). `VALIDATED` no es alcanzable con estos datos.
Fecha de ejecución 2026-12-03 · semilla 20261202 · manifiesto `f59367ef1126…` · precios `8bd7144ce7bc…` · factores `0df6c65a32e5…`.
Generado por `scripts/make_report.py` desde `runs/EXP-006-strategy-dna/20261203/results.json`. Los diagnósticos marcados **EXPLORATORIO** no estaban pre-registrados y no cambian ninguna etiqueta.

## 1. Familia A — efectivo en drawdown (pre-registrada, 5 pruebas)

| Sujeto | Episodios (≤−10%) | Peor DD | β (Δefectivo 7d por unidad de DD) | IC 95% | p | p Holm (41) | Resultado |
|---|---|---|---|---|---|---|---|
| KeshavLohiya | 4 | -0.273 | -0.147 | [-0.308, 0.100] | 0.320 | 1.000 | SIN EVIDENCIA / INCONCLUSIVE |
| thomaspj | 4 | -0.355 | 0.004 | [-0.095, 0.117] | 0.820 | 1.000 | SIN EVIDENCIA / INCONCLUSIVE |
| Momentum-LS | 3 | -0.226 | -0.049 | [-0.050, 0.015] | 0.396 | 1.000 | SIN EVIDENCIA / INCONCLUSIVE |
| TheDividendFund | 4 | -0.182 | -0.051 | [-0.445, 0.283] | 0.802 | 1.000 | SIN EVIDENCIA / INCONCLUSIVE |
| mick_repo | 4 | -0.153 | -0.005 | [-0.099, 0.080] | 0.899 | 1.000 | SIN EVIDENCIA / INCONCLUSIVE |

Ningún sujeto muestra una relación detectable entre su drawdown y el cambio activo de efectivo. Con 3–4 episodios por sujeto los intervalos son anchos: es *ausencia de evidencia*, no evidencia de que no la haya.

## 2. Familia C — momento de entrada de posiciones abiertas (pre-registrada, 36 pruebas)

`S` = media de (percentil − 0.5) del valor de la variable en t−1 frente a los 252 días previos del mismo instrumento. S<0: entra cuando la variable está baja. **Sesgo de supervivencia** (solo posiciones aún abiertas) y **dependencia entre entradas del mismo día** (el bootstrap pre-registrado las trata como independientes).

Pruebas que pasan el criterio pre-registrado (Holm, signo estable en ambas mitades, mínimos): **7** de 36.

| Prueba | Grupos | S | IC 95% | p Holm | Estable | Prior | Etiqueta pre-registrada |
|---|---|---|---|---|---|---|---|
| TheDividendFund|long|r21 | 43 | 0.212 | [0.118, 0.298] | 0.000 | True | — | DETECTADO (pasa Holm, signo estable en ambas mitades) |
| mick_repo|long|r21 | 46 | -0.205 | [-0.291, -0.117] | 0.000 | True | — | DETECTADO (pasa Holm, signo estable en ambas mitades) |
| mick_repo|long|r63 | 46 | -0.264 | [-0.330, -0.193] | 0.000 | True | — | DETECTADO (pasa Holm, signo estable en ambas mitades) |
| mick_repo|long|dist52wHigh | 46 | -0.293 | [-0.366, -0.218] | 0.000 | True | S<0 | DETECTADO (pasa Holm, signo estable en ambas mitades) |
| mick_repo|long|distSMA200 | 46 | -0.320 | [-0.385, -0.250] | 0.000 | True | — | DETECTADO (pasa Holm, signo estable en ambas mitades) |
| mick_repo|long|vol60 | 46 | 0.182 | [0.094, 0.264] | 0.000 | True | S<0 | DETECTADO (pasa Holm, signo estable en ambas mitades) |
| thomaspj|long|vol60 | 46 | 0.153 | [0.065, 0.239] | 0.025 | True | — | DETECTADO (pasa Holm, signo estable en ambas mitades) |

Prioridades declaradas (§6) y su resultado: KeshavLohiya|long|dist52wHigh → S=-0.119, consistente; Momentum-LS|long|r252m21 → S=0.312, consistente; Momentum-LS|short|r252m21 → S=-0.260, consistente; mick_repo|long|dist52wHigh → S=-0.293, consistente; mick_repo|long|vol60 → S=0.182, contraria; thomaspj|long|distSMA200 → S=0.036, consistente.

### Diagnóstico EXPLORATORIO: fechas independientes detrás de los grupos

| Sujeto/lado | Grupos | Fechas distintas | Máx. grupos en un día |
|---|---|---|---|
| KeshavLohiya|long | 18 | 17 | 2 |
| Momentum-LS|long | 37 | 7 | 24 |
| Momentum-LS|short | 31 | 5 | 20 |
| TheDividendFund|long | 43 | 12 | 14 |
| mick_repo|long | 46 | 37 | 5 |
| thomaspj|long | 46 | 28 | 6 |

Re-estimación **EXPLORATORIA** agrupando por fecha (S por fecha, p del bootstrap sobre fechas):

| Sujeto/lado | r21 | r63 | r252m21 | dist52wHigh | distSMA200 | vol60 |
|---|---|---|---|---|---|---|
| KeshavLohiya|long | -0.14 (p=0.060) | -0.09 (p=0.236) | -0.01 (p=0.894) | -0.12 (p=0.170) | -0.13 (p=0.111) | 0.09 (p=0.204) |
| Momentum-LS|long | -0.01 (p=0.794) | -0.03 (p=0.760) | 0.34 (p=0.000) | -0.01 (p=0.901) | 0.13 (p=0.092) | 0.05 (p=0.616) |
| Momentum-LS|short | -0.20 (p=0.000) | -0.03 (p=0.536) | -0.30 (p=0.000) | -0.32 (p=0.000) | -0.17 (p=0.000) | -0.10 (p=0.233) |
| TheDividendFund|long | 0.13 (p=0.076) | -0.03 (p=0.682) | -0.21 (p=0.023) | -0.13 (p=0.107) | -0.09 (p=0.213) | 0.10 (p=0.026) |
| mick_repo|long | -0.19 (p=0.000) | -0.23 (p=0.000) | -0.08 (p=0.107) | -0.27 (p=0.000) | -0.30 (p=0.000) | 0.14 (p=0.004) |
| thomaspj|long | -0.01 (p=0.913) | 0.06 (p=0.294) | -0.10 (p=0.106) | 0.00 (p=0.964) | 0.02 (p=0.770) | 0.16 (p=0.000) |

Lectura exploratoria: las carteras de Momentum-LS concentran sus entradas visibles en muy pocas fechas (rebalanceos de un algoritmo), por lo que sus p pre-registrados casi nulos **no son confiables**; lo mismo, en menor grado, para TheDividendFund. mick_repo y thomaspj tienen más fechas distintas.

## 3. Familia D — factores (5 primarias + 10 de robustez)

Ventana: días en que SPY cotiza (fechas de la serie fuera de esos días descartadas: 344). Modelo primario M3 (mercado con rezago de Dimson, tamaño, valor, momentum).

| Sujeto | n | α anual (M3) | EE | p | p Holm (5) | β mercado (M3) | R² | α M1 | α M4 |
|---|---|---|---|---|---|---|---|---|---|
| KeshavLohiya | 722 | 0.147 | 0.120 | 0.219 | 0.658 | 0.60 | 0.17 | 0.161 | 0.148 |
| thomaspj | 722 | -0.021 | 0.070 | 0.766 | 1.000 | 0.95 | 0.68 | -0.042 | -0.020 |
| Momentum-LS | 722 | 0.113 | 0.069 | 0.100 | 0.500 | 0.33 | 0.58 | 0.072 | 0.113 |
| TheDividendFund | 722 | 0.034 | 0.056 | 0.551 | 1.000 | 0.84 | 0.61 | 0.004 | 0.033 |
| mick_repo | 722 | 0.139 | 0.087 | 0.113 | 0.500 | 0.64 | 0.25 | 0.154 | 0.141 |

Ningún alfa es distinguible de cero tras corregir. Los errores estándar anuales son del orden de 6–12 puntos: la potencia es baja, como se declaró en el pre-registro (§7). Las betas de mercado son bajas en KeshavLohiya, mick_repo y Momentum-LS (posiciones cortas) y cercanas a 1 en thomaspj.

## 4. Comparación con benchmarks simples (descriptivo, misma ventana, costos 0.05%+0.05% por lado en la regla)

| Sujeto | Ret. anual | Vol | Sharpe | Sortino | Calmar | Máx. DD | Corr. con SPY |
|---|---|---|---|---|---|---|---|
| KeshavLohiya | 0.286 | 0.206 | 1.12 | 1.57 | 0.98 | -0.291 | 0.39 |
| thomaspj | 0.127 | 0.238 | 0.44 | 0.62 | 0.36 | -0.351 | 0.77 |
| Momentum-LS | 0.191 | 0.205 | 0.75 | 1.03 | 0.79 | -0.241 | 0.46 |
| TheDividendFund | 0.167 | 0.172 | 0.73 | 1.04 | 0.92 | -0.182 | 0.75 |
| mick_repo | 0.286 | 0.165 | 1.35 | 2.00 | 1.94 | -0.148 | 0.26 |
| *SPY* | 0.176 | 0.161 | 0.82 | 1.19 | 0.94 | -0.188 | — |
| *QQQ* | 0.178 | 0.221 | 0.66 | 0.94 | 0.78 | -0.228 | — |
| *SPY_SMA200_rule* | 0.140 | 0.123 | 0.78 | 1.07 | 1.44 | -0.097 | — |

Desempeño ≠ habilidad: los retornos altos de KeshavLohiya y mick_repo en esta ventana no se atribuyen a regla alguna (ver §3: sin alfa detectable).

## 5. Descriptivos de cartera (sin hipótesis)

| Sujeto | N efectivo mediano | Altas | Bajas | Cambio L1 diario medio (investedPct) | V1: Spearman | V1: usable |
|---|---|---|---|---|---|---|
| KeshavLohiya | 8.9 | 28 | 25 | 0.0115 | 1.00 | True |
| thomaspj | 11.3 | 47 | 48 | 0.0177 | 1.00 | True |
| Momentum-LS | 39.6 | 304 | 301 | 0.0213 | 0.99 | True |
| TheDividendFund | 19.5 | 103 | 104 | 0.0152 | 0.97 | True |
| mick_repo | 12.0 | 11 | 9 | 0.0051 | 1.00 | True |

`investedPct` se comporta como peso a costo (V1 cumple en los cinco), de modo que sus cambios sí sirven para detectar operaciones; no se analizaron más allá de estos conteos.

## 6. Conclusiones y nivel de evidencia

* **¿Qué hace diferente cada estrategia?** Solo descriptivo: concentración muy distinta (N efectivo mediano en la tabla §5), betas de mercado distintas (§3). No hay evidencia de reglas.
* **Factores:** el retorno de thomaspj y TheDividendFund se parece más a beta de mercado (R² alto); el de KeshavLohiya y mick_repo no (R² bajo, beta baja). 🟡 (máximo permitido).
* **Alfa:** no detectado en ninguno tras Holm. 🟠.
* **Efectivo en drawdown:** sin evidencia en ninguno (3–4 episodios). 🟠.
* **Entradas:** el criterio pre-registrado marca detecciones en mick_repo (compra con retornos recientes y distancia a máximos/medias *bajos*, es decir tras caídas, y con volatilidad *alta*), thomaspj (volatilidad alta, sin evidencia de la prioridad de tendencia sobre SMA200) y TheDividendFund (retorno de 21 días alto). Con la re-estimación exploratoria por fecha, las de mick_repo y thomaspj siguen; la de TheDividendFund (`r21`) no. Nivel 🟠 (techo por sesgo de supervivencia); lo de TheDividendFund `r21` debe leerse como 🔴.
* **Momentum-LS:** sus entradas visibles caben en pocas fechas de rebalanceo; sus p son poco informativos. Sin conclusión.
* **No evaluable** (sin datos): valuación/fundamentales, salidas, adiciones y reducciones, tesis. Las hipótesis de *value* de KeshavLohiya y mick_repo no se probaron. 🔴 si alguien las afirma.
* **No se reconstruyó ninguna regla ejecutable ni se hizo backtest** (etapa 4 requiere enmienda `PREREGISTRATION_v2`).

## 7. Limitaciones

* Sesgo de supervivencia (posiciones abiertas, traders populares), muestra de conveniencia de 5, una sola ventana de ~2.9 años, factores con proxies ETF, retorno de plataforma no auditado.
* Dependencia entre entradas del mismo día ignorada en las pruebas pre-registradas (anti-conservador).
* El pre-registro se evaluó con 101 estimaciones planeadas + 36 exploratorias (por fecha) = 137 en `trials.json`.
