# SPEC v2 — RSI(2) Pullback Above EMA200, Daily, 27 Equities (FROZEN 2026-12-31, pre-data)
# Status: PRE-REGISTERED. The operator approved the run, sections 5 and 6 and the liquidity
# condition of section 2 on 2026-12-31. The sha256 of this text is recorded by the architect
# outside this file. The approved draft had sha256 22a1da4afb8ce5d7...88f9bf7a; only this
# status block and the three "OPERATOR TO APPROVE" marks and step 1 of section 8 differ from it.
# One run, no iterations. Any deviation must be documented in the results artifact.
# v1 -> v2: one revision after the Duet review ME-261231-0711 (verdict "fix", 6 blocking
# findings, all accepted after the architect re-derived them). Nobody has computed the rule
# of section 2 on any data: not the architect, not Duet, not the implementer.

## 0. Origin, prior evidence, test count
- Idea source: `handiko/RSI-2-Stock-Trading-Strategy-Pinescript`, file `RSI-2 Strategy.pine`
  @ `89c398fe` (read by Duet and by the architect on 2026-12-31).
- Signal parameters are taken from the source unchanged. Nothing is tuned on our data.
- Standing Rejection #1 (RSI<30 standalone on 4H, PF 0.55) does not cover this construction
  (2-period RSI, daily bars, trend filter, different exit). Operator decision 2026-12-31:
  test allowed.
- Prior evidence against the family (declared, not a rejection):
  - Module 9 Trend Pullback, SHELVED 2026-04-16 (PF 0.99 RTH, 2025 OOS 0.76). Intraday.
  - M5 RSI(14) pullback entry under the 4H gate: borderline (PF 2.08, session bias only). Intraday.
  - Day 15 Bounce Study, DAILY (`Project_Roadmap_v84`, 2026-03-27): 4 down days with VIX >= 25
    gave +5.52% (N=22); with VIX < 20 the result was NEGATIVE. Above EMA200 the VIX is usually
    low, so most signals of this spec are expected in the weak zone (assumption, not measured).
  - Duet quick check SR-261231 check 1 (not recomputed by the architect): a daily
    pullback-in-uptrend rule (pinkfish `ac-countertrend`) on `research.db` 2021-2025 gave
    872 trades, +75.7 bps net per trade, profit factor 1.31, but -0.9 bps in excess of the
    same stock's ordinary drift (t = -0.02).
- Consequence: profit factor can never pass this spec. The drift-adjusted excess decides.
- This data file was used before: hypotheses H1-H3 of the 20-week SMA arc
  (`Validation_Log_entry_389`, section 2) ran on the same 27-ticker panel. Different
  hypotheses (beta ranking, breadth, semis lead-lag at QQQ touches); they do not enter K.
- Test count K in this arc: 5 quick checks already made on 2021-2025 data (overnight reversal,
  three variants, ME-261231-0447; pullback in uptrend and first-hour range breakout,
  SR-261231). This spec is test 6. Section 5 uses K = 6. K is fixed at the freeze.

## 1. Universe and data (fixed)
Universe, exactly these 27: AAPL AMD AMZN ARM AVGO BA BABA BIDU C COIN COST GOOGL GS INTC JD
JPM MARA META MSFT MSTR MU NVDA PLTR SMCI TSLA TSM V. QQQ is in the file and is excluded.
Do not read the list from any `tickers.py` (the one in `stock-data-mining` holds a different
25-ticker list).
DECISION sample: `research/2026_08_20wsma_bounce/data/tickers27_daily_2012_2026.csv`
  (yfinance daily, `auto_adjust=False`, wide layout with three header rows, canonical sha256
  `5a010fea6df488673eb771e3ebde1c16c8d7b390231776629a4d4af60cb60ae7`). The file runs from
  2012-06-01 to 2026-07-31. First step of the code: write a copy without the 145 rows dated
  after 2025-12-31 and record the copy's sha256; everything is computed on the copy.
  Year 2026 stays closed.
