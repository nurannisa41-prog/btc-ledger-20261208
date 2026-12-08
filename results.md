# Results — v3 vs v2 vs v1 vs baselines (exact integer backtester)

Backtester validated against kit grade-local: momentum baseline score
620892344722 pBTC, final 787967223127, DD 212032 ppm, 440 trades — identical
to the kit's own grading. All v3 numbers below are the shipped `main.py`
run as a subprocess through the exact engine, not a research proxy. Kit
grade-local (process driver) on the shipped bot: score 1014563365569 pBTC,
final 1029720076555, worst drawdown 14719 ppm, 9 trades, 0 of 864 decisions
rejected, L1 regrade reproduced byte for byte — identical to the
backtester's dev-window line.

## Full dev window (288 steps)

| strategy | final BTC | worst DD | score | trades |
|---|---|---|---|---|
| **v3 (shipped)** | 1.029720 | 1.472% | **1.014563** | 9 |
| v2 (superseded) | 1.045920 | 1.464% | 1.030609 | 15 |
| v1 (dip-only) | 0.998724 | 0.205% | 0.996673 | 8 |
| hold (ineligible: no trade) | 1.000000 | 0.000% | 1.000000 | 0 |
| momentum baseline | 0.787967 | 21.203% | 0.620892 | 440 |
| buy&hold 95% | 1.078414 | 2.377% | 1.052783 | 3 |

v3 double-run stdout byte-identical (15628 bytes, sha256 3ed5160ed1667ba9…).

## Walk-forward folds (72 steps each, fresh 1 BTC, cold start)

Cold start = no indicator warmup, matching live conditions (the graded
window starts with empty history). v2's originally published fold numbers
used warmup; cold-start v2 is shown for a like-for-like comparison.

| fold | v3 score | v2 score (cold) | v1 score (warmup) |
|---|---|---|---|
| 1 (steps 0-71) | 0.9933 | 0.9992 | 0.9959 |
| 2 (steps 72-143) | 0.9957 | 0.9893 | 0.9994 |
| 3 (steps 144-215) | 1.0000 | 0.9973 | 0.9983 |
| 4 (steps 216-287) | 0.9817 | 0.9956 | 1.0000 |

Worst cold fold: v3 0.9817, v2 0.9893 (v2 with warmup: 0.9824).

## Synthetic regime stress (20 seeds/regime; score min/median)

Tuning seeds (3000/4000/5000 series):

| regime | v3 min | v3 median | v2 min | v2 median |
|---|---|---|---|---|
| trend_up | 0.956 | 1.068 | 0.964 | 1.037 |
| trend_down | 0.969 | 0.985 | 0.979 | 0.994 |
| chop | 0.952 | 0.972 | 0.967 | 0.985 |
| crash_recover | 0.971 | 0.985 | 0.967 | 0.983 |
| mixed | 0.939 | 0.986 | 0.954 | 0.984 |
| vol2 | 0.947 | 0.976 | 0.973 | 0.990 |
| vol2_down | 0.950 | 0.973 | 0.969 | 0.991 |
| gap_crash | 0.949 | 0.972 | 0.955 | 0.983 |
| slow_bleed | 0.951 | 0.975 | 0.977 | 0.992 |
| whipsaw | 0.940 | 0.971 | 0.958 | 0.981 |
| pump_dump | 0.962 | 1.011 | 0.997 | 1.024 |
| block-bootstrap | 0.958 | 0.987 | 0.969 | 0.986 |
| **pooled (240 runs)** | **0.9394** | **0.9798** | **0.9540** | **0.9892** |

Fresh seeds (7000/8000/9000 series, never used for selection):

| | v3 | v2 | v1 |
|---|---|---|---|
| pooled worst | 0.9402 | 0.9415 | 0.9561 |
| pooled median | 0.9805 | 0.9885 | 0.9885 |

Zero-trade runs: 0 (activity guarantee). Per-line compute is trivial
(incremental EMAs, 288-step histories).

## Regression tests for the v2 audit defects

**Breaker lockout.** Synthetic path: gentle uptrend to step 60, −2.5% dip
at steps 100–104 (trips the breaker at 70% exposure), flat to step 120,
then a +8% rally to step 180.

| bot | score | fills | re-entered after dip? |
|---|---|---|---|
| v3 | 0.9857 | 7 | yes — buy/sell, then buy/sell in the rally |
| v2 | 0.9782 | 6 | no — breaker re-armed forever, rally missed |

**Activity guarantee under a dropped fill candle.** Flat prices (no trend
trades), with every candle at step 251 removed, so a forced buy decided
at step 250 has no fill candle and is rejected.

| bot | score | fills |
|---|---|---|
| v3 | 0.9976 | 2 (retry buy filled, then sell) |

(v2 counted emitted orders, not fills: the same rejection left it with
zero filled trades — ineligible. v2's forced trade fired at step 240, so
this exact drop pattern does not hit it; the defect is structural, not
seed-specific.)

**Cap bypass.** In v2, three same-step strong-trend entries read settled
weights and filled 40+40+20 = 100% exposure against the 70% cap. v3
counts pending orders in the cap arithmetic (`eff_weight_pct`), so the
third entry is clamped before emission.

## Selection notes

- v3 trades ~1.5 points of pooled synthetic worst-case (0.9394 vs 0.9540
  tuning; fresh-seed worst is a wash, 0.9402 vs 0.9415) and ~1 point of
  pooled median for: recovery capture after breaker events (structurally
  impossible in v2), an activity guarantee that cannot finish unranked,
  a pending-aware exposure cap, 16 steps earlier trend availability, and
  a higher trend-up median (1.068 vs 1.037). In a 6,748-entry field
  graded on one future window, eligibility safety and recovery capture
  dominate a 1-point median difference concentrated in chop regimes
  where every long-only entry clusters near 0.98–0.99.
- v3's dev score (1.014563) is below v2's (1.030609). The dev window is
  the one path where v2's lockouts never fired (its 1.464% worst
  drawdown sat 3.6bp under its 1.5% breaker); it is evidence about that
  path, not about the graded future window.
- Breaker threshold: 1.2% chosen over 1.5% (pooled worst 0.9345 →
  0.9394, trend-up median 1.066 → 1.068) and over 1.0% (worst 0.9423 but
  trend-up median falls to 1.025 — the breaker starts interrupting
  uptrends). With the peak re-anchoring, a tighter breaker no longer
  risks permanent lockout.
- Rejected directions, with evidence: fast-EMA sleeves (breaker whipsaw),
  continuous rebalancing (minimum-trade churn), immediate trend exits
  without hysteresis (dev 0.986, exit churn on one-candle dips),
  trend start at 56 closes (dev 0.967 — the dev sleeve's profitable
  entries begin before step 56), spread-floor entries (dev 0.967).
