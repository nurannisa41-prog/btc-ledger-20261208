# Results — v11 vs v10 vs v9 vs v8 vs baselines (exact integer backtester)

Backtester validated against kit grade-local: momentum baseline score
620892344722 pBTC, final 787967223127, DD 212032 ppm, 440 trades —
identical to the kit's own grading. All numbers below are the shipped
`main.py` run through the exact engine, not a research proxy.

**Kit grade-local (v11, process driver; streams identical to v10):
score 986733900701 pBTC, final 1008311980845, worst drawdown
21400 ppm (2.140%), 15 trades (ETH 8, SOL 3, RAY 4), 0 of 864
decisions rejected, L1 regrade reproduced byte for byte.**
Double-run stdout byte-identical (15685 bytes, sha256 prefix
17b8fbc1897ac954). Dev improves on v9 (959233627561, DD 2.220%):
score +2.75 pts, drawdown −0.08 pts, same 15 trades.

## v11 changes (hygiene + evidence, no mechanics change)

1. **Dead breaker tier collapsed.** v10 shipped
   `DD_BREAK_HI_PCT = 2.0` equal to `DD_BREAK_PCT = 2.0`, so
   `_dd_threshold()` returned 2.0% on both branches and
   `DD_TIER_PEAK` was inert. v11 removes both parameters, the
   branch, and the stale tier comments; the breaker tests
   `DD_BREAK_PCT` (2.0%) directly. Hard gate: decision streams
   byte-identical to v10 on dev (864 decisions, sha256
   5cbeb387fafb6f22f5b712fd959c4c18e39c91115cfe6aaaf0aecd0f65e53ff7),
   TUNE 240 paths (207,360 decisions,
   b96ffd842e8a23d0fc611a0522873c373e0b27ec5b67825e389e199a975be712),
   and HOLD61 240 paths (207,360 decisions,
   09e1cec04f51cbd159c0bf45e6de7346e1060422d625562cde1ef9de063b3da4).
   No trading parameter or guard changed.
2. **Floor wording corrected** (see ship gates + reconciliation
   below). The v10 text's "breached the tuning floor" overclaimed:
   no tuning-worst gate was stated, and the shipped tuning worst
   0.8756 sits below the rejected 1.2%-alone arm's 0.8758.
3. **Evidence folded in:** 61000 same-block outcomes for
   v8/v9/v11, per-fix ablation, the v9 four-artifact closure
   table (4th row a labeled reconstruction), the 249-firing
   audit, and the reachability scan — all re-verified fresh on
   the exact backtester for v11.

## v10 fixes (v9 audit)

1. **Dead step-only breaker branch removed.** v9 shipped a mode-gated
   complete-step breaker evaluation behind `BREAKER_STEP_ONLY = 0`;
   the branch could never execute in the shipped configuration. It is
   deleted outright (parameter, step-start block, per-candle early
   return, stale comments). Control test: decision streams identical
   to v9 on the dev window and all 240 tuning paths.
2. **Entry-quality filter (floor).** Fresh entries now require a
   trailing return of +0.75% (was +0.5%). On tuning this widened the
   worst path (0.8815 -> 0.8851 at +0.75%, 0.8921 at +1.0%) at a small
   tail cost; a post-breaker strong-spread re-entry gate was also
   grid-tested (24/48-step windows) and had exactly zero effect in
   every form — the equity gate and post-crash shield already block
   weak post-breaker entries — so it was not shipped.
3. **Leader lift behind a spread gate (convexity).** The leader tier
   rises 70% -> 80% only when the leader's EMA spread clears 1.4%.
   Tuning worsts: ungated 0.8727, @1.0% 0.8727, @1.2% alone
   0.8758, shipped @1.4% combination 0.8756 — the floor does not
   separate the shipped arm from the rejected 1.2% arm. The real
   discriminators were tuning P (0.087 shipped vs 0.079 @1.2%),
   61000 trend_up (1.0815 vs 1.0578–1.0634), and dev score/DD
   (0.9867 / 2.140%). Full reconciliation below.

## v10 selection: tuning grid, fresh 61000 holdout

Protocol: selection on the 240 tuning paths (3000-series); acceptance
on a NEW untouched 61000-series holdout (seed bases 61000/62000/63000)
against a same-block v9 baseline. The 51000 block is burned for
selection (used in v9) and reported as reference only. Ship gates:
61000 worst >= 0.88 and P(score > 1.05) >= v9's same-block P; shield
min gap >= 72 with 0 violations; 0 snap-ups; dev trades <= 25.

