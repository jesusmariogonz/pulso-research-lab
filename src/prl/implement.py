"""Ciclo de implementación guiado por tests (TDD automático con DeepSeek).

    python -m prl.implement features [--max-iter 6]
    python -m prl.implement macro_vintage [--max-iter 6]

Cada módulo conocido (ver registro `MODULOS`) declara su propio contrato
(IMPLEMENTATION_SPEC.md del experimento correspondiente), test y archivo
destino. El LLM recibe el contrato y los tests, escribe el módulo, se corren
los tests SIN secretos en el entorno, y si fallan se le devuelve la salida
de pytest. Se repite hasta pasar o agotar el tope (iteraciones y presupuesto
de tokens).

Lo que el LLM NO puede hacer: editar tests, spec o pre-registro (solo se
escribe el archivo del módulo) ni usar imports fuera de la lista blanca.
Pasar los tests NO sustituye la revisión humana del PR.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from prl.llm.deepseek import Budget, DeepSeek, PresupuestoAgotado
from prl.sandbox import CodigoNoPermitido, revisar_codigo

ROOT = Path(__file__).resolve().parents[2]
# El razonamiento del modelo cuenta contra max_tokens: con 12k las respuestas se
# truncaban antes de cerrar el bloque de código (backtest, 11-nov-2026). Con
# 32k volvió a truncarse (finish_reason="length", 0 caracteres de contenido,
# las 3 iteraciones) en el orquestador de EXP-017 (short_squeeze_exp017,
# 21-dic-2026) — es el módulo más largo hasta ahora (spec + tests de
# integración más extensos). Subido a 48k.
TOKENS_POR_RESPUESTA = 48000

# Cada módulo declara su propio contrato (spec), archivo destino y test —
# así un experimento nuevo no necesita tocar la lógica del ciclo, solo
# agregar su entrada aquí. "spec" se manda completo al LLM igual que antes
# (son contratos cortos pensados para eso).
_EXP001 = ROOT / "experiments" / "EXP-001-emergency-model" / "IMPLEMENTATION_SPEC.md"
_EXP002 = ROOT / "experiments" / "EXP-002-growth-max-global" / "IMPLEMENTATION_SPEC.md"
MODULOS: dict[str, dict[str, Path]] = {
    nombre: {"spec": _EXP001, "destino": ROOT / "src" / "prl" / "emergency" / f"{nombre}.py", "test": ROOT / "tests" / "emergency" / f"test_{nombre}.py"}
    for nombre in ("features", "state_machine", "backtest", "grid", "inputs", "evaluation", "exp001", "daily", "robustness")
}
MODULOS["macro_vintage"] = {"spec": _EXP002, "destino": ROOT / "src" / "prl" / "data" / "macro_vintage.py", "test": ROOT / "tests" / "test_macro_vintage.py"}
MODULOS["signals"] = {"spec": _EXP002, "destino": ROOT / "src" / "prl" / "growth_max" / "signals.py", "test": ROOT / "tests" / "growth_max" / "test_signals.py"}
MODULOS["portfolio"] = {"spec": _EXP002, "destino": ROOT / "src" / "prl" / "growth_max" / "portfolio.py", "test": ROOT / "tests" / "growth_max" / "test_portfolio.py"}
MODULOS["growth_backtest"] = {"spec": _EXP002, "destino": ROOT / "src" / "prl" / "growth_max" / "backtest.py", "test": ROOT / "tests" / "growth_max" / "test_growth_backtest.py"}
MODULOS["growth_grid"] = {"spec": _EXP002, "destino": ROOT / "src" / "prl" / "growth_max" / "grid.py", "test": ROOT / "tests" / "growth_max" / "test_growth_grid.py"}
MODULOS["growth_evaluation"] = {"spec": _EXP002, "destino": ROOT / "src" / "prl" / "growth_max" / "evaluation.py", "test": ROOT / "tests" / "growth_max" / "test_growth_evaluation.py"}
MODULOS["exp002"] = {"spec": _EXP002, "destino": ROOT / "src" / "prl" / "growth_max" / "exp002.py", "test": ROOT / "tests" / "growth_max" / "test_growth_exp002.py"}

_EXP005 = ROOT / "experiments" / "EXP-005-reverse-winners" / "IMPLEMENTATION_SPEC.md"
MODULOS["reverse_winners_features"] = {"spec": _EXP005, "destino": ROOT / "src" / "prl" / "reverse_winners" / "features.py", "test": ROOT / "tests" / "reverse_winners" / "test_reverse_winners_features.py"}
MODULOS["reverse_winners_grid"] = {"spec": _EXP005, "destino": ROOT / "src" / "prl" / "reverse_winners" / "grid.py", "test": ROOT / "tests" / "reverse_winners" / "test_reverse_winners_grid.py"}
MODULOS["reverse_winners_baselines"] = {"spec": _EXP005, "destino": ROOT / "src" / "prl" / "reverse_winners" / "baselines.py", "test": ROOT / "tests" / "reverse_winners" / "test_reverse_winners_baselines.py"}
MODULOS["reverse_winners_evaluation"] = {"spec": _EXP005, "destino": ROOT / "src" / "prl" / "reverse_winners" / "evaluation.py", "test": ROOT / "tests" / "reverse_winners" / "test_reverse_winners_evaluation.py"}
MODULOS["reverse_winners_exp005"] = {"spec": _EXP005, "destino": ROOT / "src" / "prl" / "reverse_winners" / "exp005.py", "test": ROOT / "tests" / "reverse_winners" / "test_reverse_winners_exp005.py"}

_EXP005_FORWARD = ROOT / "experiments" / "EXP-005-reverse-winners" / "FORWARD_VALIDATION_SPEC.md"
MODULOS["reverse_winners_forward_validation"] = {"spec": _EXP005_FORWARD, "destino": ROOT / "src" / "prl" / "reverse_winners" / "forward_validation.py", "test": ROOT / "tests" / "reverse_winners" / "test_reverse_winners_forward_validation.py"}
MODULOS["reverse_winners_forward_runner"] = {"spec": _EXP005_FORWARD, "destino": ROOT / "src" / "prl" / "reverse_winners" / "forward_runner.py", "test": ROOT / "tests" / "reverse_winners" / "test_reverse_winners_forward_runner.py"}
MODULOS["reverse_winners_forward_check"] = {"spec": _EXP005_FORWARD, "destino": ROOT / "src" / "prl" / "reverse_winners" / "forward_check.py", "test": ROOT / "tests" / "reverse_winners" / "test_reverse_winners_forward_check.py"}

_EXP004 = ROOT / "experiments" / "EXP-004-short-pressure-reversal" / "IMPLEMENTATION_SPEC.md"
MODULOS["short_pressure_features"] = {"spec": _EXP004, "destino": ROOT / "src" / "prl" / "short_pressure" / "features.py", "test": ROOT / "tests" / "short_pressure" / "test_short_pressure_features.py"}
MODULOS["short_pressure_grid"] = {"spec": _EXP004, "destino": ROOT / "src" / "prl" / "short_pressure" / "grid.py", "test": ROOT / "tests" / "short_pressure" / "test_short_pressure_grid.py"}
MODULOS["short_pressure_baselines"] = {"spec": _EXP004, "destino": ROOT / "src" / "prl" / "short_pressure" / "baselines.py", "test": ROOT / "tests" / "short_pressure" / "test_short_pressure_baselines.py"}
MODULOS["short_pressure_evaluation"] = {"spec": _EXP004, "destino": ROOT / "src" / "prl" / "short_pressure" / "evaluation.py", "test": ROOT / "tests" / "short_pressure" / "test_short_pressure_evaluation.py"}
MODULOS["short_pressure_exp004"] = {"spec": _EXP004, "destino": ROOT / "src" / "prl" / "short_pressure" / "exp004.py", "test": ROOT / "tests" / "short_pressure" / "test_short_pressure_exp004.py"}

_EXP006 = ROOT / "experiments" / "EXP-006-strategy-dna" / "IMPLEMENTATION_SPEC.md"
for _n in ("regression", "bootstrap", "entry_features", "cash_drawdown"):
    MODULOS[f"strategy_dna_{_n}"] = {"spec": _EXP006, "destino": ROOT / "src" / "prl" / "strategy_dna" / f"{_n}.py", "test": ROOT / "tests" / "strategy_dna" / f"test_strategy_dna_{_n}.py"}

_EXP008 = ROOT / "experiments" / "EXP-008-portfolio-architecture" / "IMPLEMENTATION_SPEC.md"
MODULOS["portfolio_architecture_adapters"] = {"spec": _EXP008, "destino": ROOT / "src" / "prl" / "portfolio_architecture" / "adapters.py", "test": ROOT / "tests" / "portfolio_architecture" / "test_portfolio_architecture_adapters.py"}
MODULOS["portfolio_architecture_baseline"] = {"spec": _EXP008, "destino": ROOT / "src" / "prl" / "portfolio_architecture" / "baseline.py", "test": ROOT / "tests" / "portfolio_architecture" / "test_portfolio_architecture_baseline.py"}
MODULOS["portfolio_architecture_portfolios"] = {"spec": _EXP008, "destino": ROOT / "src" / "prl" / "portfolio_architecture" / "portfolios.py", "test": ROOT / "tests" / "portfolio_architecture" / "test_portfolio_architecture_portfolios.py"}
MODULOS["portfolio_architecture_backtest"] = {"spec": _EXP008, "destino": ROOT / "src" / "prl" / "portfolio_architecture" / "backtest.py", "test": ROOT / "tests" / "portfolio_architecture" / "test_portfolio_architecture_backtest.py"}
MODULOS["portfolio_architecture_evaluation"] = {"spec": _EXP008, "destino": ROOT / "src" / "prl" / "portfolio_architecture" / "evaluation.py", "test": ROOT / "tests" / "portfolio_architecture" / "test_portfolio_architecture_evaluation.py"}
MODULOS["portfolio_architecture_exp008"] = {"spec": _EXP008, "destino": ROOT / "src" / "prl" / "portfolio_architecture" / "exp008.py", "test": ROOT / "tests" / "portfolio_architecture" / "test_portfolio_architecture_exp008.py"}

_EXP009_PORT = ROOT / "experiments" / "EXP-009-institutional-strategies-lab" / "STR-001-002-003-portfolio-optimizers" / "IMPLEMENTATION_SPEC.md"
MODULOS["portfolio_optimizers_markowitz"] = {"spec": _EXP009_PORT, "destino": ROOT / "src" / "prl" / "portfolio_optimizers" / "markowitz.py", "test": ROOT / "tests" / "portfolio_optimizers" / "test_portfolio_optimizers_markowitz.py"}
MODULOS["portfolio_optimizers_monte_carlo"] = {"spec": _EXP009_PORT, "destino": ROOT / "src" / "prl" / "portfolio_optimizers" / "monte_carlo.py", "test": ROOT / "tests" / "portfolio_optimizers" / "test_portfolio_optimizers_monte_carlo.py"}
MODULOS["portfolio_optimizers_cvar"] = {"spec": _EXP009_PORT, "destino": ROOT / "src" / "prl" / "portfolio_optimizers" / "cvar.py", "test": ROOT / "tests" / "portfolio_optimizers" / "test_portfolio_optimizers_cvar.py"}
MODULOS["portfolio_optimizers_backtest"] = {"spec": _EXP009_PORT, "destino": ROOT / "src" / "prl" / "portfolio_optimizers" / "backtest.py", "test": ROOT / "tests" / "portfolio_optimizers" / "test_portfolio_optimizers_backtest.py"}
MODULOS["portfolio_optimizers_exp009"] = {"spec": _EXP009_PORT, "destino": ROOT / "src" / "prl" / "portfolio_optimizers" / "exp009_portfolios.py", "test": ROOT / "tests" / "portfolio_optimizers" / "test_portfolio_optimizers_exp009.py"}

_EXP010 = ROOT / "experiments" / "EXP-010-dividend-compounding-engine" / "IMPLEMENTATION_SPEC.md"
MODULOS["dividend_compounding_reinversion"] = {"spec": _EXP010, "destino": ROOT / "src" / "prl" / "dividend_compounding" / "reinversion.py", "test": ROOT / "tests" / "dividend_compounding" / "test_reinversion.py"}
MODULOS["dividend_compounding_features"] = {"spec": _EXP010, "destino": ROOT / "src" / "prl" / "dividend_compounding" / "features.py", "test": ROOT / "tests" / "dividend_compounding" / "test_features.py"}
MODULOS["dividend_compounding_grid"] = {"spec": _EXP010, "destino": ROOT / "src" / "prl" / "dividend_compounding" / "grid.py", "test": ROOT / "tests" / "dividend_compounding" / "test_grid.py"}
MODULOS["dividend_compounding_baselines"] = {"spec": _EXP010, "destino": ROOT / "src" / "prl" / "dividend_compounding" / "baselines.py", "test": ROOT / "tests" / "dividend_compounding" / "test_baselines.py"}
MODULOS["dividend_compounding_evaluation"] = {"spec": _EXP010, "destino": ROOT / "src" / "prl" / "dividend_compounding" / "evaluation.py", "test": ROOT / "tests" / "dividend_compounding" / "test_evaluation.py"}
MODULOS["dividend_compounding_exp010"] = {"spec": _EXP010, "destino": ROOT / "src" / "prl" / "dividend_compounding" / "exp010.py", "test": ROOT / "tests" / "dividend_compounding" / "test_exp010.py"}

_EXP017 = ROOT / "experiments" / "EXP-017-short-squeeze-intelligence" / "IMPLEMENTATION_SPEC.md"
MODULOS["short_squeeze_features"] = {"spec": _EXP017, "destino": ROOT / "src" / "prl" / "short_squeeze" / "features.py", "test": ROOT / "tests" / "short_squeeze" / "test_short_squeeze_features.py"}
MODULOS["short_squeeze_grid"] = {"spec": _EXP017, "destino": ROOT / "src" / "prl" / "short_squeeze" / "grid.py", "test": ROOT / "tests" / "short_squeeze" / "test_short_squeeze_grid.py"}
MODULOS["short_squeeze_baselines"] = {"spec": _EXP017, "destino": ROOT / "src" / "prl" / "short_squeeze" / "baselines.py", "test": ROOT / "tests" / "short_squeeze" / "test_short_squeeze_baselines.py"}
MODULOS["short_squeeze_evaluation"] = {"spec": _EXP017, "destino": ROOT / "src" / "prl" / "short_squeeze" / "evaluation.py", "test": ROOT / "tests" / "short_squeeze" / "test_short_squeeze_evaluation.py"}
MODULOS["short_squeeze_exp017"] = {"spec": _EXP017, "destino": ROOT / "src" / "prl" / "short_squeeze" / "exp017.py", "test": ROOT / "tests" / "short_squeeze" / "test_short_squeeze_exp017.py"}

_EXP011 = ROOT / "experiments" / "EXP-011-intraday-adaptive-trading-engine" / "IMPLEMENTATION_SPEC.md"
for _n in ("features", "engine", "grid", "baselines", "regime", "evaluation", "orchestrator", "exp011_e"):
    MODULOS[f"intraday_adaptive_{_n}"] = {"spec": _EXP011, "destino": ROOT / "src" / "prl" / "intraday_adaptive" / f"{_n}.py", "test": ROOT / "tests" / "intraday_adaptive" / f"test_intraday_adaptive_{_n}.py"}

_EXP013 = ROOT / "experiments" / "EXP-013-interest-rate-macro-regime-engine" / "IMPLEMENTATION_SPEC.md"
for _n in ("regime", "rules", "portfolio", "grid", "evaluation", "orchestrator"):
    MODULOS[f"rate_regime_{_n}"] = {"spec": _EXP013, "destino": ROOT / "src" / "prl" / "rate_regime" / f"{_n}.py", "test": ROOT / "tests" / "rate_regime" / f"test_rate_regime_{_n}.py"}

_EXP023 = ROOT / "experiments" / "EXP-023-statistical-arbitrage-pairs" / "IMPLEMENTATION_SPEC.md"
for _n in ("signals", "grid", "evaluation", "orchestrator"):
    MODULOS[f"pairs_trading_{_n}"] = {"spec": _EXP023, "destino": ROOT / "src" / "prl" / "pairs_trading" / f"{_n}.py", "test": ROOT / "tests" / "pairs_trading" / f"test_pairs_trading_{_n}.py"}

_EXP021 = ROOT / "experiments" / "EXP-021-overnight-alpha-engine" / "IMPLEMENTATION_SPEC.md"
for _n in ("features", "grid", "portfolio", "baselines", "evaluation", "orchestrator"):
    MODULOS[f"overnight_alpha_{_n}"] = {"spec": _EXP021, "destino": ROOT / "src" / "prl" / "overnight_alpha" / f"{_n}.py", "test": ROOT / "tests" / "overnight_alpha" / f"test_overnight_alpha_{_n}.py"}

_EXP025 = ROOT / "experiments" / "EXP-025-quality-value-openap" / "IMPLEMENTATION_SPEC.md"
for _n in ("grid", "evaluation", "orchestrator"):
    MODULOS[f"quality_value_openap_{_n}"] = {"spec": _EXP025, "destino": ROOT / "src" / "prl" / "quality_value_openap" / f"{_n}.py", "test": ROOT / "tests" / "quality_value_openap" / f"test_quality_value_openap_{_n}.py"}

_EXP024 = ROOT / "experiments" / "EXP-024-cross-asset-lead-lag" / "IMPLEMENTATION_SPEC.md"
for _n in ("grid", "signals", "evaluation", "orchestrator"):
    MODULOS[f"lead_lag_{_n}"] = {"spec": _EXP024, "destino": ROOT / "src" / "prl" / "lead_lag" / f"{_n}.py", "test": ROOT / "tests" / "lead_lag" / f"test_lead_lag_{_n}.py"}

_EXP012 = ROOT / "experiments" / "EXP-012-futures-alpha-engine" / "IMPLEMENTATION_SPEC.md"
for _n in ("features", "grid", "portfolio", "evaluation", "orchestrator"):
    MODULOS[f"futures_alpha_{_n}"] = {"spec": _EXP012, "destino": ROOT / "src" / "prl" / "futures_alpha" / f"{_n}.py", "test": ROOT / "tests" / "futures_alpha" / f"test_futures_alpha_{_n}.py"}

SISTEMA = (
    "Eres un ingeniero cuantitativo senior. Implementas módulos de Python para que pasen un conjunto de "
    "tests y cumplan un contrato. No inventes requisitos: el contrato y los tests mandan. "
    "Código claro, tipado, sin look-ahead."
)


def _prompt(modulo: str, destino_rel: str, spec: str, tests: str, codigo_previo: str | None, salida_pytest: str | None) -> str:
    previo = ""
    if codigo_previo:
        previo = f"\nCÓDIGO ACTUAL de {destino_rel}:\n```python\n{codigo_previo}\n```\n"
    fallo = f"\nSALIDA DE PYTEST DEL INTENTO ANTERIOR (corrige lo que falla):\n{salida_pytest}\n" if salida_pytest else ""
    return f"""Implementa el módulo `{destino_rel}`.

