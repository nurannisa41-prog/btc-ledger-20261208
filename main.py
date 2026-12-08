"""BTC Ledger bot v14: quantized slow-trend sleeve with dip overlay, equity gate,
directional vol gate, trailing stops, pending-aware total-exposure cap, a
re-anchoring drawdown circuit breaker, and a fill-counted activity guarantee.

v14 is a hygiene and confirmation release on v13/v11 mechanics:
no trading parameter or guard changed, and decision streams are
byte-identical to v11 on dev, tuning, and the 61000 holdout. It
publishes the per-file SHA-256 + git blob bridge for the v13
commits (local 62854fb, GitHub 24c2b63), restores the authored
share the v13 transcript bundle lost by dropping two build
sessions (72.9% -> 93.9% on the restored bundle; fresh usage
export, 194 priced records), and reports the pre-registered
confirmation run on the untouched 71000-series block (240
paths, v13 vs v8/v9 same-block): 1 of 4 acceptance gates
passed — worst 0.8976 clears its gate, median 0.9676, DD worst
6.778%, and the paired mean CI vs v8 do not — stated plainly
in results.md. v13 is an evidence-only release on v11 mechanics: no trading
parameter or guard changed, and decision streams are byte-identical
to v11 on dev, tuning, and the 61000 holdout. It folds in the
paired pathwise win-rates with bootstrap confidence intervals
(v11 vs v8/v9 on 61000), the per-file SHA-256 bridge between the
local and GitHub v11 commits, and the formal v9-verdict attestation.
Two mechanics candidates were evaluated and rejected on
pre-registered gates before this release: the rebound re-entry
sleeve (v12, negative in both forms; no rebound symbols remain)
and the travel-confirmed leader C3 (leader 80% also at spread
>= 0.8% with 48-step trailing return >= +3.0%), which lifted
61000 P(score > 1.05) from 20/240 to 23/240 but lowered the 61000
median from 0.9690 to 0.9684 and the mean by 0.0006, failing the
pre-registered median gate; it is not shipped. v11 is a hygiene
and evidence release over v10 with no trading
parameter or guard changed: the behaviorally dead profit-tiered
breaker width is collapsed to the single shipped 2.0% width (the
tier returned 2.0% on both branches, so decision streams are
byte-identical to v10 on dev, tuning, and the 61000 holdout), the
leader-gate floor wording is corrected to the real ship gates and
discriminators, and the 61000 evidence is folded into STRATEGY.md
and results.md. v10 applies the v9 audit's fixes: the dead step-only breaker branch
is removed outright (its mode was grid-priced in v9 and rejected;
the shipped per-candle check is now the only breaker path), fresh
entries require a stronger trailing-return confirmation (+0.75%
instead of +0.5%), and the leader tier rises to 80% only behind a 1.4%
EMA-spread gate (the shipped arm was selected on tuning P held at
0.087, 61000 trend_up 1.0815, and dev score/DD, not on a tuning-floor
claim; its tuning worst 0.8756 is below the rejected 1.2%-alone
arm's 0.8758). v9 applies the v8 audit's fixes: both equity re-anchors now require
equity below eq_ema (a profitable exit no longer snaps eq_ema up and
erases the gate's profit cushion), the unreachable complete-step
breaker sweep is removed (a step-only breaker mode and wider
profit-tiered breaker widths were grid-priced against the per-candle
check and rejected on tail cost; the tier structure that remained
with equal 2.0% widths is collapsed to the single width in v11). v8 repaired two state-machine regressions an
independent audit found in
v7's complete-step breaker sweep. First, the sweep ran before the
post-cooldown peak re-anchor and re-fired on the stale peak every step
after cooldown expiry, pushing the cooldown forward forever: after any
>= 2.0% drawdown breaker event the bot never re-entered (permanent
lockout), which flattered v7's worst-path numbers. Second, the fast
equity re-anchor tested drawdown against the already re-anchored peak,
so one step after a peak re-anchor it read 0.0% and collapsed the
72-step post-crash equity shield to ~17 steps. v8 re-anchors the peak
before the sweep tests it (the sweep can still catch a breach the
per-candle check missed, but cannot re-arm on a stale peak), records
each exit's drawdown from peak at exit time, and lets the fast
re-anchor fire only for exits recorded below 0.8% drawdown, after at
least 4 flat steps, and never within 72 steps of a breaker event whose
realized drawdown reached 1.0%. v7's numbers are void (lockout-
confounded); v8 was selected on 240 tuning paths and accepted on a
brand-new untouched 240-path holdout. v9 keeps v8's repairs and
adds the fixes below, tightens the fast re-anchor's exit-drawdown
bound to 0.5% (dev churn 22 -> 15 trades at equal tail), and keeps
v6's fixes over v5:

  - Full closes emit pct=100. The ledger clamps an excess sell pct to the
    whole position, so a full close liquidates exactly the position even
    when the asset gaps up between the decision close and the fill open.
    (v5's ceil(cur_pct) could leave real-ledger dust while the bot's
    internal quantity read zero.)
  - Peak and equity-gate accounting run on complete-step equity only
    (snapshotted at step start, after every asset's previous-step fill is
    known). The breaker test itself stays live on the current close.
  - Buys and partial sells are deferred one step while another asset has
    an unapplied pending fill from the previous step. The ledger fills
    pending orders at step start; the bot learns other assets' opens only
    when their candles arrive, so sizing an order in that window would
    use equity the ledger does not have and desync the bot's replica.
    Full closes (pct=100) are equity-independent and never deferred.
  - Leader concentration: the single highest-spread qualifying asset
    whose EMA spread is at least twice the strong threshold may size to
    80% within the 95% cap when its spread clears 1.4%, so a one-asset breakout does not need a
    second alt trending in parallel to use the cap. (Unqualified leader-tier
    concentration and a trend-verified early equity re-anchor were both
    grid-tested and rejected: the re-anchor breached the worst-path
    floor in every tested form, including a tightened variant, because
    stabilization proofs still fire inside ongoing crashes.)

Parameters were selected on 240 tuning paths only (maximize P(score >
1.05) + trend_up median) and validated on a separate untouched 240-path
holdout (see STRATEGY.md); v5's selection had reused its fresh block in
the objective, so v6 re-measured everything honestly, and v8 repeats
that discipline on a fresh seed block because v7's grid was confounded
by its lockout regression.

Strategy (see STRATEGY.md for the full description and backtest evidence):
  - Per asset, a sleeve position is held only in a confirmed slow uptrend:
    EMA(16) above EMA(64), close at/above EMA(64), and trailing return
    above +0.75%. EMAs are bias-corrected weighted means, so the trend test
    is live after 24 closes instead of waiting for a full 64-candle
    window; the trailing-return window adapts to the closes available
    (min 16).
    Base size 20% of holdings; 50% when the EMA spread exceeds 0.4% of
    price (strong trend); 80% for the single qualified leader asset behind a 1.4% spread gate
    (see leader concentration below).
  - Trend hysteresis: the sleeve turns on only after the raw trend test
    passes on 2 consecutive candles of that asset, and turns off only
    after it fails on 2 consecutive candles. Breaker, vol, and trailing
    stop exits bypass the hysteresis and fire immediately. The trailing
    return gate is asymmetric too: entries need >= +0.75%, exits wait
    until it falls below 0.
  - Dip overlay: while the sleeve is active in an established uptrend
    (trailing return >= +1%), a close more than 1.5 sigma below the
    rolling 24-candle mean raises the target to 50% until the price
    recovers to the mean.
  - Targets are quantized to {0, 20, 50, 80}% and trades fire only on >=19%
    adjustments, full closes, or fresh >=20% entries: the 20% minimum trade
    would otherwise churn sub-20% rebalances.
  - Total exposure across assets is capped at 95% of holdings, counting
    pending (decided, not yet filled) orders toward the cap so same-step
    entries cannot stack past it.
  - Equity gate: no new buys while total holdings are below their own
    EMA (alpha 0.04); exits and trims still fire. After 72 consecutive
    flat steps the gate re-anchors to current holdings, so it cannot
    lock out re-entry forever after a small realized loss. A fast
    re-anchor shortens that wait only after a non-breaker exit: the
    exit's drawdown from peak, recorded when the book went flat, must
    be under 0.5%, at least 4 flat steps must have passed, and no
    breaker event with realized drawdown >= 1.0% may sit within the
    last 72 steps, so the fast path can never shorten the post-crash
    shield. Full closes sell the entire position exactly, so no
    rounding dust can keep the book non-flat and defeat that re-anchor.
  - Vol gate (directional): while 24-step return volatility exceeds 0.6%
    and the trailing 24-step return is below +0.2%, the sleeve closes;
    high vol with a stronger trailing return only caps the target at the
    20% base instead of forcing an exit mid-rally.
  - Trailing stop: a position closes if price falls 4% from its peak close
    since entry, with a 24-step re-entry cooldown for that asset.
  - Circuit breaker: if total holdings fall 2.0% below their peak,
    everything is sold and nothing opens for 16 steps. (Wider
    profit-tiered widths and a step-only breaker evaluation were
    grid-tested and rejected on tail cost; v11 keeps the single
    2.0% width with no tier branch.) The breaker is
    evaluated on the current candle's close equity (after the close is
    booked), not on a pre-fill snapshot from the previous step, so the
    liquidation decision uses the freshest data the ledger allows; the
    fill itself still lands at the next candle's open. When the cooldown
    expires the peak re-anchors to current holdings, so a realized loss
    cannot re-arm the breaker forever and lock the bot out of a recovery.
  - Activity guarantee: the bar needs at least one filled trade. Fills are
    counted when orders actually settle, not when they are emitted. If no
    fill has happened by step 250, the bot buys 20% of the asset with the
    strongest trailing 16-step return among assets still producing
    candles, retries if that order is rejected
    (e.g. its fill candle is missing), and sells two steps after the buy
    fills.

The bot replicates the ledger exactly (integer pBTC arithmetic, fills at the
next candle's open, 0.3% fee) so its sizing decisions use the same total
holdings the replay computes. Deterministic: no randomness, no clock, no I/O
beyond stdin/stdout. Python 3.13 standard library only.
"""

