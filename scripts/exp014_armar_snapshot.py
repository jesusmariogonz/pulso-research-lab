"""Arma y publica el snapshot del sitio de EXP-014 a partir de la respuesta de `get-my-positions-and-orders`
(account="demo", detail="full", symbols = todos los de las 3 patas), guardada en un archivo JSON.

    python3 scripts/exp014_armar_snapshot.py respuesta_posiciones.json /home/user/jesus-site/lib/trading/exp014-snapshot.json

Reparte las posiciones por pata: Cortos = direction "short"; mezcla EXP-008 = símbolos de estado_mezcla.json;
EXP-005 = el resto (símbolos de estado_stops_exp005.json). Efectivo de cada pata desde sus archivos de estado."""
import json, subprocess, sys, tempfile
from pathlib import Path
EXP = Path(__file__).resolve().parents[1] / "experiments" / "EXP-014-etoro-multi-estrategia"
resp = json.loads(Path(sys.argv[1]).read_text())
pos = resp["direct"]["positions"] if "direct" in resp else resp["positions"]
mezcla_syms = set(json.loads((EXP / "estado_mezcla.json").read_text())["posiciones"])
cortos, mezcla, exp5 = [], [], []
for p in pos:
    s = p["market"]["symbol"]
    row = {"symbol": s, "nombre": p["market"]["name"], "units": p["units"], "openRate": p["openRate"], "currentRate": p["currentRate"],
           "invertido": p["invested"], "pnl": p["pnl"], "pnlPct": p["pnlPercent"], "stopLossRate": p["stopLossRate"]}
    (cortos if p["direction"] == "short" else mezcla if s in mezcla_syms else exp5).append(row)
ec = json.loads((EXP / "estado_cortos.json").read_text()); em = json.loads((EXP / "estado_mezcla.json").read_text())
_e5 = json.loads((EXP / "estado_capital_exp005.json").read_text())
cash5 = round(_e5["cash_disponible_usd"] + _e5.get("comprometido_pendiente_usd", 0.0), 2)  # incluye efectivo congelado en ordenes pendientes
ent = {"posiciones_exp005": exp5, "cash_exp005_usd": cash5, "posiciones_cortos": cortos, "cash_cortos_usd": ec["cash_disponible_usd"],
       "posiciones_mezcla": mezcla, "cash_mezcla_usd": round(sum(em["cash"].values()), 2),
       "cerradas": json.loads((EXP / "historial_cerradas.json").read_text()) if (EXP / "historial_cerradas.json").exists() else []}
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump(ent, f); tmp = f.name
subprocess.run([sys.executable, str(Path(__file__).parent / "exp014_generar_snapshot_sitio.py"), tmp, sys.argv[2]], check=True)
print(f"posiciones: EXP-005 {len(exp5)}, Cortos {len(cortos)}, mezcla {len(mezcla)}")
