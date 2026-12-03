# EXP-006 — Strategy DNA · CIERRE

**Fecha:** 2026-12-03 · **Decisión del usuario:** cerrar el experimento sin pasar a la etapa 4 (backtest).
**Etiqueta final:** `EXPERIMENTAL` — evidencia insuficiente, salvo un patrón débil (🟠) en mick_repo. `VALIDATED` no era alcanzable con estos datos.

## Qué se hizo
Etapa 1 (datos), pre-registro bloqueado antes de analizar (`PREREGISTRATION.md`, commit `02f7582`), código de análisis commiteado antes de correrlo (`d98eca3`), una sola ejecución (`runs/EXP-006-strategy-dna/20261203/results.json`) y el informe generado desde ella (`RESULTADOS.md`). 5 sujetos: KeshavLohiya, thomaspj, Momentum-LS, TheDividendFund (elegido por una regla documentada) y mick_repo (adicional).

## Conclusión (resumen)
* Efectivo en drawdown: sin evidencia en ningún sujeto (3–4 episodios por sujeto).
* Alfa tras factores: no detectado en ninguno; potencia baja.
* Momento de entrada: 7 de 36 pruebas pasan el criterio pre-registrado; con el diagnóstico exploratorio por fecha solo se sostienen mick_repo (compra tras caídas) y thomaspj (volatilidad alta). Momentum-LS y TheDividendFund: sin conclusión.
* No evaluable por falta de datos: valuación, fundamentales, salidas, adiciones/reducciones, tesis.

## Por qué no hay etapa 4
Una regla candidata proveniente de una sola cartera, sin salidas observables y con sesgo de supervivencia no justifica un backtest. Si se retomara, requiere `PREREGISTRATION_v2.md` (entrenamiento/prueba, walk-forward, costos 0.05%+0.05% por lado, benchmarks buy-and-hold y SMA200, ablación y robustez) **antes** de simular.

## Pendientes conocidos (no bloquean el cierre)
* Revisión humana de `src/prl/strategy_dna/regression.py` y `bootstrap.py` (el código pasó sus tests pero nadie lo revisó).
* Cuatro archivos transcritos a mano, no byte-idénticos a la API (cartera viva de KeshavLohiya, resúmenes de perfil, suplemento de instrumentos): ver `data/quality_report.md`.
* Las pruebas pre-registradas de la familia C ignoran la dependencia entre entradas del mismo día (anti-conservador); el diagnóstico por fecha es exploratorio y no pre-registrado.
* La llave de DeepSeek guardada en el entorno "Predeterminado" no funcionó (401); no se usó. El código lo escribió Claude, no DeepSeek.
* No hay recolección programada: los datos son una instantánea del 2026-12-02/03 y la API puede cambiar entre descargas (símbolos inestables).

## Reproducir
`PYTHONPATH=src python3 -m prl.strategy_dna.exp006 <dir>` sobre los datos congelados (`experiments/EXP-006-strategy-dna/data/`, manifiesto con hashes) y luego `scripts/exploratory_c_dates.py` y `scripts/make_report.py`. Requiere `pyarrow` y `scipy` solo para los scripts de congelado y el descriptivo V1.
