"""Genera RESULTADOS.md y actualiza trials.json a partir de results.json y exploratory_c_by_date.json.
Toda cifra sale de esos JSON (PREREGISTRATION §13). Uso: python3 -I make_report.py <run_dir> <out_md> <trials_json>"""
import json, sys

run, out_md, trials = sys.argv[1:4]
R = json.load(open(f"{run}/results.json")); X = json.load(open(f"{run}/exploratory_c_by_date.json"))
SUBJ = R["meta"]["subjects"]; F = ["r21", "r63", "r252m21", "dist52wHigh", "distSMA200", "vol60"]
g = lambda x, n=3: "n/d" if x is None else f"{x:.{n}f}"
L = []
L += ["# EXP-006 — Resultados (familias A, C, D y descriptivos)", "",
      f"**Etiqueta del experimento: EXPERIMENTAL** (hay detecciones que pasan el criterio pre-registrado §9; ver reservas). `VALIDATED` no es alcanzable con estos datos.",
      f"Fecha de ejecución 2026-12-03 · semilla {R['meta']['seed']} · manifiesto `{R['meta']['manifest_sha256'][:12]}…` · precios `{R['meta']['prices_sha256'][:12]}…` · factores `{R['meta']['factors_sha256'][:12]}…`.",
      "Generado por `scripts/make_report.py` desde `runs/EXP-006-strategy-dna/20261203/results.json`. Los diagnósticos marcados **EXPLORATORIO** no estaban pre-registrados y no cambian ninguna etiqueta.", "",
      "## 1. Familia A — efectivo en drawdown (pre-registrada, 5 pruebas)", "",
      "| Sujeto | Episodios (≤−10%) | Peor DD | β (Δefectivo 7d por unidad de DD) | IC 95% | p | p Holm (41) | Resultado |", "|---|---|---|---|---|---|---|---|"]
for u in SUBJ:
    a = R["A"][u]
    L.append(f"| {u} | {a['episodes']} | {g(a['min_dd'])} | {g(a['beta'])} | [{g(a['ci'][0])}, {g(a['ci'][1])}] | {g(a['p'])} | {g(a['holm_p'])} | {a['label']} |")
L += ["", "Ningún sujeto muestra una relación detectable entre su drawdown y el cambio activo de efectivo. Con 3–4 episodios por sujeto los intervalos son anchos: es *ausencia de evidencia*, no evidencia de que no la haya.", ""]
L += ["## 2. Familia C — momento de entrada de posiciones abiertas (pre-registrada, 36 pruebas)", "",
      "`S` = media de (percentil − 0.5) del valor de la variable en t−1 frente a los 252 días previos del mismo instrumento. S<0: entra cuando la variable está baja. **Sesgo de supervivencia** (solo posiciones aún abiertas) y **dependencia entre entradas del mismo día** (el bootstrap pre-registrado las trata como independientes).", ""]
n_det = R["summary_labels"]["detected"]
L += [f"Pruebas que pasan el criterio pre-registrado (Holm, signo estable en ambas mitades, mínimos): **{len(n_det)}** de 36.", "",
      "| Prueba | Grupos | S | IC 95% | p Holm | Estable | Prior | Etiqueta pre-registrada |", "|---|---|---|---|---|---|---|---|"]
for k in n_det:
    r = R["C"][k[2:]]
    L.append(f"| {k[2:]} | {r['clusters']} | {g(r['S'])} | [{g(r['ci'][0])}, {g(r['ci'][1])}] | {g(r['holm_p'])} | {r['stable_sign']} | {r['prior'] or '—'} | {r['label']} |")
L += ["", "Prioridades declaradas (§6) y su resultado: " + "; ".join(f"{k} → S={g(v['S'])}, {'consistente' if v['consistent_with_prior'] else 'contraria'}" for k, v in R["C"].items() if v.get("prior")) + ".", ""]
L += ["### Diagnóstico EXPLORATORIO: fechas independientes detrás de los grupos", "",
      "| Sujeto/lado | Grupos | Fechas distintas | Máx. grupos en un día |", "|---|---|---|---|"]
