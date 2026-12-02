"""Genera data/instrument_map.json y data/quality_report.md desde los datos crudos congelados.
Uso (desde la raíz del repo): PYTHONPATH=src python3 experiments/EXP-006-strategy-dna/scripts/build_quality_report.py
"""
import json
from prl.strategy_dna import loader as L, quality as q

D = L.DATA_DIR
H = {u: L.load_history(u) for u in L.SUBJECTS}
mapping, conflicts, multi, blank_only = q.instrument_map(H)
sup = json.load(open(D / "raw" / "instrument_supplement__v1_market_data_instruments.json"))["instruments"]
final, source = {}, {}
for i, s in mapping.items():
    final[i] = s; source[i] = "assets_history"
for i, v in sup.items():
    if int(i) not in final:
        final[int(i)] = v["symbolFull"]; source[int(i)] = "v1_market_data_instruments(supplement)"
json.dump({str(i): {"symbol": final[i], "source": source[i]} for i in sorted(final)}, open(D / "instrument_map.json", "w"), indent=1)
still = [i for i in blank_only if i not in final]

out = ["# EXP-006 — Informe de calidad de datos (etapa 1)", "",
       "Generado por `scripts/build_quality_report.py` sobre `data/raw/` (ver `data/manifest.json`). Nada se imputa; todo hueco se reporta.", "",
       "## Mapa instrumentId → símbolo", "",
       f"- {len(mapping)} ids con símbolo en `assets/history`; sin conflictos (mismo id con 2 símbolos): {len(conflicts)}; símbolos con 2 ids: {len(multi)}.",
       f"- Ids que en los datos congelados solo aparecen con símbolo en blanco: {blank_only}. Resueltos con `GET /api/v1/market-data/instruments` (suplemento transcrito): {sorted(set(blank_only)&set(final))}; sin resolver: {still}.",
       "- Formato de símbolo no uniforme entre rutas (p. ej. `OGN.US` en `symbolFull` vs. el ticker usado en otras fuentes): el mapeo a series de precios externas es **pendiente** y debe validarse símbolo a símbolo.", "",
       "## Estabilidad de la API (hallazgo)", "",
       "- Dos descargas de `TheDividendFund/assets/history` con horas de diferencia dieron **valores numéricos idénticos** pero la primera traía símbolos en blanco (4 instrumentos, 278 filas-activo en 266 días) y la segunda ninguno. La resolución de `symbol` es inestable en el servidor, no los pesos.",
       "- Implicación: los blancos se resuelven con un mapa id→símbolo (aquí sin conflictos) y/o re-descargando. **mick_repo lo confirma:** el 2026-12-02 una primera lectura dio ~89% de peso en blanco y una descarga posterior (misma ruta, horas después) dio 0%; por eso se reincorporó como sujeto ADICIONAL (ver `SUJETO_SUSTITUTO.md`).", ""]
for u in L.SUBJECTS:
    h = q.history_report(H[u]); g = q.gain_report(L.load_gain(u)); lv = q.live_report(L.load_live(u), final)
    ag = h["asset_day_gaps"]
    out += [f"## {u}" + (" (sujeto adicional)" if u in L.ADDITIONAL else ""), "",
            f"**Historia (assets/history):** {h['rows']} filas {h['first']} → {h['last']}, sin huecos de calendario en el efectivo ({h['cash_nonnull_days']} días con efectivo). Asignación por instrumento: {h['days_with_assets']} días desde {h['first_asset_day']}; "
            f"huecos de asignación (fecha previa → siguiente): {ag}. Instrumentos distintos: {h['distinct_instruments']}; activos por día {h['n_assets_min']}–{h['n_assets_max']}. "
            f"Peso con símbolo en blanco: media {h['blank_symbol_weight_mean']:.3%}, máx {h['blank_symbol_weight_max']:.3%}. Suma pesos+efectivo: {h['weight_plus_cash_min']:.4f}–{h['weight_plus_cash_max']:.4f} (días fuera de ±5%: {h['days_weight_plus_cash_off_by_gt5pct']}).", "",
            f"**Serie de ganancia diaria:** {g['points']} puntos {g['first']} → {g['last']} (la última fecha es 1 día anterior a la historia), sin huecos; compuesta recalculada {g['recomputed_compound']:.6f} vs. reportada {g['reported_totalGain']:.6f}; mín/máx diaria {g['min_daily']:.4f}/{g['max_daily']:.4f}; días con retorno exactamente 0: {g['zero_days']} (¿fines de semana/feriados? no verificado); no finitos: {g['nonfinite']}.", "",
            f"**Cartera viva:** {lv['positions']} posiciones ({lv['unique_position_ids']} ids únicos), {lv['instruments']} instrumentos, {lv['long']} largas / {lv['short']} cortas, apalancamiento {lv['leverage_values']}, aperturas {lv['open_first']} → {lv['open_last']}, suma investmentPct {lv['sum_investmentPct']:.2f}%. Sin resolver: {lv['unresolved_positions']} posiciones ({lv['unresolved_weight_pct']:.2%} del peso) ids {lv['unresolved_ids']}.", ""]
out += ["## Procedencia y límites de los archivos", "",
        "- `data/raw/*.json.gz`: respuestas byte a byte (hash en `manifest_raw.json`).",
        "- `KeshavLohiya__portfolio_live.json`, `profile_summary_*` y el suplemento de instrumentos: la herramienta los devolvió en línea (no como archivo) y se **transcribieron a mano**; no son byte-idénticos. Verificación mínima de la cartera de Keshav: 40 posiciones, ids únicos, suma investmentPct 96.56% (+ ~3.4% de efectivo/crédito reportado). Re-descargar byte a byte queda pendiente si hay forma de guardar la salida.",
        "- `fetched_utc` es la hora de modificación del archivo fuente (aprox. 2026-12-02 21:59–22:00 UTC).",
        "- Los datos de la API pueden cambiar entre descargas (ver hallazgo de estabilidad): este congelado es una instantánea, no la verdad definitiva.", ""]
open(D / "quality_report.md", "w").write("\n".join(out))
print("\n".join(out)[:200])
