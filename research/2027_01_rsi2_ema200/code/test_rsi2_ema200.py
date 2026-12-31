"""Acceptance tests for research/2027_01_rsi2_ema200 (frozen SPEC v2). Written by the architect.

The implementer never edits this file. All data here is SYNTHETIC: the tests never touch the
real price file, so they may be run any number of times. Expected values come from two
separately written reference implementations that agree on every trade.
"""
import csv
import datetime as dt
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

FIELDS = ["Open", "High", "Low", "Close", "Adj Close", "Volume"]
FIX_TICKERS = ["AAA", "BBB", "CCC", "DDD"]


def make_fixture(path):
    """Synthetic wide file in the layout of the real one. Deterministic; no market data."""
    rng = random.Random(20261231)

    def z():
        s = -6.0
        for _ in range(12):
            s += rng.random()
        return s

    days, d = [], dt.date(2012, 6, 1)
    while d <= dt.date(2026, 2, 27):
        if d.weekday() < 5:
            days.append(d.isoformat())
        d += dt.timedelta(days=1)
    # start day, daily drift, daily sd, base dollar volume, start price
    par = {"AAA": ("2012-06-01", 0.0009, 0.018, 9.0e7, 20.0),
           "BBB": ("2012-06-01", 0.0007, 0.024, 2.05e7, 35.0),
           "CCC": ("2023-04-03", 0.0025, 0.026, 6.0e7, 50.0),
           "DDD": ("2016-05-02", 0.0005, 0.021, 4.0e7, 12.0),
           "QQQ": ("2012-06-01", 0.0006, 0.011, 5.0e9, 60.0)}
    rows = {day: [] for day in days}
    for t in ["BBB", "QQQ", "AAA", "DDD", "CCC"]:
        start, mu, sd, dv, px = par[t]
        prev = px
        for day in days:
            if day < start:
                rows[day] += [""] * 6
                continue
            o = prev * math.exp(0.3 * mu + 0.45 * sd * z())
            c = o * math.exp(0.7 * mu + 0.89 * sd * z())
            if t == "CCC" and "2025-11-20" <= day <= "2025-12-19":
                o, c = prev * 1.001, prev * 1.012          # push above EMA200 before the end
            if t == "CCC" and "2025-12-22" <= day <= "2025-12-31":
                o, c = prev * 0.999, prev * 0.993          # trade still open on the last day
            if t == "DDD" and "2025-11-20" <= day <= "2025-12-30":
                o, c = prev * 1.001, prev * 1.012
            if t == "DDD" and day == "2025-12-31":
                o, c = prev * 0.998, prev * 0.850          # signal on the last day: no fill
            h = max(o, c) * math.exp(0.35 * sd * abs(z()))
            lo = min(o, c) * math.exp(-0.35 * sd * abs(z()))
            v = int(dv * math.exp(0.5 * z()) / c)
            o, h, lo, c = (round(q, 4) for q in (o, h, lo, c))
            rows[day] += [repr(o), repr(h), repr(lo), repr(c), repr(c), str(v)]
            prev = c
    order = ["BBB", "QQQ", "AAA", "DDD", "CCC"]
    with open(path, "w", newline="", encoding="ascii") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["Ticker"] + [t for t in order for _ in FIELDS])
        w.writerow(["Price"] + FIELDS * len(order))
        w.writerow(["Date"] + [""] * (6 * len(order)))
        for day in days:
            w.writerow([day] + rows[day])
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


EXPECTED = json.loads("""
{
 "fixture_sha256": "098852e837ba01fe89553bc139b808c805a235afbbf5c2745e4da86f721e11b6",
 "truncated_sha256": "07586a4444a31b1c8c7d98f43eed8b51c08b304ab172053973aa94509ab49e16",
 "trade_list_sha256": "4736a8b96f12f55b77673d2cd6d4c1160bdbe7c3bcac8e1b833a83865f685ae2",
 "sum_r": 1.652130722280219,
 "sum_x": 0.8444484522912552,
 "sum_h": 830,
 "worst_mae": -0.19081842248905623,
 "stats": {
  "n": 218,
  "months": 113,
  "theta": 0.003873616753629611,
  "p_month": 0.048795120487951205,
  "p_quarter": 0.024997500249975,
  "n_months_sample": 145,
  "n_era1": 98,
  "n_era2": 120,
  "x_era1": 0.004506980259749581,
  "x_era2": 0.0033563698902983026,
  "net_mean": 0.00557858129486339,
  "pf_era1": 1.597095348322714,
  "pf_era2": 1.451841935451005,
  "b1_n": 5248,
  "b1_mean_x": 0.0007021670221487449,
  "top_ticker": "BBB",
  "theta_ex_top": 0.002197651207076345,
  "n_forced": 1
 },
 "no_liquidity": {
  "n": 249,
  "theta": 0.00303114301127185
 },
 "close_fill": {
  "n": 218,
  "mean_r": 0.006327825169126541
 }
}
""")
PER_TICKER = {"AAA": 77, "BBB": 80, "CCC": 9, "DDD": 52}


