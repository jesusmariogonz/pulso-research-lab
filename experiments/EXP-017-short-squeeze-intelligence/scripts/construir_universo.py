"""Construye y congela el universo de ~200 nombres small/micro-cap de
EXP-017 (Short Squeeze Intelligence), según la regla fijada en
PREREGISTRATION.md ANTES de ver este resultado:

1. Directorio completo de símbolos listados (NASDAQ + NYSE/AMEX),
   gratis, sin auth: `nasdaqtrader.com/dynamic/SymDir/`.
2. Excluir ETFs, test issues, y tipos no-acción-común por nombre
   (Warrant, Right, Unit, Preferred, Depositary).
3. Volumen SIN llamadas nuevas por símbolo: short volume diario de
   FINRA (ya gratis, mismo endpoint de `prl.data.finra`, un archivo
   por día cubre TODO el mercado) de los últimos ~20 días hábiles.
4. Market cap y último precio vía `yf.Ticker.fast_info` para TODOS los
   candidatos con dato FINRA (sí es una llamada por ticker, pero
   `fast_info` es liviano — ~0.3s/ticker, ~4 min para ~5,700 en
   paralelo modesto) — filtra a banda $50M-$2B. **Importante**: el
   market cap se filtra ANTES de rankear por liquidez, no después —
   rankear primero por volumen en dólares sobre TODO el mercado sesga
   el resultado hacia mega-caps (ya pasó en el primer intento de este
   script: solo 10 sobrevivían la banda porque el Top 600 por volumen
   crudo eran casi todas acciones grandes).
5. Volumen en dólares = `avg_total_volume_finra × último precio`
   (FINRA ya da el volumen consolidado real, no hace falta una
   descarga OHLCV aparte) — Top 200 dentro de la banda.

NO usa ninguna fuente que requiera simular ser un navegador para
esquivar un bloqueo anti-bot (ej. api.nasdaq.com/api/screener) — se
descartó esa vía, mismo criterio que EXP-004 descartando iShares IWB.

    python3 scripts/construir_universo.py   (desde la raíz del repo)
"""

from __future__ import annotations

import io
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[3]  # .../pulso-research-lab
sys.path.insert(0, str(ROOT / "src"))

from prl.data.finra import descargar_short_volume_diario  # noqa: E402

DESTINO_UNIVERSO = ROOT / "data" / "universes" / "exp017_microcap.txt"
DESTINO_MANIFIESTO = ROOT / "data" / "universes" / "exp017_microcap_manifest.json"

URL_NASDAQ = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt"
URL_OTHER = "https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt"

PATRON_NO_COMUN = re.compile(
    r"\b(Warrant|Right[s]?|Unit[s]?|Preferred|Depositary|Depository|"
    r"Subordinated|Notes?|Debentures?|Trust Preferred)\b",
    re.IGNORECASE,
)

MKT_CAP_MIN = 50_000_000
MKT_CAP_MAX = 2_000_000_000
TOP_N = 200
N_WORKERS_FINRA = 16
N_WORKERS_MKTCAP = 5
DIAS_FINRA = 20


def normalizar_simbolo_yahoo(simbolo: str) -> str:
    return simbolo.strip().upper().replace(".", "-")


def descargar_directorios() -> tuple[pd.DataFrame, pd.DataFrame]:
    r1 = requests.get(URL_NASDAQ, timeout=30)
    r1.raise_for_status()
    # Última línea es un footer "File Creation Time: ..." sin 10 campos.
    lineas1 = [l for l in r1.text.splitlines() if l.count("|") == 7]
    nasdaq = pd.read_csv(io.StringIO("\n".join(lineas1)), sep="|")

    r2 = requests.get(URL_OTHER, timeout=30)
    r2.raise_for_status()
    lineas2 = [l for l in r2.text.splitlines() if l.count("|") == 7]
    other = pd.read_csv(io.StringIO("\n".join(lineas2)), sep="|")
    return nasdaq, other


