# Archipelago Weekly Quality — predicted-stocks-week-01

[![make.fun](https://make.fun/badge/predicted-stocks-week-01.svg)](https://make.fun/bounty/predicted-stocks-week-01)
[![rank](https://make.fun/badge/predicted-stocks-week-01/rizalarkana77/predicted-stocks-week-01/rank.svg)](https://make.fun/bounty/predicted-stocks-week-01)
[![reward](https://make.fun/badge/predicted-stocks-week-01/rizalarkana77/predicted-stocks-week-01/reward.svg)](https://make.fun/bounty/predicted-stocks-week-01)

Entry for the make.fun bounty
[predicted-stocks-week-01](https://make.fun/bounty/predicted-stocks-week-01):
race a live US equities paper bot on predicted.gg across five NYSE
sessions (23, 24, 28, 29 and 30 December 2026), scored by
annualized MPPM (gamma = 10), paid places only above the cash-par
floor.

## Strategy

Gamma = 10 punishes variance far harder than it rewards return, so
this bot runs a small diversified quality basket instead of a
concentrated bet: 14 liquid names (SPY, QQQ, AAPL, MSFT, NVDA,
AMZN, GOOGL, META, JPM, XOM, UNH, WMT, AVGO, COST), roughly $1.7k
each, about 24% of the $100k paper equity deployed and the rest in
cash. Buy once in the first session, then hold quietly for the
week: no daily churn, no repeated fee drag, tiny max drawdown,
and any positive basket drift clears par. Fourteen market buys
clear the 10-fill gate; every race order is tagged
`mf1.<commit8>.<n>` (14 of 15 accepted orders including the bind
order = 93% tagged, above the 80% gate). No leverage, no shorts,
no options; the only crypto order is the far-below-touch $1
BTC-USD bind limit that never fills. Paper trading only — no real
money moves.

## Layout

- `main.py` — sandbox entrypoint: copies `PREDICTED.json` to
  `/output/PREDICTED.json` byte for byte and verifies the bind
  nonce, signed receipt and handle before copying.
- `bot.py` — the live bot that runs on our own infrastructure
  against https://api.predicted.gg (`bind`, `trade`, `status`
  commands; API key from the environment, never committed).
- `PREDICTED.json` — bind-by-receipt file tying the fresh
  predicted.gg agent to this make.fun entry.
