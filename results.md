# Results — v7 vs v6 vs v5 vs baselines (exact integer backtester)

Backtester validated against kit grade-local: momentum baseline score
620892344722 pBTC, final 787967223127, DD 212032 ppm, 440 trades —
identical to the kit's own grading. All numbers below are the shipped
`main.py` run through the exact engine, not a research proxy.

## v7 selection: tuning vs fresh untouched holdout

An independent audit of v6 (7.5/10) found: the leader test raced
intra-step (dual-leader possible, stalled feed could block leadership,
hysteresis-free 70<->50 boundary on the 19% rebalance trigger), the
equity gate locked out 254/864 dev asset-steps after fee-sized losses,
~30 lines of falsified early-re-anchor code shipped dead, and reporting
tables were stale. v7 fixes: leadership from a completed-step spread
snapshot with recency guard + hysteresis; fee-nick lockouts separated
from crash protection by a fast equity re-anchor after non-breaker
exits (flat within 0.8% of peak); a solo-breakout tier (85% when one
asset alone trends with spread >= 0.8%); a complete-step breaker sweep;
dead code stripped. A small-loss gate deadband (0.003-0.006) and a
cross-asset crash brake were grid-tested and rejected (below).

Protocol: selection on the 240 tuning paths only (maximize P(>1.05) +
trend_up median); acceptance on a NEW untouched 240-path holdout (seed
bases 31000/32000/33000 — v6's 11000-block was inspected during v6
reporting, so it is secondary only): worst >= 0.88, tuning P > 0.087,
holdout P >= 0.087, crash_recover/whipsaw/gap_crash medians within 0.01
of v6's on the same block.

| variant | dev | fold worst | tune P(>1.05) | tune trend_up | tune worst | holdout P(>1.05) | holdout trend_up | holdout worst | holdout median |
|---|---|---|---|---|---|---|---|---|---|
| v6 shipped (re-measured) | 0.9717 | 0.9711 | 0.087 | 1.0993 | 0.8792 | 0.087 | 1.0910 | 0.8766 | 0.9695 |
| v7 Fix1 only (leader+sweep) | 0.9717 | 0.9702 | 0.087 | 1.0923 | 0.9331 | 0.079 | 1.0835 | 0.9157 | 0.9690 |
| v7 + deadband 0.0045 | 0.9573 | 0.9699 | 0.087 | 1.0936 | 0.9322 | 0.079 | 1.0639 | 0.9352 | 0.9640 |
| v7 + fast re-anchor | 0.9585 | 0.9702 | 0.096 | 1.0970 | 0.9312 | 0.096 | 1.0835 | 0.9157 | 0.9701 |
| v7 fast + solo85@1.0% + brake10 | 0.9585 | 0.9702 | 0.092 | 1.0992 | 0.9237 | 0.092 | 1.0808 | 0.9157 | 0.9695 |
| **v7 shipped: Fix1 + fast re-anchor + solo85@0.8%** | **0.9585** | **0.9702** | **0.096** | **1.0992** | **0.9237** | **0.096** | **1.0808** | **0.9157** | **0.9687** |

Findings:

- **Fix1 is a downside upgrade, not free.** The completed-step leader
  snapshot + breaker sweep lift tune worst 0.8792 -> 0.9331 and
  holdout worst 0.8766 -> 0.9157 (v6 itself breaches 0.88 on this
  fresh block), at a small tail cost (holdout P 0.087 -> 0.079).
- **The fast re-anchor is the tail lever.** Re-anchoring the equity
  gate immediately after a non-breaker exit (flat within 0.8% of
  peak) restores the tail (tune/holdout P 0.096/0.096) without
  touching the floor — post-crash flats keep the 72-step shield. The
  deadband alternative lifted the floor further (0.935) but cost
  trend_up (1.064) and dev; rejected.
- **Solo85@0.8% ships; the crash brake does not.** Solo escalation
  holds P at 0.096 on both blocks. Every brake variant cost tuning P
  (0.096 -> 0.092) and moved no worst-path or regime median (holdout
  worst identical 0.9157 with and without) — rejected on evidence,
  code removed rather than shipped disabled.

v7 walk-forward folds (72 steps, cold start): 0.9863 / 0.9702 /
0.9905 / 1.0217 (v6: 0.9958 / 0.9711 / 0.9905 / 1.0179).

v7 holdout per-regime median / min: trend_up 1.0808/0.9551, mixed
1.0038/0.9571, crash_recover 0.9825/0.9566, vol2 0.9718/0.9397,
trend_down 0.9679/0.9463, slow_bleed 0.9645/0.9438, chop
0.9633/0.9382, bootstrap 0.9633/0.9410, vol2_down 0.9620/0.9378,
gap_crash 0.9602/0.9157, whipsaw 0.9563/0.9477, pump_dump
1.0056/0.9430. (v6 same block: crash_recover 0.9747, whipsaw 0.9346,
gap_crash 0.9411 — v7 improves all three.)

Kit grade-local (process driver, worktree) on the shipped v7 bot:
score 958512006274 pBTC, final 979036264024, worst drawdown 20963 ppm,
15 trades, 0 of 864 decisions rejected — identical to the
backtester's dev-window line.

Verification (all PASS): determinism byte-identical; lockout,
activity, dust, stale-best regressions; lockstep parity on dev + 6
synthetic regimes; full-close upward-gap regression; leader-race
(single leader slot, no dual 70% buys), stale-leader (dropped 2 steps
after feed cut), and hysteresis (3 trades on oscillating spread)
regressions; kit grade-local below.

## Full dev window (288 steps)

| strategy | final BTC | worst DD | score | trades |
|---|---|---|---|---|
| **v7 (shipped)** | 0.979036 | 2.096% | **0.958512** | 15 |
| v6 (superseded) | 0.990865 | 1.933% | 0.971711 | 11 |
| v5 (superseded) | 0.991088 | 1.910% | 0.972157 | 12 |
| hold (ineligible: no trade) | 1.000000 | 0.000% | 1.000000 | 0 |
| momentum baseline | 0.787967 | 21.203% | 0.620892 | 440 |
| buy&hold 95% | 1.078414 | 2.377% | 1.052783 | 3 |

Dev is one path; v7 was selected on the suites above. Its dev score
falls because the fast re-anchor re-enters after the dev window's
early fee-nick exit and pays a second whipsaw round-trip — the suites
price that trade +0.9pp of tail probability.

## The honest trade

Score = final BTC x (1 - worst drawdown) over a future 3-day window.
v7 is a regime bet with a hardened floor: it places only if alts
trend during the window (holdout P(score > 1.05) = 0.096; trend_up
median 1.081; mixed 1.004), and its worst synthetic path is 0.916 —
the 2% breaker, 72-step post-crash gate shield, and complete-step
accounting keep crash paths near 0.96-0.98 instead of compounding.
In down/chop windows it scores ~0.96 and does not place; no variant
tested placed there without breaching the floor. Earlier-version
ablations (v2's breaker-boundary luck, v3's dust lockout, v5's
holdout contamination, v6's intra-step leader race) are documented
in git history; each was caught by ablation or audit, not by dev
score, which is why selection runs on tuning suites with an
untouched holdout.