import json
import math
import sys

STEP_MS = 15 * 60_000
PBTC_PER_BTC = 10 ** 12
QTY_PER_UNIT = 10 ** 12
FEE_NUM = 9970
FEE_DEN = 10000
ASSETS = ("ETH", "SOL", "RAY")

# Strategy parameters (chosen on walk-forward folds + synthetic regime stress
# and confirmed on fresh seeds; see STRATEGY.md).
EMA_FAST = 16
EMA_SLOW = 64
TREND_MIN_CLOSES = 24
TREND_CONFIRM = 2
BASE_PCT = 20
STRONG_PCT = 50
STRONG_SPREAD = 0.004
TRAIL_MIN_RET = 0.0075
TRAIL_N = 48
TRAIL_MIN_N = 16
DIP_N = 24
DIP_SIGMA = 1.5
DIP_PCT = 50
TOTAL_CAP_PCT = 95
VOL_MAX = 0.006
VOL_N = 24
TRAIL_STOP = 0.04
TRAIL_COOLDOWN = 24
DD_BREAK_PCT = 2.0
COOLDOWN_STEPS = 16
EQ_EMA_ALPHA = 0.04
EQ_REANCHOR_STEPS = 72
EQ_FAST_REANCHOR = 1
EQ_FAST_MIN_FLAT = 4
EQ_FAST_MAX_EXIT_DD = 0.5
EQ_SHIELD_DD = 1.0
LEADER_PCT = 80
LEADER_LIFT_SPREAD = 0.014
LEADER_SPREAD_MULT = 2.0
LEADER_HOLD_SPREAD = 0.006
LEADER_BEAT_MARGIN = 0.002
FORCE_STEP = 250
FORCE_RETRY_STEPS = 3
MIN_PCT = 20
MAX_PCT = 100