History per ticker starts 2012-06-01, except JD 2014-05-22, BABA 2014-09-19, PLTR 2020-09-30,
COIN 2021-04-14, ARM 2023-09-14. An unbalanced panel is accepted. After the warm-up of
section 2 the first possible signal day is 2014-01-06 (JD 2015-12-22, BABA 2016-04-22,
PLTR 2022-05-03, COIN 2022-11-11, ARM 2025-04-21): about 290 ticker-years.
`research.db` (`bars_m5`, 2021-04-19 to 2025-12-31) is used only for the checks of section 7.
Its timestamps are UTC; daily bars are built over the regular session with DST-aware
conversion (open = 09:30 ET bar open, close = 15:55 ET bar close). On shortened sessions the
last regular bar is 12:55 ET; bars after the official close never enter close, high or low.

## 2. Signal and execution (as in the source, two declared differences)
- EMA200: alpha = 2/201, first value = first Close of the ticker's history. No signal before
  bar 401 of that history (the weight of the first value is then under 2%).
- RSI2: Wilder RSI of Close, length 2. RSI2 of a bar with zero average loss is 100.
- ENTRY signal on day D: Close[D] > EMA200[D] AND RSI2[D] < 10 AND no open position in the
  ticker AND the liquidity condition holds on D.
- Liquidity condition (ours, not in the source; operator approved): the median of
  Close*Volume over the 60 bars ending at D is at least 20,000,000 USD. Reason: MARA and SMCI
  fail it on 99% of days in 2014-2020 and MSTR on 86%; 10 bps per side is not a real cost there.
- EXIT signal: the first day E >= D+1 with Close[E] > High[E-1].
  Declared difference from the source: in the Pine script the sell block can formally fire on
  the signal bar itself; this spec starts at D+1.
- Fills: entry at Open[D+1], exit at Open[E+1] (orders fill at the next bar's open, the
  TradingView default the source runs under). One position per ticker. Long only. No stop and
  no time limit (the source has none).
