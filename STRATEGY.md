# Strategy v14 — quantized slow-trend sleeve, convexity-tuned for a Top-50 tournament

v14 is a hygiene and confirmation release on v13/v11
mechanics: no trading parameter or guard changed, and
decision streams are byte-identical to v11 on dev, tuning,
and the 61000 holdout (hashes in results.md). It publishes
the v13 commit bridge (local 62854fb ↔ GitHub 24c2b63),
restores the authored share the v13 transcript bundle lost
(72.9% -> 93.9% on the restored 35-session bundle with a
fresh 194-record usage export), and reports the
pre-registered 71000 confirmation (1 of 4 gates passed;
results.md). The strategy description below is v11's,
unchanged; the v13 evidence section follows it, with the v14
additions at its end.

## How the bot decides

The score is final BTC × (1 − worst drawdown), so drawdown control is worth
more than upside capture: a 5% drawdown costs as much as a 5% gain earns, and
the 0.3% fee on ≥20% trades punishes churn (each round trip costs at least
0.12% of equity). Version 1 (gated dip-buying only) maximized the floor but
captured almost no trend upside. Version 2 added a disciplined trend sleeve.
Versions 3–4 kept the sleeve and removed a stack of accidental lockouts an
independent audit found (a breaker that never re-armed, an activity
guarantee that counted emitted orders instead of fills, rounding dust that
defeated the equity re-anchor, an activity pick that could stall on a silent
asset). Version 5 re-tuned the exposure parameters for the actual payoff
structure: a single future 288-step window in a ~6,800-entry field where
only Top-50 placement pays. In that structure median score is nearly
irrelevant — the right tail decides — so v5 traded a little floor for
convexity. Version 6 keeps v5's parameters and fixes the defects a second
independent audit found in v5 (below), re-measuring everything on an
honest holdout: v5's grid had selected parameters on the same 480 paths
it reported as validation, so its tail estimates were biased upward.
Version 7 fixed the defects a third audit found in v6 (leader race,
fee-nick gate lockouts, dead code) but its complete-step breaker
sweep introduced two state-machine regressions a fourth audit caught:
the sweep re-armed on the stale peak after cooldown expiry (permanent
lockout after any >= 2.0% breaker event, flattering every v7
worst-path number), and the fast equity re-anchor read drawdown
against the re-anchored peak, collapsing the 72-step post-crash shield
to ~17 steps. Version 8 repairs both: the peak re-anchors before the
sweep tests it, each exit's drawdown is recorded at exit time, and
the fast re-anchor fires only for exits recorded under 0.8% drawdown
after >= 4 flat steps, never within 72 steps of a breaker event with
realized drawdown >= 1.0%. Re-gridded unconfounded, the 85% solo tier
and the cross-asset crash brake both fail (no tail lift; solo85
breaches the worst-path floor) and are removed. Selection ran on 240
tuning paths, accepted on a brand-new untouched 240-path holdout
(worst 0.889, P(>1.05) 0.087 on both blocks, trend_up 1.095; see
results.md). v7's numbers are void. Version 9 applies the v8 audit's
fixes: both equity re-anchors require equity below eq_ema (v8's
unguarded fast re-anchor snapped eq_ema up after profitable exits,
erasing the gate's profit cushion), the unreachable complete-step
breaker sweep is removed (a step-only breaker mode was grid-priced
and rejected: tuning P(>1.05) 0.087 -> 0.075), and the fast
re-anchor's exit-drawdown bound tightens 0.8% -> 0.5% (dev churn
22 -> 15 trades at equal tuning tail). A profit-tiered breaker width
(2.5%/3.0% above +3% peak) and a faster 16-close warmup were
grid-tested and rejected on tail cost. On the fresh 51000-series
holdout v9 matches v8's tail (P 0.075 both) and worst (0.8824 both)
with a higher median (0.9663 vs 0.9659); neither reaches the
41000-block anchors (0.087/1.09) on this harder block. Version 10
applies the v9 audit's fixes: the dead step-only breaker branch is
deleted outright (control test: decision streams identical to v9 on
dev + all 240 tuning paths), fresh entries require a +0.75%
trailing-return confirmation (the entry-quality filter widened the
tuning worst path and the 51000 reference worst 0.8824 -> 0.8910; a
post-breaker re-entry gate had zero effect in every tested form and
was not shipped), and the leader tier rises to 80% only behind a
1.4% EMA-spread gate. The real ship gates were stated on the fresh
61000 holdout (worst >= 0.88, P(score > 1.05) >= v9's same-block P,
shield min gap >= 72 with 0 violations, 0 snap-ups, dev trades
<= 25); no tuning-worst gate was stated. Honest reconciliation:
the shipped arm's tuning worst 0.8756 is below the rejected
1.2%-alone arm's 0.8758 and below v9's 0.8815, so no tuning-floor
claim separates them — the discriminators were tuning P (0.087
shipped vs 0.079 at 1.2%), 61000 trend_up (1.0815 vs
1.0578–1.0634), and dev score/DD (0.9867 / 2.140%). On the fresh
61000-series holdout v10 holds v9's worst (0.8856 both) while
raising the tail (P(>1.05) 0.083 vs 0.079, trend_up 1.0815 vs
1.0685). Version 11 is hygiene + evidence only: the behaviorally
dead profit-tiered breaker width (2.0% on both branches) is
collapsed to the single 2.0% width with decision streams
byte-identical to v10, and the 61000 evidence below is folded in.
No trading parameter or guard changed in v11. See results.md.