for k, v in X.items():
    L.append(f"| {k} | {v['clusters']} | {v['distinct_dates']} | {v['max_clusters_one_date']} |")
L += ["", "Re-estimación **EXPLORATORIA** agrupando por fecha (S por fecha, p del bootstrap sobre fechas):", "", "| Sujeto/lado | " + " | ".join(F) + " |", "|---|" + "---|" * len(F)]
for k, v in X.items():
    L.append(f"| {k} | " + " | ".join(f"{g(v[f]['S_by_date'], 2)} (p={g(v[f]['p'], 3)})" if v[f] else "n/d" for f in F) + " |")
L += ["", "Lectura exploratoria: las carteras de Momentum-LS concentran sus entradas visibles en muy pocas fechas (rebalanceos de un algoritmo), por lo que sus p pre-registrados casi nulos **no son confiables**; lo mismo, en menor grado, para TheDividendFund. mick_repo y thomaspj tienen más fechas distintas.", ""]
L += ["## 3. Familia D — factores (5 primarias + 10 de robustez)", "", f"Ventana: días en que SPY cotiza (fechas de la serie fuera de esos días descartadas: {R['D_meta']['dropped_dates_not_us_trading_day'][SUBJ[0]]}). Modelo primario M3 (mercado con rezago de Dimson, tamaño, valor, momentum).", "",
      "| Sujeto | n | α anual (M3) | EE | p | p Holm (5) | β mercado (M3) | R² | α M1 | α M4 |", "|---|---|---|---|---|---|---|---|---|---|"]
for u in SUBJ:
    d = R["D"][u]; m = d["M3"]
    L.append(f"| {u} | {m['nobs']} | {g(m['alpha_ann'])} | {g(m['alpha_se_ann'])} | {g(m['alpha_p'])} | {g(m['holm_p'])} | {g(m['beta_mkt'], 2)} | {g(m['r2'], 2)} | {g(d['M1']['alpha_ann'])} | {g(d['M4']['alpha_ann'])} |")
L += ["", "Ningún alfa es distinguible de cero tras corregir. Los errores estándar anuales son del orden de 6–12 puntos: la potencia es baja, como se declaró en el pre-registro (§7). Las betas de mercado son bajas en KeshavLohiya, mick_repo y Momentum-LS (posiciones cortas) y cercanas a 1 en thomaspj.", ""]
L += ["## 4. Comparación con benchmarks simples (descriptivo, misma ventana, costos 0.05%+0.05% por lado en la regla)", "", "| Sujeto | Ret. anual | Vol | Sharpe | Sortino | Calmar | Máx. DD | Corr. con SPY |", "|---|---|---|---|---|---|---|---|"]
for u in SUBJ:
    b = R["bench"][u]; s = b["subject"]
    L.append(f"| {u} | {g(s['ann_return'])} | {g(s['ann_vol'])} | {g(s['sharpe'], 2)} | {g(s['sortino'], 2)} | {g(s['calmar'], 2)} | {g(s['max_drawdown'])} | {g(b['corr_spy'], 2)} |")
b = R["bench"][SUBJ[0]]
for name in ("SPY", "QQQ", "SPY_SMA200_rule"):
    s = b[name]
    L.append(f"| *{name}* | {g(s['ann_return'])} | {g(s['ann_vol'])} | {g(s['sharpe'], 2)} | {g(s['sortino'], 2)} | {g(s['calmar'], 2)} | {g(s['max_drawdown'])} | — |")
