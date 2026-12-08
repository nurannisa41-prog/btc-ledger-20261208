# Strategy v9 — quantized slow-trend sleeve, convexity-tuned for a Top-50 tournament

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
41000-block anchors (0.087/1.09) on this harder block. See
results.md.

Per asset (ETH, SOL, RAY quoted in BTC), on each 15-minute candle:

1. **Slow-trend sleeve.** A position is held only in a confirmed slow
   uptrend: EMA(16) above EMA(64), close at/above EMA(64), and trailing
   return above +0.5%. EMAs are bias-corrected weighted means, live after
   24 closes; the trailing window adapts to the closes available (min 16,
   full 48 once history allows). Base size 20% of holdings; 50% when the
   EMA spread exceeds 0.4% of price (strong trend).
2. **Hysteresis.** The sleeve turns on only after the raw trend test passes
   on 2 consecutive candles of that asset, and off only after 2 consecutive
   failures, so a one-candle crossover cannot open or close a position.
   The trailing-return gate is asymmetric: entries need ≥ +0.5%, exits
   wait until it falls below 0. Breaker, vol, and trailing-stop exits
   bypass hysteresis and fire immediately.
3. **Dip overlay.** While the sleeve is active in an established uptrend
   (trailing return ≥ +1%), a close more than 1.5σ below the rolling
   24-candle mean raises the target to 50% until the price recovers to
   the mean.
4. **Quantized targets.** Targets are {0, 20, 50}% and trades fire only on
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
11. **Leader concentration (v6).** The single asset with the largest EMA
    spread, when that spread is at least twice the strong threshold
    (≥0.8% of price), sizes to 70% instead of 50% within the 95% cap, so
    a one-asset breakout is not starved waiting for a second alt to trend
    in parallel. Unqualified 70% concentration was grid-tested and
    rejected (it churned on marginal spreads); the 2× spread qualifier
    keeps the tail gain without the churn.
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
| Trend gate | bias-corrected EMA 16/64 (live ≥24 closes), close ≥ EMA64, trailing return (≤48, min 16) > +0.5% entry / < 0 exit |
| Trend hysteresis | 2 consecutive raw readings to flip sleeve state |
| Sleeve size | 20% base, 50% when EMA spread ≥ 0.4% of price, 70% for the single largest-spread asset when its spread ≥ 0.8% |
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
- **Leader concentration** (top-spread asset to 70%): accepted only with
  a 2× spread qualifier. Unqualified 70% churned (dev: 25 trades,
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

## Dev-window results

| strategy | final BTC | worst DD | score | trades |
|---|---|---|---|---|
| **v6 (this bot)** | 0.990865 | 1.933% | **0.971711** | 11 |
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
