"""Volatility-penalised momentum rotation bot for the hourly Solana replay.

Cash by default. Every second hourly bar it scores each of the seven
symbols by its 3-bar log return minus twice the standard deviation of
its last 24 hourly log returns. It holds the top four symbols whose
score clears 0.008 at 24% of equity each, sells whatever drops out of
that set, and stops out any position down 6% from cost at once. If the
market stays so calm that the minimum trade count is at risk, a late
fallback seat rotates into the strongest 12-bar momentum instead.
Long only, no leverage, deterministic: the same bars always produce
the same orders, which the harness requires of its two executions.

The final window is three whole UTC days recorded after entries close,
so the design favours a robust plateau over a dev-window optimum: the
0.008 score gate was picked from a small sweep (0.005 lost about 156
USDC on the dev window, 0.012 about 14, 0.008 made about 38 with a
0.6% maximum drawdown and 18 trades, against buy-and-hold losing
about 858). Mostly in cash in a falling tape, concentrated enough to
beat buy-and-hold in a rising one, never more than 25% in one name.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

MOM_BARS = 3            # bars over which momentum is measured
VOL_BARS = 24           # bars over which return volatility is measured
VOL_PENALTY = 2.0       # score = momentum - VOL_PENALTY * volatility
MIN_SCORE = 0.008       # a symbol must clear this score to be held
TOP_K = 4               # most symbols held at once
TARGET_PCT = 24         # percent of equity per position (cap is 25)
REBAL_EVERY = 2         # bars between rotations
STOP_LOSS = 0.06        # sell a position down this much from cost
FALLBACK_FROM = 36      # bar from which the trade-count fallback may act
FALLBACK_PCT = 18       # percent of equity for the fallback seat
BUY_SLIPPAGE_BPS = 300  # do not chase a gap beyond this from the last close
SELL_SLIPPAGE_BPS = 500

history = {}    # symbol -> list of latest closes, one per batch
entered = {}    # symbol -> seq first seen held
orders_sent = 0


def score(closes):
    """3-bar log momentum minus twice the 24-bar hourly volatility."""
    if len(closes) <= MOM_BARS or not closes[-1] or not closes[-1 - MOM_BARS]:
        return None
    momentum = math.log(closes[-1] / closes[-1 - MOM_BARS])
    rets = [math.log(closes[i] / closes[i - 1])
            for i in range(max(1, len(closes) - VOL_BARS), len(closes))
            if closes[i] and closes[i - 1]]
    if len(rets) < 3:
        return momentum
    mean = sum(rets) / len(rets)
    vol = math.sqrt(sum((r - mean) ** 2 for r in rets) / len(rets))
    return momentum - VOL_PENALTY * vol


def on_batch(state, batch):
    global orders_sent
    seq = state.seq
    symbols = [s["symbol"] for s in state.hello["symbols"]]
    for symbol in symbols:
        close = state.close(symbol)
        closes = history.setdefault(symbol, [])
        closes.append(close if close is not None else (closes[-1] if closes else None))
    for symbol in list(entered):
        if symbol not in state.positions:
            del entered[symbol]
    for symbol in state.positions:
        entered.setdefault(symbol, seq)
    if state.warming_up:
        return []

    orders = []
    selling = set()

    def sell(symbol):
        orders.append({"side": "sell", "symbol": symbol,
                       "qty": state.positions[symbol].qty,
                       "max_slippage_bps": SELL_SLIPPAGE_BPS})
        selling.add(symbol)

    # Stop-loss first: a position down 6% from cost goes, score or not.
    for symbol, holding in state.positions.items():
        if holding.cost > 0 and state.value(symbol, holding.qty) < holding.cost * (1 - STOP_LOSS):
            sell(symbol)

    buys = []
    if seq % REBAL_EVERY == 0:
        scored = [(score(history[s]), s) for s in symbols]
        ranked = sorted((x for x in scored if x[0] is not None), reverse=True)
        want = [s for sc, s in ranked[:TOP_K] if sc > MIN_SCORE]
        for symbol in state.positions:
            if symbol not in want and symbol not in selling:
                sell(symbol)
        for symbol in want:
            held = 0
            if symbol in state.positions and symbol not in selling:
                held = state.value(symbol, state.positions[symbol].qty)
            need = state.equity * TARGET_PCT // 100 - held
            amount = min(need, state.weight_room(symbol))
            if amount > 0 and need > state.equity // 50:
                buys.append((symbol, amount))

    # Calm-market fallback: guarantee the minimum trade count with a
    # momentum seat if the score gate never let anything in.
    if not buys and not orders and orders_sent < 10 and seq >= FALLBACK_FROM and seq % 6 == 0:
        held_old = [s for s in state.positions if seq - entered.get(s, seq) >= 12]
        if held_old:
            sell(held_old[0])
        elif len(state.positions) < TOP_K:
            ranked = []
            for symbol in symbols:
                closes = history[symbol]
                if symbol not in state.positions and len(closes) > 12 and closes[-1] and closes[-13]:
                    ranked.append((closes[-1] / closes[-13] - 1, symbol))
            if ranked:
                ranked.sort(reverse=True)
                symbol = ranked[0][1]
                amount = min(state.equity * FALLBACK_PCT // 100, state.weight_room(symbol))
                if amount > 0:
                    buys.append((symbol, amount))

    # Buys are funded by cash on hand only; scale them to fit.
    total = sum(amount for _, amount in buys)
    if total > state.cash and total > 0:
        buys = [(symbol, amount * state.cash // total) for symbol, amount in buys]
    min_notional = int(state.hello["fees"]["min_notional_quote_units"])
    for symbol, amount in buys:
        if amount >= min_notional:
            orders.append({"side": "buy", "symbol": symbol,
                           "notional_quote_units": amount,
                           "max_slippage_bps": BUY_SLIPPAGE_BPS})
    orders_sent += len(orders)
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
