# Results — v6 vs v5 vs v4 vs v3 vs v2 vs v1 vs baselines (exact integer backtester)

Backtester validated against kit grade-local: momentum baseline score
620892344722 pBTC, final 787967223127, DD 212032 ppm, 440 trades — identical
to the kit's own grading. All numbers below are the shipped `main.py` run
through the exact engine, not a research proxy. Kit grade-local (process
driver) on the shipped v6 bot: score 971711091606 pBTC, final 990865426289,
worst drawdown 19330 ppm, 11 trades, 0 of 864 decisions rejected, L1
regrade reproduced byte for byte — identical to the backtester's
dev-window line. (v5 grade-local: 972157185546, final 991088233361,
19101 ppm, 12 trades.)

## v6 selection: tuning vs untouched holdout (honest protocol)

v5's grid selected parameters by maximizing P(score > 1.05) over all 480
synthetic paths while filtering on the same "fresh" block it reported —
holdout contamination that biased its 0.087 / 0.9087 upward. v6 selects
on the 240 tuning paths only (maximize P(>1.05) + trend_up median) and
accepts on a separate untouched 240-path holdout (new seed bases, never
used in any selection; acceptance: worst ≥ 0.88). The v5 "fresh" block
is reported as a secondary holdout. Suites: 5 synthetic regimes + 6 harsh
kinds + bootstrap of dev returns, 20 paths each per block.

| variant | dev | fold worst | tune P(>1.05) | tune trend_up | tune worst | holdout P(>1.05) | holdout trend_up | holdout worst | holdout median |
|---|---|---|---|---|---|---|---|---|---|
| v5 (honest re-measure) | 0.9722 | 0.9905 | 0.079 | 1.1016 | 0.8896 | 0.075 | 1.1062 | 0.9030 | 0.9709 |
| v6 Fix1 only (accounting) | 0.9749 | 0.9769 | 0.075 | 1.0952 | 0.8822 | 0.083 | 1.1058 | 0.9030 | 0.9703 |
| v6 Fix1 + early re-anchor | 1.0142 | 0.9769 | 0.071 | 1.0997 | 0.8339 | 0.087 | 1.1089 | **0.8349 ✗** | 0.9680 |
| v6 Fix1 + leader 70% | 0.9717 | 0.9695 | 0.083 | 1.1021 | 0.8856 | 0.071 | 1.1050 | 0.8920 | 0.9645 |
| v6 Fix1 + leader 70% + early re-anchor | 0.9601 | 0.9695 | 0.087 | 1.1023 | 0.8375 | 0.087 | 1.1093 | **0.8322 ✗** | 0.9630 |
| v6 Fix1 + leader 70% + tightened re-anchor | 0.9515 | 0.9695 | 0.083 | 1.1026 | 0.8348 | 0.075 | 1.1093 | **0.8223 ✗** | 0.9633 |
| **v6 shipped: Fix1 + leader 70% @ spread ≥0.8%** | **0.9717** | **0.9711** | **0.087** | **1.0993** | **0.8792** | **0.087** | **1.1005** | **0.8950** | **0.9664** |

Findings:

- **Fix1 (accounting) is free.** pct=100 full closes, complete-step
  peak/gate accounting, and stale-pending deferral change no parameter;
  holdout worst identical to v5 (0.9030), holdout P slightly better
  (0.083 vs 0.075). A lockstep parity test (bot internal btc/qty vs the
  exact engine after every step) passes on dev and synthetic paths; v5
  desynced on dev itself from step 278 (a partial sell sized on equity
  that excluded a same-step fill).
- **The trend-verified early re-anchor fails in every form.** It lifts
  dev (1.0142) and holdout P, but holdout worst breaches the 0.88 floor
  (0.835; tightened 0.822) and crash_recover median *falls* (0.978 vs
  0.984): stabilization proofs fire inside ongoing crashes. Rejected;
  the blind 72-step timer stays.