Tuning grid (240 paths; v9: P 0.087, worst 0.8815, trend_up 1.0970):

| arm | dev | trades | P(>1.05) | worst | trend_up |
|---|---|---|---|---|---|
| entry +0.75% | 0.9565 | 13 | 0.079 | 0.8851 | 1.1047 |
| entry +1.0% | 0.9482 | 10 | 0.075 | 0.8921 | 1.1043 |
| post-breaker gate 24/48 | 0.9592 | 15 | 0.087 | 0.8815 | 1.0970 (no effect) |
| leader 80% ungated | 0.9528 | 13 | 0.075 | 0.8727 | 1.0785 |
| leader 80% gate 1.0% | 0.9754 | 20 | 0.079 | 0.8727 | 1.0645 |
| leader 80% gate 1.2% | 0.9862 | 18 | 0.079 | 0.8758 | 1.0956 |
| entry +1.0% + 80%@1.2% | 0.9578 | 9 | 0.083 | 0.8833 | 1.0965 |
| **entry +0.75% + 80%@1.4% (shipped)** | **0.9867** | **15** | **0.087** | **0.8756** | **1.0972** |
| 80%@1.4% alone | 0.9666 | 21 | 0.087 | 0.8758 | 1.0967 |

Fresh 61000 holdout (240 paths), v9 same-block baseline vs shipped v10:

| metric | v9 | v10 |
|---|---|---|
| P(score > 1.05) | 0.079 | **0.083** |
| worst | 0.8856 | 0.8856 |
| median | 0.9679 | 0.9690 |
| trend_up median | 1.0685 | **1.0815** |
| crash_recover median / min | 0.986 / 0.9447 | 0.9743 / 0.9382 |
| whipsaw median / min | 0.9201 / 0.8919 | 0.9284 / 0.8870 |
| gap_crash median / min | 0.9501 / 0.8856 | 0.9524 / 0.8856 |