Per asset (ETH, SOL, RAY quoted in BTC), on each 15-minute candle:

1. **Slow-trend sleeve.** A position is held only in a confirmed slow
   uptrend: EMA(16) above EMA(64), close at/above EMA(64), and trailing
   return above +0.75%. EMAs are bias-corrected weighted means, live after
   24 closes; the trailing window adapts to the closes available (min 16,
   full 48 once history allows). Base size 20% of holdings; 50% when the
   EMA spread exceeds 0.4% of price (strong trend).
2. **Hysteresis.** The sleeve turns on only after the raw trend test passes
   on 2 consecutive candles of that asset, and off only after 2 consecutive
   failures, so a one-candle crossover cannot open or close a position.
   The trailing-return gate is asymmetric: entries need ≥ +0.75%, exits
   wait until it falls below 0. Breaker, vol, and trailing-stop exits
   bypass hysteresis and fire immediately.
3. **Dip overlay.** While the sleeve is active in an established uptrend
   (trailing return ≥ +1%), a close more than 1.5σ below the rolling
   24-candle mean raises the target to 50% until the price recovers to
   the mean.
4. **Quantized targets.** Targets are {0, 20, 50, 80}% and trades fire only on
   ≥19% adjustments, full closes, or fresh ≥20% entries. The 20% minimum
   trade rounds smaller rebalances up to 20% and churns them (buy 20%,
   sell 20%, repeat) — the single biggest failure of naive sleeve designs
   in testing.
5. **Exposure cap, pending-aware.** Total exposure across assets ≤95% of
   holdings, counting pending (decided, not yet filled) orders toward the
   cap so same-step entries on several assets cannot stack past it.
6. **Equity gate.** No new buys while total holdings are below their own
   EMA (α=0.04); exits and trims still fire. After 72 consecutive flat
   steps the gate re-anchors to current holdings: while flat, the EMA
   decays toward equity from above and would otherwise stay fractionally
   above it forever, locking out re-entry after any small realized loss.
7. **Directional vol gate.** While 24-step return volatility exceeds 0.6%
   and the trailing 24-step return is below +0.2%, the sleeve closes;
   high vol with a stronger trailing return only caps the target at the
   20% base instead of forcing an exit mid-rally.