def filtrar_candidatos(nasdaq: pd.DataFrame, other: pd.DataFrame) -> pd.DataFrame:
    nasdaq = nasdaq.rename(columns={"Symbol": "symbol", "Security Name": "name"})
    nasdaq = nasdaq[nasdaq["ETF"] == "N"]
    nasdaq = nasdaq[nasdaq["Test Issue"] == "N"]
    nasdaq = nasdaq[["symbol", "name"]]

    other = other.rename(columns={"ACT Symbol": "symbol", "Security Name": "name"})
    other = other[other["ETF"] == "N"]
    other = other[other["Test Issue"] == "N"]
    other = other[other["Exchange"].isin(["N", "A"])]  # NYSE, NYSE American — no OTC/"P"/"Z" varios
    other = other[["symbol", "name"]]

    todos = pd.concat([nasdaq, other], ignore_index=True)
    todos = todos.dropna(subset=["symbol", "name"])
    todos = todos[~todos["name"].str.contains(PATRON_NO_COMUN, na=False)]
    todos = todos[~todos["symbol"].str.contains(r"[\.\$\^]", na=False, regex=True)]  # clases/unidades raras
    todos = todos.drop_duplicates(subset="symbol")
    return todos.reset_index(drop=True)


def volumen_finra_reciente(dias: int = DIAS_FINRA) -> pd.DataFrame:
    """Promedio de TotalVolume de los últimos `dias` días hábiles
    reales (reintentando hacia atrás si algún día no tiene archivo
    todavía publicado), vía el mismo endpoint gratis de
    `prl.data.finra` — cubre TODO el mercado en un archivo por día,
    cero llamadas nuevas por símbolo."""
    hoy = pd.Timestamp.now().normalize()
    candidatos = pd.bdate_range(hoy - pd.Timedelta(days=60), hoy)[::-1]

    frames: list[pd.DataFrame] = []
    dias_ok: list[str] = []

    def _intentar(d):
        return d, descargar_short_volume_diario(d)

    with ThreadPoolExecutor(max_workers=N_WORKERS_FINRA) as ex:
        futs = {ex.submit(_intentar, d): d for d in candidatos[: dias * 2]}
        resultados = {}
        for fut in as_completed(futs):
            d, df = fut.result()
            resultados[d] = df

    for d in sorted(resultados, reverse=True):
        df = resultados[d]
        if df is not None and not df.empty:
            frames.append(df)
            dias_ok.append(str(d.date()))
        if len(frames) >= dias:
            break

    consolidado = pd.concat(frames, ignore_index=True)
    promedio = consolidado.groupby("symbol")["total_volume"].mean().rename("avg_total_volume_finra")
    return promedio.reset_index(), dias_ok


PAUSA_MKTCAP_SEGUNDOS = 1.0
MAX_BLOQUEOS_SEGUIDOS = 3


def market_cap_y_precio_batch(simbolos: list[str]) -> tuple[pd.DataFrame, dict]:
    """Una llamada liviana (`fast_info`) por símbolo, **secuencial**,
    con pausa fija de `PAUSA_MKTCAP_SEGUNDOS` entre cada una desde el
    primer símbolo (no solo tras fallar) — nunca en paralelo.

    Dos intentos previos con ThreadPoolExecutor (12 hilos, luego 5 con
    reintento-con-backoff) dispararon un bloqueo de IP de Yahoo a mitad
    de camino (771/5,677 antes de bloquearse del todo, y el bloqueo NO
    se liberó reintentando más rápido ni esperando 90s) — el problema
    no era "pocos reintentos", era el RITMO desde el inicio. Esta
    versión no reintenta agresivamente: si ve `MAX_BLOQUEOS_SEGUIDOS`
    fallos seguidos que huelen a rate-limit, para de inmediato y
    devuelve lo que ya tiene (nunca sigue insistiendo)."""
    import time as _time

    import yfinance as yf

    filas = []
    bloqueos_seguidos = 0
    bloqueado_a_mitad = False
    ultimo_simbolo = None

    for i, sym in enumerate(simbolos):
        if i > 0:
            _time.sleep(PAUSA_MKTCAP_SEGUNDOS)
        ultimo_simbolo = sym
        try:
            fi = yf.Ticker(sym).fast_info
            mc = fi.get("marketCap") or fi.get("market_cap")
            precio = fi.get("lastPrice") or fi.get("last_price")
            filas.append({
                "symbol_yahoo": sym,
                "market_cap": float(mc) if mc else None,
                "last_price": float(precio) if precio else None,
            })
            bloqueos_seguidos = 0
        except Exception as e:
            es_rate_limit = "429" in str(e) or "Rate" in type(e).__name__ or "rate" in str(e).lower()
            filas.append({"symbol_yahoo": sym, "market_cap": None, "last_price": None})
            if es_rate_limit:
                bloqueos_seguidos += 1
                if bloqueos_seguidos >= MAX_BLOQUEOS_SEGUIDOS:
                    print(
                        f"BLOQUEO detectado ({bloqueos_seguidos} fallos de rate-limit "
                        f"seguidos) en el símbolo {i+1}/{len(simbolos)} ({sym}) — "
                        "deteniendo, no se reintenta de forma agresiva.",
                        file=sys.stderr,
                    )
                    bloqueado_a_mitad = True
                    break
            else:
                bloqueos_seguidos = 0
        if (i + 1) % 250 == 0:
            print(f"  market_cap: {i+1}/{len(simbolos)} procesados", file=sys.stderr)

    info = {
        "procesados": len(filas),
        "total_candidatos": len(simbolos),
        "bloqueado_a_mitad": bloqueado_a_mitad,
        "ultimo_simbolo_antes_de_parar": ultimo_simbolo if bloqueado_a_mitad else None,
    }
    return pd.DataFrame(filas), info


