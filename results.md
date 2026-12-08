# Results — v9 vs v8 vs baselines (exact integer backtester)

Backtester validated against kit grade-local: momentum baseline score
620892344722 pBTC, final 787967223127, DD 212032 ppm, 440 trades —
identical to the kit's own grading. All numbers below are the shipped
`main.py` run through the exact engine, not a research proxy.

**Kit grade-local (v9, process driver): score 959233627561 pBTC,
final 981015270809, worst drawdown 22203 ppm (2.220%), 15 trades
(ETH 8, SOL 2, RAY 5), 0 of 864 decisions rejected, L1 regrade
reproduced byte for byte.** v9 double-run stdout byte-identical
(15687 bytes, sha256
f066c7d84d390e640e33d398795c07a492775dc26a570677cf61e13e9fb0fd69).
v8's 1/864 rejected decision was a buy emitted on the final candle
(step 287) with no next open to fill at (`after_end`); v9's dev run
emits no step-287 order and rejects 0.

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

## v9 selection: tuning grid, fresh 51000 holdout

Protocol: selection on the 240 tuning paths; acceptance on a NEW
untouched 51000-series holdout (seed bases 51000/52000/53000) against
v8 re-run on the same block. The 41000-block anchors (P >= 0.087,
trend_up >= 1.09) are not met on 51000 by any candidate including v8
itself (0.075 / 1.0750) — the block is harder; v9 is judged
same-block against v8.

Tuning grid (240 paths):

| variant | dev | dev trades | tune P(>1.05) | tune worst | tune trend_up | verdict |
|---|---|---|---|---|---|---|
| v8 (reference) | 0.9667 | 22 | 0.087 | 0.8815 | 1.0970 | baseline |
| v9 Fix1 only | 0.9667 | 22 | 0.087 | 0.8815 | 1.0970 | zero-cost |
| v9 step-only breaker | 0.9667 | 22 | 0.075 | 0.8815 | 1.0970 | rejected: tail cost |
| v9 MIN_FLAT 8 / 12 | 0.9743 / 0.9748 | 22 / 21 | 0.083 / 0.087 | 0.8670 / 0.8664 | 1.0917 / 1.0981 | rejected: floor breach |
| **v9 shipped: Fix1 + exit-DD 0.5%** | **0.9592** | **15** | **0.087** | **0.8815** | **1.0970** | **shipped** |
| v9 tier 2.5% / 3.0% | 0.9667 | 22 | 0.079 / 0.075 | 0.8815 | 1.1027 | rejected: tail cost |
| v9 warmup 16/12 | 0.9676 | 22 | 0.087 | 0.8865 | 1.0924 | rejected on holdout |

51000 holdout (240 paths, untouched):

| variant | P(>1.05) | worst | median | trend_up |
|---|---|---|---|---|
| v8 (same-block baseline) | 0.075 | 0.8824 | 0.9659 | 1.0750 |
| **v9 shipped** | **0.075** | **0.8824** | **0.9663** | **1.0750** |
| v9 warmup 16/12 | 0.071 | 0.8881 | 0.9631 | 1.0808 |
| v9 exit-DD 0.5% + warmup | 0.071 | 0.8881 | 0.9657 | 1.0808 |

v9 per-regime median / min (51000): trend_up 1.0750/0.9821,
trend_down 0.9743/0.9575, chop 0.9554/0.9163, crash_recover
0.9682/0.9245, mixed 0.9975/0.9547, vol2 0.9603/0.9183,
vol2_down 0.9663/0.9325, gap_crash 0.9406/0.8824,
slow_bleed 0.9605/0.9344, whipsaw 0.9198/0.8947,
pump_dump 0.9889/0.8968, bootstrap 0.9653/0.9230.
v8 same-block: trend_up 1.0750/0.9531, trend_down 0.9711/0.9561,
chop 0.9572/0.9109, crash_recover 0.9680/0.9245, mixed
0.9975/0.9547, vol2 0.9557/0.9183, vol2_down 0.9649/0.8971,
gap_crash 0.9371/0.8824, slow_bleed 0.9535/0.9325,
whipsaw 0.9204/0.8947, pump_dump 0.9980/0.8968,
bootstrap 0.9654/0.9230.