- **Leader concentration needs the 2× spread qualifier.** Unqualified
  70% churns (25 dev trades, breaker tripped, dev DD 4.0%) and its
  tuning gain does not replicate (holdout P 0.071). Requiring spread ≥
  0.8% (2× the strong threshold) for the 70% size: tuning P 0.087,
  holdout P 0.087 — both above v5's honest 0.079/0.075 — holdout worst
  0.895, crash_recover 0.9841. Shipped.
- **Dev-trade audit (why v5 scored 0.9722 in a +7.8% alt-up window):**
  the move concentrated in the last ~40 steps. Gate census over 864
  asset-steps: trend_off 393, equity-gated 254, trail < +0.5% 97,
  cold-start 72, eligible 43. The bot entered at step 262/288 (ETH 50% +
  SOL 45%) and captured only the tail. The equity gate is the binding
  friction on this path — and the synthetic suites price its patience
  higher (see re-anchor rejection above).

v6 holdout per-regime medians: trend_up 1.1005, mixed 1.0062,
crash_recover 0.9841, trend_down 0.9701, vol2_down 0.9714, bootstrap
0.9663, slow_bleed 0.9639, vol2 0.9630, pump_dump 0.9626, chop 0.9569,
gap_crash 0.9421, whipsaw 0.9303.

Verification (all PASS): determinism byte-identical (15648 bytes);
lockout, activity, dust, stale-best regressions; lockstep parity on dev
+ trend_up/chop/crash_recover/gap_crash/whipsaw/pump_dump; full-close
upward-gap regression (pct=100 liquidates exactly, zero dust); kit
grade-local 0/864 rejected, L1 byte-identical.

## Full dev window (288 steps)

| strategy | final BTC | worst DD | score | trades |
|---|---|---|---|---|
| **v6 (shipped)** | 0.990865 | 1.933% | **0.971711** | 11 |
| v5 (superseded) | 0.991088 | 1.910% | 0.972157 | 12 |
| v4 (superseded) | 0.987341 | 1.369% | 0.973828 | 14 |
| v3 (superseded) | 1.029720 | 1.472% | 1.014563 | 9 |
| v2 (superseded) | 1.045920 | 1.464% | 1.030609 | 15 |
| v1 (dip-only) | 0.998724 | 0.205% | 0.996673 | 8 |
| hold (ineligible: no trade) | 1.000000 | 0.000% | 1.000000 | 0 |
| momentum baseline | 0.787967 | 21.203% | 0.620892 | 440 |
| buy&hold 95% | 1.078414 | 2.377% | 1.052783 | 3 |

v5 double-run stdout byte-identical (15653 bytes, sha256 e26e2d21dc996671…).
Earlier ablations (v4 write-up): v3's dev score was flattered by rounding
dust that defeated its equity re-anchor, and v2's by a breaker lockout that
never fired on dev (worst DD 1.464% vs its 1.5% threshold). Dev is one path;
v5 was selected on the suites below.

## v5 grid (selection evidence)

Metric: maximize P(score > 1.05) over 480 synthetic paths (240 tuning +
240 fresh seeds) + trend_up median, subject to fresh-seed worst ≥ 0.88.
Key rows (full grid run in-process through the exact engine):

| variant | dev | P(>1.05) | trend_up med | fresh worst | verdict |
|---|---|---|---|---|---|
| v4 base (cap70, DD1.2, ra72, mc48) | 0.9738 | 0.048 | 1.067 | 0.9258 | baseline |
| cap90/strong50 only | 0.9743 | 0.065 | 1.048 | 0.9053 | breaker-bound |
| cap90 DD1.8 ra24 | 0.9787 | 0.069 | 1.081 | 0.8345 | floor breach |
| cap90 DD1.8 ra72 | 0.9865 | 0.067 | 1.081 | 0.9140 | ok |
| cap90 DD1.8 ra48 | 1.0194 | 0.065 | 1.081 | 0.8839 | floor-thin |
| cap90 DD1.8 ra72 + recovery bypass | 0.9156 | 0.075 | 1.091 | 0.8235 | floor breach |
| cap90 DD1.8 mc32 | 0.9865 | 0.075 | 1.085 | 0.9150 | ok |
| cap90 DD1.8 mc32 + breaker-on-close | 0.9865 | 0.079 | 1.080 | 0.9062 | ok |
| cap90 DD2.0 mc24 + breaker-on-close | 0.9793 | 0.079 | 1.097 | 0.9050 | ok |
| **cap95 DD2.0 mc24 + breaker-on-close (v5)** | **0.9722** | **0.087** | **1.098** | **0.9087** | **selected** |
| v5 + re-anchor 48 | 0.9321 | 0.077 | 1.099 | 0.8693 | floor breach |
| v5 + 1-candle strong confirm | 0.9793 | 0.075 | 1.089 | 0.8959 | no gain |

