# RSI(2) pullback above EMA200, daily, 27 equities - single pre-registered run

**PRELIMINARY PASS**

PRELIMINARY until the architect's code check.

## What was run
The rule of section 2 of the frozen spec, once, with
`python research/2027_01_rsi2_ema200/code/rsi2_ema200.py --run`, on daily bars 2012-06-01 to
2025-12-31 of the 27 tickers of spec section 1. Year 2026 (145 rows) was cut off before the run.

| Item | Value |
| --- | --- |
| Start of the run (UTC) | 2026-12-31T08:52:01Z |
| Commit of the run | `cf23aff42df2e7bc6fc82c66a44dc3710eebb01a` |
| sha256 spec (`spec/SPEC_v2_RSI2_EMA200_Daily_FROZEN.md`) | `f25bc29f0acb822c5d46c05bda8361fcc98ef0246b101646ba0b1e9d81ba82c3` |
| sha256 data (`research/2026_08_20wsma_bounce/data/tickers27_daily_2012_2026.csv`) | `5a010fea6df488673eb771e3ebde1c16c8d7b390231776629a4d4af60cb60ae7` |
| sha256 truncated copy (not committed) | `b2a293b2748d9314e62e7770e8e4beb22d58435818a9fa8ced058681dfc2b83c` |

Units: pp = percentage points per trade. r = trade return, x = drift-adjusted excess (spec section
3), net = r - 0.20 pp. Full precision is in `results/summary.json`.

## Decision table (spec section 5)
| Group | Condition | Value | Threshold | Result |
| --- | --- | --- | --- | --- |
| PASS | N event trades | 1953 | >= 200 | true |
| PASS | calendar months with entries | 141 | >= 60 | true |
| PASS | theta (mean drift-adjusted excess) | +0.667 pp | >= +0.200 pp | true |
| PASS | bootstrap one-sided p (months) | 0.000100 | < 0.0083 | true |
| PASS | mean x, era 1 (entries to 2019-12-31) | +0.501 pp | > 0 | true |
| PASS | mean x, era 2 (entries from 2020-01-01) | +0.823 pp | > 0 | true |
| PASS | pooled net mean trade return | +0.849 pp | > 0 | true |
| PASS | mean x of events vs mean x of B1 | +0.667 pp | > +0.206 pp | true |
| PASS | theta without the top ticker | +0.626 pp | > 0 | true |
| PASS | CODE CHECK of section 7 (architect) | pending | 100% | pending |
| KILL | theta | +0.667 pp | <= 0 | false |
| KILL | bootstrap one-sided p (months) | 0.000100 | >= 0.2 | false |

p = (1 + 0) / 10001: no bootstrap draw had theta* <= 0. This is the smallest value the test can give.

Trades closed by the end of the sample (`forced`): 3.
Trades with `touches_unverified`: 1 (MARA, D 2020-12-09, exit fill 2020-12-15).

## Secondary outputs (spec section 6) - descriptive, they gate nothing
| Output | Value |
| --- | --- |
| Net profit factor, era 1 (entries to 2019-12-31, N 944) | 1.562 |
| Net profit factor, era 2 (entries from 2020-01-01, N 1009) | 1.892 |
| Sum of trade returns / sum of days held, events | +0.262 pp |
| Sum of trade returns / sum of days held, B1 (N 47330) | +0.162 pp |
| Mean x of B1 | +0.206 pp |
| p with quarter clustering (sensitivity, does not decide) | 0.000200 |
| Top ticker by total excess | NVDA |
| Days held: mean / median / max | 4.00 / 3 / 42 |
| Worst trade | MARA, D 2025-10-30, entry 2025-10-31, E 2025-11-24, h 17, r -40.437 pp, x -23.000 pp, MAE -46.940 pp |
| Worst adverse excursion | MARA, D 2025-10-30, entry 2025-10-31, E 2025-11-24, h 17, r -40.437 pp, x -23.000 pp, MAE -46.940 pp |
| Without the liquidity condition (test 7 if acted on) | N 2070, theta +0.600 pp |
| Entry and exit at the signal day's Close (test 8 if acted on) | N 1953, mean r +0.830 pp, net mean +0.630 pp |

Warning required by spec section 6: mean x of B1 was expected near zero; a large value is a warning
about the drift control. Here it is +0.206 pp per trade. The spec sets no threshold for "large".

