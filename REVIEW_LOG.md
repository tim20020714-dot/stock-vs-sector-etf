# Review log

Each change records who found the problem and what was done.

## Round 1: first real run

| # | Found by | Problem | Change |
|---|---|---|---|
| 1 | Data check | Every US and Hong Kong holiday showed up as "missing prices" because the two markets have different calendars. | A gap now counts only if another ticker on the same exchange traded that day. Test added. |
| 2 | Data check | NVDA moved +31.5% from 2026-11-20 to 2026-11-23. | Kept as a flag for manual checking. Yahoo shows no split on that date. |

## Round 2: Codex review (read-only, 2026-11-28)

Codex was asked to look for calculation errors, calendar alignment bugs, weak data checks, test gaps and README claims the code does not support. It returned 10 findings (raw output: [reviews/codex_round2.md](reviews/codex_round2.md)).

| # | Severity | Codex finding | What I did |
|---|---|---|---|
| 1 | High | Dropping non-common dates before calculating returns joins several sessions into one return, and US and HK closes happen at different times. | **Partly fixed.** Pairs must now trade on the same exchange (the script stops otherwise), so close times match. Returns are still taken on common dates, so both sides always cover the same interval. A full exchange calendar was left out to keep the tool simple. |
| 2 | High | Drawdown used only common dates and could miss a low on a day the other fund did not trade. | **Fixed.** Each drawdown uses that fund's own trading days within the comparison window. Test added. |
| 3 | High | Missing prices before the first or after the last valid price were never reported, so a short download looked clean. | **Fixed.** Now reported as "missing at start" or "missing at end". Test added. |
| 4 | Medium | Peer prices are not a full exchange calendar, and a ticker with no peer gets no holiday filtering. | **Documented** in README limits. |
| 5 | Medium | The stale check flagged after 6 identical prices, not the 5 the README says. | **Fixed** (off-by-one). A real gap now breaks the run. Test for 4 vs 5 prices added. |
| 6 | Medium | A move across a missing day was labelled "one-day move". | **Fixed.** Renamed "large move" and the report shows both dates. |
| 7 | Medium | Too few common dates crashed, and a flat ETF made beta undefined. | **Fixed.** Pair is skipped with a reason in the report, and beta is blank if the ETF never moved. Test added. |
| 8 | Medium | Saved price files were not sorted or checked for duplicate dates. | **Fixed.** Sorted on load, and duplicate dates stop the run. Test added. |
| 9 | Medium | Zero, negative or infinite prices were flagged but still used. | **Fixed.** Flagged as "invalid price" and the pair is skipped. Test added. |
| 10 | Low | The report always said "adjusted close", even for a user's own file. | **Fixed.** The report now states the price source. |

Codex also noted that total return, excess return and volatility had no tests with known values. **Fixed:** test added with hand-calculated numbers.

Results after the fixes: 12 tests pass, and the five pairs' numbers did not change.

## Round 3: Codex review of the watchlist, alerts and intraday tab (read-only, 2026-11-28)

New features: an editable watchlist with alerts, 13 default pairs, and an intraday tab. Codex reviewed only these changes and returned 8 findings (raw output: [reviews/codex_round3.md](reviews/codex_round3.md)).

| # | Severity | Codex finding | What I did |
|---|---|---|---|
| 1 | High | A stock with only one price crashed the watchlist. | **Fixed.** Stocks with no data are skipped, and one price gives a blank move instead of an error. Tests added. |
| 2 | High | The intraday tab could crash when one ticker had no bars or the two did not overlap. | **Fixed.** Both tickers are checked before use, with a clear message if data is missing. |
| 3 | High | One bad ticker made the whole download fail over to sample data and stopped every tab. | **Fixed.** Tickers that downloaded are kept, and only the pairs with a bad ticker are skipped with a warning. Tested with a fake ticker. |
| 4 | High | Watchlist alerts ignored data problems in the ETF, even though excess return and beta depend on it. | **Fixed.** The alert names whichever ticker has the problem. Test added. |
| 5 | Medium | "Beta 1y" and "3-month high" were shown even with a few days of history. | **Fixed.** They are blank (and cannot trigger an alert) without a full year or full 3 months of prices. Tests added. |
| 6 | Medium | "Last trading day" could be a session still in progress, or a move across several sessions. | **Fixed.** Renamed "latest session", the table notes it may still be in progress, and the move is blank if the stock skipped a session the ETF traded. A first version of this fix still missed the gap, and the new test caught it. |
| 7 | Medium | The intraday-vs-daily warning could fire during the session simply because prices moved. | **Fixed.** It only runs 30 minutes after the last bar, when the daily close is final. |
| 8 | Medium | "vs previous close" used dividend-adjusted prices. | **Fixed.** The intraday tab uses unadjusted daily closes. |

Results after the fixes: 19 tests pass.
