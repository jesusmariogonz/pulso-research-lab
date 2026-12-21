"""Descarga short volume diario + short interest bi-mensual de FINRA
para el universo de 200 símbolos de EXP-017, reutilizando
`prl.data.finra.descargar_y_congelar_rango` TAL CUAL (EXP-004) — solo
redirige los destinos para no pisar los datos de EXP-004 (que usan el
universo de S&P1500, distinto).

    python3 scripts/descargar_finra.py --inicio 2019-02-01 --fin 2026-12-20
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # .../pulso-research-lab
sys.path.insert(0, str(ROOT / "src"))

import prl.data.finra as finra  # noqa: E402

DESTINO = ROOT / "data" / "raw_short_exp017"
UNIVERSO_EXP017 = ROOT / "data" / "universes" / "exp017_microcap.txt"

# Redirige los destinos del módulo (en vez de duplicar su lógica).
finra.RAW_SHORT_VOLUME = DESTINO / "finra_short_volume"
finra.RAW_SHORT_INTEREST = DESTINO / "finra_short_interest"
finra.MANIFIESTO = DESTINO / "finra_manifest.json"


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inicio", default="2019-02-01")
    ap.add_argument("--fin", required=True)
    args = ap.parse_args()

    manifiesto = finra.descargar_y_congelar_rango(args.inicio, args.fin, universo_path=UNIVERSO_EXP017)
    print(json.dumps(manifiesto, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
