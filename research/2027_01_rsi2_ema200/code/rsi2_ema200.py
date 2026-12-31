"""RSI(2) pullback above EMA200, daily, 27 equities - single pre-registered run.

Implements spec/SPEC_v2_RSI2_EMA200_Daily_FROZEN.md. The spec is the contract; section numbers
in the comments refer to it. The real price file is computed once, by `--run`.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
RESULTS = HERE.parent / "results"
DATA_FILE = REPO / "research/2026_08_20wsma_bounce/data/tickers27_daily_2012_2026.csv"
DATA_SHA256 = "5a010fea6df488673eb771e3ebde1c16c8d7b390231776629a4d4af60cb60ae7"
TRUNCATED_SHA256 = "b2a293b2748d9314e62e7770e8e4beb22d58435818a9fa8ced058681dfc2b83c"
TICKERS = ("AAPL AMD AMZN ARM AVGO BA BABA BIDU C COIN COST GOOGL GS INTC JD JPM MARA META "
           "MSFT MSTR MU NVDA PLTR SMCI TSLA TSM V").split()

SAMPLE_END = "2025-12-31"
ERA1_END = "2019-12-31"
FIRST_IDX = 400              # bar 401: first possible signal bar, first day of the drift mean
EMA_ALPHA = 2 / 201
RSI_MAX = 10.0
LIQ_BARS, LIQ_MIN = 60, 20_000_000.0
MIN_YEAR_DAYS = 40
COST = 0.0020
DRAWS, SEED = 10_000, 20261231
FIELDS = ["Open", "High", "Low", "Close", "Volume"]

TRADE_KEYS = ["ticker", "D", "entry", "E", "h", "r", "x", "mae", "forced", "touches_unverified"]

# Days of DATA CHECK A without a second price source.
UNVERIFIED = {
    "AMD": ["2015-01-02", "2016-04-22"],
    "MARA": ["2020-12-15", "2021-01-07", "2021-02-08", "2021-03-01", "2021-03-09"],
    "MSTR": ["2020-11-30", "2021-02-08"],
    "NVDA": ["2016-11-11"],
}


# ---------------------------------------------------------------- input

def _sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_input(path):
    """Raise ValueError unless the file is the pinned data file. Returns its sha256."""
    got = _sha256(path)
    if got != DATA_SHA256:
        raise ValueError(f"data file sha256 {got} != pinned {DATA_SHA256}")
    return got


def write_truncated_copy(src, dst):
    """Copy the three header lines and every data line dated <= 2025-12-31, bytes unchanged."""
    lines = Path(src).read_bytes().splitlines(keepends=True)
    end = SAMPLE_END.encode()
    out = b"".join(lines[:3] + [ln for ln in lines[3:] if ln[:10] <= end])
    Path(dst).write_bytes(out)
    return hashlib.sha256(out).hexdigest()


def load_panel(csv_path, tickers):
    """{ticker: {"date": [...], "Open": array, ...}}; bars = rows with a non-empty Close."""
    with open(csv_path, newline="") as f:
        reader = csv.reader(f)
        names, prices = next(reader), next(reader)
    cols = {(t, p): i for i, (t, p) in enumerate(zip(names, prices)) if i > 0}
    # round_trip: the parsed doubles are exactly the ones written in the file
    df = pd.read_csv(csv_path, header=None, skiprows=3, float_precision="round_trip",
                     dtype={0: str}, low_memory=False)
    df = df[df[0] <= SAMPLE_END]
    if not df[0].is_monotonic_increasing or df[0].duplicated().any():
        raise ValueError("dates are not strictly ascending")
    panel = {}
    for t in tickers:
        sub = df[df[cols[t, "Close"]].notna()]
        bars = {f: sub[cols[t, f]].to_numpy(dtype=float) for f in FIELDS}
        if not all(np.isfinite(a).all() for a in bars.values()):
            raise ValueError(f"{t}: a bar with a Close has another field empty")
        bars["date"] = sub[0].tolist()
        panel[t] = bars
    return panel


# ---------------------------------------------------------------- indicators (section 2)

def ema200(close):
    out = np.empty(len(close))
    e = close[0]
    out[0] = e
    for i in range(1, len(close)):
        e = EMA_ALPHA * close[i] + (1 - EMA_ALPHA) * e
        out[i] = e
    return out


def rsi2(close):
    out = np.full(len(close), np.nan)
    if len(close) < 3:
        return out
    chg = np.diff(close)
    up, dn = np.maximum(chg, 0.0), np.maximum(-chg, 0.0)
    au, ad = up[:2].mean(), dn[:2].mean()
    for i in range(2, len(close)):
        if i > 2:
            au, ad = (au + up[i - 1]) / 2, (ad + dn[i - 1]) / 2
        out[i] = 100.0 if ad == 0 else 100 - 100 / (1 + au / ad)
    return out


# ---------------------------------------------------------------- one ticker

class Ticker:
    def __init__(self, name, bars):
        self.name = name
        self.date = bars["date"]
        self.o, self.hi, self.lo, self.c = (bars[k] for k in ("Open", "High", "Low", "Close"))
        self.n = len(self.c)
        self.unverified = UNVERIFIED.get(name, [])
        idx = np.arange(self.n)
        self.trend = (self.c > ema200(self.c)) & (idx >= FIRST_IDX)
        self.oversold = rsi2(self.c) < RSI_MAX
        med = pd.Series(self.c * bars["Volume"]).rolling(LIQ_BARS).median().to_numpy()
        self.liquid = med >= LIQ_MIN
        # next_exit[i] = first E >= i with Close[E] > High[E-1]; n if there is none
        self.next_exit = np.full(self.n + 1, self.n)
        for i in range(self.n - 1, 0, -1):
            self.next_exit[i] = i if self.c[i] > self.hi[i - 1] else self.next_exit[i + 1]
        self.m = self._drift()

    def _drift(self):
        """m(ticker, year of d) for every day d (section 3); NaN where it is undefined."""
        c, n = self.c, self.n
        ema = ema200(c)
        d = np.arange(FIRST_IDX, n - 1)
        d = d[c[d - 1] > ema[d - 1]]
        g = self.o[d + 1] / self.o[d] - 1
        year = np.array([int(s[:4]) for s in self.date])
        late = np.array([s > ERA1_END for s in self.date])
        out = np.full(n, np.nan)
        for y in np.unique(year):
            sel = year[d] == y
            if sel.sum() < MIN_YEAR_DAYS:
                sel = late[d] == late[year == y][0]
            if sel.any():
                out[year == y] = g[sel].mean()
        return out

    def trade(self, D):
        """Trade signalled on bar D (D + 1 must exist): fills, return, excess."""
        E = int(self.next_exit[D + 1])
        forced = E >= self.n - 1                      # no Open[E+1] inside the sample
        if forced:
            E = self.n - 1
        exit_bar = E if forced else E + 1
        exit_px = self.c[E] if forced else self.o[E + 1]
        entry_px = self.o[D + 1]
        r = exit_px / entry_px - 1
        drift = self.m[D + 1:E + 1].sum()
        if not math.isfinite(drift):
            raise ValueError(f"{self.name} {self.date[D]}: no drift mean for a held day")
        lo, hi = self.date[D], self.date[exit_bar]
        return {
            "ticker": self.name, "D": lo, "entry": self.date[D + 1], "E": self.date[E],
            "h": E - D, "r": float(r), "x": float(r - drift),
            "mae": float(min(self.lo[D + 1:E + 1].min(), exit_px) / entry_px - 1),
            "forced": forced,
            "touches_unverified": any(lo <= u <= hi for u in self.unverified),
            "_close_r": float(self.c[E] / self.c[D] - 1), "_E": E,
        }

    def events(self, liquidity=True):
        """Section 2: one position at a time; a new signal is possible from E + 1 on."""
        signal = self.trend & self.oversold
        if liquidity:
            signal = signal & self.liquid
        out, free_from = [], 0
        for D in np.flatnonzero(signal[:self.n - 1]):
            if D >= free_from:
                z = self.trade(int(D))
                out.append(z)
                free_from = z["_E"] + 1
        return out

    def b1(self):
        """Section 3, B1: every trend day with the liquidity condition, no RSI condition."""
        return [self.trade(int(D)) for D in
                np.flatnonzero((self.trend & self.liquid)[:self.n - 1])]


# ---------------------------------------------------------------- statistics (sections 4-6)

def _mean(v):
    return float(np.mean(v)) if len(v) else math.nan


def _pf(net):
    net = np.asarray(net, dtype=float)
    loss = -net[net < 0].sum()
    return float(net[net > 0].sum() / loss) if loss > 0 else math.nan


def _col(trades, key):
    return np.array([z[key] for z in trades], dtype=float)


def _month(date):
    return int(date[:4]) * 12 + int(date[5:7]) - 1


def bootstrap_p(period, x, first, last):
    """One-sided p of theta <= 0; resamples the periods first..last, empty ones included."""
    M = last - first + 1
    k = np.asarray(period, dtype=int) - first
    sx, cnt = np.bincount(k, weights=x, minlength=M), np.bincount(k, minlength=M)
    draw = np.random.default_rng(SEED).integers(0, M, size=(DRAWS, M))
    s, c = sx[draw].sum(axis=1), cnt[draw].sum(axis=1)
    theta = np.divide(s, c, out=np.zeros(DRAWS), where=c > 0)
    return (1 + int((theta <= 0).sum())) / (DRAWS + 1), M


def _table(trades, key_name, key):
    rows = []
    for k in sorted({key(z) for z in trades}):
        sub = [z for z in trades if key(z) == k]
        r, x, h = _col(sub, "r"), _col(sub, "x"), _col(sub, "h")
        rows.append({key_name: k, "n": len(sub), "mean_r": _mean(r), "net_mean": _mean(r - COST),
                     "pf_net": _pf(r - COST), "mean_x": _mean(x), "sum_x": float(x.sum()),
                     "mean_h": _mean(h), "worst_r": float(r.min()),
                     "worst_mae": float(_col(sub, "mae").min()),
                     "n_forced": sum(z["forced"] for z in sub),
                     "n_touches_unverified": sum(z["touches_unverified"] for z in sub)})
    return rows


def run_study(csv_path, tickers):
    data = [Ticker(t, b) for t, b in load_panel(csv_path, tickers).items()]
    trades = [z for t in data for z in t.events()]
    no_liq = [z for t in data for z in t.events(liquidity=False)]
    b1 = [z for t in data for z in t.b1()]

    r, x, h = _col(trades, "r"), _col(trades, "x"), _col(trades, "h")
    late = np.array([z["entry"] > ERA1_END for z in trades], dtype=bool)
    names = np.array([z["ticker"] for z in trades])
    months = [_month(z["entry"]) for z in trades]

    longest = max(data, key=lambda t: t.n)
    first, last = _month(longest.date[FIRST_IDX + 1]), _month(SAMPLE_END)
    p_month, n_months = bootstrap_p(months, x, first, last)
    p_quarter, _ = bootstrap_p([m // 3 for m in months], x, first // 3, last // 3)

    total_x = {t: float(x[names == t].sum()) for t in sorted(set(names.tolist()))}
    top = max(total_x, key=total_x.get)

    stats = {
        "n": len(trades), "months": len(set(months)), "theta": _mean(x),
        "p_month": p_month, "p_quarter": p_quarter, "n_months_sample": n_months,
        "n_era1": int((~late).sum()), "n_era2": int(late.sum()),
        "x_era1": _mean(x[~late]), "x_era2": _mean(x[late]),
        "net_mean": _mean(r - COST),
        "pf_era1": _pf(r[~late] - COST), "pf_era2": _pf(r[late] - COST),
        "b1_n": len(b1), "b1_mean_x": _mean(_col(b1, "x")),
        "top_ticker": top, "theta_ex_top": _mean(x[names != top]),
        "n_forced": sum(z["forced"] for z in trades),
    }

    close_r = _col(trades, "_close_r")
    public = [{k: z[k] for k in TRADE_KEYS} for z in trades]
    b1_r, b1_h = _col(b1, "r"), _col(b1, "h")
    secondary = {
        "no_liquidity": {"n": len(no_liq), "theta": _mean(_col(no_liq, "x"))},
        "close_fill": {"n": len(trades), "mean_r": _mean(close_r),
                       "net_mean": _mean(close_r - COST)},
        "return_per_day_held": {"events": float(r.sum() / h.sum()),
                                "b1": float(b1_r.sum() / b1_h.sum())},
        "holding_days": {"mean": _mean(h), "median": float(np.median(h)), "max": int(h.max()),
                         "distribution": {str(k): v for k, v in
                                          sorted(Counter(int(v) for v in h).items())}},
        "worst_trade": min(public, key=lambda z: z["r"]),
        "worst_adverse_excursion": min(public, key=lambda z: z["mae"]),
        "b1_mean_x": stats["b1_mean_x"],
        "n_touches_unverified": sum(z["touches_unverified"] for z in trades),
    }
    return {"trades": public, "stats": stats, "secondary": secondary}


# ---------------------------------------------------------------- section 5 and output files

def decision_table(s):
    """Section 5 conditions with value, threshold and result, and the preliminary label."""
    def row(name, value, op, threshold):
        ok = {">=": value >= threshold, ">": value > threshold,
              "<": value < threshold, "<=": value <= threshold}[op]
        return {"condition": name, "value": value, "threshold": f"{op} {threshold}",
                "result": bool(ok)}

    passes = [
        row("N event trades", s["n"], ">=", 200),
        row("calendar months with entries", s["months"], ">=", 60),
        row("theta (mean drift-adjusted excess)", s["theta"], ">=", 0.0020),
        row("bootstrap one-sided p (months)", s["p_month"], "<", 0.0083),
        row("mean x, era 1 (entries to 2019-12-31)", s["x_era1"], ">", 0),
        row("mean x, era 2 (entries from 2020-01-01)", s["x_era2"], ">", 0),
        row("pooled net mean trade return", s["net_mean"], ">", 0),
        row("mean x of events vs mean x of B1", s["theta"], ">", s["b1_mean_x"]),
        row("theta without the top ticker", s["theta_ex_top"], ">", 0),
    ]
    kills = [row("theta", s["theta"], "<=", 0),
             row("bootstrap one-sided p (months)", s["p_month"], ">=", 0.20)]
    if any(k["result"] for k in kills):
        label = "KILL"
    elif all(p["result"] for p in passes):
        label = "PASS"
    else:
        label = "GREY"
    passes.append({"condition": "CODE CHECK of section 7 (architect)", "value": "pending",
                   "threshold": "100%", "result": "pending"})
    return {"pass_conditions": passes, "kill_conditions": kills}, f"PRELIMINARY {label}"


def _json_safe(v):
    if isinstance(v, dict):
        return {k: _json_safe(w) for k, w in v.items()}
    if isinstance(v, list):
        return [_json_safe(w) for w in v]
    return None if isinstance(v, float) and not math.isfinite(v) else v


def _write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def write_outputs(result, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    trades = result["trades"]
    _write_csv(out / "trades.csv", trades)
    _write_csv(out / "per_ticker.csv", _table(trades, "ticker", lambda z: z["ticker"]))
    _write_csv(out / "per_year.csv", _table(trades, "entry_year", lambda z: z["entry"][:4]))
    table, label = decision_table(result["stats"])
    summary = {"label": label, "section5": table,
               "stats": result["stats"], "secondary": result["secondary"]}
    (out / "summary.json").write_text(
        json.dumps(_json_safe(summary), indent=1, allow_nan=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- the single run

def _git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def run():
    marker = RESULTS / "RUN_STARTED.txt"
    if marker.exists():
        sys.exit(f"REFUSED: {marker} exists; the single run was already started")
    dirty = _git("status", "--porcelain", "--untracked-files=all")
    if dirty:
        sys.exit(f"REFUSED: the work tree is not clean:\n{dirty}")
    commit = _git("rev-parse", "HEAD")
    data_sha = check_input(DATA_FILE)
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "truncated.csv"
        copy_sha = write_truncated_copy(DATA_FILE, copy)
        if copy_sha != TRUNCATED_SHA256:
            sys.exit(f"STOP: truncated copy sha256 {copy_sha} != pinned {TRUNCATED_SHA256}")
        load_panel(copy, TICKERS)        # file structure only: a format error must not cost the run
        RESULTS.mkdir(parents=True, exist_ok=True)
        now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(marker, "x", encoding="utf-8", newline="\n") as f:
            f.write(f"utc: {now}\ncode_commit: {commit}\ndata_sha256: {data_sha}\n"
                    f"truncated_copy_sha256: {copy_sha}\n")
        result = run_study(copy, TICKERS)
    write_outputs(result, RESULTS)
    print(f"done: {len(result['trades'])} trades, results in {RESULTS}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Single pre-registered run (frozen SPEC v2).")
    ap.add_argument("--run", action="store_true", required=True)
    ap.parse_args()
    run()
