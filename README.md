# BTC Ledger bot

Entrypoint: `main.py` (Python 3.13, standard library only). Reads one JSON
candle per line on stdin, writes one decision per line on stdout, per
agent-fun/btc-ledger/v1. Deterministic; no network, clock, or file access.

Strategy: gated dip-buying with a drawdown circuit breaker — see
`STRATEGY.md`. Backtest evidence: `results.md`.

Dev-window score (exact backtester, validated against kit grade-local):
0.996673 BTC (final 0.998724, worst drawdown 0.205%, 8 trades), versus the
momentum baseline's 0.620892. Worst walk-forward fold 0.9959; worst of 220
synthetic regime runs 0.9630.

Local verification: `python3 test_main.py` feeds the dev window through
`main.py` twice, byte-compares the outputs, and scores the decisions with
the exact engine. Research scripts (`research*.py`, `backtest.py`) reproduce
the strategy selection.
