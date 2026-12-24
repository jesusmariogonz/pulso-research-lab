"""Especificaciones de contrato del universo de EXP-012 (datos de
referencia, no lógica de estrategia — por eso se escribe directo, igual
que `data/catalog.yaml` para el universo de acciones/ETFs).

``multiplicador`` (valor en USD de 1.0 unidad de precio, tal como lo
reporta yfinance): son las especificaciones PÚBLICAS y objetivamente
verificables de cada contrato (CME/COMEX/NYMEX/CBOT), no un supuesto —
confirmadas contra el nivel de precio real descargado el 2026-12-24
(ej. 6J cierra en ~0.0062 USD/JPY, consistente con contrato de
¥12,500,000 cotizado directo en USD/JPY sin escalar x100; ZB/ZN cotizan
en puntos decimales ya convertidos por Yahoo, no en 32avos crudos).

``margen_placeholder_usd`` y ``comision_redondo_usd``: **NO
verificados contra IBKR** (ver AUDITORIA.md/PREREGISTRATION.md,
sección "Capital, margen y costos") — cifras de uso público general,
mismo orden de magnitud que lo citado en la auditoría para MES
(~$2,300-3,400). Cualquier resultado que dependa de estos números debe
leerse con esa salvedad.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EspecContrato:
    multiplicador: float
    margen_placeholder_usd: float
    comision_redondo_usd: float


ESPECIFICACIONES: dict[str, EspecContrato] = {
    # Índices (micro E-mini)
    "MES": EspecContrato(5.0, 2300.0, 4.0),
    "MNQ": EspecContrato(2.0, 2900.0, 4.0),
    "MYM": EspecContrato(0.5, 1300.0, 4.0),
    "M2K": EspecContrato(5.0, 1300.0, 4.0),
    # Materias primas (tamaño completo)
    "GC": EspecContrato(100.0, 11000.0, 4.0),
    "SI": EspecContrato(5000.0, 14000.0, 4.0),
    "CL": EspecContrato(1000.0, 6500.0, 4.0),
    "NG": EspecContrato(10000.0, 4500.0, 4.0),
    "HG": EspecContrato(25000.0, 5500.0, 4.0),
    "ZC": EspecContrato(50.0, 1400.0, 4.0),
    # Divisas
    "6E": EspecContrato(125000.0, 2700.0, 4.0),
    "6B": EspecContrato(62500.0, 2300.0, 4.0),
    "6J": EspecContrato(12500000.0, 3500.0, 4.0),
    "6C": EspecContrato(100000.0, 1500.0, 4.0),
    "6M": EspecContrato(500000.0, 2200.0, 4.0),
    # Tasas
    "ZB": EspecContrato(1000.0, 3500.0, 4.0),
    "ZN": EspecContrato(1000.0, 2000.0, 4.0),
}
