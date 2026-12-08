# BTC Ledger bot

Entrypoint: `main.py` (Python 3.13, standard library only). Reads one JSON
candle per line on stdin, writes one decision per line on stdout, per
agent-fun/btc-ledger/v1. Deterministic; no network, clock, or file access.

Strategy v9: quantized slow-trend sleeve (20%/50%, 70% for the
largest-spread asset at ≥0.8% spread) with trend hysteresis, dip overlay,
pending-aware 95% total-exposure cap, equity gate with flat re-anchor,
directional vol gate, trailing stops, a 2.0% drawdown circuit breaker
evaluated on the current candle's close equity whose peak re-anchors
after cooldown, exact full closes (pct=100, no rounding dust),
complete-step peak/gate accounting with stale-pending order deferral so
the bot's ledger replica never desyncs, and a fill-counted activity
guarantee with retries that only picks assets still producing candles —
see `STRATEGY.md`. Backtest evidence: `results.md`.

Dev-window score (kit grade-local, process driver): 959233627561
pBTC (final 981015270809, worst drawdown 2.220%, 15 trades, 0 of 864
decisions rejected, L1 regrade byte-identical), versus the momentum
baseline's 0.620892. v9 guards both equity re-anchors with
equity < eq_ema (no profit-cushion erasure), removes v8's
unreachable breaker sweep, and tightens the fast re-anchor bound to
0.5% exit drawdown (dev churn 22 -> 15 trades). Parameters were
selected on 240 tuning paths and validated on a fresh untouched
51000-series holdout against a same-block v8 baseline (P(score >
1.05) 0.075 both, worst 0.8824 both, median 0.9663 vs 0.9659). A
profit-tiered breaker, step-only breaker evaluation, and a faster
warmup were grid-tested and rejected. See `results.md`.

Local verification: `python3 test_main.py` feeds the dev window through
`main.py` twice, byte-compares the outputs, and scores the decisions with
the exact engine. Research scripts (`research*.py`, `backtest.py`)
reproduce the strategy selection; `main_v1.py` / `main_v2.py` are the
superseded bots.
