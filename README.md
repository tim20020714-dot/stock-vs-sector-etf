# Stock vs Sector ETF

A watchlist that compares US and Hong Kong stocks with their sector ETFs, raises alerts, and checks the price data before anyone uses the numbers.

**Live demo:** https://stock-vs-sector-etf.streamlit.app

For my own investing, I used to clean market data with Excel VBA macros and then compare stocks with their sector ETFs, with AI tools doing part of the work. The original files were personal and are no longer available. This repo is a public rebuild of that workflow, using free Yahoo Finance data.

## What it does

The web app has three tabs:

1. **Watchlist.** An editable list of stocks, each paired with a sector ETF from the same market. One table shows the latest price, the latest session's move, excess return over the ETF for 20 days, 3 months and 1 year, 1-year beta, and the distance from the 3-month high. Rows that hit an alert are highlighted:
   - behind its ETF by 10% or more over 20 days
   - 20% or more below its 3-month high
   - a move of 5% or more in the latest session
   - a data problem in the stock or its ETF

   The limits can be changed in the sidebar.
2. **Pair detail.** Pick a pair from the watchlist or type any two tickers. Data checks, return, volatility, beta, correlation and maximum drawdown for one pair, a rebased chart, and the actual closing prices to view or download.
3. **Intraday.** For a watchlist pair or any two tickers, the latest session in 5-minute steps, refreshed every minute, with the change against the previous close. **This is free Yahoo data, usually delayed about 15 minutes, not a real-time feed.** If the last 5-minute price differs from the official close after the session ends, the app says so.

**Data checks run first** everywhere. They flag missing prices (holidays are not counted), data that starts late or ends early, prices that stay the same for 5+ days, moves larger than 20%, and zero or invalid prices.

`compare.py` runs the same comparison from the command line and saves `output/report.md`, `output/summary.csv` and one chart per pair.

## Example output (2 Jan 2024 to 27 Nov 2026)

| Pair | Stock return | ETF return | Beta | Correlation |
|---|---|---|---|---|
| ExxonMobil vs US Energy (XOM / XLE) | +72.2% | +58.5% | 0.96 | 0.90 |
| JPMorgan vs US Financials (JPM / XLF) | +100.0% | +57.8% | 1.20 | 0.83 |
| NVIDIA vs US Technology (NVDA / XLK) | +213.3% | +73.7% | 1.48 | 0.78 |
| UnitedHealth vs US Health Care (UNH / XLV) | -30.9% | +38.9% | 1.03 | 0.41 |
| Tencent vs Hang Seng TECH (0700.HK / 3067.HK) | +22.2% | +0.1% | 0.75 | 0.78 |
| CCB vs Hang Seng Index (0939.HK / 2800.HK) | +172.5% | +49.0% | 0.63 | 0.64 |

All 13 pairs are in [output/report.md](output/report.md).

![Tencent vs Hang Seng TECH](output/0700.HK_vs_3067.HK.png)

The data checks on this run flagged four things for a person to look at:

- **UNH -22.4% from 2025-04-16 to 2025-04-17.** This one is real news: UnitedHealth cut its full-year forecast that day. It shows why a large move is flagged for checking rather than removed.
- **NVDA +31.5% from 2026-11-20 to 2026-11-23.** Yahoo shows no stock split on that date, and volume was about twice the usual level. Not yet confirmed against news.
- **3067.HK and 2800.HK missing on 2025-10-24** while Hong Kong stocks traded. That day is skipped in the comparison.

## How it was built

I built this with two AI coding tools:

1. **Claude Code** wrote the code and the tests. The first real run flagged every US and Hong Kong holiday as "missing data", so the check was changed to compare each ticker with others on the same exchange.
2. **Codex** reviewed the code twice: once after the first version, and again after the watchlist, alerts and intraday tab were added. It found 18 issues in total, such as an off-by-one in the stale-price check, one bad ticker breaking the whole watchlist, and a "latest move" that could span several sessions. Each finding and what changed is in [REVIEW_LOG.md](REVIEW_LOG.md).

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py                       # web app
python compare.py --start 2024-01-01       # command line: download and compare pairs.csv
python compare.py --prices output/prices.csv   # rerun on saved prices
pytest -q                                  # 19 tests
```

Edit `pairs.csv` to change the default watchlist. Hong Kong tickers use the `.HK` suffix.

## Limits

- Yahoo Finance data is free but not guaranteed, and intraday prices are delayed. That is why the checks run first.
- Beta and correlation use daily returns over the chosen period. The watchlist shows 1-year beta only when a full year of common prices exists.
- Holidays are found by comparing tickers on the same exchange, not from an official exchange calendar. A ticker with no other ticker from its exchange in the file gets no holiday filtering.
- This is a learning project, not investment advice.
