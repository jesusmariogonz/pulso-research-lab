# EXP-006 — Sustituto de mick_repo (nota de selección)

**Fecha:** 2026-12-02 · **Elegido: `TheDividendFund`** (estilo declarado: dividendos / ingreso). Muestra de **conveniencia**; no es una muestra representativa de traders de eToro.

## Cómo se eligió (declarado antes de ver su rendimiento)
1. Universo: ranking eToro (`/api/v2/portfolios/rankings`, periodo `LastTwoYears`) con `popularInvestor=true`, `riskScoreMax=4`, orden `-copiers` (popularidad, no rendimiento). 353 resultados; se inspeccionaron los primeros 100.
2. Criterio de estilo: distinto de los otros tres (value concentrado; tendencia+macro; momentum long/short) → se buscó dividendos/baja rotación, acciones, 100% largo.
3. Se verificó la ruta `assets/history` en 4 candidatos escogidos por perfil (no por retorno): TheDividendFund, triangulacapital, FundManagerZech, Slow_and_Steady. Se descartó Slow_and_Steady (principalmente ETFs, no acciones). Los otros dos también resolvían símbolos; se eligió el de estilo dividendos por diversidad metodológica. **Es una elección discrecional del analista, no un algoritmo**; los candidatos no elegidos quedan como reemplazo (triangulacapital, FundManagerZech).
4. No se consultó la serie de ganancia para elegir. El `gain` de 2 años (22.5%, anualizado 15.5%) se vio solo después de elegir; está en el rango medio de la lista, no en el extremo.

## Evidencia de datos (verificada hoy)
- Historial de efectivo: 1,067 días (2024-01-01 → 2026-12-02), igual que los demás.
- Asignación por instrumento: 349 días (desde 2025-12-02). Peso con símbolo en blanco: 2.9% en promedio, 3.0% el último día (mick_repo: ~89%). 93 símbolos distintos resueltos.
- Perfil (LastTwoYears): PI elite-pro, AUM ≈ $3.2M, 1,191 copiadores, 100% largo, apalancamiento bajo ~100%, 122 instrumentos distintos, riesgo actual 3 (máx. mensual 6), 227 semanas desde el registro. Clase de activo principal: acciones (id 5).

## Limitaciones / sesgos
- Selección por popularidad (supervivencia: es un PI activo con 1.2k copiadores). Sesgo de selección retrospectiva no eliminable.
- Cartera con ~23% de efectivo y posiciones pequeñas (promedio 0.84%): efectos de la plataforma sobre `valuePct` no verificados; no interpretar.
- Mismos huecos de datos que ETAPA1_DATOS.md (sin operaciones cerradas, sin salidas).
- Ya no hay prueba de la hipótesis original de mick_repo (value + downside); ese sujeto queda excluido.