HOLD = {"action": "hold"}


def value(qty, price):
    return qty * price // QTY_PER_UNIT


def after_fee(amount):
    return amount * FEE_NUM // FEE_DEN


class AssetState:
    __slots__ = ("closes", "ema_fast", "ema_slow", "dip", "peak_px",
                 "trail_out", "pending_side", "pending_amount", "pending_t",
                 "pending_step", "last_step",
                 "trend_on", "trend_streak", "ema_n", "_raw_f", "_raw_s")

    def __init__(self):
        self.closes = []
        self.ema_fast = None
        self.ema_slow = None
        self.ema_n = 0
        self.dip = False
        self.peak_px = 0
        self.trail_out = -1
        self.pending_side = None
        self.pending_amount = 0
        self.pending_t = 0
        self.pending_step = -1
        self.last_step = -1
        self.trend_on = False
        self.trend_streak = 0

    def update_ema(self, close_price):
        """Bias-corrected EMAs: raw accumulators start at 0 and are divided
        by (1 - (1-k)^n), so the averages are proper weighted means from
        the first closes instead of being anchored to the seed price."""
        self.ema_n += 1
        kf = 2.0 / (EMA_FAST + 1)
        ks = 2.0 / (EMA_SLOW + 1)
        if self.ema_fast is None:
            self._raw_f = 0.0
            self._raw_s = 0.0
        self._raw_f += kf * (close_price - self._raw_f)
        self._raw_s += ks * (close_price - self._raw_s)
        self.ema_fast = self._raw_f / (1 - (1 - kf) ** self.ema_n)
        self.ema_slow = self._raw_s / (1 - (1 - ks) ** self.ema_n)

    def raw_trend_up(self):
        return (
            len(self.closes) >= TREND_MIN_CLOSES
            and self.ema_fast is not None
            and self.ema_fast > self.ema_slow
            and self.closes[-1] >= self.ema_slow
        )

    def update_trend(self):
        """Hysteresis: flip the sleeve state only after TREND_CONFIRM
        consecutive raw readings on the other side, so a one-candle
        crossover cannot open or close a position. Breaker, vol, and
        trailing-stop exits bypass this and fire immediately."""
        raw = self.raw_trend_up()
        if raw == self.trend_on:
            self.trend_streak = 0
            return
        self.trend_streak += 1
        if self.trend_streak >= TREND_CONFIRM:
            self.trend_on = raw
            self.trend_streak = 0

    def mu_sd(self):
        w = self.closes[-DIP_N:]
        mu = sum(w) / len(w)
        var = sum((x - mu) ** 2 for x in w) / len(w)
        return mu, math.sqrt(var)

    def vol(self):
        if len(self.closes) < 9:
            return None
        rets = [math.log(self.closes[i] / self.closes[i - 1])
                for i in range(len(self.closes) - VOL_N, len(self.closes))
                if i >= 1]
        if len(rets) < 8:
            return None
        m = sum(rets) / len(rets)
        var = sum((r - m) ** 2 for r in rets) / len(rets)
        return math.sqrt(var)

    def trail_ret(self, n):
        if len(self.closes) <= n:
            return None
        return self.closes[-1] / self.closes[-1 - n] - 1.0

    def sleeve_trail_ret(self):
        """Trailing return over up to TRAIL_N closes, live once TRAIL_MIN_N
        closes exist (cold-start mitigation)."""
        n = min(TRAIL_N, len(self.closes) - 1)
        if n < TRAIL_MIN_N:
            return None
        return self.closes[-1] / self.closes[-1 - n] - 1.0


