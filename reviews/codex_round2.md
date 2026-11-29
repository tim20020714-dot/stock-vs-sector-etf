# Codex review, round 2 (raw output)

Model: gpt-6.1-terra, read-only sandbox, 2026-11-28. Unedited except for this header. Line numbers refer to compare.py before the fixes.

1. **High — [compare.py:70](compare.py:70)** — Dropping noncommon dates *before* calculating returns combines multiple trading sessions into one observation when either market is closed or a price is missing. The resulting volatility, beta and correlation treat unequal-length intervals as daily returns; cross-market closing times also do not represent the same information window. **Fix:** Define a calendar and return-alignment policy, calculate returns over comparable intervals, account for differing close times, and test US/HK holiday sequences.

2. **High — [compare.py:85](compare.py:85)** — Drawdown uses only common dates, so it can miss a stock’s peak or trough on a day its counterpart did not trade. **Fix:** Calculate each instrument’s drawdown on its own valid trading dates within the common analysis window, and test a trough on a noncommon date.

3. **High — [compare.py:42](compare.py:42)** — Validation excludes missing prices before the first and after the last valid observation. A truncated download can therefore appear clean and produce a materially shorter comparison period. **Fix:** Compare coverage with the requested period and expected exchange sessions; report missing boundaries separately.

4. **Medium — [compare.py:43](compare.py:43)** — Peer prices are not a reliable exchange calendar: a date absent from the entire file or missing for every peer goes undetected, while a ticker with no peers treats every row as a trading day, including other-market holidays. This contradicts the blanket holiday claim in [README.md:12](README.md:12). **Fix:** Validate against an exchange trading calendar and add tests for missing whole-market dates and single-ticker markets.

5. **Medium — [compare.py:52](compare.py:52)** — A run of five identical prices has only four zero differences, so the default flags it on the sixth observation, contrary to README’s “5+ days.” Dropping missing prices first can also join separate runs. **Fix:** Count consecutive identical observations on expected trading sessions, breaking runs at missing data; test four, five and six observations.

6. **Medium — [compare.py:56](compare.py:56)** — After missing values are dropped, a change spanning several sessions is labeled a “one-day move.” This can create false positives and obscure the period over which the move occurred. **Fix:** Calculate changes only between consecutive expected sessions, or label multi-session changes explicitly; test a gap followed by a large move.

7. **Medium — [compare.py:70](compare.py:70)** — Empty or insufficient overlap crashes at `iloc`, while constant ETF returns make beta and correlation undefined. The current tests cover neither case. **Fix:** Validate overlap and return variance, report unavailable metrics with a clear reason, and test zero, one and constant-price observations.

8. **Medium — [compare.py:133](compare.py:133)** — Saved CSV dates are neither sorted nor checked for duplicates. Out-of-order rows can reverse return intervals and distort total return and drawdown; duplicates add spurious observations. **Fix:** Validate unique, parseable dates and sort chronologically before checks and calculations, with regression tests.

9. **Medium — [compare.py:139](compare.py:139)** — The checks report non-positive prices but the program still computes and publishes metrics from them; non-finite values such as infinity are not flagged. Division by zero or invalid values can make results meaningless. **Fix:** Reject non-finite and non-positive prices before calculation, or mark affected pair metrics unavailable; test both.

10. **Low — [compare.py:118](compare.py:118)** — The report always says returns use adjusted closes, but `--prices` accepts any CSV without establishing that its values are adjusted. **Fix:** Require or document adjusted input and record its provenance, or use conditional wording for supplied files.

The existing tests verify a simple beta, correlation and drawdown example, but do not assert total return, excess return or annualized volatility against known values. Add numerical cases for those metrics alongside the edge cases above.

This was a read-only review; I did not modify files or run the test suite.