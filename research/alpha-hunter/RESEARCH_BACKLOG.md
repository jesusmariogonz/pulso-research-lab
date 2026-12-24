# Project Alpha Hunter — Fase 6: backlog de experimentos candidatos

Diseño de especificación técnica únicamente — **ninguno construido,
ninguno pre-registrado todavía**. Requiere autorización explícita antes
de pasar a AUDITORIA.md/PREREGISTRATION.md formal, siguiendo el mismo
proceso que el resto del laboratorio (audita → decide → bloquea →
construye → verifica).

## Candidato 1 — Completar EXP-021 (Overnight Alpha)

Ya registrada como propuesta. No requiere trabajo nuevo de este
proyecto — solo iniciar su auditoría formal. Ver
`experiments/EXP-021-overnight-alpha-engine/PROPUESTA.md`.

## Candidato 2 — EXP-023: Arbitraje estadístico / Pairs Trading (cointegración)

**Mecanismo propuesto**: identificar pares de activos cointegrados
(prueba de Engle-Granger o Johansen), operar el spread cuando se
desvía más de N desviaciones estándar de su media histórica, cerrar en
reversión a la media o por vencimiento de la ventana. Genuinamente
distinto de todo lo ya probado: no apuesta a la dirección de ningún
activo individual, apuesta a la relación entre dos.

**Universo candidato**: pares dentro del mismo sector (ya tenemos
sector SPDRs y ETFs — punto de partida natural, mismo universo de
EXP-008/EXP-013) o pares de ETFs con exposición solapada (ej. VOO/SPY,
QQQ/XLK).

**Datos**: ya disponibles (precios diarios ya descargados). Sin
bloqueo nuevo.

**Riesgo conocido, declarado de antemano**: el "half-life" de reversión
y la estabilidad de la relación de cointegración pueden romperse
(structural break) — el pre-registro debe incluir una prueba explícita
de ruptura estructural, no asumir que la relación es estable.

**Referencia metodológica** (no copiar código ciego, solo estudiar el
enfoque): `hudson-and-thames/arbitragelab` (BSD-3), y el paper base
Gatev-Goetzmann-Rouwenhorst (2006, RFS).

## Candidato 3 — Reabrir STR-005 (Quality & Value) vía Open Source Asset Pricing

**Cambio respecto al bloqueo original**: en vez de pagar por datos
fundamentales point-in-time, usar los predictores ya calculados y
gratis de `openassetpricing.com` (212 factores, formato Parquet,
cobertura CRSP).

**Advertencia que debe ir en el pre-registro, no descubrirse después**:
los datos son **mensuales**, no diarios. El diseño debe asumir
rebalanceo mensual desde el inicio — replicar el error de EXP-011
(tratar una señal de baja frecuencia como si fuera de alta frecuencia)
sería exactamente el tipo de cosa que este laboratorio ya aprendió a
evitar.

**Pendiente antes de pre-registrar**: abrir el Signal Browser /
`SignalDoc.csv` de OpenAP para confirmar qué predictores específicos
de calidad/valor/profitabilidad/inversión están disponibles y su
cobertura temporal real (no asumir que los 212 están completos para
todo el periodo).

## Candidato 4 — Segunda hipótesis dentro de EXP-012 (Futures Carry)

EXP-012 ya está `LOCKED` con H1 (momentum) y H2 (momentum intradía,
piloto corto) como hipótesis de Fase 1. Antes de construir su
infraestructura de datos (todavía no se ha hecho ningún trabajo),
proponer agregar **H3 (Carry)**: posición larga en el contrato con
mayor rendimiento de roll positivo (backwardation) y corta en el de
mayor contango, dentro del mismo universo de 17 instrumentos ya
verificado. Comparte el 100% de la infraestructura de datos con H1/H2
— es el momento correcto para agregarlo, no después de construir.

**Referencia**: Koijen-Moskowitz-Pedersen-Vrugt (2018, JFE), "Carry".

## Candidato 5 — Auditoría formal de Cross-Asset Lead-Lag (dentro de EXP-018)

Ya registrada como propuesta, sin bloqueo de datos, pero el diseño
actual ("qué activo anticipa a otro") es todavía vago — necesita una
auditoría que fije: qué par de activos específicamente, qué ventana de
anticipación, y cómo se corrige por el número de pares probados (si se
prueban muchos pares, el DSR debe corregir por ese número, no solo por
las variantes dentro de un par).

## No se agrega al backlog (evaluado y descartado explícitamente)

- **Microestructura de mercado** (order book imbalance, efectos de
  subasta): requiere datos L2/L3 en tiempo real y latencia de
  colocation — inviable para este laboratorio, no por falta de
  evidencia académica sino por infraestructura.
- **Prima de riesgo de volatilidad**: evidencia académica real, pero
  requiere datos de volatilidad implícita (opciones) sin fuente gratis
  confirmada — revisar antes de invertir tiempo en pre-registrar.
- **Reconstrucción directa de AQR/Man AHL**: el mecanismo subyacente
  (momentum, value) ya se probó 3 veces en este laboratorio y perdió —
  bajo valor marginal salvo una combinación genuinamente distinta.