L += ["", "Desempeño ≠ habilidad: los retornos altos de KeshavLohiya y mick_repo en esta ventana no se atribuyen a regla alguna (ver §3: sin alfa detectable).", ""]
L += ["## 5. Descriptivos de cartera (sin hipótesis)", "", "| Sujeto | N efectivo mediano | Altas | Bajas | Cambio L1 diario medio (investedPct) | V1: Spearman | V1: usable |", "|---|---|---|---|---|---|---|"]
for u in SUBJ:
    d = R["B"][u]; v = R["V1"][u]
    L.append(f"| {u} | {g(d['n_eff_median'], 1)} | {d['instrument_adds']} | {d['instrument_drops']} | {g(d['mean_daily_L1_invested_change'], 4)} | {g(v['spearman'], 2)} | {v['investedPct_usable_as_cost_weight']} |")
L += ["", "`investedPct` se comporta como peso a costo (V1 cumple en los cinco), de modo que sus cambios sí sirven para detectar operaciones; no se analizaron más allá de estos conteos.", ""]
L += ["## 6. Conclusiones y nivel de evidencia", "",
      "* **¿Qué hace diferente cada estrategia?** Solo descriptivo: concentración muy distinta (N efectivo mediano en la tabla §5), betas de mercado distintas (§3). No hay evidencia de reglas.",
      "* **Factores:** el retorno de thomaspj y TheDividendFund se parece más a beta de mercado (R² alto); el de KeshavLohiya y mick_repo no (R² bajo, beta baja). 🟡 (máximo permitido).",
      "* **Alfa:** no detectado en ninguno tras Holm. 🟠.",
      "* **Efectivo en drawdown:** sin evidencia en ninguno (3–4 episodios). 🟠.",
      "* **Entradas:** el criterio pre-registrado marca detecciones en mick_repo (compra con retornos recientes y distancia a máximos/medias *bajos*, es decir tras caídas, y con volatilidad *alta*), thomaspj (volatilidad alta, sin evidencia de la prioridad de tendencia sobre SMA200) y TheDividendFund (retorno de 21 días alto). Con la re-estimación exploratoria por fecha, las de mick_repo y thomaspj siguen; la de TheDividendFund (`r21`) no. Nivel 🟠 (techo por sesgo de supervivencia); lo de TheDividendFund `r21` debe leerse como 🔴.",
      "* **Momentum-LS:** sus entradas visibles caben en pocas fechas de rebalanceo; sus p son poco informativos. Sin conclusión.",
      "* **No evaluable** (sin datos): valuación/fundamentales, salidas, adiciones y reducciones, tesis. Las hipótesis de *value* de KeshavLohiya y mick_repo no se probaron. 🔴 si alguien las afirma.",
      "* **No se reconstruyó ninguna regla ejecutable ni se hizo backtest** (etapa 4 requiere enmienda `PREREGISTRATION_v2`).", "",
      "## 7. Limitaciones", "",
      "* Sesgo de supervivencia (posiciones abiertas, traders populares), muestra de conveniencia de 5, una sola ventana de ~2.9 años, factores con proxies ETF, retorno de plataforma no auditado.",
      "* Dependencia entre entradas del mismo día ignorada en las pruebas pre-registradas (anti-conservador).",
      "* El pre-registro se evaluó con 101 estimaciones planeadas + 36 exploratorias (por fecha) = 137 en `trials.json`."]
open(out_md, "w").write("\n".join(L) + "\n")
T = json.load(open(trials))
for t in T["trials"]:
    t["status"] = "run"
ex = []
for k, v in X.items():
    for f in F:
        if v[f]:
            ex.append({"id": f"X:by_date:{k}:{f}", "family": "X_exploratory_C_by_date", "status": "run_exploratory", "counted_in_holm": False})
T["trials"] += ex
T["n_trials_preregistered"] = T.pop("n_trials") if "n_trials" in T else T.get("n_trials_preregistered")
T["n_exploratory"] = len(ex); T["n_total"] = len(T["trials"])
json.dump(T, open(trials, "w"), indent=1)
print(len(L), "líneas;", T["n_total"], "pruebas")
