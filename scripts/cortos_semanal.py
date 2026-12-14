"""Serie SEMANAL de cortos exploratorios (solo papel, sin rigor científico). CAPITAL COMPUESTO (cambio del 2026-12-14):
la cohorte 2 arranca con 5,000 MXN = US$250; cada cohorte siguiente entra con TODO el efectivo en que terminó la anterior
(capital previo + P&L neto con stop, ya cerradas las posiciones). La simulación es en USD; los MXN son referencia al tipo de
cambio fijo de cada cohorte (el movimiento del peso NO forma parte del P&L).

    python scripts/cortos_semanal.py fijar [--hoy YYYY-MM-DD] [--seco]   # lunes antes de la apertura
    python scripts/cortos_semanal.py seguir <salida.json>                # a diario, tras el cierre

`fijar` elige las 3 acciones de la semana con el filtro de scripts/seleccion_cortos.py (datos hasta la última
sesión ANTES de la entrada), escribe config.json, lista_fijada.csv y PREREGISTRO.md en
experiments/EXPLORATORIO-cortos-semanales/<fecha_entrada>/ (la rutina lo commitea ANTES de la apertura).
`seguir` recalcula todas las cohortes (la 2 vive en EXPLORATORIO-cortos-cohorte-2) y el resumen acumulado.
Reglas = PREREGISTRO.md de la cohorte 2; la única diferencia declarada es el tipo de cambio (se fija por cohorte).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd
import yfinance as yf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from seguimiento_cortos import K_ATR, atr_pct_serie, r, simular_stop  # noqa: E402
import seleccion_cortos as sel  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
EXPS = ROOT / "experiments"
C2 = EXPS / "EXPLORATORIO-cortos-cohorte-2"
SEMANALES = EXPS / "EXPLORATORIO-cortos-semanales"
SITE_LIB = Path("/home/user/jesus-site/lib")
COSTO = 0.001
N_POS = 3
FERIADOS = {dt.date.fromisoformat(x) for x in (
    "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-04-02", "2027-05-31", "2027-06-18", "2027-07-05")}


def es_sesion(d):
    return d.weekday() < 5 and d not in FERIADOS


def sesion_desde(d, paso=1):
    while not es_sesion(d):
        d += dt.timedelta(days=paso)
    return d


def fechas_semana(hoy):
    entrada = sesion_desde(hoy, 1)
    viernes = entrada + dt.timedelta(days=4 - entrada.weekday())
    return entrada, sesion_desde(viernes, -1)


def excluidos():
    s = set()

    def walk(x):
        if isinstance(x, dict):
            if "symbol" in x and ("shares" in x or "entry_price" in x):
                s.add(x["symbol"])
            if "ticker" in x:
                s.add(x["ticker"])
            for k, v in x.items():
                if "cerrad" not in k:
                    walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    for f in ("exp005-snapshot.json", "paper-trading-snapshot.json", "trading-snapshot-vivo.json",
              "piloto-mean-reversion-snapshot.json", "piloto-mean-reversion-b-snapshot.json"):
        p = SITE_LIB / f
        if p.exists():
            d = json.loads(p.read_text())
            walk({k: v for k, v in d.items() if "cerrad" not in k} if isinstance(d, dict) else d)
        else:
            print(f"AVISO: no existe {p}; esa fuente no se excluye")
    return s


def configs():
    out = []
    for cfg in [C2 / "config.json", *sorted(SEMANALES.glob("*/config.json"))]:
        if cfg.exists():
            c = json.loads(cfg.read_text())
            c["dir"] = cfg.parent
            out.append(c)
    return sorted(out, key=lambda c: c["entrada"])


def fijar(hoy, seco):
    entrada, salida = fechas_semana(hoy)
    if (SEMANALES / str(entrada) / "config.json").exists() or any(c["entrada"] == str(entrada) for c in configs()):
        print(f"cohorte {entrada} ya fijada; nada que hacer"); return
    previa = [c for c in configs() if c["entrada"] < str(entrada)]
    ex = excluidos()
    if previa:
        lp = pd.read_csv(previa[-1]["dir"] / previa[-1]["lista"])
        ex |= set(lp[lp.grupo == "seleccion"].simbolo)
    corte = (entrada - dt.timedelta(days=1)).isoformat()
    capital_usd = 250.0
    if previa:
        pv = previa[-1]
        lp2 = pd.read_csv(pv["dir"] / pv["lista"])
        sy = sorted(set(lp2[lp2.grupo.isin(["seleccion", "control"])].simbolo) | {"SPY"})
        dd = yf.download(sy, period="120d", interval="1d", auto_adjust=False, progress=False, group_by="ticker", threads=True)
        dat = {}
        for z in sy:
            try:
                q = dd[z].dropna(subset=["Close"]); q.index = pd.to_datetime(q.index).tz_localize(None); dat[z] = q
            except KeyError:
                pass
        hp = seguir_cohorte(pv, dat, pd.Timestamp.now(tz="America/New_York"))
        if hp["estado"] != "cerrada":
            print(f"ABORTO: la cohorte previa {pv['id']} no está cerrada (estado={hp['estado']}); no se fija la nueva para no inventar el capital"); return
        capital_usd = round(hp["capital_usd"] + hp["cartera"]["pnl_con_stop_usd"], 2)
        print(f"capital previo {hp['capital_usd']} + P&L {hp['cartera']['pnl_con_stop_usd']} = {capital_usd} USD")
    fx_df = yf.download("MXN=X", start=(entrada - dt.timedelta(days=10)).isoformat(), end=entrada.isoformat(), progress=False, auto_adjust=False)
    fx = round(float(fx_df["Close"].dropna().iloc[-1].squeeze()), 2)
    simbolos = [x.strip() for x in sel.UNIVERSO.read_text().split() if x.strip() and x.strip() not in ex]
    datos = sel.descargar(simbolos + ["SPY"], corte)
    spy = datos["SPY"]
    filas = [{"simbolo": s, **e} for s in simbolos if s in datos and (e := sel.evaluar(datos[s], spy))]
    df = pd.DataFrame(filas).sort_values(["criterios", "rend_6m_vs_SPY_pp"], ascending=[False, True])
    cuatro = df[df.criterios == 4]
    df["grupo"] = "otros"
    df.loc[cuatro.index[:N_POS], "grupo"] = "seleccion"
    df.loc[cuatro.index[N_POS:], "grupo"] = "control"
    elegidas = list(df[df.grupo == "seleccion"].simbolo)
    print(f"entrada={entrada} salida={salida} corte={spy.index[-1].date()} fx={fx} evaluadas={len(df)} con_4={len(cuatro)} elegidas={elegidas}")
    if seco:
        print("--seco: no se escribe nada"); return
    if not elegidas:
        print("Ninguna acción cumple 4/4: no se abre cohorte esta semana"); return
    d = SEMANALES / str(entrada)
    d.mkdir(parents=True, exist_ok=True)
    df.to_csv(d / "lista_fijada.csv", index=False)
    cfg = {"id": str(entrada), "entrada": str(entrada), "salida": str(salida), "capital_usd": capital_usd, "capital_mxn": round(capital_usd * fx, 2), "fx_mxn_usd": fx,
           "lista": "lista_fijada.csv", "fijada_utc": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%MZ"), "datos_hasta": str(spy.index[-1].date())}
    (d / "config.json").write_text(json.dumps(cfg, indent=2))
    nom = capital_usd / len(elegidas)
    (d / "PREREGISTRO.md").write_text(f"""# Cortos exploratorios semanales — cohorte {entrada}