Per-regime v10 (median, min): trend_up (1.0815, 0.956), trend_down
(0.975, 0.9467), chop (0.9634, 0.9312), crash_recover (0.9743,
0.9382), mixed (1.0066, 0.9551), vol2 (0.9578, 0.9353), vol2_down
(0.9713, 0.9323), gap_crash (0.9524, 0.8856), slow_bleed (0.9663,
0.9304), whipsaw (0.9284, 0.887), pump_dump (0.9734, 0.917),
bootstrap (0.9706, 0.9287). Rejected on 61000: entry +1.0% + 80%@1.2%
(P 0.075 < v9's 0.079); entry-only arms matched v9's P at equal floor
but without the trend_up lift.

Reference (51000, burned block): shipped v10 P 0.062, worst 0.8910,
median 0.9671, trend_up 1.0587 — worst widens +0.86 pts over v9's
0.8824 on the block the entry filter was aimed at; its P is not used
for selection.

Re-anchor evidence on 61000 (corrected labeling, instrumented
trace): 435 total re-anchors = 67 fast + 368 slow (72-step); 186
post-breaker firings (22 fast + 164 slow), min gap exactly 72
steps, 0 shield violations, 0 firings during cooldown; 0 snap-ups
in 435. Dev: 15 trades, DD 2.140% (inside the <= 2.191% margin
target v9 missed at 2.220%). Full audit below.

## Ship gates and floor reconciliation (v11 correction)

Actual ship gates (acceptance on the fresh 61000 holdout):
(1) 61000 worst >= 0.88 — shipped 0.8856; (2) P(score > 1.05) >=
v9's same-block P (0.079, 19/240) — shipped 0.083 (20/240);
(3) shield min gap >= 72, 0 violations — min gap 72, 0 violations;
(4) 0 snap-ups — 0 of 435; (5) dev trades <= 25 — 15. No
tuning-worst gate was stated in the protocol.

Every arm's tuning worst beside its 61000 worst:

| arm | tuning worst | tuning P | 61000 worst | 61000 P | 61000 trend_up | dev / dev DD |
|---|---|---|---|---|---|---|
| v9 (neither) | 0.8815 | 0.087 | 0.8856 | 0.079 (19) | 1.0685 | 0.9592 / 2.220% |
| entry +0.75% alone | 0.8851 | 0.079 | 0.8856 | 0.079 (19) | 1.0753 | 0.9565 / 2.240% |
| entry +1.0% alone | 0.8921 | 0.075 | 0.8843 | 0.079 (19) | 1.0761 | 0.9482 / 2.697% |
| leader 80% ungated | 0.8727 | 0.075 | 0.8856 | 0.083 (20) | 1.0685 | 0.9528 / 2.612% |
| leader 80% @1.0% | 0.8727 | 0.079 | 0.8856 | 0.083 (20) | 1.0599 | 0.9754 / 2.608% |
| leader 80% @1.2% alone | 0.8758 | 0.079 | 0.8856 | 0.083 (20) | 1.0578 | 0.9862 / 2.140% |
| entry+0.75% + 80%@1.2% | 0.8756 | 0.083 | 0.8856 | 0.083 (20) | 1.0634 | 0.9578 / 2.131% |
| entry+1.0% + 80%@1.2% | 0.8833 | 0.083 | 0.8843 | 0.075 (18) ✗ gate 2 | 1.0634 | 0.9578 / 2.209% |
| leader 80% @1.4% alone | 0.8758 | 0.087 | 0.8856 | 0.083 (20) | 1.0766 | 0.9666 / 2.134% |
| **entry+0.75% + 80%@1.4% (shipped)** | **0.8756** | **0.087** | **0.8856** | **0.083 (20)** | **1.0815** | **0.9867 / 2.140%** |

Why the 1.4% arm shipped: on the stated gates it is the only arm
that simultaneously holds 61000 worst 0.8856 >= 0.88, raises 61000
P to 20/240, keeps tuning P at v9's 0.087 (the 1.2% arms drop to
0.079–0.083), lifts 61000 trend_up to 1.0815 (best of all arms),
and posts the best dev score 0.9867 at dev DD 2.140%. Honest
flags: (i) shipped tuning worst 0.8756 is below v9's 0.8815 and
below the rejected @1.2%-alone 0.8758 — "rejected for breaching
the tuning floor" cannot discriminate 0.8758 from 0.8756; the
real discriminators were tuning P, 61000 trend_up, and dev.
(ii) The ungated and @1.0% arms also hold 61000 worst 0.8856 and
P 20/240 — the 61000 floor does not separate the leader gates
(the block-worst gap_crash path is gate-insensitive); tuning
worst (0.8727 vs 0.8756), trend_up, and dev DD (2.61% vs 2.14%)
do. (iii) All leader-lift arms trade ~0.6 pt of tuning worst
(one whipsaw path) for tail/trend gains; the 61000 worst is
0.8856 for every arm except the +1.0% entry arms (0.8843). The
ship decision is supported on trend_up + dev + tuning-P grounds,
not on floor grounds.

## 61000 same-block outcomes: v8 / v9 / v11

Fresh same-block runs on HOLD61 (240 paths); v8 had never been
run on 61000 before this evidence. v11 streams = v10 streams.

| metric (61000) | v8 | v9 | v11 | v11 − v8 | v11 − v9 |
|---|---|---|---|---|---|
| score mean | 0.9746 | 0.9764 | **0.9773** | +0.0027 | +0.0009 |
| score median | 0.9674 | 0.9679 | **0.9690** | +0.0016 | +0.0011 |
| score worst | 0.8818 | 0.8856 | **0.8856** | +0.0038 | 0.0000 |
| P(score > 1.05) | 0.0792 (19/240) | 0.0792 (19/240) | **0.0833 (20/240)** | +1 path | +1 path |
| trend_up median | 1.0685 | 1.0685 | **1.0815** | +0.0130 | +0.0130 |
| DD worst | 6.270% | 5.967% | **5.967%** | −0.303 pt | 0.000 |
| DD median | 2.671% | 2.624% | **2.607%** | −0.064 pt | −0.017 pt |
| DD mean | 2.868% | 2.759% | **2.668%** | −0.200 pt | −0.091 pt |
| mean trades/path | 13.65 | 12.96 | **11.88** | −1.77 | −1.08 |
| dev score / DD / trades | 0.9667 / 2.291% / 22 | 0.9592 / 2.220% / 15 | **0.9867 / 2.140% / 15** | +0.0200 / −0.151 pt / −7 | +0.0275 / −0.080 pt / 0 |