Findings: the cap lever only works once the breaker widens; fast equity
re-anchors (16/24/48) and the recovery bypass all breach the floor —
re-entering hours after a stop walks back into ongoing crashes; cold
start at 24 closes is safe with bias-corrected EMAs; 1-candle strong
confirmation adds nothing.

## Walk-forward folds (72 steps each, fresh 1 BTC, cold start)

Cold start = no indicator warmup, matching live conditions.

| fold | v5 score | v4 score |
|---|---|---|
| 1 (steps 0-71) | 0.9958 | 0.9933 |
| 2 (steps 72-143) | 0.9937 | 0.9958 |
| 3 (steps 144-215) | 0.9905 | 1.0000 |
| 4 (steps 216-287) | 1.0184 | 0.9817 |
| **worst** | **0.9905** | 0.9816 |

## Synthetic suites (240 tuning seeds, per-regime min / median)

| regime | v5 min | v5 median | v4 median |
|---|---|---|---|
| trend_up | 0.9799 | **1.1016** | 1.067 |
| trend_down | 0.9245 | 0.9798 | — |
| chop | 0.9085 | 0.9536 | — |
| crash_recover | 0.9456 | 0.9850 | — |
| mixed | 0.9373 | 0.9865 | — |
| vol2 | 0.9096 | 0.9626 | — |
| vol2_down | 0.9497 | 0.9660 | — |
| gap_crash | 0.9216 | 0.9447 | — |
| slow_bleed | 0.9456 | 0.9677 | — |
| whipsaw | 0.8896 | 0.9302 | — |
| pump_dump | 0.9239 | 0.9575 | — |
| bootstrap | 0.9396 | 0.9770 | — |
| **pooled (240)** | **0.8896** | **0.9674** | 0.9786 |

Fresh seeds (240, disjoint): worst **0.9087**, median 0.9712 (v4: worst
0.9258, median 0.9790). P(score > 1.05) across all 480 paths: v5 **0.087**
vs v4 0.048. Trend_up median (tuning+fresh): v5 **1.098** vs v4 1.067.
Crash-recover median: v5 0.985 vs v4 0.990.

## Regression tests (all pass on shipped v5)

- **Determinism:** double-run stdout byte-identical (15653 bytes).
- **Lockout recovery** (−2.5% dip at step 100, +8% rally from 120): v5
  re-enters after cooldown, 8 fills, score 1.0078 (v2 never re-entered).
- **Activity guarantee** (all step-251 candles dropped so the forced buy
  is rejected): retries and ends with 2 fills, score 0.9976.
- **Dust:** after any exit, quantity is exactly 0; re-entry works.
- **Stale-best:** leading asset's candles stop at step 250 → force fills
  on a live asset (SOL), score 0.9976.
- **Kit grade-local:** 0 of 864 decisions rejected; L1 regrade byte-identical.

## The honest trade

v5 pays ~1 point of pooled median (0.967–0.971 vs v4's 0.979) and 1.7
points of fresh-seed worst case (0.909 vs 0.926) for a near-doubling of
the right tail that a Top-50-of-6,800 payout rewards: P(>1.05) 0.087 vs
0.048, trend_up median 1.098 vs 1.067, worst fold 0.991 vs 0.982. In
down/chop windows both versions finish unplaced; v5's edge is confined
to trend and early-dump-then-rally windows, which is where the paid
ranks live. The graded window is a future, unseen 288 steps.