v9 walk-forward folds (72 steps, cold start): 0.989 / 0.970 /
0.991 / 1.022. Dev: final 0.981015, DD 2.220%, score 0.959234,
15 trades. Dev DD improved vs v8's 2.291% by 0.071pt; the
pre-registered margin target (<= 2.191%) is missed by 0.029pt.

## Peer pre-registered gates: evidence

1. **Same-block baseline:** v8 re-run on 51000 above (P 0.075,
   worst 0.8824, trend_up 1.0750, median 0.9659, crash_recover
   0.9680/0.9245; full regime table above).
2. **Fast re-anchor after profitable exits:** 449 fast firings
   across dev + 51000 block; snap-up firings (equity >= eq_ema at
   firing) **0**; firings within 72 steps after a profitable exit
   **0**.
3. **Sweep closure:** `main_v8.py` lines 479-487 (unconditional
   step-start sweep) replaced in `main_v9.py` lines 491-510 by the
   mode-gated complete-step evaluation (`BREAKER_STEP_ONLY`, shipped
   0 after grid rejection); per-candle check honors the mode.
   Lockout trace on 51000 (crash_recover path 11): breaker step
   191, flat_until 207 (re-arm exactly +16), peak re-anchor 208,
   first buy fill 209 (18 steps after breaker, within 32).
4. **Zero-cost control:** v9-Fix1 decision streams are byte-identical
   to v8's on dev and on 477/480 tuning+holdout paths; the 3
   differing paths are exactly where v8's unguarded re-anchor
   snapped eq_ema up. Guard present-but-untriggered reproduces v8
   numbers exactly (tuning 0.087/0.8815/1.0970 both).
