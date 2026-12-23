from __future__ import annotations

import numpy as np
import pandas as pd


def _finite(x) -> float:
    """Convierte a float finito; cualquier NaN/inf/error -> NaN."""
    try:
        xf = float(x)
    except (TypeError, ValueError):
        return float("nan")
    if not np.isfinite(xf):
        return float("nan")
    return xf


def _a_bool(serie: pd.Series) -> pd.Series:
    """NaN/pd.NA -> False y casteo a bool."""
    relleno = pd.Series(serie).fillna(False)
    return relleno.astype(bool)


def generar_posicion_objetivo(
    entra_long: pd.Series,
    entra_short: pd.Series,
    dia: pd.Series,
    barras_de_tenencia: int,
) -> pd.Series:
    """Posición objetivo int {-1, 0, 1} con tenencia fija de N barras y
    cierre forzado al cambiar de día (sin arrastre overnight)."""
    if barras_de_tenencia <= 0:
        raise ValueError("barras_de_tenencia debe ser > 0")

    n = len(entra_long)
    index = entra_long.index
    el = _a_bool(entra_long).to_numpy(dtype=bool)
    es = _a_bool(entra_short).to_numpy(dtype=bool)
    dia_vals = np.asarray(pd.Series(dia), dtype=object)

    out = np.zeros(n, dtype=int)
    pos = 0
    restante = 0
    prev_dia = None
    have_prev = False

    for i in range(n):
        di = dia_vals[i]
        if have_prev and di != prev_dia:
            # Nuevo día: se fuerza cierre y se reinicia limpio.
            pos = 0
            restante = 0
        prev_dia = di
        have_prev = True

        if pos != 0:
            restante -= 1
            if restante <= 0:
                pos = 0
                restante = 0
                out[i] = 0
            else:
                out[i] = pos
        else:
            l = bool(el[i])
            s = bool(es[i])
            if l and not s:
                pos = 1
                restante = int(barras_de_tenencia)
                out[i] = 1
            elif s and not l:
                pos = -1
                restante = int(barras_de_tenencia)
                out[i] = -1
            else:
                out[i] = 0

    return pd.Series(out, index=index, dtype=int)


def ejecutar_backtest(
    posicion_decidida: pd.Series,
    retorno_barra: pd.Series,
    dia: pd.Series,
    costo_por_lado: float = 0.001,
) -> pd.DataFrame:
    """Aplica la posición con shift(1), cierre forzado en la primera barra
    de cada día, costos sobre turnover y equity acumulado."""
    cols = [
        "posicion_aplicada",
        "ret_neto",
        "equity",
        "turnover",
        "costo_transaccion",
    ]

    pos = pd.Series(posicion_decidida, dtype=float)
    index = pos.index
    n = len(pos)
    if n == 0:
        return pd.DataFrame({c: pd.Series(dtype=float) for c in cols})

    ret = pd.Series(np.asarray(retorno_barra, dtype=float), index=index)
    dia_vals = np.asarray(dia, dtype=object)

    pos_aplicada = pos.shift(1).fillna(0.0)

    nueva = np.zeros(n, dtype=bool)
    nueva[0] = True
    for i in range(1, n):
        nueva[i] = dia_vals[i] != dia_vals[i - 1]
    pos_aplicada = pos_aplicada.where(~pd.Series(nueva, index=index), 0.0)

    if ((pos_aplicada != 0) & (ret.isna())).any():
        raise ValueError(
            "retorno_barra NaN con posición aplicada distinta de 0"
        )

    turnover = pos_aplicada.diff().abs()
    turnover.iloc[0] = abs(float(pos_aplicada.iloc[0]))

    costo_transaccion = turnover * float(costo_por_lado)
    ret_neto = pos_aplicada * ret.fillna(0.0) - costo_transaccion
    equity = (1.0 + ret_neto).cumprod()

    return pd.DataFrame(
        {
            "posicion_aplicada": pos_aplicada,
            "ret_neto": ret_neto,
            "equity": equity,
            "turnover": turnover,
            "costo_transaccion": costo_transaccion,
        },
        index=index,
    )


def combinar_retornos_equiponderado(
    retornos_por_simbolo: dict[str, pd.Series],
) -> pd.Series:
    """Promedio igual-ponderado barra a barra skipna; excluye timestamps
    donde ningún símbolo tiene valor."""
    if not retornos_por_simbolo:
        return pd.Series(dtype=float)

    df = pd.DataFrame(
        {k: pd.Series(v, dtype=float) for k, v in retornos_por_simbolo.items()}
    )
    if df.shape[1] == 0:
        return pd.Series(dtype=float)

    media = df.mean(axis=1, skipna=True)
    media = media.dropna()
    return media.astype(float)