8. **Trailing stop.** A position closes if price falls 4% from its peak
   close since entry; that asset cannot re-enter for 24 steps.
9. **Circuit breaker with re-anchoring peak, evaluated on the current
   close.** If total holdings fall 2.0% below their peak, everything is
   sold and nothing opens for 16 steps. The breaker is checked after each
   candle's close is booked, using that close's equity — not a pre-fill
   snapshot from the previous step — so a breach visible at this close
   liquidates at the next open instead of one step later (the fill itself
   still lands at the next candle's open, per market rules). When the
   cooldown expires the peak re-anchors to current holdings: in v2 the
   peak never reset, so after a breaker exit realized equity sat below
   the old peak forever, the breaker re-armed every 17 steps, and the bot
   could never trade again — including never capturing a recovery rally.
10. **Fill-counted activity guarantee.** At least one filled trade is
    required to rank. Fills are counted when orders actually settle. If
    no fill has happened by step 250, buy 20% of the asset with the
    strongest trailing 16-step return among assets still producing
    candles; if that order is rejected (its fill candle is missing),
    pick again and retry; sell two steps after the buy fills. Full closes
    sell the entire position exactly, so no rounding dust can keep the
    book non-flat and defeat the equity re-anchor.
11. **Leader concentration (v6, gated lift v10).** The single asset with the largest EMA
    spread, when that spread is at least twice the strong threshold
    (≥0.8% of price), sizes to 80% instead of 50% within the 95% cap when its spread clears 1.4%, so
    a one-asset breakout is not starved waiting for a second alt to trend
    in parallel. Unqualified leader-tier concentration was grid-tested and
    rejected (it churned on marginal spreads). The 1.4% gate was selected
    on tuning P held at 0.087, 61000 trend_up 1.0815, and dev score/DD —
    not on a tuning-floor claim (shipped tuning worst 0.8756 vs rejected
    1.2%-alone 0.8758; see the floor reconciliation in results.md).
12. **Exact ledger replication (v6).** Three accounting fixes keep the
    bot's internal replica identical to the replay's ledger after every
    step (verified by a lockstep parity test, see `results.md`):
    - Full closes emit pct=100. The ledger clamps an excess sell pct to
      the whole position, so the close liquidates exactly the position
      even when the asset gaps up between the decision close and the
      fill open. v5's `ceil(cur_pct)` could liquidate less than the
      position and strand real-ledger dust while the internal quantity
      read zero.
    - The equity peak and the equity gate read complete-step equity only
      (snapshotted at step start). The breaker test stays live on the
      current close, but a partially-marked mid-step equity can no
      longer inflate the peak or flip the gate for assets processed
      later in the same step.
    - Buys and partial sells defer one step while another asset's
      previous-step fill is still unapplied. The ledger fills pending
      orders at step start; the bot learns other assets' opens only when
      their candles arrive, so sizing an order in that window would use
      equity the ledger does not have (v5 desynced its replica this way
      on the dev window itself). Full closes are equity-independent
      under pct=100 and are never deferred.

The bot replicates the ledger exactly — integer pBTC balances, fills at the
next candle's open (rejected if the asset has no candle at the next step),
0.3% fee, positions marked at latest closes — so every sizing decision uses
the same total holdings the replay computes. Deterministic: no randomness,
no clock, no files, no network; Python 3.13 standard library only.

## Parameters

| parameter | value |
|---|---|
| Trend gate | bias-corrected EMA 16/64 (live ≥24 closes), close ≥ EMA64, trailing return (≤48, min 16) > +0.75% entry / < 0 exit |
| Trend hysteresis | 2 consecutive raw readings to flip sleeve state |
| Sleeve size | 20% base, 50% when EMA spread ≥ 0.4% of price, 80% for the single largest-spread asset when its spread ≥ 1.4% |
| Dip overlay | 24-candle mean −1.5σ → 50% until mean recovery (trailing return ≥ +1% only) |
| Total exposure cap | 95% of holdings, pending orders counted |
| Equity gate | no new buys below equity EMA (α=0.04); re-anchors after 72 flat steps |
| Vol gate | 24-step σ > 0.6%: exit if trailing-24 return < +0.2%, else cap at 20% |
| Trailing stop | 4% from peak close, 24-step asset cooldown |
| Drawdown breaker | 2.0% from equity peak, evaluated on current close equity, 16-step cooldown, peak re-anchors at cooldown expiry |
| Activity guarantee | forced buy at step 250 if zero fills, freshness-aware pick, retry on rejection, sell 2 steps after fill |

## How the v5 parameters were chosen (grid)

v4 was audited as a "compressed middle" for a Top-50 tournament: capped
and slow in bull windows, whipsawed in chop, P(Top-50) ≈ 1%. The audit
prescribed three convexity levers — exposure cap 70→90–95% with strong
size 50%; breaker 1.2→1.8–2.0% with equity re-anchor 72→16–24 steps;
cold start 48→24–32 closes with 1-candle confirmation on strong spreads —
plus fixing the breaker's two-step execution lag. Each lever was
grid-tested on the exact integer backtester (validated against the kit's
grade-local to the pBTC) over the dev window, four 72-step cold-start
folds, 240 tuning-seed synthetic runs and 240 fresh-seed runs. Selection
metric for a Top-50 payoff: maximize P(score > 1.05) across all 480
synthetic paths + trend_up median, subject to fresh-seed worst ≥ 0.88
and the activity guarantee intact.

What the grid showed:

- **Cap alone does nothing; cap + wider breaker unlocks.** Cap 90/95 at
  the v4 breaker (1.2%) left trend_up median flat (1.048 vs 1.067):
  bigger positions trip a 1.2% equity breaker on ~1.3% asset moves.
  Widening the breaker to 1.8–2.0% is what lets the cap work.
- **The 72-step equity re-anchor is load-bearing for the floor.** Fast
  re-anchors (16/24/48 steps) all breached the fresh-worst constraint
  (0.81–0.88): re-entering 4–12 hours after a stop walks back into
  ongoing crashes. A "recovery bypass" (skip the gate when a confirmed
  uptrend shows trailing return ≥ +1%) also breached it (0.82) — crash
  bounces trigger it. The 72-step re-anchor stays; V-recovery capture
  comes from the breaker re-anchor (16 steps) instead.
- **Cold start 24 closes with the bias-corrected EMAs is safe.** 24 and
  32 both beat 48 on the objective; 24 wins. One-candle confirmation on
  strong spreads was neutral-to-negative in every combination and was
  not adopted.
- **Breaker-on-current-close** (evaluating after the close is booked)
  lifted P(>1.05) and the worst fold at no floor cost, and removes the
  audited two-step lag artifact. Adopted.

Selected: cap 95%, strong/dip 50%, breaker 2.0% on current-close equity,
trend live at 24 closes (trailing min 16), re-anchor 72 steps. Grid
table and per-regime numbers: results.md.

## Findings that drove the design (v1–v5)

- **Minimum-trade churn.** Any target adjustment under 20% of equity is
  rounded up to a 20% trade by the ledger minimum, so continuous
  rebalancing (equal-split sleeves, vol targeting) buys and sells the same
  20% repeatedly. Quantized targets with a ≥19% adjustment threshold
  removed the churn entirely.
- **Breaker whipsaw vs. breaker blindness.** A tight breaker with
  meaningful exposure fires on ordinary noise and flattens at local lows;
  a breaker evaluated on stale equity fires a step late and realizes
  drawdowns far past its threshold on gap paths. v5 pairs a wider 2.0%
  threshold with current-close evaluation.
- **Lockouts masquerade as protection.** Three separate v2/v3 mechanisms
  (never-reset breaker peak; equity EMA converging to flat equity from
  above; rounding dust keeping the book non-flat) silently converted
  "temporary" exits into permanent ones, and each flattered the dev
  score on the one path where sitting out happened to help — ablations
  isolated each effect to the pBTC. v5 keeps all three fixes: every
  protection re-arms, and every exit is exact.
- **Tournament payoff is convex; floor insurance is not rewarded.** In a
  ~6,800-entry single-window field, a bot that scores 0.99 in every
  regime places nowhere; the entries that place hold large exposure
  through clean rallies. v5 accepts ~1 point of pooled-median give-up
  (0.969 vs v4's 0.979) for a near-doubling of P(score > 1.05)
  (0.087 vs 0.048) and trend_up median 1.098 vs 1.067, while keeping
  the fresh-seed worst case at 0.909 (v4: 0.926).

## How the v6 changes were chosen (honest holdout)

The v5 audit found three classes of defect: a full-close accounting bug
(ceil pct vs. internal quantity), intra-step partial-mark accounting
(peak/gate reading mid-step equity), and holdout contamination (v5's
grid maximized P(>1.05) over all 480 paths and filtered on the same
"fresh" block it reported, biasing 0.087/0.9087 upward). v6 fixes the
accounting defects unconditionally and re-runs selection honestly:
parameters are chosen on 240 tuning paths only, and a separate untouched
240-path holdout (different seed bases, never used in any selection) is
reported for acceptance (worst ≥ 0.88). v5 re-measured honestly on that
holdout: P(>1.05) 0.075, trend_up median 1.106, worst 0.903 — the
contamination was real but mild.

Two audit-prescribed levers were grid-tested:

- **Trend-verified early equity re-anchor** (re-anchor before 72 flat
  steps only with cooldown expired, vol ≤ 0.45%, confirmed uptrend,
  spread ≥ 0.4%, trailing-24 ≥ +1.5% at a new 24-candle high): **rejected
  on evidence**. Holdout worst fell to 0.835 and crash_recover median
  *dropped* (0.978 vs 0.984) — the stabilization proof still fires
  inside ongoing crashes. A tightened variant (≥24 flat steps, vol ≤
  0.35%, trailing ≥ +2%) breached worse (0.822). The blind 72-step timer
  stays.
- **Leader concentration** (top-spread asset to 70%, raised to 80% in v10 behind a 1.4% spread gate): accepted only with
  a spread qualifier. Unqualified concentration churned (dev: 25 trades,
  breaker tripped) and its tuning gain did not replicate on the holdout
  (P 0.071 vs v5's 0.075). With spread ≥ 0.8% required, tuning P(>1.05)
  0.087 and holdout P 0.087 both beat v5's honest 0.079/0.075, holdout
  worst 0.895, crash_recover 0.984.

A dev-trade audit explained v5's 0.9722 on the alt-up dev window: the
move concentrated in the last ~40 steps; trend_off covered 393 of 864
asset-steps and the equity gate 254, so the bot entered at step 262 of
288 and captured only the tail, giving back gains into the close. The
gate census is why the early re-anchor was tested first — and why its
rejection is reported rather than tuned around: on synthetic crash
paths the gate's patience is worth more than the dev window's tail.

## v11 evidence: 61000 holdout, ablation, firings, reachability

Methods: exact integer backtester driving the shipped sources on
HOLD61 (240 paths, seed bases 61000/62000/63000, 12 regimes × 20,
288 steps each) and TUNE (240 paths, 3000/4000/5000). Score =
final × (1 − max DD). v11 decision streams are byte-identical to
v10 on dev (864 decisions), TUNE (207,360), and HOLD61 (207,360),
so every v10 number below is the v11 number.

61000 same-block outcomes (v8 had never been run on 61000 before
this evidence):

| metric (61000) | v8 | v9 | v11 (= v10) |
|---|---|---|---|
| score mean | 0.9746 | 0.9764 | **0.9773** |
| score median | 0.9674 | 0.9679 | **0.9690** |
| score worst | 0.8818 | 0.8856 | **0.8856** |
| P(score > 1.05) | 0.0792 (19/240) | 0.0792 (19/240) | **0.0833 (20/240)** |
| trend_up median | 1.0685 | 1.0685 | **1.0815** |
| DD worst | 6.270% | 5.967% | **5.967%** |
| DD median | 2.671% | 2.624% | **2.607%** |
| DD mean | 2.868% | 2.759% | **2.668%** |
| mean trades/path | 13.65 | 12.96 | **11.88** |
| dev score / DD / trades | 0.9667 / 2.291% / 22 | 0.9592 / 2.220% / 15 | **0.9867 / 2.140% / 15** |

Per-regime medians/mins on 61000 (v11 DD med/worst in the last
column):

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

Read honestly: v11 ≥ v8 on every 61000 aggregate, with regime
medians up in 9/12 (exceptions crash_recover, vol2, slow_bleed)
and mins up in 10/12. The tail margin over v9 is one path in 240
and the mean margin 0.0027 — directionally consistent, inside
single-path noise. crash_recover regresses vs v9 (−0.0117 median).

Per-fix ablation (same blocks):

| arm | dev | dev DD | dev trades | 61000 worst | 61000 P | 61000 median | 61000 mean | 61000 trend_up |
|---|---|---|---|---|---|---|---|---|
| neither (v9) | 0.9592 | 2.220% | 15 | 0.8856 | 19/240 | 0.9679 | 0.9764 | 1.0685 |
| entry +0.75% alone | 0.9565 | 2.240% | 13 | 0.8856 | 19/240 | 0.9681 | 0.9761 | 1.0753 |
| leader 80%@1.4% alone | 0.9666 | 2.134% | 21 | 0.8856 | 20/240 | 0.9685 | 0.9775 | 1.0766 |
| **both (shipped)** | **0.9867** | **2.140%** | **15** | 0.8856 | 20/240 | **0.9690** | 0.9773 | **1.0815** |

The leader gate alone carries the 61000 tail gain; the entry
filter alone adds tuning worst +0.0036 and trend_up +0.0068; the
combination is super-additive only on dev and trend_up. Two
thresholds were selected from a 16-arm grid on 240 tuning paths;
no grid arm dominates the shipped arm on 61000.

Re-anchor firings audit (240 HOLD61 paths, instrumented trace):
435 total re-anchors = 67 fast (4-step) + 368 slow (72-step).
Post-breaker: 186 (22 fast + 164 slow), minimum gap exactly 72
steps, 0 shield violations, 0 firings during cooldown. The 249
non-breaker firings are 45 fast + 204 slow, all on paths where no
breaker had ever fired (fee-nick / trend-exit re-anchors at
exit_dd 0.060–0.498% on the fast path). Snap-ups: 0 of 435 (both
sites require equity < eq_ema by construction). The earlier
"249 fast firings" label conflated the slow path; there is no
mechanics defect.

Reachability: AST scan of the shipped source finds every module
constant referenced and every function called; the v10 scan found
one behaviorally dead parameter (the equal-width breaker tier),
which v11 removes. No `DD_BREAK_HI_PCT`, `DD_TIER_PEAK`,
`_dd_threshold`, or `BREAKER_STEP_ONLY` symbol remains. Line
coverage over dev + TUNE + HOLD61 (481 paths) left only
import-time, stdin/stdout-loop, malformed-input-guard, and
stale-feed defensive lines unexecuted, each with a stated
triggering condition; none is provably unreachable.

## v13 evidence: C3 rejection, paired statistics, checksum bridge

**Travel-confirmed leader (C3), evaluated and rejected.** The
candidate added one delta to v11: leader 80% also when spread
>= 0.8% (2x STRONG_SPREAD) and 48-step trailing return >= +3.0%
(4x TRAIL_MIN_RET). Parity control first: with the travel gate
disabled the candidate reproduces v11 streams byte-identically
on dev/TUNE/HOLD61, isolating the delta. On 61000 C3 lifted
P(score > 1.05) 20 -> 23/240 and crash_recover median
0.9743 -> 0.9781, holding worst (0.8856) and DD worst (5.967%)
exactly, but lowered the median 0.9690 -> 0.9684 (unrounded
0.96896 -> 0.96844) and the mean by 0.0006, with TUNE P
21 -> 19 and dev DD 2.140% -> 2.716%. The pre-registered median
gate (>= 0.9690) fails, so C3 does not ship and the fresh
71000-series acceptance block was not spent on it. Paired
deltas vs v11: 51 wins / 63 losses / 126 ties, mean −0.0006
[95% CI −0.0025, +0.0016]. Shield audit on the candidate: 0
violations, min post-breaker gap 72, 0 snap-ups. Mechanism
read: 3% of 48-step travel is trend confirmation in trend_up
but routine noise in chop/mixed/whipsaw (median deltas −0.0047
/ −0.0059 / −0.0044), where the extra 30% leader exposure pays
fees without carry. The 1.4% spread gate remains the shipped
convexity lever because it bought its tail at zero median cost.

**Paired statistics (ROI-2).** Same-block paired pathwise
comparison on 61000 with 10,000-resample bootstrap percentile
CIs: v11 − v8 wins 117/94/29, mean delta +0.0027 [−0.0003,
+0.0059], median delta 0.0000 [0.0000, +0.0012]; v11 − v9 wins
101/102/37, mean delta +0.0009 [−0.0017, +0.0036], median
delta 0.0000 [0.0000, 0.0000]. Every mean CI includes zero:
the v11 edge is consistent across worst path, DD, dev,
trend_up, and win counts, but is not a statistically separable
mean shift at 240 paths. Displacement rests on the joint
evidence, stated at that strength.

**Commit bridge (ROI-3).** SHA-256 of the four shipped v11
files at local commit 6d8fc81, with git blob SHA-1s (blob ids
are content-addressed, and the GitHub commit b38a4aa was
checked at the v13 audit to carry the same four blob ids, so
its files are byte-identical): main.py
a477396044e2fb0e753346958f185726c8b7e574d7acfa3c0f3f148369d0adef
(blob bd67b294a3f756c19c9527b260769e39c9e9178d); STRATEGY.md
d7a5103855e21ea2f4d44a7a6c56f7285c5fa2bb93082c81cdca901b1cf99f0e
(blob 701c555baaa2adb6839473e05c088032c34c89fa); results.md
7cde5cb07c983c09d03e5654f0b37be338a9e2b4bf78b88ed9cbdd669cd11134
(blob 5d135fd44c52895072e2b06bf45dfa2bfcbb7c15); README.md
092c2640ac1bb314041e0769f6bb8b888e378d73aed76e5c43e5d84828229dc9
(blob 87d3e7105a598ac115f0a5b6c572464fd13ec86c). The v9 audit
verdict's verbatim artifact list is not in the project records
(searched: audit directory, loop records, daily memory); the
surviving record is "Gemini v9: 8.2 FAIL 4 artifacts" plus the
three documented v10 fixes, and closure row 4 remains a
labeled reconstruction closed by proof-of-redundancy (full
attestation in results.md).

## v14 additions: v13 bridge, compliance restoration, 71000 confirmation

**v13 bridge.** SHA-256 of the four shipped v13 files at
local commit 62854fb, with git blob SHA-1s for the hub to
verify against GitHub commit 24c2b63 (content-addressed; the
same blob id means byte-identical content): main.py
31b922b3b6f99dd7c16828dc61b1e535a6e9f80fb2b20ea421bef9a3ded08dd2
(blob 393405070c45ddd04d24da3fb659c5973b8d70f3); STRATEGY.md
a672feb8d791a3e26a33697648fc8b78a349499b0c92d6761406add4571564e2
(blob 2addfd75ffcef13ce5512dc69484eb8e25ab2977); results.md
104ed178a5b8c41cf7cda98392c5288812934f0a144f7ec56b3ba0dc672d55f7
(blob 18c2c5ad4abacd145a135b29955d2f502c3fc4d0); README.md
a594c55562cc76b66745205f74d4848ca8b828a987141b67fd6cae00a37ada74
(blob a9ebc26a47a2bfa8dec954f9080e5b849bc76d02).

**Compliance restoration.** The v13 authored share fell
92.5% -> 72.9% (non-authored 103 -> 415; main.py authored
706 -> 437) because the v13 bundle dropped the two earliest
build sessions (`9291924d`, `c920548e`) that the v11 bundle
carried. v14 re-bundles the 35-session union with a fresh
usage export (194 priced records, all attached). Kit check
on the restored bundle at 62854fb: ok=true, authored 1444 of
1537 counted lines (93.9%; non-authored 93), main.py 720
authored. The five skips (`committed_secret`,
`thinking_committed`, `thinking_fresh`, `thinking_own_work`,
`repo_public`) are notes, named with reasons in results.md.

**71000 confirmation (pre-registered).** Fresh untouched
block, 240 paths, v13 streams vs v8/v9 same-block: v13 mean
0.9754, median 0.9676, worst 0.8976, P 14/240, trend_up
1.0386, DD worst 6.778%, DD median 2.500%, crash_recover
0.9778/0.9271; v8 0.9739/0.9658/0.8819/13/1.0229/6.548%/
0.9800/0.9318; v9 0.9744/0.9679/0.8955/13/1.0229/5.678%/
0.9808/0.9318. Paired: v13−v8 126/87/27, mean +0.0016
[−0.0008, +0.0040]; v13−v9 114/90/36, mean +0.0011
[−0.0010, +0.0032] (10,000-resample percentile bootstrap,
seed 20261209). Gates: worst ≥ 0.8856 PASS; median ≥ 0.9690
FAIL (0.9676); DD worst ≤ 5.967% FAIL (6.778%); paired mean
CI strictly above zero FAIL. 1 of 4. The block does not
upgrade the 61000 low-power statement, and no mechanics
change ships on it.

## Dev-window results

| strategy | final BTC | worst DD | score | trades |
|---|---|---|---|---|
| **v14 (this bot, = v11 streams)** | 1.008312 | 2.140% | **0.986734** | 15 |
| v9 (superseded) | — | 2.220% | 0.959234 | 15 |
| v8 (superseded) | — | 2.291% | 0.9667 | 22 |
| v6 (superseded) | 0.990865 | 1.933% | 0.971711 | 11 |
| v5 (superseded) | 0.991088 | 1.910% | 0.972157 | 12 |
| v4 (superseded) | 0.987341 | 1.369% | 0.973828 | 14 |
| v3 (superseded) | 1.029720 | 1.472% | 1.014563 | 9 |
| v2 (superseded) | 1.045920 | 1.464% | 1.030609 | 15 |
| v1 (dip-only) | 0.998724 | 0.205% | 0.996673 | 8 |
| hold (ineligible: no trade) | 1.000000 | 0.000% | 1.000000 | 0 |
| momentum baseline | 0.787967 | 21.203% | 0.620892 | 440 |
| buy & hold 95% | 1.078414 | 2.377% | 1.052783 | 3 |

The dev window is one path, and every version's dev score is partly an
accident of where its protections happened to fire on it (v2's and v3's
dev scores were both flattered by lockouts that never fired there — see
results.md ablations). v6 was selected on 240 tuning paths and accepted
on a separate untouched holdout, not on dev. Full numbers: results.md.
