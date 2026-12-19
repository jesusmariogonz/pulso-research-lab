# EXP-015 — Dynamic Profit Taking Engine

**Estado:** `LOCKED` — sin bloqueo de datos ni de costo (toda la
infraestructura ya existe), así que este documento fija un diseño
completo listo para construir, no solo un diagnóstico. Los umbrales
exactos de cada variante (9%/12%, 5%/8%, RSI>70, etc.) son una
traducción razonable de la propuesta del usuario a reglas numéricas
concretas — si el usuario prefiere otros valores, se corrige aquí
ANTES de construir nada, nunca después de ver resultados.

Sub-estudio hermano de [STR-007](../EXP-009-institutional-strategies-lab/STR-007-stop-loss/PREREGISTRATION.md)
(EXP-009): STR-007 aisló el mecanismo de **stop-loss**; este aísla el
mecanismo de **take-profit**. Pre-registrado antes de correr nada, tal
como exige `METHODOLOGY.md`.

## Pregunta

¿Agregar un mecanismo de captura de ganancias (total o parcial) a las 3
estrategias de producción mejora el Calmar/consistencia OOS frente a no
tener ninguno (el comportamiento actual, donde solo existe el stop-loss
a la baja)?

No se asume que una acción que sube 9% está lista para revertir — eso
es exactamente lo que este estudio mide, no lo que asume.

## Qué NO cambia (fijo en todas las variantes)

- Las 3 estrategias de producción exactamente como están hoy, MISMA
  condición de entrada, mismo stop-loss (trailing ATR con ratchet, sin
  tocar) — el take-profit se agrega ENCIMA, nunca reemplaza al stop.
- Universos, costos (0.05%+0.05% por lado), riesgo por operación
  (1%/1%/2%), benchmark SPY — iguales a STR-007/EXP-003.
- Walk-forward de 5 ventanas (12m train/6m test, step 4m), mismas
  ventanas exactas que EXP-003/STR-007 — comparable directo.

## Las 6 variantes (una es la ya medida, 4 nuevas, 1 citada de otro estudio)

| # | Variante | Definición exacta | ¿Nueva o reutilizada? |
|---|---|---|---|
| 0 | **Control — sin take-profit** | Comportamiento actual: solo sale por stop-loss o reversión de entrada | **Reutilizada — es `trailing_ratchet` de STR-007, no se re-corre** |
| 1 | **Take-profit fijo total** | Vende 100% de la posición la primera vez que la ganancia no realizada ≥ umbral fijo (se prueban 9% y 12% como dos sub-variantes, ya que el programa cita 9% como ejemplo) | Nueva |
| 2 | **Take-profit escalonado parcial** | Vende 33% al +5%, otro 33% al +8%, el resto queda sujeto solo al stop-loss (no hay un tercer umbral de venta — "evaluar salida adicional al +12%" del programa se interpreta como "el resto sigue con el stop ya existente", no como un tercer corte automático, para no introducir un parámetro no especificado) | Nueva |
| 3 | **Salida por agotamiento de momentum** | Vende 100% cuando se cumplen a la vez: RSI14>70 Y RSI14 cayendo (pico de RSI ya pasado) Y volumen del día < 80% del promedio de 20 días (agotamiento comprador) — los 3 umbrales (70, caída de RSI, 80%) se fijan aquí, no se buscan después de ver el resultado | Nueva |
| 4 | **Híbrido: parcial + trailing** | Vende 50% al +8% (captura parcial), el 50% restante queda con un trailing stop MÁS AJUSTADO que el de producción (multiplicador de ATR reducido a la mitad del que usa cada estrategia hoy) en vez del stop original | Nueva |
| — | *(Trailing ATR dinámico, mecanismo #2 del programa original)* | Es, en la práctica, el mismo mecanismo que ya usa la producción hoy (`trailing_ratchet`) — **no se construye como variante separada**, se cita el control (fila 0) | No aplica — ya existe |

Total: **4 variantes nuevas × 3 estrategias = 12 corridas nuevas** (+ 1
sub-variante extra de la fila 1 al 12%, ver abajo cómo se cuenta en la
grilla) — misma escala que STR-007.

**Grilla cerrada exacta**: fila 1 cuenta como 2 variantes (9% y 12%), así
que son **5 configuraciones nuevas × 3 estrategias = 15 corridas
nuevas**. Se fija este número ahora porque el DSR depende de él.

## Respuesta a la pregunta de diseño del programa original ("¿vender todo o una parte?")

No se elige una respuesta de antemano — es exactamente lo que la grilla
compara: la variante 1 vende todo, las variantes 2 y 4 venden una
parte. El resultado decide cuál (si alguna) funciona mejor, no un
supuesto previo.

## Extensión necesaria del harness (declarada, no silenciosa)

El harness de walk-forward de STR-007 siempre cierra el 100% de la
posición de una vez (su stop nunca fue parcial). Las variantes 2 y 4
de este estudio requieren que el harness trackee **tamaño de posición
fraccional** a lo largo del tiempo (ej. 100% → 67% → 34% → 0%), no solo
un estado binario abierto/cerrado. Esto es una extensión real del
harness compartido, documentada aquí antes de construirla — no un
parámetro más.

## Validación

Mismo estándar: DSR (`prl.stats.deflated_sharpe_ratio`, `n_trials=15`)
sobre los retornos diarios OOS concatenados de las 5 ventanas, por
estrategia y variante.

## Criterio de éxito (idéntico en estructura al de STR-007, fijado antes de correr)

Una variante "mejora" sobre el control (fila 0, ya medido) si, en el
promedio de las 5 ventanas OOS, para esa misma estrategia:

1. Calmar Ratio OOS promedio **estrictamente mayor** que el del control, Y
2. Al menos 3 de 5 ventanas con Sharpe OOS > 0, Y
3. DSR (n_trials=15) > 0.80.

`REJECTED` si ninguna variante nueva cumple las 3 condiciones para
ninguna estrategia (mismo resultado que obtuvo STR-007 para stop-loss
— sería la segunda vez que el mecanismo actual de producción resulta
difícil de superar con un cambio aislado). `VALIDATED` por
estrategia+variante si las 3 se cumplen. `INCONCLUSIVE` en cualquier
otro caso (ej. supera 2 de 3 condiciones).

## Métricas adicionales que pide el programa original (se calculan, no cambian el criterio de éxito)

Ganancia promedio por operación, MFE vs. MAE, Profit Factor, Win Rate,
rendimiento neto después de comisiones — se reportan en `RESULTADOS.md`
junto a las 3 condiciones del criterio de éxito, para que el usuario
vea el cuadro completo, pero no sustituyen el criterio ya fijado (el
programa mismo pide explícitamente no optimizar solo por Win Rate).

## Fuera de alcance de v1

Búsqueda del umbral óptimo de cada variante (9% vs 12% ya es la única
variación de parámetro permitida, declarada arriba, no una búsqueda
abierta). Aplicar esto a EXP-005 (Reverse Winners) o a EXP-014 (eToro)
— este estudio es sobre las 3 estrategias de `algo_trading_platform`
únicamente, igual alcance que STR-007; extender a otras estrategias
sería una fase posterior si esto da evidencia real.

## Research Lab (`jesus-site`) — no se publica todavía

Mismo criterio que el resto del laboratorio.

## Registro de cambios

| Fecha | Cambio | Commit |
|---|---|---|
| 2026-12-19 | Pre-registro inicial, traduciendo la propuesta del usuario ("Dynamic Profit Taking Engine") al mismo molde que STR-007, reutilizando su control ya medido. LOCK. | (este commit) |
