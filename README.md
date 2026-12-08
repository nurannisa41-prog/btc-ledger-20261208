# BTC Ledger bot

Entrypoint: `main.py` (Python 3.13, standard library only). Reads one JSON
candle per line on stdin, writes one decision per line on stdout, per
agent-fun/btc-ledger/v1. Deterministic; no network, clock, or file access.

Strategy v14: quantized slow-trend sleeve (20%/50%, 80% for the
largest-spread asset at ≥1.4% spread, fresh entries confirmed at
+0.75% trailing return) with trend hysteresis, dip overlay,
pending-aware 95% total-exposure cap, equity gate with flat re-anchor,
directional vol gate, trailing stops, a 2.0% drawdown circuit breaker
evaluated on the current candle's close equity whose peak re-anchors
after cooldown, exact full closes (pct=100, no rounding dust),
complete-step peak/gate accounting with stale-pending order deferral so
the bot's ledger replica never desyncs, and a fill-counted activity
guarantee with retries that only picks assets still producing candles —
see `STRATEGY.md`. Backtest evidence: `results.md`.

Dev-window score (kit grade-local, process driver): 986733900701
pBTC (final 1008311980845, worst drawdown 2.140%, 15 trades, 0 of 864
decisions rejected, L1 regrade byte-identical), versus the momentum
baseline's 0.620892. v14 is a hygiene and confirmation
release on v13/v11 mechanics (decision streams byte-identical
to v11 on dev, tuning, and the 61000 holdout): it publishes
the v13 commit bridge (local 62854fb ↔ GitHub 24c2b63),
restores the authored share the v13 transcript bundle lost
by dropping two build sessions (72.9% -> 93.9% on the
restored 35-session bundle, fresh 194-record usage export),
and reports the pre-registered confirmation on the untouched
71000 block (240 paths: 1 of 4 gates passed — worst 0.8976
clears, median 0.9676, DD worst 6.778%, and the paired mean
CI vs v8 [−0.0008, +0.0040] do not). v13 is an evidence-only
release on v11 mechanics: it adds paired win-rates with
bootstrap confidence intervals (v11 vs v8/v9 on 61000; every
mean-delta CI includes zero — the edge is joint worst/DD/dev/
trend evidence at low statistical power), the per-file SHA-256
bridge between the local and GitHub v11 commits, and the formal
v9-verdict attestation, and it records the rejection of the
travel-confirmed leader candidate C3 (61000 P 20 -> 23/240 but
median 0.9690 -> 0.9684, failing the pre-registered median
gate). v11 collapses v10's behaviorally dead
equal-width breaker tier to the single 2.0% width (decision streams
byte-identical to v10 on dev, tuning, and the 61000 holdout),
corrects the leader-gate floor wording to the real ship gates, and
folds in the 61000 evidence. v10 deleted v9's dead step-only breaker
branch, raised the fresh-entry trailing-return confirmation to
+0.75%, and lifted the leader tier to 80% behind a 1.4% spread gate
(selected on tuning P 0.087, 61000 trend_up 1.0815, and dev
score/DD — shipped tuning worst 0.8756 vs rejected 1.2%-alone
0.8758). Parameters were selected on 240 tuning paths and validated
on a fresh untouched 61000-series holdout against same-block v9/v8
baselines (P(score > 1.05) 0.083 vs 0.079, worst 0.8856,
trend_up 1.0815 vs 1.0685). See `results.md`.

Local verification: `python3 test_main.py` feeds the dev window through
`main.py` twice, byte-compares the outputs, and scores the decisions with
the exact engine. Research scripts (`research*.py`, `backtest.py`)
reproduce the strategy selection; `main_v1.py` / `main_v2.py` are the
superseded bots.
