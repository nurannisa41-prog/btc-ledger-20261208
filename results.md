# Results — v2 vs v1 vs baselines (exact integer backtester)

Backtester validated against kit grade-local: momentum baseline score
620892344722 pBTC, final 787967223127, DD 212032 ppm, 440 trades — identical
to the kit's own grading. All v2 numbers below are the shipped `main.py`
run through the exact engine (subprocess decisions replayed), not a
research proxy.

## Full dev window (288 steps)

| strategy | final BTC | worst DD | score | trades |
|---|---|---|---|---|
| **v2 (shipped)** | 1.045920 | 1.464% | **1.030609** | 15 |
| v1 (dip-only) | 0.998724 | 0.205% | 0.996673 | 8 |
| hold (ineligible: no trade) | 1.000000 | 0.000% | 1.000000 | 0 |
| momentum baseline | 0.787967 | 21.203% | 0.620892 | 440 |
| buy&hold 95% | 1.078414 | 2.377% | 1.052783 | 3 |

v2 score in pBTC: 1030608765271 (final 1045920103854, DD 14639 ppm, 15
trades). Double-run stdout byte-identical (15687 bytes, sha256
26f3499380c64f9b…).

## Walk-forward folds (72 steps each, fresh 1 BTC, indicator warmup)

| fold | v2 score | v1 score | momentum | buy&hold |
|---|---|---|---|---|
| 1 (steps 0-71) | 0.9992 | 0.9959 | 0.8780 | 0.9737 |
| 2 (steps 72-143) | 0.9824 | 0.9994 | 0.8668 | 0.9857 |
| 3 (steps 144-215) | 0.9839 | 0.9983 | 0.8669 | 0.9610 |
| 4 (steps 216-287) | 1.0246 | 1.0000 | 0.9351 | 1.0705 |

Worst fold: v2 0.9824, v1 0.9959.

## Synthetic regime stress (20 seeds/regime; score min/median)

Tuning seeds (3000/4000/5000 series):

| regime | v2 min | v2 median | v1 min | v1 median |
|---|---|---|---|---|
| trend_up | 0.964 | 1.037 | 0.990 | 0.992 |
| trend_down | 0.979 | 0.994 | 0.989 | 0.995 |
| chop | 0.967 | 0.985 | 0.972 | 0.985 |
| crash_recover | 0.967 | 0.982 | 0.976 | 0.987 |
| mixed | 0.954 | 0.984 | 0.978 | 0.989 |
| vol2 | 0.973 | 0.990 | 0.969 | 0.988 |
| vol2_down | 0.969 | 0.991 | 0.980 | 0.990 |
| gap_crash | 0.955 | 0.983 | 0.979 | 0.992 |
| slow_bleed | 0.977 | 0.992 | 0.986 | 0.995 |
| whipsaw | 0.958 | 0.981 | 0.963 | 0.976 |
| pump_dump | 0.997 | 1.024 | 0.963 | 0.983 |
| block-bootstrap | 0.969 | 0.986 | 0.980 | 0.992 |
| **pooled (240 runs)** | **0.9540** | **0.9892** | **0.9630** | **0.9901** |

Fresh seeds (7000/8000/9000 series, never used for selection):

| | v2 | v1 |
|---|---|---|
| pooled worst | 0.9415 | 0.9561 |
| pooled median | 0.9885 | 0.9885 |
| trend_up median | 1.041 | 0.993 |
| pump_dump median | 1.016 | 0.983 |
| gap_crash min/median | 0.942 / 0.980 | 0.978 / 0.988 |

Zero-trade runs: 0 (activity guarantee). Per-line compute is trivial
(incremental EMAs, 288-step histories).

## Selection notes

- Target bar was synth worst ≥0.95, pooled median ≥1.00, dev ≥1.02.
  v2 meets worst (0.9540 tuning) and dev (1.0306). Pooled median ≥1.00
  proved unattainable for any long-only bot on this suite: 7 of 12 regimes
  are down/chop random walks where the long-only ceiling is ≈0.99 (cash
  minus the forced trade), capping the pooled median near 0.99 regardless
  of strategy. v1's median (0.9901) and v2's (0.9892) both sit at that cap.
- v2 was chosen over v1 on expected rank in a 6,748-entry field: +0.034
  dev score and +0.04–0.05 median in up regimes cross the buy-and-hold
  cluster in alt-up windows, while the worst-case give-up (−0.009 tuning,
  −0.015 fresh, concentrated in gap-crash) still leaves v2 far above
  momentum-style entries in crash windows.
- Rejected directions, with evidence: fast-EMA sleeves (breaker whipsaw,
  median ≈0.955); equal-split and vol-target rebalancing (20%-minimum
  churn); ungated/shallow mean reversion (fees eat the edge on random
  walks, median 0.978); rotation (median 0.959); bigger v1 dips
  (worst 0.917–0.955, median 0.980).
