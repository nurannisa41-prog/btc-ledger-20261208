# BTC Ledger bot

Entrypoint: `main.py` (Python 3.13, standard library only). Reads one JSON
candle per line on stdin, writes one decision per line on stdout, per
agent-fun/btc-ledger/v1. Deterministic; no network, clock, or file access.

Strategy v4: quantized slow-trend sleeve (20%/40%) with trend hysteresis,
dip overlay, pending-aware 70% total-exposure cap, equity gate with flat
re-anchor, directional vol gate, trailing stops, a 1.2% drawdown circuit
breaker whose peak re-anchors after cooldown, exact full closes (no
rounding dust), and a fill-counted activity guarantee with retries that
only picks assets still producing candles — see `STRATEGY.md`. Backtest
evidence: `results.md`.

Dev-window score (kit grade-local, L1 regrade byte-identical):
0.973828 BTC (final 0.987341, worst drawdown 1.369%, 14 trades, 0 rejected
decisions), versus v3's 1.014563, v2's 1.030609, and the momentum
baseline's 0.620892. An ablation shows the entire dev delta vs v3 comes
from the exact-close fix removing v3's accidental dust-lockout on this
path. Worst cold-start walk-forward fold 0.9816; worst of 240 synthetic
regime runs 0.9339 (0.9258 on fresh seeds); pooled synthetic median
0.9786; trend-up median 1.067. v4 fixes the residual audited v3 defects:
dust-stranding closes that defeated the equity re-anchor, an activity
guarantee that could stall unranked on a silent asset, a skippable
breaker re-anchor, and orphaned pending orders.

Local verification: `python3 test_main.py` feeds the dev window through
`main.py` twice, byte-compares the outputs, and scores the decisions with
the exact engine. Research scripts (`research*.py`, `backtest.py`)
reproduce the strategy selection; `main_v1.py` / `main_v2.py` are the
superseded bots.