def extraer_operaciones(
    posicion_aplicada: pd.Series,
    ret_neto: pd.Series,
) -> pd.DataFrame:
    """Corridas contiguas máximas de posición constante y distinta de 0."""
    cols = ["inicio", "fin", "direccion", "barras", "retorno_operacion"]

    pos = pd.Series(posicion_aplicada, dtype=float)
    n = len(pos)
    if n == 0:
        return pd.DataFrame(columns=cols)

    ret = pd.Series(np.asarray(ret_neto, dtype=float), index=pos.index)
    idx = pos.index
    vals = pos.to_numpy(dtype=float)
    ret_vals = ret.to_numpy(dtype=float)

    filas = []
    i = 0
    while i < n:
        v = vals[i]
        if np.isnan(v) or v == 0.0:
            i += 1
            continue
        j = i
        while j + 1 < n and not np.isnan(vals[j + 1]) and vals[j + 1] == v:
            j += 1
        r_seg = ret_vals[i : j + 1]
        comp = float(np.prod(1.0 + r_seg) - 1.0)
        filas.append(
            {
                "inicio": idx[i],
                "fin": idx[j],
                "direccion": int(v),
                "barras": int(j - i + 1),
                "retorno_operacion": _finite(comp),
            }
        )
        i = j + 1

    if not filas:
        return pd.DataFrame(columns=cols)
    return pd.DataFrame(filas, columns=cols)


def metricas_desempeno(
    ret_neto: pd.Series,
    barras_por_anio: float = 6552.0,
) -> dict:
    """CAGR (días calendario reales), max_drawdown, Sharpe y Sortino
    anualizados con sqrt(barras_por_anio), más retorno total y n_barras."""
    r = pd.Series(ret_neto, dtype=float)
    n = len(r)

    out = {
        "cagr": float("nan"),
        "retorno_neto_total": float("nan"),
        "max_drawdown": float("nan"),
        "sharpe": float("nan"),
        "sortino": float("nan"),
        "n_barras": int(n),
    }
    if n == 0:
        return out

    arr = r.to_numpy(dtype=float)
    arr = np.where(np.isfinite(arr), arr, 0.0)
    r = pd.Series(arr, index=r.index)

    equity = (1.0 + r).cumprod()
    fin = float(equity.iloc[-1])
    out["retorno_neto_total"] = _finite(fin - 1.0)

    pico = equity.cummax()
    dd = equity / pico - 1.0
    out["max_drawdown"] = _finite(float(dd.min()))

    dias = float("nan")
    index = r.index
    if isinstance(index, pd.DatetimeIndex):
        delta = index[-1] - index[0]
        dias = delta.total_seconds() / 86400.0

    if np.isfinite(dias) and dias > 0 and np.isfinite(fin) and fin >= 0:
        try:
            cagr = fin ** (365.25 / dias) - 1.0
        except (OverflowError, ValueError, ZeroDivisionError):
            cagr = float("nan")
        out["cagr"] = _finite(cagr)

    media = float(np.mean(arr))
    if n > 1:
        sd = float(np.std(arr, ddof=1))
    else:
        sd = float("nan")
    if np.isfinite(sd) and sd > 0:
        out["sharpe"] = _finite(media / sd * float(np.sqrt(barras_por_anio)))

    downside = np.minimum(arr, 0.0)
    dd_dev = float(np.sqrt(np.mean(downside ** 2)))
    if np.isfinite(dd_dev) and dd_dev > 0:
        out["sortino"] = _finite(
            media / dd_dev * float(np.sqrt(barras_por_anio))
        )

    return out


def metricas_operaciones(operaciones: pd.DataFrame) -> dict:
    """Estadísticas agregadas de las operaciones extraídas."""
    n = len(operaciones)
    if n == 0:
        return {
            "n_operaciones": 0,
            "win_rate": float("nan"),
            "profit_factor": float("nan"),
            "expectativa": float("nan"),
        }

    rets = pd.Series(operaciones["retorno_operacion"], dtype=float).to_numpy(
        dtype=float
    )
    rets = rets[np.isfinite(rets)]
    if rets.size == 0:
        return {
            "n_operaciones": int(n),
            "win_rate": float("nan"),
            "profit_factor": float("nan"),
            "expectativa": float("nan"),
        }

    win_rate = float(np.mean(rets > 0))
    ganancias = float(np.sum(rets[rets > 0]))
    perdidas = float(np.sum(rets[rets < 0]))
    if perdidas < 0:
        profit_factor = _finite(ganancias / abs(perdidas))
    else:
        profit_factor = float("nan")
    expectativa = _finite(float(np.mean(rets)))

    return {
        "n_operaciones": int(n),
        "win_rate": _finite(win_rate),
        "profit_factor": profit_factor,
        "expectativa": expectativa,
    }


def exposicion(posicion_aplicada: pd.Series) -> float:
    """Fracción de barras con posición distinta de 0."""
    s = pd.Series(posicion_aplicada, dtype=float)
    if len(s) == 0:
        return float("nan")
    return _finite(float((s.fillna(0.0) != 0).mean()))
