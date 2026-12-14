"""Selección de cortos EXPLORATORIOS (reconstrucción versionada del filtro bajista del 2026-12-04).

    python scripts/seleccion_cortos.py <fecha_corte YYYY-MM-DD> <salida.csv> [excluir.txt]

Usa SOLO datos hasta el cierre de <fecha_corte>. Universo: data/universes/sp1500_short_pressure.txt.
Los umbrales son una RECONSTRUCCIÓN (los originales del 12-04 se definieron en un chat y no quedaron
en código); se fijan aquí, antes de ver ningún precio posterior a la fecha de corte.

Criterios (cada uno vale 1):
  tendencia_bajista     cierre < SMA50 < SMA200
  momentum_negativo     rendimiento a 63 y a 126 sesiones MENOR que el de SPY en ambos plazos
  ruptura_con_volumen   en las últimas 5 sesiones, un cierre por debajo del mínimo de las 20 sesiones
                        previas con volumen > 1.5x el promedio de 20 sesiones
  caidas_crecientes     en las últimas 20 sesiones hay más días con caída <= -2% que en las 20 previas
                        (y al menos 2)
Desempate: peor rendimiento a 126 sesiones relativo a SPY. Excluye los símbolos del archivo opcional.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
UNIVERSO = ROOT / "data" / "universes" / "sp1500_short_pressure.txt"


def descargar(simbolos, hasta):
    fin = (pd.Timestamp(hasta) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    out = {}
    for i in range(0, len(simbolos), 250):
        lote = simbolos[i:i + 250]
        df = yf.download(lote, start="2025-10-01", end=fin, interval="1d", auto_adjust=False,
                         progress=False, group_by="ticker", threads=True)
        for s in lote:
            try:
                d = df[s].dropna(subset=["Close"])
            except KeyError:
                continue
            d.index = pd.to_datetime(d.index).tz_localize(None)
            if len(d):
                out[s] = d
    return out


def evaluar(d, spy):
    if len(d) < 210 or d.index[-1] != spy.index[-1]:
        return None
    c, v = d["Close"], d["Volume"]
    ret = lambda s, n: s.iloc[-1] / s.iloc[-1 - n] - 1
    r3, r6 = ret(c, 63), ret(c, 126)
    rel6 = (r6 - ret(spy["Close"], 126)) * 100
    tend = bool(c.iloc[-1] < c.rolling(50).mean().iloc[-1] < c.rolling(200).mean().iloc[-1])
    mom = bool(r3 < ret(spy["Close"], 63) and r6 < ret(spy["Close"], 126))
    rup = False
    for k in range(1, 6):
        i = len(d) - k
        if c.iloc[i] < d["Low"].iloc[i - 20:i].min() and v.iloc[i] > 1.5 * v.iloc[i - 20:i].mean():
            rup = True
    rets = c.pct_change()
    n_rec = int((rets.iloc[-20:] <= -0.02).sum())
    n_prev = int((rets.iloc[-40:-20] <= -0.02).sum())
    cai = bool(n_rec >= 2 and n_rec > n_prev)
    return {"criterios": int(tend) + int(mom) + int(rup) + int(cai), "tendencia_bajista": tend, "momentum_negativo": mom,
            "ruptura_con_volumen": rup, "caidas_crecientes": cai, "rend_6m_vs_SPY_pp": round(rel6, 1),
            "cierre": round(float(c.iloc[-1]), 2), "volumen_prom_20": int(v.iloc[-20:].mean())}


def main(corte, salida, excluir):
    simbolos = [s.strip() for s in UNIVERSO.read_text().split() if s.strip() and s.strip() not in excluir]
    datos = descargar(simbolos + ["SPY"], corte)
    spy = datos["SPY"]
    filas = []
    for s in simbolos:
        if s in datos and (e := evaluar(datos[s], spy)):
            filas.append({"simbolo": s, **e})
    df = pd.DataFrame(filas).sort_values(["criterios", "rend_6m_vs_SPY_pp"], ascending=[False, True])
    df.to_csv(salida, index=False)
    print(f"evaluadas={len(df)} con_4={int((df.criterios == 4).sum())} fecha_spy={spy.index[-1].date()}")
    print(df.head(8).to_string(index=False))


if __name__ == "__main__":
    excl = set(Path(sys.argv[3]).read_text().split()) if len(sys.argv) > 3 else set()
    main(sys.argv[1], Path(sys.argv[2]), excl)