class Bot:
    def __init__(self):
        self.btc = PBTC_PER_BTC
        self.qty = {a: 0 for a in ASSETS}
        self.latest = {}
        self.assets = {a: AssetState() for a in ASSETS}
        self.t0 = None
        self.step = -1
        self.current_t = 0
        self.peak = PBTC_PER_BTC
        self.last_equity = PBTC_PER_BTC
        self.step_equity = PBTC_PER_BTC
        self.eq_ema = None
        self.flat_steps = 0
        self.flat_until = -1
        self.peak_reanchored = True
        self.fills = 0
        self.force_state = 0  # 0 need a fill, 1 buy emitted, 2 sell emitted, 3 done
        self.force_asset = None
        self.force_step = -1
        self.force_fill_step = -1
        self.leader_asset = None
        self.was_flat = True
        self.exit_dd = None
        self.breaker_step = -10 ** 9
        self.breaker_dd = 0.0

    def equity(self):
        total = self.btc
        for a in ASSETS:
            q = self.qty[a]
            if q > 0:
                total += value(q, self.latest[a])
        return total

    def weight_pct(self, asset):
        e = self.equity()
        if e <= 0 or self.qty[asset] <= 0:
            return 0.0
        return value(self.qty[asset], self.latest[asset]) * 100.0 / e

    def eff_weight_pct(self, asset):
        """Settled weight plus pending orders, so same-step decisions see
        each other's exposure before any of them fills."""
        e = self.equity()
        if e <= 0:
            return 0.0
        st = self.assets[asset]
        w = self.weight_pct(asset)
        if st.pending_side == "buy":
            w += st.pending_amount * 100.0 / e
        elif st.pending_side == "sell" and asset in self.latest:
            w -= value(st.pending_amount, self.latest[asset]) * 100.0 / e
        return max(0.0, w)

    def order_to_pct(self, asset, target_pct):
        """Buy/sell toward target_pct percent of holdings; returns a decision or None."""
        e = self.equity()
        if e <= 0:
            return None
        st = self.assets[asset]
        if target_pct <= 0:
            # Full close: sell the entire position exactly. pct=100 makes
            # the ledger clamp the sell to the whole position (its sell
            # quantity is min(floor(equity*pct/100 * QTY / close), qty)),
            # so the close liquidates everything even if the asset gaps
            # up between the decision close and the fill open. A
            # ceil(cur_pct) pct can liquidate less than the position and
            # strand real-ledger dust while the internal quantity reads
            # zero, desyncing every later sizing decision.
            if self.qty[asset] <= 0:
                return None
            pct = MAX_PCT
            st.pending_side = "sell"
            st.pending_amount = self.qty[asset]
            st.pending_t = self.current_t
            st.pending_step = self.step
            return {"action": "sell", "pct": pct}
        cur_pct = self.weight_pct(asset)
        diff = target_pct - cur_pct
        if abs(diff) < 2.0:
            return None
        if diff > 0:
            pct = int(round(diff))
            pct = max(MIN_PCT, min(MAX_PCT, pct))
            spend = e * pct // 100
            waiting = sum(
                s.pending_amount for s in self.assets.values() if s.pending_side == "buy"
            )
            if spend > self.btc - waiting:
                afford = (self.btc - waiting) * 100 // e
                if afford < MIN_PCT:
                    return None
                pct = int(afford)
                spend = e * pct // 100
            st.pending_side = "buy"
            st.pending_amount = spend
            st.pending_t = self.current_t
            st.pending_step = self.step
            return {"action": "buy", "pct": pct}
        pct = int(round(-diff))
        pct = max(MIN_PCT, min(MAX_PCT, pct))
        want = e * pct // 100
        q = want * QTY_PER_UNIT // self.latest[asset]
        if q == 0 or self.qty[asset] <= 0:
            return None
        st.pending_side = "sell"
        st.pending_amount = min(q, self.qty[asset])
        st.pending_t = self.current_t
        st.pending_step = self.step
        return {"action": "sell", "pct": pct}

    def emit_q(self, asset, target_pct):
        """Quantized emitter: trade only on >=19% adjustments, full closes,
        or fresh >=20% entries (the 20% minimum trade churns smaller moves).

        Buys and partial sells are deferred while another asset's
        previous-step fill is still unapplied: their quantities derive
        from equity, and the ledger's equity already includes that fill
        at an open this bot has not seen. Full closes emit pct=100,
        which the ledger clamps to the whole position regardless of
        equity, so they are never deferred."""
        cur = self.weight_pct(asset)
        if target_pct <= 0:
            if cur > 0:
                d = self.order_to_pct(asset, 0)
                return d if d is not None else HOLD
            return HOLD
        if self._stale_pending(asset):
            return HOLD
        if cur == 0.0:
            if target_pct >= MIN_PCT:
                d = self.order_to_pct(asset, target_pct)
                return d if d is not None else HOLD
            return HOLD
        diff = target_pct - cur
        if abs(diff) >= 19.0:
            d = self.order_to_pct(asset, target_pct)
            return d if d is not None else HOLD
        return HOLD

    def apply_pending(self, asset, t, open_price):
        st = self.assets[asset]
        if st.pending_side is None:
            return
        side, amount, decided_t = st.pending_side, st.pending_amount, st.pending_t
        st.pending_side = None
        st.pending_amount = 0
        if t != decided_t + STEP_MS:
            return  # no candle at the next step: the order was rejected
        if side == "buy":
            q = after_fee(amount) * QTY_PER_UNIT // open_price
            if q > 0:
                self.btc -= amount
                self.qty[asset] += q
                self.fills += 1
                if self.force_state == 1 and asset == self.force_asset:
                    self.force_state = 2
                    self.force_fill_step = self.step
        else:
            gross = value(amount, open_price)
            self.btc += after_fee(gross)
            self.qty[asset] -= amount
            self.fills += 1
            if self.force_state == 2 and asset == self.force_asset:
                self.force_state = 3

    def on_step_start(self, step):
        # Orphan-pending sweep: an order decided at step s fills at s+1 or
        # is rejected. If its asset produced no candle since, apply_pending
        # never ran and the stale pending would keep distorting the
        # exposure cap; clear it once its fill window has passed.
        for a in ASSETS:
            st = self.assets[a]
            if st.pending_side is not None and step > st.pending_step + 1:
                st.pending_side = None
                st.pending_amount = 0
        # Complete-step equity snapshot: last_equity here is the previous
        # step's closing equity with every asset marked. Peak and the
        # equity gate read only this snapshot, never the partially-marked
        # equity of a step still in progress.
        self.step_equity = self.last_equity
        if self.step_equity > self.peak:
            self.peak = self.step_equity
        e = self.step_equity
        self.eq_ema = e if self.eq_ema is None else e * EQ_EMA_ALPHA + self.eq_ema * (1 - EQ_EMA_ALPHA)
        flat_now = all(self.qty[a] == 0 for a in ASSETS) and all(
            self.assets[a].pending_side is None for a in ASSETS
        )
        if flat_now and not self.was_flat:
            # Exit event: record the drawdown from peak NOW, while the
            # peak is still the pre-exit peak. The fast re-anchor below
            # must judge the exit by this recorded value, never by a
            # drawdown recomputed after the peak has re-anchored (that
            # reads 0.0% and would collapse the post-crash shield).
            self.exit_dd = (self.peak - e) * 100.0 / self.peak if self.peak > 0 else 0.0
            if step - self.breaker_step <= COOLDOWN_STEPS + 2:
                # This flat transition is the breaker liquidation settling:
                # the exit drawdown is the event's realized drawdown.
                self.breaker_dd = self.exit_dd
        self.was_flat = flat_now
        # Peak re-anchor BEFORE the breaker sweep: once the cooldown of
        # a breaker event expires, the peak re-anchors to current
        # holdings exactly once, so the sweep below tests drawdown
        # against the fresh peak and cannot re-arm on the stale peak
        # (v7's sweep ran first and re-fired every step after expiry,
        # a permanent lockout). >= with a once-per-event flag, so a
        # step with no candles cannot skip the re-anchor.
        if self.flat_until >= 0 and step >= self.flat_until + 1 and not self.peak_reanchored:
            self.peak = e
            self.peak_reanchored = True
        # No step-start breaker sweep: the per-candle check evaluated
        # this same closing equity at the end of the previous step, so
        # a step-start re-test could never fire (v8 shipped such a dead
        # sweep; a step-only evaluation mode was grid-priced in v9 and
        # rejected on tail cost, and its branch is removed in v10).
        # Equity-gate re-anchor: both paths require e < eq_ema -- a
        # re-anchor only clears a below-EMA lockout; snapping eq_ema UP
        # to equity after a profitable exit would erase the accumulated
        # profit cushion and let the next trade's fee flip the gate.
        # While flat, eq_ema decays toward equity
        # from above and stays fractionally above it forever, which would
        # lock out re-entry after any small realized loss. After
        # EQ_REANCHOR_STEPS flat steps the gate re-anchors to current
        # holdings. The fast path shortens that wait only for exits
        # recorded under EQ_FAST_MAX_EXIT_DD drawdown (fee nicks and
        # trend exits, not crashes), after EQ_FAST_MIN_FLAT flat steps,
        # and never within EQ_REANCHOR_STEPS of a breaker event whose
        # realized drawdown reached EQ_SHIELD_DD: the 72-step post-crash
        # shield is not negotiable.
        if flat_now:
            self.flat_steps += 1
            if self.flat_steps >= EQ_REANCHOR_STEPS and e < self.eq_ema:
                self.eq_ema = e
                self.flat_steps = 0
                self.exit_dd = None
            elif (EQ_FAST_REANCHOR and e < self.eq_ema and step > self.flat_until
                    and self.flat_steps >= EQ_FAST_MIN_FLAT
                    and self.exit_dd is not None
                    and self.exit_dd < EQ_FAST_MAX_EXIT_DD
                    and not (self.breaker_dd >= EQ_SHIELD_DD
                             and step - self.breaker_step < EQ_REANCHOR_STEPS)):
                self.eq_ema = e
                self.flat_steps = 0
                self.exit_dd = None
        else:
            self.flat_steps = 0
        self._update_leader(step)

    def _fire_breaker(self, step, dd_pct):
        self.flat_until = step + COOLDOWN_STEPS
        self.peak_reanchored = False
        self.breaker_step = step
        self.breaker_dd = dd_pct
        for a in ASSETS:
            self.assets[a].dip = False

    def _breaker_check(self, step):
        """Circuit breaker on the current candle's close equity. Called
        after the close is booked (not from the pre-fill step-start
        snapshot), so a breach visible at this close liquidates at the
        next open instead of one step later. The peak it tests against
        updates only on complete-step equity (on_step_start), so a
        partially-marked mid-step equity cannot inflate the peak."""
        e = self.last_equity
        if self.peak > 0:
            dd_pct = (self.peak - e) * 100.0 / self.peak
            if dd_pct >= DD_BREAK_PCT and step > self.flat_until:
                self._fire_breaker(step, dd_pct)

    def gated(self):
        # Complete-step equity only: a mid-step partial mark (some assets
        # at this step's close, others at the previous) must not flip
        # the gate for assets processed later in the same step.
        return self.eq_ema is not None and self.step_equity < self.eq_ema

    def _stale_pending(self, asset):
        """True while another asset has a pending order from a previous
        step whose fill this bot has not applied yet. The ledger fills
        it at this step's open, which the bot learns only when that
        asset's candle arrives; sizing a buy or partial sell before
        then would use equity the ledger does not have."""
        for a in ASSETS:
            if a == asset:
                continue
            st = self.assets[a]
            if st.pending_side is not None and st.pending_step < self.step:
                return True
        return False

    def _update_leader(self, step):
        """Leader state from completed-step spreads, refreshed once per
        step at step start (every asset's closes run through the
        previous step, so no asset can claim leadership on a fresher
        spread than another's -- the intra-step dual-leader race is
        structurally impossible). Only assets with a candle within the
        last 2 steps are eligible, so a stalled feed cannot block
        leadership. Hysteresis: the holder keeps the leader tier while
        its spread stays >= LEADER_HOLD_SPREAD and no rival beats it
        by LEADER_BEAT_MARGIN; entry needs spread >= 2x the strong
        threshold. Without hysteresis the 80<->50 boundary sits
        exactly on the 19% rebalance trigger and churns fees."""
        spreads = {}
        for a in ASSETS:
            st = self.assets[a]
            if (not st.trend_on or not st.closes or st.ema_fast is None
                    or st.last_step < step - 2):
                continue
            spreads[a] = (st.ema_fast - st.ema_slow) / st.closes[-1]
        cur = self.leader_asset
        if cur in spreads and spreads[cur] >= LEADER_HOLD_SPREAD:
            beaten = any(sp > spreads[cur] + LEADER_BEAT_MARGIN
                         for a, sp in spreads.items() if a != cur)
            if not beaten:
                return
        best, best_sp = None, None
        for a in ASSETS:
            if a in spreads and (best_sp is None or spreads[a] > best_sp):
                best, best_sp = a, spreads[a]
        self.leader_asset = best if (best_sp is not None
                                     and best_sp >= STRONG_SPREAD * LEADER_SPREAD_MULT) else None

    def _is_leader(self, asset):
        return self.leader_asset == asset

    def target_pct(self, step, asset):
        st = self.assets[asset]
        if step <= self.flat_until or step <= st.trail_out:
            return 0
        if not st.trend_on:
            return 0
        vol_capped = False
        v = st.vol()
        if v is not None and v > VOL_MAX:
            tr24 = st.trail_ret(VOL_N)
            if tr24 is not None and tr24 < 0.002:
                return 0
            vol_capped = True
        tr = st.sleeve_trail_ret()
        # Asymmetric trail thresholds: enter at >= +0.75%, exit only below 0,
        # so hovering near the entry line cannot churn full closes. (The
        # EMA spread below only sizes the sleeve 20/50/80%; it is not
        # an entry condition.)
        trail_ok = tr is not None and (
            tr >= TRAIL_MIN_RET or (self.weight_pct(asset) > 0 and tr >= 0.0)
        )
        if not trail_ok:
            t = 0
        else:
            t = BASE_PCT
            spread = (st.ema_fast - st.ema_slow) / st.closes[-1]
            if spread >= STRONG_SPREAD:
                t = STRONG_PCT
                if (LEADER_PCT > STRONG_PCT and self._is_leader(asset)
                        and spread >= LEADER_LIFT_SPREAD):
                    # Leader concentration: the single strongest-spread
                    # asset may use more of the cap, so a one-asset
                    # breakout is not starved waiting for a second alt.
                    # The 80% tier sits behind LEADER_LIFT_SPREAD. On
                    # tuning, ungated/@1.0% arms posted worst 0.8727
                    # and @1.2% alone 0.8758; the shipped @1.4% arm
                    # posted 0.8756, so no tuning-floor claim separates
                    # them. The discriminators were tuning P (0.087
                    # shipped vs 0.079 @1.2%), 61000 trend_up (1.0815
                    # vs 1.0578-1.0634), and dev score/DD. (An 85%
                    # solo tier was grid-tested earlier and pruned.)
                    t = LEADER_PCT
        if vol_capped:
            t = min(t, BASE_PCT)
        mu, sd = st.mu_sd()
        if st.closes[-1] < mu - DIP_SIGMA * sd:
            st.dip = True
        elif st.closes[-1] >= mu:
            st.dip = False
        if st.dip and t > 0 and tr is not None and tr >= 0.01:
            t = max(t, DIP_PCT)
            if vol_capped:
                t = min(t, BASE_PCT)
        others = sum(self.eff_weight_pct(x) for x in ASSETS if x != asset)
        t = min(t, max(0.0, TOTAL_CAP_PCT - others))
        if 0 < t < MIN_PCT:
            if self.weight_pct(asset) == 0 and others + MIN_PCT <= TOTAL_CAP_PCT + 0.1:
                t = MIN_PCT
            elif self.weight_pct(asset) > 0:
                t = self.weight_pct(asset)
            else:
                t = 0
        if self.gated():
            t = min(t, self.weight_pct(asset))
        return t

    def force_decide(self, step, asset):
        """Activity guarantee driven by settled fills, with retries when an
        emitted order is rejected (missing fill candle)."""
        if self.force_state == 0:
            if self.fills > 0:
                self.force_state = 3
                return None
            if step < FORCE_STEP:
                return None
            # Pick among assets with a recent candle (this step or within
            # 2 steps). A leader whose candles stopped would otherwise be
            # picked forever and never trade, stalling the guarantee; the
            # freshness window ages it out within 3 steps.
            fresh = [a for a in ASSETS if self.assets[a].last_step >= step - 2]
            if not fresh:
                fresh = [max(ASSETS, key=lambda a: self.assets[a].last_step)]
            best, best_r = None, None
            for a in fresh:
                r = self.assets[a].trail_ret(16)
                if r is not None and (best_r is None or r > best_r):
                    best, best_r = a, r
            if best is None:
                best = asset if asset in fresh else fresh[0]
            if asset == best:
                d = self.emit_q(asset, MIN_PCT)
                if d != HOLD:
                    self.force_state = 1
                    self.force_asset = asset
                    self.force_step = step
                return d
            return HOLD
        if self.force_state == 1:
            if step >= self.force_step + FORCE_RETRY_STEPS and self.fills == 0:
                # The buy never settled (rejected): pick again and retry.
                self.force_state = 0
                self.force_asset = None
                return self.force_decide(step, asset)
            return HOLD
        if self.force_state == 2:
            if asset == self.force_asset and step >= self.force_fill_step + 2:
                return self.emit_q(asset, 0)
            return HOLD
        return None

    def decide(self, line):
        try:
            c = json.loads(line)
        except (ValueError, RecursionError):
            return HOLD
        if not isinstance(c, dict):
            return HOLD
        asset, t = c.get("asset"), c.get("t")
        open_s, close_s = c.get("open"), c.get("close")
        if asset not in self.assets or type(t) is not int:
            return HOLD
        if not (
            isinstance(open_s, str) and open_s.isascii() and open_s.isdigit()
            and isinstance(close_s, str) and close_s.isascii() and close_s.isdigit()
            and len(open_s) <= 20 and len(close_s) <= 20
        ):
            return HOLD
        open_price, close_price = int(open_s), int(close_s)
        if open_price <= 0 or close_price <= 0:
            return HOLD

        if self.t0 is None:
            self.t0 = t
        step = (t - self.t0) // STEP_MS
        if step != self.step:
            if self.step >= 0:
                self.last_equity = self.equity()
            self.step = step
            self.on_step_start(step)
        self.current_t = t

        self.apply_pending(asset, t, open_price)
        self.latest[asset] = close_price
        st = self.assets[asset]
        st.last_step = step
        st.closes.append(close_price)
        st.update_ema(close_price)
        st.update_trend()
        self.last_equity = self.equity()
        self._breaker_check(step)

        # Trailing stop.
        if self.qty[asset] > 0:
            if close_price > st.peak_px:
                st.peak_px = close_price
            if st.peak_px > 0 and close_price < st.peak_px * (1 - TRAIL_STOP):
                st.trail_out = step + TRAIL_COOLDOWN
                st.peak_px = 0
                st.dip = False
                return self.emit_q(asset, 0)
        else:
            st.peak_px = 0

        # Activity guarantee: at least one filled trade is required to rank.
        fd = self.force_decide(step, asset)
        if fd is not None:
            return fd

        return self.emit_q(asset, self.target_pct(step, asset))


def main():
    bot = Bot()
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(bot.decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