- On day E the position is still open, so a new signal is possible from E+1 on.
- A signal on the last sample day has no fill and is not a trade.
- Trade return r = Open[E+1] / Open[D+1] - 1. Net return = r - 0.20% (10 bps per side, the
  paper agent's `AGENT_SLIPPAGE_BPS` convention). Days held h = E - D.
- A trade still open on 2025-12-31 is closed at that day's Close; the last step counts as one
  held day. Such trades enter all statistics and their count is reported.

## 3. Controls
PRIMARY control (drift of the same stock): daily step g[d] = Open[d+1] / Open[d] - 1.
m(ticker, year) = mean of g[d] over all days d of that calendar year with
Close[d-1] > EMA200[d-1], d after bar 400 of the ticker, and d+1 inside the sample.
If a ticker-year has fewer than 40 such days, use the ticker's mean over its whole era.
For a trade entered at Open[D+1] and exited at Open[E+1]:
excess x = r - sum over held days d = D+1..E of m(ticker, year of d).
Costs do NOT cancel here: holding the stock pays no round trip.
SECONDARY control (trigger vs no trigger), B1: same ticker, every day D with
Close[D] > EMA200[D], the liquidity condition, and no RSI condition; hypothetical entry at
Open[D+1], exit by the same exit rule. B1 entries overlap by construction. Events and B1 are
compared on the same drift-adjusted x, never on raw trade returns.
Why not B1 as the primary control (v1): after a drop the exit comes later, so event trades are
held longer and collect more ordinary drift. On a random walk with no edge the raw difference
to B1 is +10 to +18 bps per trade at a drift of 15-25 bps per day; the drift-adjusted x is zero
(two independent simulations, Duet and architect, 2026-12-31).

## 4. Primary test (pooled, pre-registered)
- Statistic: theta = sum(x) / N over all event trades, 27 tickers pooled.
- Bootstrap: resample calendar months of the ENTRY date (Open[D+1]) with replacement from all
  months of the sample, months without trades included; theta* = sum(x) / N of the draw;
  10,000 draws, seed 20261231; one-sided p = (1 + count(theta* <= 0)) / 10001.
- Quarter clustering is reported as a sensitivity line and does not decide.
- Eras fixed in advance: entries up to 2019-12-31, and entries from 2020-01-01.

## 5. Decision criteria (named now, before any data) — operator approved 2026-12-31
PASS -> "candidate for a shadow-module design review" (not a module, no sizing, no alerts)
requires ALL of:
  - N >= 200 event trades, with entries in at least 60 calendar months;
  - theta (mean drift-adjusted excess) >= +0.20 percentage points per trade (the trade must
    beat simply holding the stock by at least its own round-trip cost);
  - bootstrap one-sided p < 0.0083 (0.05 / K, K = 6);
  - mean excess x > 0 in EACH era;
  - pooled net mean trade return > 0;
  - mean x of events > mean x of B1;
  - theta > 0 after removing the single ticker with the largest total excess;
  - CODE CHECK of section 7 passed at 100%.
KILL -> permanent archive, no re-cuts, candidate line for the Standing Rejections archive:
  - theta <= 0, OR p >= 0.20.
  Meaning of KILL: no excess of a size this test can see. It is not proof of zero effect.
GREY (everything else): archived, logged as a weak lean, no status, no further internal
re-analysis of this family on this data.
Power, declared in advance (random entries on this file, month-clustered, no rule computed):
the standard error of theta is about 0.17-0.35 pp. The test passes p < 0.0083 only from about
+0.4 to +0.85 pp per trade and reaches 80% power at a true excess of about +0.6 to +1.1 pp.
A true excess of +0.25 pp would pass in roughly one run out of ten. GREY or KILL is the
likely outcome; the value of the run is an honest closure of the family.

## 6. Secondary outputs (descriptive only, never gate anything) — operator approved 2026-12-31
Per-ticker and per-year tables; net profit factor per era; sum of trade returns / sum of days
held for events and B1; holding-period distribution; worst trade and worst adverse excursion;
mean x of B1 (expected near zero; a large value is reported as a warning about the drift
control); results without the liquidity condition; results with entry and exit at the signal
day's Close instead of the next Open. Each of these two variants counts as a further test
(K = 7, K = 8) if anyone acts on it.

## 7. Checks and data honesty (declared in advance)
- Survivorship: the 27 tickers were chosen in 2026. The drift control removes each stock's own
  growth per year; what remains is the absence of companies where a pullback never recovered.
  A PASS here is a reason for a forward shadow observation, never for sizing.
- DATA CHECK A (architect, BEFORE the run, gates the run):
  (1) sha256 of the data file equals section 1;
  (2) 200 random (ticker, day) pairs from 2021-04-19 to 2025-12-31, seed 20261231: yfinance
      Close vs the last regular-session bar close in `research.db`; fewer than 95% within
      0.25% = STOP;
  (3) list every day after bar 400 with the liquidity condition true and |daily return| > 25%,
      zero volume, or High = Low. Each is confirmed against `research.db` (2021 onward) or
      marked "unverified" (earlier years have no second source). Unverified days do not stop
      the run; trades that touch them are flagged in the results.
- STOP (data or sha mismatch, before the run): no result was computed, the attempt is not
  spent, the spec returns for a new version. After the run has started there is no STOP, only
  PASS / KILL / GREY or "INVALID: code error", which requires the operator's word to rerun.
- CODE CHECK (architect, after the run, gates the verdict): the architect's independent code
  on the SAME csv must give the same trade list (ticker, D, E) for 100% of trades. Any
  difference is resolved against section 2 before the verdict is read; a coding error is
  corrected and logged, the rule is not changed.
- DATA CHECK B (architect, after the run, reported, does not gate): the same rule on
  `research.db` daily bars from bar 400 of that history; share of entry dates matched, after
  dropping trades already open on the first common day. Below 90% = the cause is named in the
  results.
- OHLC is split-adjusted, not dividend-adjusted: slightly against long trades, equal for
  events and controls. Close*Volume is therefore the traded dollar value.
- The source holds through earnings and has no stop; so does this test. Tail losses are
  reported, not filtered.

## 8. Who does what
1. Operator (Yury): approved sections 5 and 6 and the liquidity condition of section 2 (done).
2. Architect (this chat): freezes the text and records its sha256.
3. Architect: DATA CHECK A. STOP or go.
4. Architect writes the Claude Code prompt. Claude Code (implementer) writes
   `research/2027_01_rsi2_ema200/` in `stock-data-mining` (code, results, README), runs once,
   opens a PR. The repository is public: the PR and the result are visible to everyone.
5. Architect: CODE CHECK, DATA CHECK B, verdict by section 5. Operator merges or not.
6. Duet: not a signer of this result (it proposed the idea and the drift control). It reviewed
   v1 on the operator's request (ME-261231-0711).
