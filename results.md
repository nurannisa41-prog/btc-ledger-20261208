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