@pytest.fixture(scope="module")
def panel(tmp_path_factory):
    p = tmp_path_factory.mktemp("fx") / "fixture.csv"
    return str(p), make_fixture(str(p))


@pytest.fixture(scope="module")
def res(panel):
    import rsi2_ema200 as m
    return m.run_study(panel[0], FIX_TICKERS)


def test_fixture_bytes(panel):
    """GREEN before and after: control of the generator, needs no implementation."""
    assert panel[1] == EXPECTED["fixture_sha256"]


def test_truncated_copy(panel, tmp_path):
    import rsi2_ema200 as m
    out = tmp_path / "t.csv"
    assert m.write_truncated_copy(panel[0], str(out)) == EXPECTED["truncated_sha256"]
    assert hashlib.sha256(out.read_bytes()).hexdigest() == EXPECTED["truncated_sha256"]


def test_trade_list(res):
    tr = sorted(res["trades"], key=lambda z: (z["ticker"], z["D"]))
    assert {t: sum(z["ticker"] == t for z in tr) for t in FIX_TICKERS} == PER_TICKER
    s = "".join(f"{z['ticker']},{z['D']},{z['E']}\n" for z in tr)
    assert hashlib.sha256(s.encode()).hexdigest() == EXPECTED["trade_list_sha256"]


def test_trade_values(res):
    tr = res["trades"]
    assert sum(z["h"] for z in tr) == EXPECTED["sum_h"]
    assert sum(z["r"] for z in tr) == pytest.approx(EXPECTED["sum_r"], abs=1e-9)
    assert sum(z["x"] for z in tr) == pytest.approx(EXPECTED["sum_x"], abs=1e-9)
    assert min(z["mae"] for z in tr) == pytest.approx(EXPECTED["worst_mae"], abs=1e-9)


def test_end_of_sample(res):
    forced = [z for z in res["trades"] if z["forced"]]
    assert [(z["ticker"], z["D"], z["entry"], z["E"], z["h"]) for z in forced] == [
        ("CCC", "2025-12-26", "2025-12-29", "2025-12-31", 3)]
    # DDD has a valid signal on 2025-12-31: no fill, not a trade
    assert not [z for z in res["trades"] if z["D"] == "2025-12-31"]
    assert max(z["E"] for z in res["trades"]) <= "2025-12-31"


@pytest.mark.parametrize("key", sorted(EXPECTED["stats"]))
def test_stats(res, key):
    want, got = EXPECTED["stats"][key], res["stats"][key]
    if isinstance(want, float):
        assert got == pytest.approx(want, abs=1e-9)
    else:
        assert got == want


def test_secondary(res):
    for name, sub in (("no_liquidity", "theta"), ("close_fill", "mean_r")):
        assert res["secondary"][name]["n"] == EXPECTED[name]["n"]
        assert res["secondary"][name][sub] == pytest.approx(EXPECTED[name][sub], abs=1e-9)


def test_outputs_written(res, tmp_path):
    """The whole output path runs on synthetic data, so the single real run cannot die in it."""
    import rsi2_ema200 as m
    m.write_outputs(res, str(tmp_path))
    for f in ("trades.csv", "summary.json", "per_ticker.csv", "per_year.csv"):
        assert (tmp_path / f).stat().st_size > 0
    rows = list(csv.DictReader(open(tmp_path / "trades.csv", newline="")))
    assert len(rows) == EXPECTED["stats"]["n"]
    assert {"ticker", "D", "entry", "E", "h", "r", "x", "mae", "forced", "touches_unverified"} <= set(rows[0])
    json.loads((tmp_path / "summary.json").read_text())


def test_wrong_input_is_refused(panel):
    import rsi2_ema200 as m
    with pytest.raises(ValueError):
        m.check_input(panel[0])
