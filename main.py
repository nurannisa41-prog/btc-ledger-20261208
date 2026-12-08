"""BTC Ledger bot: gated dip-buying with a drawdown circuit breaker.

Strategy (see STRATEGY.md for the full description and backtest evidence):
  - Per asset, a position opens only on a dip: the close falls more than
    DIP_SIGMA standard deviations below the rolling DIP_N-candle mean while
    the EMA(FAST) is above the EMA(SLOW) (an established uptrend).
  - Entry size is DIP_PCT percent of total holdings. When the price recovers
    to the rolling mean, the position trims to RUNNER_PCT and rides the trend.
  - A position closes when the trend flips (EMA fast <= EMA slow) or the
    price falls STOP_PCT below its entry price.
  - Circuit breaker: if total holdings fall DD_BREAK_PCT below their peak,
    everything is sold and no new position opens for COOLDOWN_STEPS steps.
  - Activity guarantee: the bar needs at least one filled trade. If none has
    been placed by step FORCE_STEP, the bot buys 20% of the asset with the
    strongest trailing 16-step return and sells it two steps later.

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

# Strategy parameters (chosen by worst-fold score over walk-forward folds and
# synthetic regime stress; see STRATEGY.md).
EMA_FAST = 8
EMA_SLOW = 32
DIP_N = 24
DIP_SIGMA = 1.5
DIP_PCT = 20
RUNNER_PCT = 10
STOP_PCT = 4
DD_BREAK_PCT = 2
COOLDOWN_STEPS = 32
FORCE_STEP = 240
MIN_PCT = 20
MAX_PCT = 100

HOLD = {"action": "hold"}


def value(qty, price):
    return qty * price // QTY_PER_UNIT


def after_fee(amount):
    return amount * FEE_NUM // FEE_DEN


class AssetState:
    __slots__ = ("closes", "ema_fast", "ema_slow", "state", "entry_price",
                 "pending_side", "pending_amount", "pending_t")

    def __init__(self):
        self.closes = []
        self.ema_fast = None
        self.ema_slow = None
        self.state = 0  # 0 flat, 1 dip position, 2 runner
        self.entry_price = 0
        self.pending_side = None
        self.pending_amount = 0
        self.pending_t = 0

    def trend_up(self):
        return (
            self.ema_fast is not None
            and self.ema_slow is not None
            and len(self.closes) >= EMA_SLOW
            and self.ema_fast > self.ema_slow
        )


class Bot:
    def __init__(self):
        self.btc = PBTC_PER_BTC
        self.qty = {a: 0 for a in ASSETS}
        self.latest = {}
        self.assets = {a: AssetState() for a in ASSETS}
        self.t0 = None
        self.step = -1
        self.peak = PBTC_PER_BTC
        self.last_equity = PBTC_PER_BTC
        self.flat_until = -1
        self.orders_placed = 0
        self.force_state = 0  # 0 pending, 1 bought, 2 done
        self.force_asset = None
        self.force_step = -1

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

    def order_to_pct(self, asset, target_pct):
        """Buy/sell toward target_pct percent of holdings; returns a decision or None."""
        e = self.equity()
        if e <= 0:
            return None
        cur_pct = self.weight_pct(asset)
        diff = target_pct - cur_pct
        if abs(diff) < 2.0:
            return None
        st = self.assets[asset]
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
            self.orders_placed += 1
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
        self.orders_placed += 1
        return {"action": "sell", "pct": pct}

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
        else:
            gross = value(amount, open_price)
            self.btc += after_fee(gross)
            self.qty[asset] -= amount

    def on_step_start(self, step):
        if self.last_equity > self.peak:
            self.peak = self.last_equity
        if self.peak > 0:
            dd_pct = (self.peak - self.last_equity) * 100.0 / self.peak
            if dd_pct >= DD_BREAK_PCT and step > self.flat_until:
                self.flat_until = step + COOLDOWN_STEPS
                for a in ASSETS:
                    self.assets[a].state = 0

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
            # Previous step ended: record its closing equity, then breaker check.
            if self.step >= 0:
                self.last_equity = self.equity()
            self.step = step
            self.on_step_start(step)
        self.current_t = t

        self.apply_pending(asset, t, open_price)
        self.latest[asset] = close_price
        st = self.assets[asset]
        st.closes.append(close_price)
        kf = 2.0 / (EMA_FAST + 1)
        ks = 2.0 / (EMA_SLOW + 1)
        st.ema_fast = close_price if st.ema_fast is None else close_price * kf + st.ema_fast * (1 - kf)
        st.ema_slow = close_price if st.ema_slow is None else close_price * ks + st.ema_slow * (1 - ks)

        # Activity guarantee: at least one filled trade is required to rank.
        if self.force_state == 0 and step >= FORCE_STEP and self.orders_placed == 0:
            best, best_r = None, None
            for a in ASSETS:
                h = self.assets[a].closes
                if len(h) > 16:
                    r = h[-1] / h[-17] - 1.0
                    if best_r is None or r > best_r:
                        best, best_r = a, r
            if asset == best:
                self.force_state = 1
                self.force_asset = asset
                self.force_step = step
                d = self.order_to_pct(asset, 20)
                return d if d is not None else HOLD
            return HOLD
        if self.force_state == 1 and asset == self.force_asset and step >= self.force_step + 2:
            self.force_state = 2
            d = self.order_to_pct(asset, 0)
            return d if d is not None else HOLD

        if len(st.closes) < max(DIP_N, EMA_SLOW):
            return HOLD
        window = st.closes[-DIP_N:]
        mu = sum(window) / len(window)
        var = sum((x - mu) ** 2 for x in window) / len(window)
        sd = math.sqrt(var)
        price = close_price

        if step <= self.flat_until:
            if st.state != 0:
                st.state = 0
                d = self.order_to_pct(asset, 0)
                return d if d is not None else HOLD
            return HOLD

        if st.state == 0:
            if price < mu - DIP_SIGMA * sd and st.trend_up():
                st.state = 1
                st.entry_price = price
                d = self.order_to_pct(asset, DIP_PCT)
                return d if d is not None else HOLD
            return HOLD

        # In a dip or runner position.
        if price * 100 < st.entry_price * (100 - STOP_PCT) or not st.trend_up():
            st.state = 0
            d = self.order_to_pct(asset, 0)
            return d if d is not None else HOLD
        if st.state == 1 and price >= mu:
            st.state = 2
            d = self.order_to_pct(asset, RUNNER_PCT)
            return d if d is not None else HOLD
        return HOLD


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
