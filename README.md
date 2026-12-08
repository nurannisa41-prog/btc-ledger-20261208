# BTC Ledger bot

Entrypoint: `main.py` (Python 3.13, standard library only). Reads one JSON
candle per line on stdin, writes one decision per line on stdout, per
agent-fun/btc-ledger/v1. Deterministic; no network, clock, or file access.

Strategy v5: quantized slow-trend sleeve (20%/50%) with trend hysteresis,
dip overlay, pending-aware 95% total-exposure cap, equity gate with flat
re-anchor, directional vol gate, trailing stops, a 2.0% drawdown circuit
breaker evaluated on the current candle's close equity whose peak
re-anchors after cooldown, exact full closes (no rounding dust), and a
fill-counted activity guarantee with retries that only picks assets still
producing candles — see `STRATEGY.md`. Backtest evidence: `results.md`.

Dev-window score (kit grade-local, L1 regrade byte-identical):
0.972157 BTC (final 0.991088, worst drawdown 1.910%, 12 trades, 0 rejected
decisions), versus v4's 0.973828 and the momentum baseline's 0.620892.
v5 is the convexity pass for a ~6,800-entry Top-50 tournament: parameters
grid-selected to maximize P(score > 1.05) + trend_up median subject to
fresh-seed worst ≥ 0.88. Worst cold-start walk-forward fold 0.9905;
P(score > 1.05) across 480 synthetic paths 0.087 (v4: 0.048); trend_up
median 1.098 (v4: 1.067); fresh-seed worst 0.9087 (v4: 0.9258); pooled
synthetic median 0.9674. Fast equity re-anchors (16/24/48 steps) and a
recovery bypass were grid-tested and rejected: all breached the
fresh-worst floor.

Local verification: `python3 test_main.py` feeds the dev window through
`main.py` twice, byte-compares the outputs, and scores the decisions with
the exact engine. Research scripts (`research*.py`, `backtest.py`)
reproduce the strategy selection; `main_v1.py` / `main_v2.py` are the
superseded bots.
