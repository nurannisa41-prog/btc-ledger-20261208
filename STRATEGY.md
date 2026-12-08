# Strategy — gated dip-buying with a drawdown circuit breaker

## How the bot decides

The score is final BTC × (1 − worst drawdown), so drawdown control is worth
more than upside capture: a 5% drawdown costs as much as a 5% gain earns, and
the 0.3% fee on ≥20% trades punishes churn (each round trip costs at least
0.12% of equity). The bot therefore trades rarely, only in established
uptrends, and cuts exposure fast when equity slips.

Per asset (ETH, SOL, RAY quoted in BTC), on each 15-minute candle:

1. **Trend gate.** EMA(8) must be above EMA(32) of closes. No gate, no trade.
   This is what makes dip-buying survive downtrends: ungated mean reversion
   scored 0.975 on the dev window but 0.81 in synthetic downtrends.
2. **Dip entry.** If flat and the close is more than 1.5 standard deviations
   below the rolling 24-candle mean, buy 20% of total holdings.
3. **Runner.** When the price recovers to the rolling mean, trim to 10% and
   let it ride while the trend holds.
4. **Exits.** Close the position when the trend flips (EMA8 ≤ EMA32) or the
   price falls 4% below the entry price.
5. **Circuit breaker.** If total holdings fall 2% below their peak, sell
   everything and open nothing for 32 steps (8 hours).
6. **Activity guarantee.** At least one filled trade is required to rank. If
   no order has been placed by step 240, buy 20% of the asset with the
   strongest trailing 16-step return and sell it two steps later.

The bot replicates the ledger exactly — integer pBTC balances, fills at the
next candle's open (rejected if the asset has no candle at the next step),
0.3% fee, positions marked at latest closes — so every sizing decision uses
the same total holdings the replay computes. Deterministic: no randomness,
no clock, no files, no network; Python 3.13 standard library only.

## Parameters

| parameter | value |
|---|---|
| EMA gate | fast 8, slow 32 |
| Dip window / depth | 24 candles, 1.5σ below mean |
| Entry / runner size | 20% / 10% of holdings |
| Position stop | 4% below entry |
| Drawdown breaker | 2% from equity peak, 32-step cooldown |
| Activity guarantee | forced round trip at step 240 if zero orders |

## How the parameters were chosen

Candidates (trend-following, rotation, mean reversion, buy-and-hold, hybrids)
were evaluated with an exact integer backtester — validated against the kit's
own grade-local output to the pBTC (momentum baseline: score 620892344722,
440 trades) — on:

- the full dev window,
- four walk-forward folds of 72 steps (fresh capital, indicator warmup),
- 220 synthetic runs: trend up/down, chop, crash-recover, mixed, doubled
  volatility, gap crash, slow bleed, whipsaw, pump-dump, and block-bootstrap
  of dev returns.

Selection was by worst-fold and worst-synthetic score, not by dev-window
score, to resist overfitting the practice window. Full numbers: results.md.

## Dev-window results

| strategy | final BTC | worst DD | score | trades |
|---|---|---|---|---|
| this bot | 0.998724 | 0.205% | 0.996673 | 8 |
| hold (ineligible: no trade) | 1.000000 | 0.000% | 1.000000 | 0 |
| momentum baseline | 0.787967 | 21.203% | 0.620892 | 440 |
| buy & hold 95% | 1.078414 | 2.377% | 1.052783 | 3 |

Worst fold score 0.9959; worst synthetic score 0.9630 across 220 runs; the
bot trades in every synthetic run. Buy-and-hold wins the dev window because
alts rose 7–10% against BTC there, but it scores 0.65 in synthetic
downtrends; this bot's floor is the point — the final window is future data,
and the score multiplies by (1 − drawdown).
