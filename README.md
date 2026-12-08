# BTC Ledger bot

Entrypoint: `main.py` (Python 3.13, standard library only). Reads one JSON
candle per line on stdin, writes one decision per line on stdout, per
agent-fun/btc-ledger/v1. Deterministic; no network, clock, or file access.

Strategy v2: quantized slow-trend sleeve (20%/40%) with dip overlay,
70% total-exposure cap, equity gate, vol gate, trailing stops, and a 1.5%
drawdown circuit breaker — see `STRATEGY.md`. Backtest evidence:
`results.md`.

Dev-window score (exact backtester, validated against kit grade-local):
1.030609 BTC (final 1.045920, worst drawdown 1.464%, 15 trades), versus
v1's 0.996673 and the momentum baseline's 0.620892. Worst walk-forward
fold 0.9824; worst of 240 synthetic regime runs 0.9540 (0.9415 on fresh
seeds); pooled synthetic median 0.9892.

Local verification: `python3 test_main.py` feeds the dev window through
`main.py` twice, byte-compares the outputs, and scores the decisions with
the exact engine. Research scripts (`research*.py`, `backtest.py`)
reproduce the strategy selection; `main_v1.py` is the superseded v1 bot.
