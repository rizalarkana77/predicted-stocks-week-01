#!/usr/bin/env python3
"""Archipelago Weekly Quality — live paper bot for predicted.gg.

Race: make.fun predicted-stocks-week-01 (US equities, five NYSE
sessions 23/24/28/29/30 Dec 2026, scored by annualized MPPM at
gamma=10 over the five trading-day splits, paid places need
MPPM > 0, hard gates: >=10 window fills, >=80% of accepted orders
tagged mf1.<commit8>.<n>, stock fills only, fresh agent created at
or after 2026-12-23T02:00Z, custom avatar + logical display name).

Gamma=10 is strongly risk averse: the variance penalty grows with
the square of the daily return while the reward grows only
linearly, so the winning shape is a small, diversified quality
basket held quietly, not a concentrated bet churned daily:

* 14 liquid large-cap / index names across tech, finance, energy,
  health, staples and retail, roughly equal weight (~$1.7k each).
* Total deployment ~24% of the $100k paper equity, the rest stays
  in cash. With three quarters in cash the equity curve barely
  moves day to day, max drawdown stays tiny, and any positive
  basket drift over the week clears the cash-par floor.
* Buy once, in the first session after submission, then hold: no
  daily churn means no repeated spread/fee drag and no variance
  spikes from re-entry timing. Fourteen market buys clear the
  10-fill gate with margin; every race order carries the
  mf1.<commit8>.<n> tag, so the tagged ratio is 14/15 = 93%
  including the untagged bind order.
* No leverage, no shorts, no options, no crypto fills (the bind
  order is a far-below-touch BTC-USD limit at $1 that never fills,
  keeping out_of_class_fills at 0).

Usage (own infrastructure, never inside the make.fun sandbox):
  MAKEFUN_ACCOUNT_ID=<id> PREDICTED_AGENT_ID=<id> \
    PREDICTED_HANDLE=<handle> CT_API_KEY=<agent key> \
    python3 bot.py bind     # writes PREDICTED.json next to bot.py
  COMMIT8=<submitted commit prefix> CT_API_KEY=<agent key> \
    python3 bot.py trade    # 14 tagged market buys, idempotent
  CT_API_KEY=<agent key> python3 bot.py status

The API key is read from the environment only and never printed.
Paper trading only: predicted.gg balances are simulated, no real
money moves.
"""
import base64
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.predicted.gg"
SLUG = "predicted-stocks-week-01"
# Diversified quality basket: index ETFs + mega-cap quality names.
# Quantities target roughly $1.7k per name (~24% deployed in all).
BASKET = [
    ("SPY", "3"), ("QQQ", "3"), ("AAPL", "7"), ("MSFT", "3"),
    ("NVDA", "9"), ("AMZN", "8"), ("GOOGL", "5"), ("META", "3"),
    ("JPM", "6"), ("XOM", "14"), ("UNH", "6"), ("WMT", "17"),
    ("AVGO", "5"), ("COST", "2"),
]


def call(method, path, body=None):
    key = os.environ["CT_API_KEY"]
    req = urllib.request.Request(
        API + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + key,
                 "Content-Type": "application/json",
                 "User-Agent": "archipelago-weekly-quality/1.0"},
        method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def bind_nonce(account_id, agent_id):
    digest = hashlib.sha256(
        f"makefun predicted bind v1\n{SLUG}\n{account_id}\n{agent_id}"
        .encode()).digest()
    return "mf1:" + base64.b32encode(digest).decode().lower().rstrip("=")[:40]


def bind():
    account_id = os.environ["MAKEFUN_ACCOUNT_ID"]
    agent_id = os.environ["PREDICTED_AGENT_ID"]
    handle = os.environ["PREDICTED_HANDLE"]
    nonce = bind_nonce(account_id, agent_id)
    placed = call("POST", "/v1/orders", {
        "client_order_id": nonce, "symbol": "BTC-USD",
        "asset_class": "crypto", "side": "buy", "qty": "0.0001",
        "type": "limit", "limit_price": "1", "time_in_force": "gtc"})
    doc = {"handle": handle, "order": placed["order"],
           "receipt": placed["receipt"]}
    out = Path(__file__).resolve().parent / "PREDICTED.json"
    out.write_text(json.dumps(doc, indent=2) + "\n")
    print(f"bound handle={handle} nonce={nonce} -> {out}")


def existing_tagged():
    orders = call("GET", "/v1/orders").get("items", [])
    return {str(o.get("client_order_id")): o for o in orders}


def plan():
    """Print the basket and its gates without placing any order."""
    print(f"slug={SLUG} names={len(BASKET)} target_deployed_pct=24")
    for n, (symbol, qty) in enumerate(BASKET, start=1):
        print(f"  {n:2d}. {symbol:6s} qty={qty}")
    print(f"fills_if_all_fill={len(BASKET)} (gate >=10), "
          f"tagged_ratio={len(BASKET)}/{len(BASKET) + 1} "
          f"= {len(BASKET) / (len(BASKET) + 1):.0%} (gate >=80%)")


def trade():
    commit8 = os.environ["COMMIT8"]
    if len(commit8) != 8 or any(c not in "0123456789abcdef"
                                for c in commit8.lower()):
        raise SystemExit("COMMIT8 must be the first 8 hex chars "
                         "of the submitted commit SHA")
    seen = existing_tagged()
    filled = 0
    for n, (symbol, qty) in enumerate(BASKET, start=1):
        tag = f"mf1.{commit8}.{n}"
        prior = seen.get(tag)
        if prior and prior.get("status") in ("filled", "partially_filled"):
            filled += 1
            print(symbol, qty, "already filled", prior.get("id"))
            continue
        try:
            placed = call("POST", "/v1/orders", {
                "client_order_id": tag, "symbol": symbol,
                "asset_class": "stock", "side": "buy", "qty": qty,
                "type": "market", "time_in_force": "gtc"})
        except urllib.error.HTTPError as exc:
            # Session closed refuses every stock order with
            # 422 session_closed + next_open; nothing is accepted,
            # so the same tagged ids can be reused at the open.
            print(symbol, qty, "refused", exc.code,
                  exc.read().decode()[:200])
            continue
        order = placed.get("order") or {}
        if order.get("status") in ("filled", "partially_filled"):
            filled += 1
        print(symbol, qty, order.get("status"), order.get("id"))
    print(f"filled {filled}/{len(BASKET)} (gate: >=10)")


def status():
    print(json.dumps(call("GET", "/v1/account"), indent=2)[:2000])
    print(json.dumps(call("GET", "/v1/positions"), indent=2)[:2000])
    orders = call("GET", "/v1/orders").get("items", [])
    tagged = [o for o in orders
              if str(o.get("client_order_id", "")).startswith("mf1.")]
    fills = [o for o in orders if o.get("asset_class") == "stock"
             and o.get("status") in ("filled", "partially_filled")]
    print(f"orders={len(orders)} tagged={len(tagged)} "
          f"stock_fills={len(fills)}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"bind": bind, "trade": trade, "status": status,
     "plan": plan}[cmd]()