**EXPLORATORIO, solo papel, sin fundamento científico.** Reglas = `../../EXPLORATORIO-cortos-cohorte-2/PREREGISTRO.md`
(diseño, costos y limitaciones), con el capital compuesto de `../README.md`. Generado automáticamente por `scripts/cortos_semanal.py fijar`, con
datos hasta el cierre del {spy.index[-1].date()} y ANTES de la apertura del {entrada}.

- Capital COMPUESTO: US${capital_usd:,.2f} = todo el efectivo con que terminó la cohorte anterior (capital + P&L neto con stop), ≈ {capital_usd * fx:,.0f} MXN a {fx:.2f} MXN/USD (referencia; el tipo de cambio no afecta el P&L).
- Selección: las {len(elegidas)} acciones con 4 de 4 criterios y peor rendimiento a 126 sesiones contra SPY: **{', '.join(elegidas)}**
  ({len(cuatro)} cumplieron 4/4; {len(cuatro) - len(elegidas)} van al control). US${nom:,.2f} por posición.
- Excluidas: posiciones abiertas de EXP-005, de los motores de paper, del motor en vivo y de los pilotos, y las elegidas de la cohorte anterior.
- Entrada: apertura del {entrada}. Salida: cierre del {salida}, salvo trailing stop ({K_ATR}× ATR(14) diario, solo baja). Costos 0.1% por lado.
- Un feriado mueve la entrada/salida a la sesión hábil más cercana (calendario fijo en el script). Un cierre anticipado (p. ej. 24-dic) cuenta como cierre.
""")
    print("escrito", d)


def corto(d_full, entrada, salida, parcial):
    atr = atr_pct_serie(d_full)
    d = d_full.loc[entrada:salida]
    if d.empty:
        return None
    previo = atr.loc[:entrada].iloc[:-1].dropna()
    atr_ini = float(previo.iloc[-1]) if len(previo) else 5.0
    e = float(d["Open"].iloc[0])
    dias = [{"fecha": str(f.date()), "cierre": r(x["Close"]), "retorno_corto_bruto_pct": r((e - float(x["Close"])) / e * 100),
             "parcial": bool(parcial and i == len(d) - 1)} for i, (f, x) in enumerate(d.iterrows())]
    ult = dias[-1]
    st = simular_stop(e, [(str(f.date()), float(x["Open"]), float(x["High"]), float(x["Close"]), float(atr.loc[f])) for f, x in d.iterrows()], atr_ini)
    if st["estado"] == "abierta":
        st["retorno_bruto_pct"] = ult["retorno_corto_bruto_pct"]
        st["retorno_neto_pct"] = r(ult["retorno_corto_bruto_pct"] - 2 * COSTO * 100)
    return {"entrada": r(e), "dias": dias, "stop": st, "ultimo_precio": ult["cierre"],
            "retorno_bruto_pct": ult["retorno_corto_bruto_pct"], "retorno_neto_pct": r(ult["retorno_corto_bruto_pct"] - 2 * COSTO * 100),
            "mayor_alza_contra_pct": r((float(d["High"].max()) / e - 1) * 100), "mayor_baja_pct": r((float(d["Low"].min()) / e - 1) * 100)}


def seguir_cohorte(c, datos_cache, ahora):
    lista = pd.read_csv(c["dir"] / c["lista"])
    elegidas = list(lista[lista.grupo == "seleccion"].simbolo)
    ctrl = list(lista[lista.grupo == "control"].simbolo)
    fx = c["fx_mxn_usd"]
    cap = c.get("capital_usd") or c["capital_mxn"] / fx
    nom = cap / len(elegidas)
    base = {"id": c["id"], "entrada_fecha": c["entrada"], "salida_fecha": c["salida"], "capital_usd": r(cap), "capital_mxn": r(cap * fx), "fx_mxn_usd": fx,
            "nominal_por_posicion_usd": r(nom), "control_n": len(ctrl), "k_atr": K_ATR, "costo_por_lado_pct": COSTO * 100,
            "dir": c["dir"].name if c["dir"] == C2 else f"{c['dir'].parent.name}/{c['dir'].name}"}
    datos = datos_cache
    ultima = max(d.index[-1] for d in datos.values()).date()
    if str(ultima) < c["entrada"]:
        return {**base, "estado": "pendiente", "plan": [{"simbolo": s, "cierre_previo": r(datos[s]["Close"].iloc[-1]) if s in datos else None} for s in elegidas]}
    parcial = (ultima == ahora.date()) and ((ahora.hour, ahora.minute) < (16, 30))
    pos = []
    for s in elegidas:
        x = corto(datos[s], c["entrada"], c["salida"], parcial) if s in datos else None
        if x:
            pos.append({"simbolo": s, **x, "pnl_sin_stop_usd": r(nom * x["retorno_neto_pct"] / 100), "pnl_con_stop_usd": r(nom * x["stop"]["retorno_neto_pct"] / 100)})
    cs = {}
    for s in ctrl:
        x = corto(datos[s], c["entrada"], c["salida"], parcial) if s in datos else None
        if x:
            for dd in x["dias"]:
                cs.setdefault(dd["fecha"], []).append(dd["retorno_corto_bruto_pct"])
    spy = corto(datos["SPY"], c["entrada"], c["salida"], parcial) if "SPY" in datos else None
    nominal = nom * len(pos)
    cart = {"nominal_total_usd": r(nominal), "pnl_sin_stop_usd": r(sum(p["pnl_sin_stop_usd"] for p in pos)),
            "pnl_con_stop_usd": r(sum(p["pnl_con_stop_usd"] for p in pos)), "stops_activados": sum(1 for p in pos if p["stop"]["estado"] == "activado")}
    for k in ("sin_stop", "con_stop"):
        cart[f"pnl_{k}_pct"] = r(cart[f"pnl_{k}_usd"] / nominal * 100)
        cart[f"pnl_{k}_mxn"] = r(cart[f"pnl_{k}_usd"] * fx)
    cerrada = str(ultima) >= c["salida"] and not parcial
    return {**base, "estado": "cerrada" if cerrada else "en_curso", "ultima_fecha_con_datos": str(ultima), "ultima_barra_parcial": parcial,
            "cartera": cart, "seleccion": pos,
            "control": {"n": len([s for s in ctrl if s in datos]), "dias": [{"fecha": f, "retorno_corto_bruto_pct": r(sum(v) / len(v)), "n": len(v)} for f, v in sorted(cs.items())]},
            "spy_largo": ({"entrada": spy["entrada"], "dias": [{"fecha": z["fecha"], "retorno_largo_pct": r(-z["retorno_corto_bruto_pct"])} for z in spy["dias"]]} if spy else None)}


def resultado_md(h):
    k = h["cartera"]
    filas = "\n".join(f"| {p['simbolo']} | ${p['entrada']} | ${p['ultimo_precio']} | {p['retorno_neto_pct']:+.2f}% | {p['stop']['retorno_neto_pct']:+.2f}% | {p['stop']['estado']} | {p['mayor_alza_contra_pct']:+.2f}% |" for p in h["seleccion"])
    ctrl = h["control"]["dias"][-1]["retorno_corto_bruto_pct"] if h["control"]["dias"] else None
    spy = h["spy_largo"]["dias"][-1]["retorno_largo_pct"] if h.get("spy_largo") and h["spy_largo"]["dias"] else None
    return f"""# Resultado — cohorte {h['id']} (cifras automáticas)