| regime | v8 med/min | v9 med/min | v11 med/min | v11 DD med/worst |
|---|---|---|---|---|
| trend_up | 1.0685/0.9507 | 1.0685/0.9615 | **1.0815**/0.9560 | 2.206%/3.898% |
| trend_down | 0.9718/0.9356 | 0.9718/0.9356 | **0.9750/0.9467** | 1.488%/3.295% |
| chop | 0.9553/0.9212 | 0.9567/0.9225 | **0.9634/0.9312** | 2.477%/3.765% |
| crash_recover | 0.9772/0.9261 | **0.9860/0.9447** | 0.9743/0.9382 | 2.458%/4.226% |
| mixed | 1.0030/0.9398 | 1.0002/0.9501 | **1.0066/0.9551** | 2.778%/4.267% |
| vol2 | 0.9592/0.9161 | 0.9590/0.9161 | 0.9578/**0.9353** | 2.972%/4.134% |
| vol2_down | 0.9691/0.9404 | 0.9687/0.9404 | **0.9713**/0.9323 | 1.928%/3.446% |
| gap_crash | 0.9501/0.8856 | 0.9501/0.8856 | **0.9524**/0.8856 | 3.436%/5.967% |
| slow_bleed | 0.9697/0.9259 | 0.9669/0.9259 | 0.9663/0.9304 | 2.311%/3.543% |
| whipsaw | 0.9141/0.8818 | 0.9201/0.8919 | **0.9284**/0.8870 | 3.797%/5.820% |
| pump_dump | 0.9636/0.9068 | 0.9616/0.9093 | **0.9734/0.9170** | 3.056%/4.247% |
| bootstrap | 0.9667/0.9246 | 0.9701/0.9287 | **0.9706**/0.9287 | 3.023%/4.513% |

Read: v11 ≥ v8 on every block aggregate; regime medians ≥ v8 in
9/12 (exceptions crash_recover −0.0029 vs v8 / −0.0117 vs v9,
vol2 −0.0014, slow_bleed −0.0034); mins ≥ v8 in 10/12. The tail
margin is one path in 240 — directional, low statistical power.

## Per-fix ablation (same blocks)

| arm | dev score | dev DD | dev trades | 61000 worst | 61000 P | 61000 median | 61000 mean | 61000 trend_up |
|---|---|---|---|---|---|---|---|---|
| neither (v9) | 0.9592 | 2.220% | 15 | 0.8856 | 19/240 | 0.9679 | 0.9764 | 1.0685 |
| entry +0.75% alone | 0.9565 | 2.240% | 13 | 0.8856 | 19/240 | 0.9681 | 0.9761 | 1.0753 |
| leader 80%@1.4% alone | 0.9666 | 2.134% | 21 | 0.8856 | 20/240 | 0.9685 | 0.9775 | 1.0766 |
| **both (shipped)** | **0.9867** | **2.140%** | **15** | 0.8856 | 20/240 | **0.9690** | 0.9773 | **1.0815** |

Attribution: the leader gate alone carries the 61000 tail gain
(P 19→20, trend_up +0.0081) at +6 dev trades. The entry filter
alone adds nothing on 61000 P; its effects are tuning worst
+0.0036 and trend_up +0.0068. The combination is super-additive
only on dev (+0.0201 over leader-alone, trades back to 15) and
trend_up (+0.0049). Overfitting read: two thresholds selected
from a 16-arm grid on 240 tuning paths; the 61000 margins over v9
(+1 tail path, +0.0130 trend_up) are directionally consistent
across tuning and 61000 but within single-path noise on the tail.

## v9 four-artifact closure table

The v9 verdict's artifact list was not recovered from records
(v9: 8.2 FAIL, 4 artifacts; v10 documented 3 fixes). Rows 1–3
map the documented v10 fixes 1-to-1; row 4 is a labeled
reconstruction from v9's recorded open items, not a recovered
quote, and must be replaced if the v9 verdict text is recovered.

