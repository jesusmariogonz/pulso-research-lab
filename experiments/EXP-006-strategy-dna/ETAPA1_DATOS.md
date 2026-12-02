# EXP-006 — Etapa 1: ¿qué datos de los 4 traders existen realmente?

**Fecha:** 2026-12-02 · **Estado:** exploración de disponibilidad de datos,
**sin hipótesis probadas ni resultados**. No es un pre-registro todavía.
Es la verificación que `PROPUESTA.md` marcó como "primer bloqueante real":
confirmar qué expone eToro antes de prometer nada.

Fuente: eToro Public API (lectura, conexión OAuth de la sesión), solo datos
públicos de los 4 sujetos. Se probó: resumen de perfil (todos), historial de
asignación por instrumento (todos), cartera viva (los 4) y el catálogo de
rutas. No se probó: serie de ganancia (`gain`), velas de precios, ni la
resolución de `instrumentId` a símbolo.

## Qué SÍ hay

| Dato | KeshavLohiya | mick_repo | thomaspj | Momentum-LS |
|---|---|---|---|---|
| Resumen del periodo (retorno, drawdown, win ratio, riesgo 1-10, apalancamiento) | sí | sí | sí | sí |
| Efectivo / total, **diario**, 2024-01 a 2026-12 (1,067 días) | sí | sí | sí | sí |
| Asignación **por instrumento**, diaria | desde 2025-12-02 (350 días) | ver abajo | desde 2025-12-02 (350) | desde 2025-12-02 (348) |
| Cartera viva (posiciones abiertas hoy: fecha de apertura, precio de apertura, dirección, apalancamiento, SL/TP, % invertido) | sí | 122 posiciones, 14 instrumentos | 177 posiciones, 10 instrumentos | 183 posiciones, 52 instrumentos (132 largas / 51 cortas) |

Datos del resumen (periodo "últimos 2 años", solo descriptivos, **no
verificados de forma independiente**): los 4 reportan apalancamiento bajo
(~100% en baja), y todos menos Momentum-LS (74.95% largo) son 100% largos.
`Momentum-LS` es un *Smart Portfolio* (cartera algorítmica de eToro), no un
trader discrecional: 250 símbolos distintos en un año.

## Qué NO hay (y por qué importa)

1. **Operaciones cerradas: no hay historial público.** Solo se ven las
   posiciones que siguen abiertas hoy. No hay precio ni fecha de salida de
   nada que ya se cerró. La ruta de historial de operaciones del catálogo
   (`getTradingInfoTradeHistory`) parece ser de la cuenta propia de quien
   consulta (no se probó).
2. **Sesgo de supervivencia dentro de la propia muestra:** las entradas
   visibles son solo las de posiciones aún abiertas. Las que ya se cerraron
   (con ganancia o con pérdida) son invisibles, así que cualquier regla de
   entrada inferida de ellas está sesgada hacia las que "sobrevivieron".
3. **Salidas, reducciones y adiciones: casi inobservables.** La pregunta
   central de la propuesta ("¿las salidas son por precio o por tesis?")
   **no se puede contestar con los datos públicos actuales.** Solo se podría
   inferir de los cambios diarios de asignación desde 2025-12-02, a nivel de
   instrumento y sin precios de ejecución.
4. **Antes de 2025-12-02 solo existe el % de efectivo**, no qué tenían. Casi
   todo el historial de 2024-2025 no es reconstruible.
5. **mick_repo: la asignación no se puede resolver.** En promedio el 89% del
   peso de su cartera viene con el símbolo en blanco (solo aparecen 3
   símbolos: LGEN.L, GSK, VNA.DE; el peso sin símbolo era 61% en el último
   día). No se pudo determinar por qué (no inventar una explicación). Para
   ese sujeto, la hipótesis de valor/downside no se puede probar con esta
   ruta; la cartera viva sí trae `instrumentId`.
6. **Los campos de stop-loss y take-profit no aportan información:** los
   valores (0.0001 y 0.01 como "stop", y take-profit ≈ 10 veces el precio
   de entrada) parecen los valores por omisión de la plataforma, no reglas
   del trader. No tratarlos como señal.

## Qué sí es posible (con evidencia limitada)

- **Comportamiento del efectivo en drawdown** (¿suben el cash, mantienen o
  promedian a la baja?): factible con el % de efectivo diario de 3 años,
  para los 4.
- **Concentración, rotación y estilo de la cartera** desde 2025-12-02
  (~1 año), para 3 de 4 sujetos.
- **Entradas de las posiciones aún abiertas** (fecha y precio de apertura):
  factible, pero con el sesgo del punto 2 y con cada conclusión limitada a
  "Evidence Level 🟠/🔴" de la propia propuesta.
- **Descomposición por factores del retorno** (alpha vs. beta, etc.) a nivel
  de serie de ganancias: probablemente factible, no probado (falta confirmar
  la serie de ganancia del trader y contrastar contra factores públicos).

## Propuesta para destrabar la recolección (a decidir, no ejecutada)

Las posiciones tienen `positionId`. Si se guarda una foto diaria de la
cartera viva de cada sujeto, **las posiciones que desaparecen entre dos
fotos son cierres** (con fecha y, usando velas de precio del instrumento,
un precio de salida aproximado), y las que aparecen son entradas nuevas con
su tamaño real. Eso construye hacia adelante exactamente el registro que no
existe hoy, sin sesgo de supervivencia, y coincide con el "shadow" de 60-90
días que la propuesta ya pedía. Cuesta una llamada por sujeto por día (el
límite es de 60 por minuto).

Limitación honesta: es solo hacia adelante. Los primeros meses no habría
suficientes cierres para sacar conclusiones sobre reglas de salida, y no se
recupera el pasado.

## Decisiones que quedan para el autor

1. ¿Se acepta el alcance reducido (entradas de posiciones abiertas, efectivo
   en drawdown, factores) mientras se acumula historia nueva?
2. ¿Se activa la foto diaria de las 4 carteras (tarea programada) para
   construir el registro de operaciones hacia adelante?
3. ¿Se mantiene `mick_repo` como sujeto, dado que su asignación histórica no
   se puede resolver, o se reemplaza/complementa?

Hasta que se decida, no hay pre-registro, no hay código y no se debe
interpretar ningún dato de este documento como evidencia de una estrategia.
