import datetime as dt
from prl.strategy_dna import quality as q


def test_calendar_gaps_detects_missing_and_duplicate():
    d = [dt.date(2024, 1, 1), dt.date(2024, 1, 2), dt.date(2024, 1, 4), dt.date(2024, 1, 4)]
    assert q.calendar_gaps(d) == [("2024-01-02", "2024-01-04"), ("2024-01-04", "2024-01-04")]


def test_instrument_map_conflicts_and_blank():
    h = {"u": [{"date": "2025-12-02", "cashPct": 0, "cashOfTotalEquityPct": 0, "assets": [
        {"instrumentId": 1, "symbol": "AAA", "investedPct": .5, "valuePct": .5},
        {"instrumentId": 2, "symbol": "", "investedPct": .5, "valuePct": .5},
        {"instrumentId": 1, "symbol": "BBB", "investedPct": 0, "valuePct": 0}]}]}
    m, conf, multi, blank = q.instrument_map(h)
    assert conf == {1: ["AAA", "BBB"]} and blank == [2] and m[1] == "AAA" and multi == {}


def test_history_report_blank_share_and_sum():
    rows = [{"date": "2025-12-01", "cashPct": .1, "cashOfTotalEquityPct": .1, "assets": []},
            {"date": "2025-12-02", "cashPct": .1, "cashOfTotalEquityPct": .1, "assets": [
                {"instrumentId": 1, "symbol": "A", "investedPct": .3, "valuePct": .3},
                {"instrumentId": 2, "symbol": None, "investedPct": .6, "valuePct": .6}]}]
    r = q.history_report(rows)
    assert r["days_with_assets"] == 1 and abs(r["blank_symbol_weight_mean"] - 2 / 3) < 1e-9
    assert r["days_weight_plus_cash_off_by_gt5pct"] == 0


def test_gain_report_compound():
    g = {"totalGain": 0.1025, "gains": [{"date": "2024-01-01", "gain": 0.05}, {"date": "2024-01-02", "gain": 0.05}]}
    r = q.gain_report(g)
    assert abs(r["recomputed_compound"] - 0.1025) < 1e-12 and r["calendar_gaps"] == []


def test_live_report_unresolved():
    live = {"positions": [
        {"positionId": 1, "openTimestamp": "2026-01-01T00:00:00Z", "instrumentId": 1, "isBuy": True, "leverage": 1, "investmentPct": 3.0},
        {"positionId": 2, "openTimestamp": "2026-02-01T00:00:00Z", "instrumentId": 9, "isBuy": False, "leverage": 1, "investmentPct": 1.0}]}
    r = q.live_report(live, {1: "A"})
    assert r["unresolved_positions"] == 1 and abs(r["unresolved_weight_pct"] - .25) < 1e-12 and r["short"] == 1