Days held (days: trades): 1: 325, 2: 458, 3: 305, 4: 232, 5: 174, 6: 134, 7: 93, 8: 73, 9: 49, 10: 32, 11: 23, 12: 18, 13: 16, 14: 2, 15: 6, 16: 3, 17: 2, 18: 3, 20: 3, 24: 1, 42: 1.

### Per ticker
| ticker | N | mean r | net mean | net PF | mean x | sum x | mean h | worst r | worst MAE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AAPL | 108 | +0.801 pp | +0.601 pp | 2.20 | +0.506 pp | +54.698 pp | 3.69 | -4.290 pp | -14.813 pp |
| AMD | 88 | +1.126 pp | +0.926 pp | 1.51 | +0.520 pp | +45.744 pp | 4.27 | -33.735 pp | -38.795 pp |
| AMZN | 91 | +0.755 pp | +0.555 pp | 1.58 | +0.585 pp | +53.257 pp | 3.60 | -8.781 pp | -15.410 pp |
| ARM | 4 | -1.527 pp | -1.727 pp | 0.54 | -1.029 pp | -4.117 pp | 8.50 | -14.696 pp | -19.109 pp |
| AVGO | 107 | +0.915 pp | +0.715 pp | 1.76 | +0.475 pp | +50.860 pp | 3.85 | -9.571 pp | -18.143 pp |
| BA | 72 | -0.223 pp | -0.423 pp | 0.70 | -0.319 pp | -22.991 pp | 4.54 | -11.539 pp | -18.047 pp |
| BABA | 54 | +1.222 pp | +1.022 pp | 2.15 | +1.027 pp | +55.456 pp | 3.96 | -10.777 pp | -18.576 pp |
| BIDU | 54 | -0.138 pp | -0.338 pp | 0.79 | -0.091 pp | -4.897 pp | 5.24 | -10.929 pp | -22.638 pp |
| C | 75 | +0.527 pp | +0.327 pp | 1.30 | +0.343 pp | +25.714 pp | 3.91 | -12.855 pp | -21.228 pp |
| COIN | 23 | +1.781 pp | +1.581 pp | 1.61 | +1.131 pp | +26.013 pp | 4.00 | -21.079 pp | -25.673 pp |
| COST | 87 | +0.242 pp | +0.042 pp | 1.05 | +0.068 pp | +5.945 pp | 3.97 | -8.120 pp | -17.712 pp |
| GOOGL | 103 | +0.668 pp | +0.468 pp | 1.63 | +0.423 pp | +43.557 pp | 3.63 | -8.764 pp | -11.330 pp |
| GS | 83 | +0.552 pp | +0.352 pp | 1.37 | +0.324 pp | +26.927 pp | 4.35 | -14.566 pp | -17.908 pp |
| INTC | 65 | +0.429 pp | +0.229 pp | 1.22 | +0.329 pp | +21.407 pp | 4.52 | -8.250 pp | -13.534 pp |
| JD | 50 | +1.269 pp | +1.069 pp | 1.71 | +1.232 pp | +61.600 pp | 3.28 | -10.430 pp | -15.480 pp |
| JPM | 98 | +0.496 pp | +0.296 pp | 1.35 | +0.278 pp | +27.253 pp | 4.55 | -11.643 pp | -23.076 pp |
| MARA | 28 | +4.674 pp | +4.474 pp | 1.78 | +4.038 pp | +113.055 pp | 4.57 | -40.437 pp | -46.940 pp |
| META | 101 | +1.583 pp | +1.383 pp | 3.37 | +1.146 pp | +115.735 pp | 3.69 | -7.437 pp | -17.733 pp |
| MSFT | 101 | +0.788 pp | +0.588 pp | 2.21 | +0.520 pp | +52.525 pp | 3.57 | -4.289 pp | -12.318 pp |
| MSTR | 40 | +2.754 pp | +2.554 pp | 2.07 | +1.516 pp | +60.650 pp | 5.22 | -25.122 pp | -34.670 pp |
| MU | 83 | +1.283 pp | +1.083 pp | 2.07 | +0.882 pp | +73.191 pp | 3.65 | -11.768 pp | -17.492 pp |
| NVDA | 104 | +2.238 pp | +2.038 pp | 3.62 | +1.389 pp | +144.486 pp | 3.77 | -20.338 pp | -33.955 pp |
| PLTR | 29 | +4.679 pp | +4.479 pp | 4.33 | +2.652 pp | +76.912 pp | 3.90 | -8.905 pp | -18.472 pp |
| SMCI | 26 | +2.969 pp | +2.769 pp | 2.19 | +0.649 pp | +16.880 pp | 4.46 | -32.153 pp | -42.415 pp |
| TSLA | 80 | +1.001 pp | +0.801 pp | 1.32 | +0.549 pp | +43.945 pp | 4.65 | -33.549 pp | -46.847 pp |
| TSM | 99 | +0.974 pp | +0.774 pp | 2.12 | +0.530 pp | +52.495 pp | 3.41 | -7.663 pp | -13.328 pp |
| V | 100 | +0.940 pp | +0.740 pp | 2.34 | +0.866 pp | +86.551 pp | 3.64 | -8.665 pp | -12.984 pp |