| # | v9 artifact | v10/v11 fix | evidence |
|---|---|---|---|
| 1 | Dead step-only breaker branch shipped disabled (`BREAKER_STEP_ONLY = 0`) | Branch deleted outright; v11 also collapses the equal-width breaker tier | Decision streams identical to v9 on dev + 240 tuning paths (v10 fix 1); v11 streams identical to v10 on dev/TUNE/HOLD61 (hashes above). No `BREAKER_STEP_ONLY`/`DD_BREAK_HI_PCT`/`DD_TIER_PEAK` symbol remains. |
| 2 | Dev DD margin miss: v9 dev DD 2.220% vs pre-registered ≤2.191% target | Entry filter +0.75% + gated leader lift | Dev DD **2.140%** ≤ 2.191%. Ablation: leader-alone 2.134%, both 2.140%, entry-alone 2.240% (the gate closes it, not the filter). |
| 3 | No convexity/tail lift: v9 = v8 on tail (51000 P 0.075 both) | Leader 70%→80% behind 1.4% gate | 61000: P 19→20/240, trend_up 1.0685→1.0815 vs v9; tuning P held 0.087. |
| 4 | **[RECONSTRUCTION]** Weak post-breaker / fresh-entry quality (inferred from v10's grid-tested post-breaker re-entry gate) | Entry bar +0.75% shipped; post-breaker gate (24/48-step) grid-tested with zero effect in every form, not shipped | Post-breaker arms ≡ reference exactly (equity gate + shield already block weak entries). 61000 crash_recover 0.9743/0.9382 vs v9 0.9860/0.9447 — **not improved**; closure is by proof-of-redundancy, not improvement. |

## The 249 non-breaker re-anchor firings

One fast re-anchor site and one slow (≥72 flat steps) site exist.
Fast guards (all conjunctive): equity < eq_ema (snap-up
impossible by construction), outside breaker cooldown, ≥4 flat
steps, recorded exit_dd < 0.5%, and no ≥1.0% breaker within 72
steps (shield). Instrumented trace of the shipped bot on all 240
HOLD61 paths:

| class | fast (4-step) | slow (72-step) | total |
|---|---|---|---|
| post-breaker (breaker_dd ≥ 1.0%) | 22 | 164 | **186** |
| non-breaker (breaker_dd < 1.0%) | 45 | 204 | **249** |
| total | 67 | 368 | **435** |

All 249 non-breaker firings occur on paths where no breaker had
ever fired (the "prior breaker with DD < 1.0%" class is 0).
Snap-ups 0/435; shield-window firings 0/186 (minimum gap exactly
72); cooldown firings 0; fast exit_dd range 0.0600–0.4981% (all
< 0.5% guard). Artifact 5 was a labeling error ("fast firings"
included the 72-step path), not a mechanics defect.

## Reachability scan

AST scan: every module constant referenced, every function
called, no constant-condition branches. The v10 scan found one
behaviorally dead parameter — `DD_BREAK_HI_PCT = 2.0` equal to
`DD_BREAK_PCT`, making the tier branch inert — which v11 removes.
Line coverage over dev + TUNE + HOLD61 (481 paths) left only
import-time lines, the stdin/stdout loop (exercised by kit
grade-local), malformed-input guards, and stale-feed defensive
fallbacks unexecuted, each with a stated triggering condition;
none is provably unreachable.

## v9 fixes (v8 audit)

1. **Cushion-erasure guard.** Both equity re-anchors (72-step and
   fast) now require equity < eq_ema. v8's unguarded fast re-anchor
   snapped eq_ema up to equity after profitable exits (exit_dd
   0.0%), erasing the gate's profit cushion so the next trade's fee
   flipped `gated()`. New cushion-preservation regression: profitable
   exit + 80 flat steps + a 0.3% fee nick leaves the gate open.
2. **Dead sweep removed.** v8's complete-step breaker sweep could
   never fire (the per-candle check already evaluated the same
   closing equity; after peak re-anchor the sweep reads 0.0%
   drawdown). It is replaced by an explicit step-only breaker mode,
   grid-priced against the per-candle check and rejected (below).
3. **Churn bound.** Fast re-anchor exit-drawdown bound 0.8% -> 0.5%:
   dev trades 22 -> 15 at equal tuning tail.
4. Hygiene: stray `pass`, truncated docstring sentence, and the
   mislabeled version header fixed; grade-local line and sha256
   restored to this file.

## Verification

`verify_v11.py` (mirrors `verify_v10.py`, plus a dead-tier
regression asserting no `DD_BREAK_HI_PCT`/`DD_TIER_PEAK`/
`_dd_threshold` remains and the single 2.0% breaker width fires
regardless of peak): determinism byte-identical; lockout,
no-cushion lockout, shield-integrity, fast re-anchor,
cushion-preservation, activity, dust, stale-best, full-close gap,
leader-race, stale-leader, hysteresis regressions PASS; lockstep
parity PASS on dev + 6 regimes. Stream identity vs v10 PASS on
dev/TUNE/HOLD61 (hashes in the v11 changes section). Kit check
and transcript bundle recorded with the re-audit packet.