CONTRATO (solo la sección de `{modulo}` y las reglas transversales te aplican):
{spec}

TESTS que deben pasar (no los modifiques):
```python
{tests}
```
{previo}{fallo}
Responde SOLO con un bloque ```python con el archivo completo (`from __future__ import annotations` permitido).
Imports permitidos: pandas, numpy, scipy, math, json, pathlib, itertools, datetime, typing, dataclasses, y `prl` (otros módulos del paquete).
NUNCA uses estos nombres/atributos (la revisión de seguridad los rechaza sin excepción, sin importar el contexto): exec, eval, compile, __import__, input, breakpoint, globals, locals, getattr, setattr, delattr, ni .system/.popen/.remove/.unlink/.rmdir/.rmtree/.rename/.environ/.getenv, ni ningún atributo que empiece con doble guion bajo (dunder)."""


def _correr_tests(test: Path) -> tuple[bool, str]:
    # Entorno vacío: el código generado no ve ningún secreto (ni la llave del LLM).
    p = subprocess.run(
        [sys.executable, "-m", "pytest", "-x", "-q", "--no-header", "-p", "no:cacheprovider", str(test)],
        cwd=ROOT, env={"PATH": "/usr/bin:/bin", "PYTHONPATH": str(ROOT / "src")},
        capture_output=True, text=True, timeout=900,
    )
    return p.returncode == 0, (p.stdout + p.stderr)[-3500:]


def implementar(modulo: str, max_iter: int = 6, cliente: DeepSeek | None = None, ahora: datetime | None = None) -> dict:
    if modulo not in MODULOS:
        raise ValueError(f"módulo desconocido: {modulo} (válidos: {sorted(MODULOS)})")
    entrada = MODULOS[modulo]
    destino, test, spec_path = entrada["destino"], entrada["test"], entrada["spec"]
    destino_rel = str(destino.relative_to(ROOT))
    spec, tests = spec_path.read_text(encoding="utf-8"), test.read_text(encoding="utf-8")

    ahora = ahora or datetime.now(timezone.utc)
    run_dir = ROOT / "runs" / "implement" / modulo / ahora.strftime("%Y%m%dT%H%M%SZ")
    run_dir.mkdir(parents=True, exist_ok=True)
    ds = cliente or DeepSeek(bitacora=run_dir / "llm_log.jsonl", budget=Budget(max_llamadas=max_iter, max_tokens_salida_total=max_iter * TOKENS_POR_RESPUESTA))

    destino.parent.mkdir(parents=True, exist_ok=True)
    (destino.parent / "__init__.py").touch()
    veredicto = {"modulo": modulo, "destino": destino_rel, "estado": "FALLIDO", "iteraciones": 0, "motivo": None}
    codigo_previo = destino.read_text(encoding="utf-8") if destino.exists() else None
    salida = None
    try:
        for i in range(1, max_iter + 1):
            veredicto["iteraciones"] = i
            resp = ds.chat(
                [{"role": "system", "content": SISTEMA}, {"role": "user", "content": _prompt(modulo, destino_rel, spec, tests, codigo_previo, salida)}],
                max_tokens=TOKENS_POR_RESPUESTA, etiqueta=f"{modulo}_iter_{i}",
            )
            m = re.search(r"```python\s*\n(.*?)```", resp, re.S)
            if not m:
                if ds.ultimo_finish_reason == "length":
                    salida = "Tu respuesta se TRUNCÓ por longitud antes de cerrar el bloque de código. Piensa menos y responde directo con el archivo completo, sin explicaciones."
                else:
                    salida = "La respuesta no traía un bloque ```python."
                continue
            codigo = m.group(1)
            try:
                revisar_codigo(codigo, frozenset({"prl", "__future__"}))
            except CodigoNoPermitido as e:
                salida = f"Código rechazado por la revisión de seguridad: {e}"
                continue
            destino.write_text(codigo, encoding="utf-8")
            codigo_previo = codigo
            ok, salida = _correr_tests(test)
            (run_dir / "ultimo_pytest.txt").write_text(salida, encoding="utf-8")
            if ok:
                veredicto["estado"] = "TESTS_PASAN"
                break
        else:
            veredicto["motivo"] = f"los tests no pasaron tras {max_iter} iteraciones"
    except PresupuestoAgotado as e:
        veredicto["motivo"] = f"presupuesto agotado: {e}"
    except Exception as e:  # noqa: BLE001
        veredicto["motivo"] = f"{type(e).__name__}: {str(e)[:500]}"
    veredicto.update(llamadas=ds.budget.llamadas, tokens_salida=ds.budget.tokens_salida, modelo=ds.modelo)
    (run_dir / "verdict.json").write_text(json.dumps(veredicto, indent=2, ensure_ascii=False), encoding="utf-8")
    return veredicto


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv:
        print("uso: python -m prl.implement <features|state_machine|backtest> [--max-iter N]")
        return 2
    max_iter = int(argv[argv.index("--max-iter") + 1]) if "--max-iter" in argv else 6
    v = implementar(argv[0], max_iter=max_iter)
    print(json.dumps(v, indent=2, ensure_ascii=False))
    return 0 if v["estado"] == "TESTS_PASAN" else 1


if __name__ == "__main__":
    raise SystemExit(main())