5. **Dev/median bounds:** dev trades 15 (<= 25); dev DD 2.220% vs
   v8 2.291% (margin target <= 2.191% missed by 0.029pt, reported);
   holdout median 0.9663 vs v8 0.9659 same-block (within 0.01;
   vs v8's 41000 median 0.9676 also within 0.01).

Verification: determinism byte-identical, lockout (incl. no-cushion
re-entry step 122), shield integrity, fee-nick fast re-anchor,
cushion preservation (new), activity, dust, stale-best, full-close
gap, leader race/stale/hysteresis, lockstep parity dev + 6 regimes
— all PASS (`verify_v9.py`).

---
# Results — v8 vs v6-repaired vs baselines (exact integer backtester)

Backtester validated against kit grade-local: momentum baseline score
620892344722 pBTC, final 787967223127, DD 212032 ppm, 440 trades —
identical to the kit's own grading. All numbers below are the shipped
`main.py` run through the exact engine, not a research proxy.

## v7 is void: two state-machine regressions

An independent audit of v7 found two critical defects, both verified
empirically before repair:

1. **Permanent breaker lockout.** v7's complete-step breaker sweep ran
   before the post-cooldown peak re-anchor and re-fired on the stale
   peak every step after cooldown expiry, pushing the cooldown forward
   forever. On a scripted crash-and-recover path v7 produced zero
   post-recovery buys and its `flat_until` was still advancing at step
   296. Every v7 worst-path number was lockout-flattered (the bot sat
   in BTC through crashes it should have re-entered after), so the
   entire v7 grid is void.
2. **Fast re-anchor shield collapse.** The fast equity re-anchor
   tested drawdown against the already re-anchored peak, reading 0.0%
   one step after a peak re-anchor and collapsing the 72-step
   post-crash equity shield to ~17 steps.

## v8 repairs

- Peak re-anchor runs before the breaker sweep, so the sweep tests
  drawdown against the fresh peak and cannot re-arm on a stale peak;
  the sweep still catches breaches the per-candle check missed.
- Each exit's drawdown from peak is recorded at exit time. The fast
  re-anchor fires only for exits recorded under 0.8% drawdown, after
  >= 4 flat steps, and never within 72 steps of a breaker event whose
  realized drawdown reached 1.0%.
- New regressions: no-cushion lockout (breaker at >= 2% DD, recovery,
  re-entry required), shield integrity (fast re-anchor blocked
  post-breaker; 72-step re-anchor still fires), fee-nick fast
  re-anchor. All pass, with the full v7 suite (determinism
  byte-identical, lockstep parity on dev + 6 synthetic regimes,
  activity, dust, stale-best, full-close gap, leader race/stale/
  hysteresis).

## v8 selection: tuning vs brand-new untouched holdout

Protocol: selection on the 240 tuning paths only (maximize P(>1.05) +
trend_up median); acceptance on a brand-new untouched 240-path holdout
(seed bases 41000/42000/43000): worst >= 0.88, P(>1.05) >= repaired
baseline on tuning and holding on the holdout, trend_up >= 1.09 on
the holdout. The baseline is v6's parameters on the repaired state
machine (leader hardening kept; fast re-anchor off, no solo tier).

| variant | dev | fold worst | tune P(>1.05) | tune trend_up | tune worst | holdout P(>1.05) | holdout trend_up | holdout worst | holdout median |
|---|---|---|---|---|---|---|---|---|---|
| v6-repaired baseline | 0.9717 | 0.9702 | 0.083 | 1.0923 | 0.8815 | 0.079 | 1.0882 | 0.8832 | 0.9683 |
| **v8 shipped: + repaired fast re-anchor** | **0.9667** | **0.9702** | **0.087** | **1.0970** | **0.8815** | **0.087** | **1.0945** | **0.8892** | **0.9676** |
| v8 + solo85 | 0.9667 | 0.969 | 0.087 | 1.0970 | 0.8760 | 0.087 | 1.0928 | 0.8765 | 0.9673 |
| v8 + solo85 + brake8 | 0.9667 | 0.969 | 0.083 | 1.0970 | 0.8760 | — | — | — | — |
| v8 + solo85 + brake12 | 0.9667 | 0.969 | 0.083 | 1.0970 | 0.8760 | — | — | — | — |
| v8 + brake8 (no solo) | 0.9667 | 0.9702 | 0.083 | 1.0970 | 0.8815 | — | — | — | — |

Findings:

- **The repaired fast re-anchor is a clean tail lever.** Tuning
  P(>1.05) 0.083 -> 0.087 and holdout P 0.079 -> 0.087 at an
  unchanged tuning worst (0.8815) and an improved holdout worst
  (0.8832 -> 0.8892). The shield-integrity guard means this comes
  only from fee-nick/trend exits, never from post-crash flats.
- **Solo85 is pruned.** Unconfounded, it lifts neither P(>1.05) nor
  trend_up on either block and pushes both worst paths down
  (holdout 0.8892 -> 0.8765, below the 0.88 floor). v7's solo85
  "evidence" was lockout-confounded. Code removed, not disabled.
- **The crash brake is rejected again, unconfounded.** Brake8/12 cost
  tuning P (0.087 -> 0.083) and moved no worst-path. Code removed.

v8 walk-forward folds (72 steps, cold start): 0.9863 / 0.9702 /
0.9905 / 1.0217.

v8 holdout per-regime median / min: trend_up 1.0945/0.9540,
trend_down 0.9781/0.9244, chop 0.9545/0.9182, crash_recover
0.9685/0.8906, mixed 0.9957/0.9509, vol2 0.9602/0.9072,
vol2_down 0.9639/0.9353, gap_crash 0.9522/0.9138,
slow_bleed 0.9626/0.9329, whipsaw 0.9351/0.8892,
pump_dump 1.0193/0.9204, bootstrap 0.9694/0.9210.

## Full dev window (288 steps)

| strategy | final BTC | worst DD | score | trades |
|---|---|---|---|---|
| **v8 (shipped)** | 0.989413 | 2.291% | **0.966746** | 22 |
| v6-repaired baseline | — | — | 0.9717 | — |
| v7 (void: lockout-confounded) | 0.979036 | 2.096% | 0.958512 | 15 |
| v6 (superseded) | 0.990865 | 1.933% | 0.971711 | 11 |
| v5 (superseded) | 0.991088 | 1.910% | 0.972157 | 12 |
| hold (ineligible: no trade) | 1.000000 | 0.000% | 1.000000 | 0 |
| momentum baseline | 0.787967 | 21.203% | 0.620892 | 440 |
| buy&hold 95% | 1.078414 | 2.377% | 1.052783 | 3 |

Dev is one path and this bot is not selected on it: the dev window's
move concentrates in the last ~40 steps, where the equity gate and
trend confirmation deliberately trade late. Selection evidence is the
tuning/holdout protocol above. v8 double-run stdout byte-identical.