def construir() -> dict:
    t0 = time.monotonic()
    nasdaq, other = descargar_directorios()
    candidatos = filtrar_candidatos(nasdaq, other)
    n_directorio = len(candidatos)

    vol_finra, dias_finra_usados = volumen_finra_reciente()
    candidatos = candidatos.merge(vol_finra, left_on="symbol", right_on="symbol", how="inner")
    n_con_finra = len(candidatos)
    candidatos["symbol_yahoo"] = candidatos["symbol"].map(normalizar_simbolo_yahoo)
    # Orden por volumen FINRA descendente ANTES de pedir market cap: si el
    # proceso secuencial se corta por un bloqueo de rate-limit a mitad de
    # camino, lo procesado hasta ahí sigue siendo lo más líquido/relevante,
    # no un corte arbitrario por orden alfabético del directorio NASDAQ.
    candidatos = candidatos.sort_values("avg_total_volume_finra", ascending=False).reset_index(drop=True)

    mktcap, info_mktcap = market_cap_y_precio_batch(candidatos["symbol_yahoo"].tolist())
    candidatos = candidatos.merge(mktcap, on="symbol_yahoo", how="left")
    n_con_mktcap = candidatos["market_cap"].notna().sum()

    candidatos["avg_dollar_volume"] = candidatos["avg_total_volume_finra"] * candidatos["last_price"]

    en_banda = candidatos[
        candidatos["market_cap"].notna()
        & (candidatos["market_cap"] >= MKT_CAP_MIN)
        & (candidatos["market_cap"] <= MKT_CAP_MAX)
        & candidatos["avg_dollar_volume"].notna()
    ].copy()
    en_banda = en_banda.sort_values("avg_dollar_volume", ascending=False)
    top200 = en_banda.head(TOP_N)

    manifiesto = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "regla": (
            "NASDAQ+NYSE/AMEX listados (sin ETF/test issue/no-acción-común) -> "
            f"cruce con short volume FINRA ({DIAS_FINRA} días) -> market cap y "
            "último precio vía fast_info para TODOS los candidatos con dato "
            f"FINRA -> filtro de banda ${MKT_CAP_MIN:,}-${MKT_CAP_MAX:,} (ANTES "
            "de rankear por liquidez, para no sesgar hacia mega-caps) -> Top "
            f"{TOP_N} por volumen en dólares (avg_total_volume_finra × último "
            "precio) dentro de la banda. Fijada en PREREGISTRATION.md antes de "
            "calcular este resultado."
        ),
        "dias_finra_usados": dias_finra_usados,
        "market_cap_lookup": info_mktcap,
        "embudo": {
            "0_directorio_nasdaq_nyse_amex_filtrado": n_directorio,
            "1_con_dato_finra": n_con_finra,
            "2_con_market_cap_fast_info": int(n_con_mktcap),
            "3_en_banda_50m_2b": len(en_banda),
            "4_top_final": len(top200),
        },
        "universo_final": top200["symbol_yahoo"].tolist(),
        "detalle_top_final": top200[
            ["symbol", "symbol_yahoo", "name", "avg_dollar_volume", "market_cap", "avg_total_volume_finra", "last_price"]
        ].to_dict(orient="records"),
        "segundos_totales": round(time.monotonic() - t0, 1),
    }
    return manifiesto


if __name__ == "__main__":
    resultado = construir()
    DESTINO_UNIVERSO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO_UNIVERSO.write_text("\n".join(resultado["universo_final"]) + "\n")
    DESTINO_MANIFIESTO.write_text(json.dumps(resultado, indent=2, ensure_ascii=False, default=str) + "\n")
    print(f"Universo congelado en {DESTINO_UNIVERSO} ({len(resultado['universo_final'])} símbolos)")
    print(json.dumps(resultado["embudo"], indent=2))
