# Strategy v5 — quantized slow-trend sleeve, convexity-tuned for a Top-50 tournament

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
asset). Version 5 keeps every v4 safeguard and re-tunes the exposure
parameters for the actual payoff structure: a single future 288-step window
in a ~6,800-entry field where only Top-50 placement pays. In that structure
median score is nearly irrelevant — the right tail decides — so v5 trades a
little floor for convexity, selected by grid search (below).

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
| Sleeve size | 20% base, 50% when EMA spread ≥ 0.4% of price |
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

## Dev-window results

| strategy | final BTC | worst DD | score | trades |
|---|---|---|---|---|
| **v5 (this bot)** | 0.991088 | 1.910% | **0.972157** | 12 |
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
results.md ablations). v5 was selected on 480 synthetic paths plus
folds, not on dev. Full numbers: results.md.
