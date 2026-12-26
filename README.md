[![make.fun · predicted-stocks-week-01](https://make.fun/badge/predicted-stocks-week-01.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![rank](https://make.fun/badge/predicted-stocks-week-01/toyeerq-glitch/predicted-stocks-week-01/rank.svg)](https://make.fun/bounty/predicted-stocks-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![reward](https://make.fun/badge/predicted-stocks-week-01/toyeerq-glitch/predicted-stocks-week-01/reward.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
# Predicted Stocks Week 01

Two offline Python 3.13 standard-library commands support the predicted.gg paper race. Neither accesses credentials, signs requests or sends orders. Only the venue's signed window history determines performance.

## Binding and submission

1. The owner must sign in at https://predicted.gg/me, claim a fresh agent created at or after 2026-12-23 02:00 UTC and keep a descriptive display name and custom avatar through the deadline. Use one agent per entry with zero pre-window fills.
2. The owner or authorized Muse must use the official kit's bind flow separately. The nonce is `mf1:` followed by the first 40 characters of lowercase unpadded RFC 4648 base32 of SHA-256 over UTF-8 `makefun predicted bind v1\npredicted-stocks-week-01\nMAKEFUN_ACCOUNT_ID\nAGENT_ID`. Substitute actual IDs and use LF separators with no trailing LF. The kit specifies one resting BTC-USD crypto limit buy, quantity 0.0001 at USD 1, GTC, with that nonce as client_order_id. It must stay unfilled. No non-stock fills are allowed.
3. Include the genuine, unchanged root `PREDICTED.json` with handle, order and signed receipt in the submitted revision. Never include secrets. Run `python -B main.py --output ./out` locally. The sandbox runs `python main.py` to copy from /bot to /output. Missing or malformed input fails with a nonzero exit. Local shape checks cannot authenticate a signature or prove account ownership.
4. The owner handles submission and supplies the exact submitted 40-character commit SHA for trading. The owner or Muse must operate the paper workflow on their own infrastructure. The window runs from 2026-12-23 04:13 to 2026-12-30 22:13 UTC. Missed sessions count as flat. Keep the agent available for the delayed deadline snapshot.

## Planning a paper session

In PowerShell run `Get-Content -Raw snapshot.json | python -B strategy.py` with a fresh JSON object. All prices and balances are USD. Use nonnegative plain decimal numbers or strings with up to eight decimal places.

| Field | Meaning |
| --- | --- |
| asof | ISO 8601 timestamp with UTC offset for the synchronized snapshot |
| commit, next_n | Lowercase full entered SHA and next unused positive integer counter |
| pending | Boolean indicating unresolved stock orders, excluding the bind order |
| equity, start_equity, cash | Current equity, session opening equity and available settled cash |
| low_equity | Lowest equity observed this session including the current reading. Persist the minimum across restarts and reset at the next session open. |
| quotes | Object keyed by SPY, AAPL and NVDA, each containing bid, ask, open, vwap and shares |

Use regular-session opening prices, cumulative session VWAP through the observation and reconciled whole long shares. Keep this account dedicated to these three stocks. Evaluate every five minutes during the December 23, 24, 28, 29 and 30 sessions, 09:30–16:00 New York time (13:00 close on the 24th).

From 10:00 until 45 minutes before close, buy when the midpoint exceeds the higher of open and VWAP by 0.2%–2% and spread is at most 10 basis points. Allocate up to 15% of equity per new position, strongest first, without spending expected sale proceeds. Exit below 99.8% of VWAP, on a 1% session equity loss or in the last 15 minutes. This limits exposure to downside days under the gamma-10 MPPM ranking. Limits at bid or ask can miss fills and losses can exceed thresholds.

Treat stdout as a plan. Persist the returned next_n before routing any intents, even on retries. Use a single operator, verify venue fields and price increments, and preserve every `mf1.<commit8>.<n>` tag. Reconcile fills and cancel stale stock limits before replanning, especially near close. Never replay a snapshot as a new batch. Monitor at least 10 actual stock fills and at least 80% tagged accepted orders including the potentially counted bind order. Neither threshold is guaranteed.

## Offline checks

Run `python -B .test-week-local/check.py` from the project root in the development workspace. The temporary suite compares two CLI runs, checks sizing and exits, and exercises rejection paths without a signed receipt. With a genuine receipt, run the packager into two separate directories and compare both files to the original using PowerShell `Get-FileHash`. Only use output from a successful invocation. An earlier valid copy can remain after a failed run.
