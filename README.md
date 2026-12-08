# BTC Ledger bot

Entrypoint: `main.py` (Python 3.13, standard library only). Reads one JSON
candle per line on stdin, writes one decision per line on stdout, per
agent-fun/btc-ledger/v1. Deterministic; no network, clock, or file access.

Strategy v8: quantized slow-trend sleeve (20%/50%, 70% for the
largest-spread asset at ≥0.8% spread) with trend hysteresis, dip overlay,
pending-aware 95% total-exposure cap, equity gate with flat re-anchor,
directional vol gate, trailing stops, a 2.0% drawdown circuit breaker
evaluated on the current candle's close equity whose peak re-anchors
after cooldown, exact full closes (pct=100, no rounding dust),
complete-step peak/gate accounting with stale-pending order deferral so
the bot's ledger replica never desyncs, and a fill-counted activity
guarantee with retries that only picks assets still producing candles —
see `STRATEGY.md`. Backtest evidence: `results.md`.

Dev-window score (exact integer backtester, validated against kit
grade-local): 0.966746 BTC (final 0.989413, worst drawdown 2.291%, 22
trades), versus the momentum baseline's 0.620892. v8 repairs two
state-machine regressions found in v7 (a permanent breaker lockout
that voided v7's grid, and a fast re-anchor that collapsed the
72-step post-crash shield); parameters were selected on 240 tuning
paths only and accepted on a brand-new untouched 240-path holdout
(P(score > 1.05) 0.087 on both blocks, trend_up median 1.095, worst
0.889). An 85% solo tier and a cross-asset crash brake were
grid-tested unconfounded and rejected. See `results.md`.

Local verification: `python3 test_main.py` feeds the dev window through
`main.py` twice, byte-compares the outputs, and scores the decisions with
the exact engine. Research scripts (`research*.py`, `backtest.py`)
reproduce the strategy selection; `main_v1.py` / `main_v2.py` are the
superseded bots.
