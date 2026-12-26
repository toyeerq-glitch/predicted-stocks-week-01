"""Read a synchronized paper account snapshot from stdin. Emit intents only."""
from datetime import datetime, timezone
from decimal import Decimal as D
import json
import re
import sys

UNIVERSE = ("SPY", "AAPL", "NVDA")
SESSIONS = {"2026-12-" + day for day in ("23", "24", "28", "29", "30")}


def amount(obj, key, minimum=D(0)):
    value = obj[key]
    if type(value) not in (str, int, D) or not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,8})?", str(value)):
        raise ValueError(f"invalid {key}")
    number = D(value)
    if number < minimum:
        raise ValueError(f"{key} below minimum")
    return number


def plan(state):
    sha = state["commit"]
    counter = state["next_n"]
    if not re.fullmatch("[0-9a-f]{40}", sha) or type(counter) is not int or counter < 1:
        raise ValueError("expected a lowercase commit SHA and positive integer next_n")
    now = datetime.fromisoformat(state["asof"])
    if now.tzinfo is None:
        raise ValueError("asof needs a timezone")
    now = now.astimezone(timezone.utc)
    minute = now.hour * 60 + now.minute
    close = (18 if now.day == 24 else 21) * 60
    result = {"orders": [], "next_n": counter}
    if now.date().isoformat() not in SESSIONS or not 870 <= minute < close:
        return dict(result, reason="closed")
    equity = amount(state, "equity", D(".01"))
    cash = amount(state, "cash")
    low = amount(state, "low_equity")
    if low > equity:
        raise ValueError("session low_equity must include the current observation")
    stop = low <= amount(state, "start_equity", D(".01")) * D(".99")
    exit_all = stop or minute >= close - 15
    if state["pending"] is not False:
        return dict(result, reason="cancel and reconcile stock orders" if exit_all
                    else "reconcile stock orders")
    quotes = state["quotes"]
    if set(quotes) != set(UNIVERSE):
        raise ValueError("expected SPY, AAPL and NVDA")
    targets = []
    for symbol in UNIVERSE:
        q = quotes[symbol]
        bid, ask, opening, vwap = (amount(q, k, D(".01")) for k in ("bid", "ask", "open", "vwap"))
        held = amount(q, "shares")
        if held != int(held) or ask < bid:
            raise ValueError("expected whole long shares and uncrossed quotes")
        mid = (bid + ask) / 2
        strength = mid / max(opening, vwap) - 1
        target = int(held)
        if exit_all or mid < vwap * D(".998"):
            target = 0
        elif (not held and 900 <= minute < close - 45 and
              D(".002") <= strength <= D(".02") and ask - bid <= mid * D(".001")):
            target = int(equity * D(".15") / ask)
        if target != held:
            targets.append((target - int(held), strength, symbol, bid, ask))
    for delta, strength, symbol, bid, ask in sorted(targets, key=lambda t: (t[0] > 0, -t[1], t[2])):
        buy = delta > 0
        qty = min(delta, int(cash / ask)) if buy else -delta
        if not qty:
            continue
        if buy:
            cash -= qty * ask
        result["orders"].append(dict(asset_class="stock", symbol=symbol,
            side="buy" if buy else "sell", qty=str(qty), type="limit",
            limit_price=format(ask if buy else bid, "f"), time_in_force="day",
            client_order_id=f"mf1.{sha[:8]}.{result['next_n']}"))
        result["next_n"] += 1
    return dict(result, reason="daily loss" if stop else "flatten" if exit_all else "signal")


if __name__ == "__main__":
    try:
        print(json.dumps(plan(json.load(sys.stdin, parse_float=D)), sort_keys=True))
    except (KeyError, TypeError, ValueError, RecursionError) as exc:
        sys.exit(f"Invalid snapshot: {exc}")
