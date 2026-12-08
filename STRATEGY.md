# Strategy v4 — quantized slow-trend sleeve, hardened gates

## How the bot decides

The score is final BTC × (1 − worst drawdown), so drawdown control is worth
more than upside capture: a 5% drawdown costs as much as a 5% gain earns, and
the 0.3% fee on ≥20% trades punishes churn (each round trip costs at least
0.12% of equity). Version 1 (gated dip-buying only) maximized the floor but
captured almost no trend upside. Version 2 added a disciplined trend sleeve.
Version 3 keeps the v2 sleeve and fixes six defects found in an independent
code audit of v2 — most importantly a circuit breaker that could lock the
bot out of the market for the rest of the window after a single 1.5%
drawdown, and an activity guarantee that counted emitted orders instead of
settled fills (a rejected order could leave the entry with zero filled
trades and therefore unranked).

Per asset (ETH, SOL, RAY quoted in BTC), on each 15-minute candle:

1. **Slow-trend sleeve.** A position is held only in a confirmed slow
   uptrend: EMA(16) above EMA(64), close at/above EMA(64), and trailing
   return above +0.5%. EMAs are bias-corrected weighted means, live after
   48 closes; the trailing window adapts to the closes available (min 32,
   full 48 once history allows). Base size 20% of holdings; 40% when the
   EMA spread exceeds 0.4% of price (strong trend).
2. **Hysteresis.** The sleeve turns on only after the raw trend test passes
   on 2 consecutive candles of that asset, and off only after 2 consecutive
   failures, so a one-candle crossover cannot open or close a position.
   The trailing-return gate is asymmetric: entries need ≥ +0.5%, exits
   wait until it falls below 0. Breaker, vol, and trailing-stop exits
   bypass hysteresis and fire immediately.
3. **Dip overlay.** While the sleeve is active in an established uptrend
   (trailing return ≥ +1%), a close more than 1.5σ below the rolling
   24-candle mean raises the target to 40% until the price recovers to
   the mean.
4. **Quantized targets.** Targets are {0, 20, 40}% and trades fire only on
   ≥19% adjustments, full closes, or fresh ≥20% entries. The 20% minimum
   trade rounds smaller rebalances up to 20% and churns them (buy 20%,
   sell 20%, repeat) — the single biggest failure of naive sleeve designs
   in testing.
5. **Exposure cap, pending-aware.** Total exposure across assets ≤70% of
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
9. **Circuit breaker with re-anchoring peak.** If total holdings fall
   1.2% below their peak, everything is sold and nothing opens for 16
   steps. When the cooldown expires the peak re-anchors to current
   holdings. In v2 the peak never reset: after a breaker exit, realized
   equity sat ≥1.5% below the old peak forever, so the breaker re-armed
   every 17 steps and the bot could never trade again — including never
   capturing a recovery rally. The tighter 1.2% threshold is affordable
   precisely because the lockout is gone.
10. **Fill-counted activity guarantee.** At least one filled trade is
    required to rank. Fills are counted when orders actually settle. If
    no fill has happened by step 250, buy 20% of the asset with the
    strongest trailing 16-step return; if that order is rejected (its
    fill candle is missing), pick again and retry; sell two steps after
    the buy fills.

The bot replicates the ledger exactly — integer pBTC balances, fills at the
next candle's open (rejected if the asset has no candle at the next step),
0.3% fee, positions marked at latest closes — so every sizing decision uses
the same total holdings the replay computes. Deterministic: no randomness,
no clock, no files, no network; Python 3.13 standard library only.

## Parameters

| parameter | value |
|---|---|
| Trend gate | bias-corrected EMA 16/64 (live ≥48 closes), close ≥ EMA64, trailing return (≤48, min 32) > +0.5% entry / < 0 exit |
| Trend hysteresis | 2 consecutive raw readings to flip sleeve state |
| Sleeve size | 20% base, 40% when EMA spread ≥ 0.4% of price |
| Dip overlay | 24-candle mean −1.5σ → 40% until mean recovery (trailing return ≥ +1% only) |
| Total exposure cap | 70% of holdings, pending orders counted |
| Equity gate | no new buys below equity EMA (α=0.04); re-anchors after 72 flat steps |
| Vol gate | 24-step σ > 0.6%: exit if trailing-24 return < +0.2%, else cap at 20% |
| Trailing stop | 4% from peak close, 24-step asset cooldown |
| Drawdown breaker | 1.2% from equity peak, 16-step cooldown, peak re-anchors at cooldown expiry |
| Activity guarantee | forced buy at step 250 if zero fills, retry on rejection, sell 2 steps after fill |

## How the parameters were chosen

