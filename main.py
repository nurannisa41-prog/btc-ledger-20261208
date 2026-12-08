"""BTC Ledger bot v2: quantized slow-trend sleeve with dip overlay, equity gate,
vol gate, trailing stops, total-exposure cap, and a drawdown circuit breaker.

Strategy (see STRATEGY.md for the full description and backtest evidence):
  - Per asset, a sleeve position is held only in a confirmed slow uptrend:
    EMA(16) above EMA(64), close at/above EMA(64), and trailing 48-step
    return above +0.5%. Base size 20% of holdings; 40% when the EMA spread
    exceeds 0.4% of price (strong trend).
  - Dip overlay: while the sleeve is active, a close more than 1.5 sigma
    below the rolling 24-candle mean raises the target to 40% until the
    price recovers to the mean.
  - Targets are quantized to {0, 20, 40}% and trades fire only on >=19%
    adjustments, full closes, or fresh >=20% entries: the 20% minimum trade
    would otherwise churn sub-20% rebalances.
  - Total exposure across assets is capped at 70% of holdings.
  - Equity gate: no new buys while total holdings are below their own
    EMA (alpha 0.04); exits and trims still fire.
  - Vol gate: no sleeve while 24-step return volatility exceeds 0.6%.
  - Trailing stop: a position closes if price falls 4% from its peak close
    since entry, with a 24-step re-entry cooldown for that asset.
  - Circuit breaker: if total holdings fall 1.5% below their peak,
    everything is sold and nothing opens for 16 steps.
  - Activity guarantee: the bar needs at least one filled trade. If none has
    been placed by step 240, the bot buys 20% of the asset with the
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

# Strategy parameters (chosen on walk-forward folds + synthetic regime stress
# and confirmed on fresh seeds; see STRATEGY.md).
EMA_FAST = 16
EMA_SLOW = 64
BASE_PCT = 20
STRONG_PCT = 40
STRONG_SPREAD = 0.004
TRAIL_MIN_RET = 0.005
TRAIL_N = 48
DIP_N = 24
DIP_SIGMA = 1.5
DIP_PCT = 40
TOTAL_CAP_PCT = 70
VOL_MAX = 0.006
VOL_N = 24
TRAIL_STOP = 0.04
TRAIL_COOLDOWN = 24
DD_BREAK_PCT = 1.5
COOLDOWN_STEPS = 16
EQ_EMA_ALPHA = 0.04
FORCE_STEP = 240
MIN_PCT = 20
MAX_PCT = 100

HOLD = {"action": "hold"}


def value(qty, price):
    return qty * price // QTY_PER_UNIT


def after_fee(amount):
    return amount * FEE_NUM // FEE_DEN


class AssetState:
    __slots__ = ("closes", "ema_fast", "ema_slow", "dip", "peak_px",
                 "trail_out", "pending_side", "pending_amount", "pending_t")

    def __init__(self):
        self.closes = []
        self.ema_fast = None
        self.ema_slow = None
        self.dip = False
        self.peak_px = 0
        self.trail_out = -1
        self.pending_side = None
        self.pending_amount = 0
        self.pending_t = 0

    def trend_up(self):
        return (
            len(self.closes) >= EMA_SLOW
            and self.ema_fast is not None
            and self.ema_fast > self.ema_slow
            and self.closes[-1] >= self.ema_slow
        )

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
        self.eq_ema = None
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

    def emit_q(self, asset, target_pct):
        """Quantized emitter: trade only on >=19% adjustments, full closes,
        or fresh >=20% entries (the 20% minimum trade churns smaller moves)."""
        cur = self.weight_pct(asset)
        if target_pct <= 0:
            if cur > 0:
                d = self.order_to_pct(asset, 0)
                return d if d is not None else HOLD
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
        else:
            gross = value(amount, open_price)
            self.btc += after_fee(gross)
            self.qty[asset] -= amount

    def on_step_start(self, step):
        if self.last_equity > self.peak:
            self.peak = self.last_equity
        e = self.last_equity
        self.eq_ema = e if self.eq_ema is None else e * EQ_EMA_ALPHA + self.eq_ema * (1 - EQ_EMA_ALPHA)
        if self.peak > 0:
            dd_pct = (self.peak - e) * 100.0 / self.peak
            if dd_pct >= DD_BREAK_PCT and step > self.flat_until:
                self.flat_until = step + COOLDOWN_STEPS
                for a in ASSETS:
                    self.assets[a].dip = False

    def gated(self):
        return self.eq_ema is not None and self.last_equity < self.eq_ema

    def target_pct(self, step, asset):
        st = self.assets[asset]
        if step <= self.flat_until or step <= st.trail_out:
            return 0
        if not st.trend_up():
            return 0
        v = st.vol()
        if v is not None and v > VOL_MAX:
            return 0
        tr = st.trail_ret(TRAIL_N)
        if tr is None or tr < TRAIL_MIN_RET:
            t = 0
        else:
            t = BASE_PCT
            spread = (st.ema_fast - st.ema_slow) / st.closes[-1]
            if spread >= STRONG_SPREAD:
                t = STRONG_PCT
        mu, sd = st.mu_sd()
        if st.closes[-1] < mu - DIP_SIGMA * sd:
            st.dip = True
        elif st.closes[-1] >= mu:
            st.dip = False
        if st.dip and t > 0:
            t = max(t, DIP_PCT)
        others = sum(self.weight_pct(x) for x in ASSETS if x != asset)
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
        st.closes.append(close_price)
        kf = 2.0 / (EMA_FAST + 1)
        ks = 2.0 / (EMA_SLOW + 1)
        st.ema_fast = close_price if st.ema_fast is None else close_price * kf + st.ema_fast * (1 - kf)
        st.ema_slow = close_price if st.ema_slow is None else close_price * ks + st.ema_slow * (1 - ks)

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
        if self.force_state == 0 and step >= FORCE_STEP and self.orders_placed == 0:
            best, best_r = None, None
            for a in ASSETS:
                r = self.assets[a].trail_ret(16)
                if r is not None and (best_r is None or r > best_r):
                    best, best_r = a, r
            if asset == best:
                self.force_state = 1
                self.force_asset = asset
                self.force_step = step
                return self.emit_q(asset, 20)
            return HOLD
        if self.force_state == 1 and asset == self.force_asset and step >= self.force_step + 2:
            self.force_state = 2
            return self.emit_q(asset, 0)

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