### Per year of entry
| entry_year | N | mean r | net mean | net PF | mean x | sum x | mean h | worst r | worst MAE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2014 | 178 | +0.905 pp | +0.705 pp | 1.82 | +0.593 pp | +105.528 pp | 4.39 | -33.735 pp | -38.795 pp |
| 2015 | 134 | +0.882 pp | +0.682 pp | 2.05 | +0.879 pp | +117.809 pp | 3.63 | -10.948 pp | -23.076 pp |
| 2016 | 142 | +0.379 pp | +0.179 pp | 1.15 | +0.083 pp | +11.715 pp | 4.44 | -11.545 pp | -18.143 pp |
| 2017 | 206 | +1.400 pp | +1.200 pp | 3.74 | +0.860 pp | +177.166 pp | 3.97 | -9.894 pp | -17.331 pp |
| 2018 | 162 | +0.428 pp | +0.228 pp | 1.16 | +0.549 pp | +88.901 pp | 4.31 | -24.734 pp | -33.955 pp |
| 2019 | 122 | +0.056 pp | -0.144 pp | 0.89 | -0.235 pp | -28.628 pp | 3.62 | -11.768 pp | -15.725 pp |
| 2020 | 160 | +1.530 pp | +1.330 pp | 2.29 | +0.878 pp | +140.437 pp | 3.33 | -33.549 pp | -46.847 pp |
| 2021 | 208 | +1.536 pp | +1.336 pp | 2.13 | +1.018 pp | +211.646 pp | 3.82 | -35.569 pp | -42.589 pp |
| 2022 | 55 | +0.345 pp | +0.145 pp | 1.10 | +1.703 pp | +93.646 pp | 4.38 | -20.870 pp | -27.154 pp |
| 2023 | 171 | +1.098 pp | +0.898 pp | 1.74 | +0.298 pp | +51.033 pp | 4.02 | -24.180 pp | -30.289 pp |
| 2024 | 227 | +1.829 pp | +1.629 pp | 2.31 | +0.946 pp | +214.704 pp | 4.02 | -32.153 pp | -42.415 pp |
| 2025 | 188 | +0.874 pp | +0.674 pp | 1.41 | +0.632 pp | +118.892 pp | 4.17 | -40.437 pp | -46.940 pp |

## Prior evidence found after the freeze
PR #145 (GN-1, 4H stretch reversion at VIX < 20): N=58, PF 1.65 full period, 0.81 out of sample. It
was found after the freeze and changes nothing in the spec. The figures are quoted from the
architect's instruction, not recomputed here.

## Deviations
None from the rule, the statistics or the criteria. Two implementation notes:

1. Addition to `--run`: before `RUN_STARTED.txt` is written, the truncated copy is also parsed once
   to check its structure (27 tickers present, dates ascending, no empty field in a bar that has a
   Close). No indicator, signal or trade is computed there. Reason: a file format error must not
   cost the single run.
2. Reading of an ambiguous line: the "exit day" of `touches_unverified` is the day of the exit fill
   (E+1; E for a trade closed by the end of the sample).

## Files
- `spec/` - frozen spec; `code/test_rsi2_ema200.py` - acceptance tests (both by the architect)
- `code/rsi2_ema200.py` - implementation
- `results/RUN_STARTED.txt`, `summary.json`, `trades.csv`, `per_ticker.csv`, `per_year.csv`
