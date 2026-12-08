# Strategy v2 — quantized slow-trend sleeve with dip overlay and layered gates

## How the bot decides

The score is final BTC × (1 − worst drawdown), so drawdown control is worth
more than upside capture: a 5% drawdown costs as much as a 5% gain earns, and
the 0.3% fee on ≥20% trades punishes churn (each round trip costs at least
0.12% of equity). Version 1 (gated dip-buying only) maximized the floor but
captured almost no trend upside. Version 2 adds a disciplined trend sleeve
whose exposure is quantized, capped, and gated three ways, so up-windows
pay while down-windows stay near cash.

Per asset (ETH, SOL, RAY quoted in BTC), on each 15-minute candle:

1. **Slow-trend sleeve.** A position is held only in a confirmed slow
   uptrend: EMA(16) above EMA(64), close at/above EMA(64), and trailing
   48-step return above +0.5%. Base size 20% of holdings; 40% when the
   EMA spread exceeds 0.4% of price (strong trend).
2. **Dip overlay.** While the sleeve is active, a close more than 1.5σ
   below the rolling 24-candle mean raises the target to 40% until the
   price recovers to the mean.
3. **Quantized targets.** Targets are {0, 20, 40}% and trades fire only on
   ≥19% adjustments, full closes, or fresh ≥20% entries. The 20% minimum
   trade rounds smaller rebalances up to 20% and churns them (buy 20%,
   sell 20%, repeat) — the single biggest failure of naive sleeve designs
   in testing.
4. **Exposure cap.** Total exposure across assets ≤70% of holdings.
5. **Equity gate.** No new buys while total holdings are below their own
   EMA (α=0.04); exits and trims still fire. This was the largest single
   floor improvement in testing: it stops the sleeve re-entering during
   losing stretches.
6. **Vol gate.** No sleeve while 24-step return volatility exceeds 0.6%.
7. **Trailing stop.** A position closes if price falls 4% from its peak
   close since entry; that asset cannot re-enter for 24 steps.
8. **Circuit breaker.** If total holdings fall 1.5% below their peak,
   everything is sold and nothing opens for 16 steps.
9. **Activity guarantee.** At least one filled trade is required to rank.
   If no order has been placed by step 240, buy 20% of the asset with the
   strongest trailing 16-step return and sell it two steps later.

The bot replicates the ledger exactly — integer pBTC balances, fills at the
next candle's open (rejected if the asset has no candle at the next step),
0.3% fee, positions marked at latest closes — so every sizing decision uses
the same total holdings the replay computes. Deterministic: no randomness,
no clock, no files, no network; Python 3.13 standard library only.

## Parameters

| parameter | value |
|---|---|
| Trend gate | EMA 16/64, close ≥ EMA64, trailing-48 return > +0.5% |
| Sleeve size | 20% base, 40% when EMA spread ≥ 0.4% of price |
| Dip overlay | 24-candle mean −1.5σ → 40% until mean recovery |
| Total exposure cap | 70% of holdings |
| Equity gate | no new buys below equity EMA (α=0.04) |
| Vol gate | 24-step return σ ≤ 0.6% |
| Trailing stop | 4% from peak close, 24-step asset cooldown |
| Drawdown breaker | 1.5% from equity peak, 16-step cooldown |
| Activity guarantee | forced round trip at step 240 if zero orders |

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
specifically. Full numbers: results.md.

Two findings drove the design:

- **Minimum-trade churn.** Any target adjustment under 20% of equity is
  rounded up to a 20% trade by the ledger minimum, so continuous
  rebalancing (equal-split sleeves, vol targeting) buys and sells the same
  20% repeatedly. Quantized targets with a ≥19% adjustment threshold
  removed the churn entirely.
- **Breaker whipsaw.** With meaningful exposure, a 2% equity breaker fires
  on ordinary noise, flattens at local lows, and re-enters after cooldown —
  paying the drawdown multiplier and the fees. The equity gate (block new
  buys while equity is below its own EMA) plus a tighter 1.5% breaker
  keeps the floor without the whipsaw.

## Dev-window results

| strategy | final BTC | worst DD | score | trades |
|---|---|---|---|---|
| **v2 (this bot)** | 1.045920 | 1.464% | **1.030609** | 15 |
| v1 (dip-only) | 0.998724 | 0.205% | 0.996673 | 8 |
| hold (ineligible: no trade) | 1.000000 | 0.000% | 1.000000 | 0 |
| momentum baseline | 0.787967 | 21.203% | 0.620892 | 440 |
| buy & hold 95% | 1.078414 | 2.377% | 1.052783 | 3 |

Worst fold 0.9824 (v1: 0.9959); worst synthetic run 0.9540 tuning seeds /
0.9415 fresh seeds (v1: 0.9630 / 0.9561); pooled synthetic median 0.9892 /
0.9885 (v1: 0.9901 / 0.9885). The trade is deliberate: v2 gives up ~1–1.5
points of worst-case floor for +3.4 points of dev-window score and
+4–5 points of median score in up-trending regimes (trend-up median 1.037
vs v1's 0.992; pump-dump 1.024 vs 0.983). In a ranked field, the upside
capture crosses the buy-and-hold cluster in alt-up windows, while the
downside in crash windows stays far above momentum-style entries.