EXPLORATORIO, solo papel, sin fundamento científico; 3 acciones y 5 sesiones no permiten concluir nada estadístico.
Entrada apertura {h['entrada_fecha']} · salida cierre {h['salida_fecha']} · capital de entrada US${h['capital_usd']} (≈{h['capital_mxn']:,.0f} MXN a {h['fx_mxn_usd']}); efectivo final US${h['capital_usd'] + k['pnl_con_stop_usd']:.2f}, que es el capital de la cohorte siguiente. Neto de costos 0.1% por lado (no incluye préstamo, dividendos ni tipo de cambio).

| Acción | Entrada | Último | Neto sin stop | Neto con stop | Stop | Mayor alza en contra |
|---|---|---|---|---|---|---|
{filas}

- **Cartera:** con stop {k['pnl_con_stop_usd']:+.2f} USD ({k['pnl_con_stop_pct']:+.2f}%, {k['pnl_con_stop_mxn']:+.0f} MXN); sin stop {k['pnl_sin_stop_usd']:+.2f} USD ({k['pnl_sin_stop_pct']:+.2f}%). Stops activados: {k['stops_activados']}.
- **Control** (otras {h['control_n']} con 4/4, en corto, bruto): {ctrl if ctrl is None else f'{ctrl:+.2f}%'} · **SPY comprado:** {spy if spy is None else f'{spy:+.2f}%'}.
- Atribución de causas a eventos: no incluida en este archivo automático; sin causa confirmada.
"""


def seguir(salida):
    cfgs = configs()
    simbolos = {"SPY"}
    for c in cfgs:
        lp = pd.read_csv(c["dir"] / c["lista"])
        simbolos |= set(lp[lp.grupo.isin(["seleccion", "control"])].simbolo)
    df = yf.download(sorted(simbolos), period="120d", interval="1d", auto_adjust=False, progress=False, group_by="ticker", threads=True)
    datos = {}
    for s in simbolos:
        try:
            d = df[s].dropna(subset=["Close"])
        except KeyError:
            continue
        d.index = pd.to_datetime(d.index).tz_localize(None)
        datos[s] = d
    ahora = pd.Timestamp.now(tz="America/New_York")
    cohortes = []
    for c in cfgs:
        h = seguir_cohorte(c, datos, ahora)
        cohortes.append(h)
        if h["estado"] == "cerrada" and not (c["dir"] / "RESULTADO.md").exists():
            (c["dir"] / "RESULTADO.md").write_text(resultado_md(h))
            print("RESULTADO.md escrito en", c["dir"])
    cerradas = [h for h in cohortes if h["estado"] == "cerrada"]
    acum = None
    if cerradas:
        pc = [h["cartera"]["pnl_con_stop_pct"] for h in cerradas]
        spys = [h["spy_largo"]["dias"][-1]["retorno_largo_pct"] for h in cerradas if h.get("spy_largo") and h["spy_largo"]["dias"]]
        acum = {"cohortes_cerradas": len(cerradas), "promedio_pnl_con_stop_pct": r(sum(pc) / len(pc)), "cohortes_ganadoras": sum(1 for x in pc if x > 0),
                "pnl_total_con_stop_usd": r(sum(h["cartera"]["pnl_con_stop_usd"] for h in cerradas)),
                "pnl_total_con_stop_mxn": r(sum(h["cartera"]["pnl_con_stop_mxn"] for h in cerradas)),
                "promedio_spy_largo_pct": r(sum(spys) / len(spys)) if spys else None,
                "capital_inicial_usd": r(cerradas[0]["capital_usd"]), "capital_actual_usd": r(cerradas[-1]["capital_usd"] + cerradas[-1]["cartera"]["pnl_con_stop_usd"]),
                "retorno_compuesto_pct": r((cerradas[-1]["capital_usd"] + cerradas[-1]["cartera"]["pnl_con_stop_usd"]) / cerradas[0]["capital_usd"] * 100 - 100),
                "nota": "Capital compuesto: cada cohorte entra con el efectivo final de la anterior. 1 observación por semana: no hay significancia estadística."}
    out = {"etiqueta": "EXPLORATORIO — simulación en papel, sin dinero ni broker, sin fundamento científico",
           "generado": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%MZ"), "cohortes": cohortes, "acumulado": acum}
    Path(salida).write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print("ok ->", salida, [(h["id"], h["estado"]) for h in cohortes])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    f = sp.add_parser("fijar"); f.add_argument("--hoy"); f.add_argument("--seco", action="store_true")
    g = sp.add_parser("seguir"); g.add_argument("salida")
    a = ap.parse_args()
    if a.cmd == "fijar":
        fijar(dt.date.fromisoformat(a.hoy) if a.hoy else dt.datetime.now(dt.timezone.utc).date(), a.seco)
    else:
        seguir(a.salida)
