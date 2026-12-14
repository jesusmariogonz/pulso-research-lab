# Cortos exploratorios — cohorte 2: registro completo

**Etiqueta: EXPLORATORIO, solo papel, SIN fundamento científico.** Es un seguimiento a pedido del usuario, no un
experimento con el estándar de EXP-001…EXP-013: no hay hipótesis contrastable con potencia estadística, no hay
grilla ni corrección por múltiples pruebas, no hay DSR ni placebo, y la muestra es de 3 acciones durante 5 sesiones.
Se documenta con el mismo nivel de transparencia (qué se fijó, cuándo, qué se decidió después y por qué) para que
las limitaciones queden tan claras como el resultado. Ningún dinero real ni broker interviene.

Continúa `../EXPLORATORIO-cortos-5-dias/` (cohorte 1, cerrada el 2026-12-10; resultado en su `RESULTADO.md`:
promedio +13.38% neto sobre $1,000 nominales por acción, 3 de 3 ganaron, impulsado por BHF).

## Pregunta
Misma que la cohorte 1: ¿las acciones que cumplen señales técnicas bajistas y no están en EXP-005 caen en
5 sesiones, y valdría la pena abrir cortos? Esta cohorte solo agrega una observación más, no una prueba.

## Cronología (commits reales, UTC)
| Timestamp (UTC) | Commit | Qué se fijó |
|---|---|---|
| 2026-12-14 04:20:35 | `4c760d3` | Pre-registro, lista fijada (RH, FIS, FLG + control), scripts de selección y seguimiento. **Antes de la apertura del 12-14**, con datos hasta el cierre del 12-11 |
| 2026-12-14 04:23:36 | `48efbc3` | El seguimiento escribe el plan cuando aún no hay datos de la ventana (cambio de presentación, no de reglas) |
| 2026-12-14 (rutina) | — | Seguimiento diario 22:07 UTC lun–vie; el viernes 12-18 escribe `RESULTADO.md` |

## Decisiones tomadas (y quién las tomó)
1. **Capital:** inicialmente 5,000 MXN → US$250 (commit `4c760d3`); **cambiado el 12-14 antes de la apertura, a pedido del usuario,** a lo que quedó en
   efectivo al cierre de la cohorte 1: 3,000 MXN × 1.1338 = 3,401.40 MXN ≈ US$170.07 a 20.00 (re-denominación: la cohorte 1 se simuló en USD).
   3 posiciones de ≈ US$56.69. Tipo de cambio fijo: no se modela el peso. Ver la adenda del `PREREGISTRO.md`.
2. **Una sola cohorte** (elegido por el usuario); sin repetir cada semana por ahora.
3. **Filtro reconstruido (mío):** el filtro de la cohorte 1 se definió en un chat y no quedó en código. Los umbrales de
   `scripts/seleccion_cortos.py` son una reconstrucción hecha el 12-14; esta cohorte **no es estrictamente comparable**
   con la anterior. DAN, que estaba en la lista original, hoy cumple solo 2 de 4.
4. **Exclusión de la cohorte anterior (mía):** BHF y WAFD cumplían 4/4 pero se excluyeron junto con DAN: el salto de
   BHF vino de un evento puntual (cancelación de la compra de Aquarian) y repetirla mezclaría eventos con la señal.
   Se decidió antes de entrar, pero **sí vi la lista completa** antes de decidir la exclusión.
5. **Stop fijado de antemano** (2.5×ATR(14) diario, solo baja): a diferencia de la cohorte 1, aquí el stop NO es una
   adenda posterior a la entrada. El multiplicador 2.5 se heredó de la cohorte 1; no está optimizado.
6. **Otras exclusiones:** posiciones abiertas en EXP-005, en los motores de paper y en el motor en vivo.

## Limitaciones declaradas
- 3 acciones, 5 sesiones, una sola ventana: ningún resultado, bueno o malo, justifica abrir ni descartar cortos reales.
- Selección entre 54 acciones con 4/4 por criterio de desempate (peor rendimiento a 126 sesiones relativo a SPY), lo
  que favorece nombres que ya cayeron mucho (riesgo de rebote, "reversal").
- Fundamentales, interés corto, insiders y noticias no se evaluaron.
- No modelados: costo de préstamo, disponibilidad real para prestar, dividendos, liquidación forzada, tipo de cambio.
  Posiciones de ≈US$83 probablemente no serían viables en un broker real.
- Precios de Yahoo Finance sin ajustar; la última barra del día en curso es parcial hasta el cierre.
- Sin revisión independiente.

## Reproducibilidad
`python scripts/seleccion_cortos.py 2026-12-11 sel.csv excluir.txt` (lista) y
`python scripts/seguimiento_cortos_cohorte2.py salida.json` (seguimiento). Lista fijada:
`lista_fijada_2026-12-14.csv` (52 acciones con 4/4 menos las 3 elegidas = 49 de control, más las demás evaluadas
marcadas como `otros`). Reglas completas: `PREREGISTRO.md`.
