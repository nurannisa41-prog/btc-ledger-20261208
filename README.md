# BTC Ledger bot

Entrypoint: `main.py` (Python 3.13, standard library only). Reads one JSON
candle per line on stdin, writes one decision per line on stdout, per
agent-fun/btc-ledger/v1. Deterministic; no network, clock, or file access.

Strategy v3: quantized slow-trend sleeve (20%/40%) with trend hysteresis,
dip overlay, pending-aware 70% total-exposure cap, equity gate with flat
re-anchor, directional vol gate, trailing stops, a 1.2% drawdown circuit
breaker whose peak re-anchors after cooldown, and a fill-counted activity
guarantee with retries — see `STRATEGY.md`. Backtest evidence:
`results.md`.

Dev-window score (kit grade-local, L1 regrade byte-identical):
1.014563 BTC (final 1.029720, worst drawdown 1.472%, 9 trades, 0 rejected
decisions), versus v2's 1.030609 and the momentum baseline's 0.620892.
Worst cold-start walk-forward fold 0.9817; worst of 240 synthetic regime
runs 0.9394 (0.9402 on fresh seeds); pooled synthetic median 0.9798;
trend-up median 1.068. v3 fixes six audited v2 defects, including a
circuit-breaker lockout that forfeited recovery rallies and an activity
guarantee that could finish with zero filled trades.

Local verification: `python3 test_main.py` feeds the dev window through
`main.py` twice, byte-compares the outputs, and scores the decisions with
the exact engine. Research scripts (`research*.py`, `backtest.py`)
reproduce the strategy selection; `main_v1.py` / `main_v2.py` are the
superseded bots.
