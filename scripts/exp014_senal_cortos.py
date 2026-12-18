"""Señal semanal de "Cortos" para EXP-014 (ejecución real en la cuenta demo de eToro).

    python scripts/exp014_senal_cortos.py [--hoy YYYY-MM-DD] [--excluir SIM1 SIM2 ...] [--forzar]

Reutiliza el filtro mecánico de scripts/seleccion_cortos.py (4 criterios sobre
el universo S&P 1500, selección = peor rendimiento a 126 sesiones vs. SPY entre
las que cumplen 4/4) y la lógica de calendario de scripts/cortos_semanal.py
(lunes de bloqueo, feriados). NO coloca ninguna orden — esto es solo la señal.
EXP-014 adopta el stop de 2.5xATR(14) desde su primera cohorte (ver
PREREGISTRATION.md sección 2); este script no calcula el stop, solo la
selección de entrada — el stop se recalcula a diario sobre la posición ya
abierta, en otro paso.

Independiente del ledger en pesos de EXPLORATORIO-cortos-semanales /
EXPLORATORIO-cortos-cohorte-2 (que se está retirando, ver
CIERRE-SISTEMAS-ANTERIORES.md): EXP-014 arranca su propio seguimiento desde
cero contra la cuenta demo de eToro, no hereda capital ni cohorte de ese
ledger. `--excluir` es para la cohorte PROPIA anterior de EXP-014 (ninguna
todavía, día cero), no para la cohorte del ledger retirado.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cortos_semanal import es_sesion, fechas_semana  # noqa: E402
import seleccion_cortos as sel  # noqa: E402

N_POS = 3


def es_dia_de_fijar_cohorte(hoy: dt.date) -> bool:
    """Lunes de bloqueo (o el primer día hábil siguiente, si el lunes es feriado) —
    mismo criterio de calendario que ya usaba el trigger `13 12 * * 1` (ahora
    desactivado): solo se fija cohorte el día en que cae esa sesión."""
    entrada, _ = fechas_semana(hoy - dt.timedelta(days=1))
    return entrada == hoy


def senal_de_hoy(
    hoy: dt.date | None = None,
    cohorte_previa_simbolos: list[str] | None = None,
    forzar: bool = False,
) -> dict:
    hoy = hoy or dt.datetime.now(dt.timezone.utc).date()
    es_dia = es_dia_de_fijar_cohorte(hoy)
    resultado: dict = {
        "fecha": str(hoy),
        "es_dia_de_fijar_cohorte": es_dia,
        "acciones_elegidas": [],
        "razon_si_vacio": None,
        "motivo_si_no_es_dia": None,
    }
    if not es_dia and not forzar:
        # Próximo lunes hábil (o el día hábil siguiente, si el lunes es feriado)
        # a partir de hoy+1 — `fechas_semana` no sirve aquí: calcula "la sesión
        # siguiente a hoy", no "el próximo lunes", y devuelve hoy mismo cuando
        # hoy ya es una sesión válida.
        candidato = hoy + dt.timedelta(days=1)
        while candidato.weekday() != 0:
            candidato += dt.timedelta(days=1)
        while not es_sesion(candidato):
            candidato += dt.timedelta(days=1)
        resultado["motivo_si_no_es_dia"] = (
            f"Hoy ({hoy}, {hoy.strftime('%A')}) no es el lunes de bloqueo de la "
            f"cohorte semanal. La próxima fijación cae en {candidato}."
        )
        return resultado

    corte = (hoy - dt.timedelta(days=1)).isoformat()
    excluir = set(cohorte_previa_simbolos or [])
    simbolos = [s.strip() for s in sel.UNIVERSO.read_text().split() if s.strip() and s.strip() not in excluir]
    datos = sel.descargar(simbolos + ["SPY"], corte)
    if "SPY" not in datos:
        resultado["razon_si_vacio"] = "No se pudo descargar SPY para la fecha de corte; no se puede evaluar nada."
        return resultado
    spy = datos["SPY"]
    filas = [{"simbolo": s, **e} for s in simbolos if s in datos and (e := sel.evaluar(datos[s], spy))]
    df = pd.DataFrame(filas).sort_values(["criterios", "rend_6m_vs_SPY_pp"], ascending=[False, True])
    cuatro = df[df.criterios == 4]
    elegidas = list(cuatro.simbolo[:N_POS])
    resultado["acciones_elegidas"] = elegidas
    resultado["evaluadas"] = int(len(df))
    resultado["con_4_de_4"] = int(len(cuatro))
    resultado["datos_hasta"] = str(spy.index[-1].date())
    if not elegidas:
        resultado["razon_si_vacio"] = "Ninguna acción del universo cumple los 4 criterios en esta fecha de corte."
    return resultado


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--hoy")
    ap.add_argument("--excluir", nargs="*", default=[])
    ap.add_argument("--forzar", action="store_true", help="Ignora el gate de calendario (solo para pruebas de la lógica de selección)")
    a = ap.parse_args()
    hoy = dt.date.fromisoformat(a.hoy) if a.hoy else None
    out = senal_de_hoy(hoy=hoy, cohorte_previa_simbolos=a.excluir, forzar=a.forzar)
    print(json.dumps(out, indent=2, ensure_ascii=False))