Candidates (trend sleeves at several speeds/caps, vol-scaled sizing,
cross-sectional rotation, breakouts, mean-reversion harvests, and v1
variants) were evaluated with an exact integer backtester — validated
against the kit's own grade-local output to the pBTC (momentum baseline:
score 620892344722, 440 trades) — on the full dev window, four walk-forward
folds of 72 steps, and 240 synthetic runs (trend up/down, chop,
crash-recover, mixed, doubled volatility, gap crash, slow bleed, whipsaw,
pump-dump, block-bootstrap of dev returns), then re-confirmed on 240
fresh-seed runs. Selection balanced worst-case, median, and dev score;
parameter count was kept low and no parameter was tuned to the dev window
specifically. Version 3's changes were driven by an independent audit of
v2 and re-verified on the same suites, plus two targeted regression tests
(breaker lockout recovery; activity guarantee under a dropped fill
candle). Version 4 fixes the residual defects a follow-up audit found in
v3: full closes that stranded rounding dust (which silently defeated the
equity gate's flat re-anchor), an activity guarantee that could stall
forever on an asset whose candles stopped, a breaker re-anchor that a
candle-less step could skip, and stale pending orders distorting the
exposure cap during candle outages. Full numbers: results.md.

Three findings drove the design:

- **Minimum-trade churn.** Any target adjustment under 20% of equity is
  rounded up to a 20% trade by the ledger minimum, so continuous
  rebalancing (equal-split sleeves, vol targeting) buys and sells the same
  20% repeatedly. Quantized targets with a ≥19% adjustment threshold
  removed the churn entirely.
- **Breaker whipsaw.** With meaningful exposure, a 2% equity breaker fires
  on ordinary noise, flattens at local lows, and re-enters after cooldown —
  paying the drawdown multiplier and the fees. The equity gate (block new
  buys while equity is below its own EMA) plus a tighter breaker keeps
  the floor without the whipsaw.
- **Lockouts masquerade as protection.** Two v2 mechanisms (the
  never-reset breaker peak, and an equity EMA that converges to flat
  equity from above) silently converted "temporary" exits into permanent
  ones. On the dev window this looked like discipline — v2's worst
  drawdown, 1.464%, sat 3.6bp under its own 1.5% breaker, so the lockout
  never fired there. On any future window with a mid-episode dip followed
  by a recovery, the same mechanisms forfeit the entire recovery. v3
  re-anchors both after their cooldowns and accepts the extra trades
  that come with being allowed back in. v4 found a third instance of the
  same pattern: v3's rounded full closes could strand sub-0.5% dust
  positions, and a non-zero dust balance meant the book never counted as
  flat, so the equity gate's re-anchor never fired — another accidental
  lockout, and another reason v3's dev score was flattered. v4 closes
  positions exactly (quantity zero, verified by regression test).

## Dev-window results

| strategy | final BTC | worst DD | score | trades |
|---|---|---|---|---|
| **v4 (this bot)** | 0.987341 | 1.369% | **0.973828** | 14 |
| v3 (superseded) | 1.029720 | 1.472% | 1.014563 | 9 |
| v2 (superseded) | 1.045920 | 1.464% | 1.030609 | 15 |
| v1 (dip-only) | 0.998724 | 0.205% | 0.996673 | 8 |
| hold (ineligible: no trade) | 1.000000 | 0.000% | 1.000000 | 0 |
| momentum baseline | 0.787967 | 21.203% | 0.620892 | 440 |
| buy & hold 95% | 1.078414 | 2.377% | 1.052783 | 3 |

v4 scores 4.1 points below v3 on the dev window, and an ablation
isolates the cause exactly: reverting only the exact-close fix restores
v3's dev score to the pBTC (1.014563). v3's rounded exits stranded dust
on this path, the dust kept the book non-flat, the equity gate never
re-anchored, and the resulting accidental lockout suppressed five
re-entries that lose money on this particular window. That is the same
flattery pattern as v2's breaker lockout, one layer down: a defect that
looks like discipline on the one path where it happens to help. On the
synthetic suites the picture is nearly neutral — pooled median 0.9786
vs v3's 0.9798, trend-up median 1.067 vs 1.068, fresh-seed worst 0.9258
vs 0.9402 — while v4 removes failure modes that are catastrophic rather
than marginal: a dust-defeated re-anchor (post-dip lockout returns), an
activity guarantee that stalls on a silent asset (zero filled trades,
unranked — v3 fails that regression test outright), and cap distortion
from orphaned pending orders. The graded window is a future, unseen 288
steps; v4 is the version whose protections all actually fire there.
Full numbers: results.md.
