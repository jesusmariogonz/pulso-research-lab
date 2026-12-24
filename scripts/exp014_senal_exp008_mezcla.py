"""EXP-014 — señales diarias de la pata "mezcla EXP-008" (grilla_011).

Genera, sin ejecutar nada, las señales de HOY para las 3 sub-estrategias
que componen la mezcla (ver PREREGISTRATION.md sección 3): B = Trend
Following/Mediano Plazo (40%), C = Momentum Breakout/Riesgo Alto (20%),
D = Mean Reversion RSI(2) (40%). Largo Plazo (A, 0%) no se opera aquí.

B y C reusan tal cual el screener de producción de `algo_trading_platform`
(`src.screening.daily_signals.today_signals`) — mismo universo, mismo
risk_pct, mismas funciones de señal. D reusa su `generate_signals` de
`src.strategies.mean_reversion_rsi2`, con una capa local equivalente a
`today_signals` (porque D ya no está en `BUCKET_CONFIG` de ese módulo:
se retiró de producción por ADR 0026/0027, y EXP-014 la revive solo
para esta mezcla — ver advertencia de riesgo en el pre-registro).

IMPORTANTE — sizing: `today_signals()` calcula `suggested_shares` como
`int(risk_amount // risk_per_share)` (acciones ENTERAS, pensado para un
bróker sin fraccionales). eToro sí soporta unidades fraccionales
(confirmado vía `get-instruments-overview` en varios instrumentos de
estos universos). Por eso este script IGNORA `suggested_shares` del
screener y recalcula su propia unidad fraccional
(`risk_amount / risk_per_share`, sin piso entero) — el entero del
screener original se conserva en el campo `suggested_shares_enteras`
solo como referencia, nunca se usa para la orden real.

Integración cross-repo: `algo_trading_platform` es otro repositorio con
su propio venv — se importa por `sys.path` (no por subproceso) porque
`today_signals()` y `generate_signals()` devuelven DataFrames de pandas
directamente; parsear su salida de texto por stdout sería más frágil.
Requiere que ese repo ya tenga datos descargados y procesados para HOY
(`src.data.download` + `src.indicators.compute` + `relative_strength`)
antes de correr esto — este script no los descarga por sí mismo.

Uso:
    python scripts/exp014_senal_exp008_mezcla.py \
        --algo-trading-platform /home/user/jesusmariogonz/algo_trading_platform \
        --capital-total 498.25
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

PESOS = {"B_mediano_plazo": 0.40, "C_riesgo_alto": 0.20, "D_mean_reversion_rsi2": 0.40}

# Universo de D: ya no vive en BUCKET_CONFIG de daily_signals.py (se
# retiró de producción, ADR 0026/0027) — se declara aquí tal como lo
# documenta PREREGISTRATION.md sección 3 (config/universe_mean_reversion.txt,
# risk_pct 2%), sin tocar el código de algo_trading_platform.
D_UNIVERSE_FILE = "config/universe_mean_reversion.txt"
D_RISK_PCT = 0.02
D_MIN_HISTORIA = 252  # mismo criterio de elegibilidad que el resto del proyecto


def _agregar_sizing_fraccional(df: pd.DataFrame, capital: float, risk_pct: float) -> list[dict]:
    """A partir de un DataFrame estilo today_signals() (columnas symbol,
    entry_price, stop_price, risk_per_share), recalcula el tamaño de
    posición en unidades FRACCIONALES (eToro), ignorando el piso entero
    del screener original."""
    filas = []
    for _, row in df.iterrows():
        risk_amount = capital * risk_pct
        risk_per_share = float(row["risk_per_share"])
        if risk_per_share <= 0:
            continue
        unidades_fraccionales = risk_amount / risk_per_share
        filas.append(
            {
                "symbol": row["symbol"],
                "entry_price": float(row["entry_price"]),
                "stop_price": float(row["stop_price"]),
                "risk_per_share": risk_per_share,
                "suggested_units_fraccional": round(unidades_fraccionales, 4),
                "suggested_shares_enteras": int(row.get("suggested_shares", 0)),
                "position_value_fraccional_usd": round(unidades_fraccionales * float(row["entry_price"]), 2),
            }
        )
    return filas


def _senal_d_mean_reversion(atp_root: Path, capital: float, risk_pct: float) -> tuple[list[dict], list[str]]:
    """Equivalente de today_signals() para D — no vive en daily_signals.py
    porque esa estrategia se retiró de producción (ADR 0026/0027)."""
    from src.backtesting.run import load_universe  # noqa: E402
    from src.strategies.mean_reversion_rsi2 import MeanReversionRSI2Params, generate_signals  # noqa: E402

    advertencias: list[str] = []
    universe_path = atp_root / D_UNIVERSE_FILE
    symbols = [
        l.strip() for l in universe_path.read_text().splitlines() if l.strip() and not l.startswith("#")
    ]
    universe = load_universe(symbols=symbols)

    params = MeanReversionRSI2Params()
    filas = []
    for symbol, df in universe.items():
        df = generate_signals(df, params)
        df = df.dropna(subset=["sma_200", "atr_14"]).reset_index(drop=True)
        if len(df) < D_MIN_HISTORIA:
            advertencias.append(f"D: {symbol} tiene menos de {D_MIN_HISTORIA} sesiones de historia, se omite.")
            continue
        if df.empty:
            continue
        last = df.iloc[-1]
        if last["signal"] != 1:
            continue
        entry_price = float(last["close"])
        stop_price = float(last["stop_price"])
        risk_per_share = entry_price - stop_price
        if risk_per_share <= 0:
            continue
        risk_amount = capital * risk_pct
        unidades_fraccionales = risk_amount / risk_per_share
        filas.append(
            {
                "symbol": symbol,
                "entry_price": round(entry_price, 2),
                "stop_price": round(stop_price, 2),
                "risk_per_share": round(risk_per_share, 2),
                "suggested_units_fraccional": round(unidades_fraccionales, 4),
                "position_value_fraccional_usd": round(unidades_fraccionales * entry_price, 2),
            }
        )
    return filas, advertencias


def senal_de_hoy(atp_root: Path, capital_total: float, pesos: dict | None = None) -> dict:
    """`pesos` opcional (default: PESOS de grilla_011/P-alfa, la mezcla
    original de EXP-014) — permite reusar esta misma lógica para otras
    combinaciones de pesos B/C/D ya evaluadas en EXP-008 (ej. P-beta/
    P-gamma de EXP-022) sin duplicar el código de integración con
    algo_trading_platform."""
    pesos = pesos or PESOS
    sys.path.insert(0, str(atp_root))
    from src.backtesting.run import load_universe  # noqa: F401 (fuerza resolución de paquete)
    from src.screening.daily_signals import BUCKET_CONFIG, today_signals  # noqa: E402

    advertencias: list[str] = []
    resultado: dict = {"fecha": None, "capital_total_mezcla_usd": round(capital_total, 2)}

    capital_b = capital_total * pesos["B_mediano_plazo"]
    capital_c = capital_total * pesos["C_riesgo_alto"]
    capital_d = capital_total * pesos["D_mean_reversion_rsi2"]

    for clave, bucket, capital in [
        ("B_mediano_plazo", "mediano_plazo", capital_b),
        ("C_riesgo_alto", "riesgo_alto", capital_c),
    ]:
        config = BUCKET_CONFIG[bucket]
        risk_pct = config["risk_pct"]
        señales_todas = []
        for estrategia in config["strategies"]:
            df = today_signals(estrategia, capital, bucket)
            if df.empty:
                continue
            if not resultado["fecha"] and "date" in df.columns and len(df):
                resultado["fecha"] = df.iloc[0]["date"]
            for fila in _agregar_sizing_fraccional(df, capital, risk_pct):
                fila["strategy"] = estrategia
                señales_todas.append(fila)
        resultado[clave] = {
            "peso_pct": round(pesos[clave] * 100, 1),
            "capital_asignado_usd": round(capital, 2),
            "risk_pct": risk_pct,
            "señales": señales_todas,
        }
        if not señales_todas:
            resultado[clave]["nota"] = "Sin señales hoy."

    señales_d, advertencias_d = _senal_d_mean_reversion(atp_root, capital_d, D_RISK_PCT)
    advertencias.extend(advertencias_d)
    resultado["D_mean_reversion_rsi2"] = {
        "peso_pct": round(pesos["D_mean_reversion_rsi2"] * 100, 1),
        "capital_asignado_usd": round(capital_d, 2),
        "risk_pct": D_RISK_PCT,
        "señales": señales_d,
    }
    if not señales_d:
        resultado["D_mean_reversion_rsi2"]["nota"] = "Sin señales hoy."

    if not resultado["fecha"]:
        # Ninguna señal en B/C hoy — toma la fecha del universo de D o de mediano_plazo igual.
        from src.backtesting.run import load_universe as _lu
        symbols = [l.strip() for l in (atp_root / "config" / "universe.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
        spy = _lu(symbols=["SPY"])["SPY"]
        resultado["fecha"] = str(spy.iloc[-1]["date"])

    resultado["advertencias"] = advertencias
    return resultado


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--algo-trading-platform", required=True, type=Path)
    parser.add_argument("--capital-total", type=float, default=498.25, help="Capital total USD de la pata mezcla EXP-008 (default: la pata de $10,000 MXN de EXP-014 al tipo de cambio del 18-dic-2026)")
    args = parser.parse_args()

    resultado = senal_de_hoy(args.algo_trading_platform.resolve(), args.capital_total)
    print(json.dumps(resultado, indent=2, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
