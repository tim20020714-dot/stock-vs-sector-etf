# Stock vs Sector ETF

A small tool that compares a stock with its sector ETF and flags data problems before anyone uses the numbers.

**Live demo:** https://stock-vs-sector-etf.streamlit.app (pick a pair or type any two tickers)

For my own investing, I used to clean market data with Excel VBA macros and then compare stocks with their sector ETFs, with AI tools doing part of the work. The original files were personal and are no longer available. This repo is a public rebuild of that workflow, using free Yahoo Finance data and covering both US and Hong Kong stocks.

## What it does

For each stock and ETF pair in `pairs.csv`, it:

1. Downloads adjusted daily prices (or reads a saved CSV).
2. **Checks the data first.** It flags missing prices (holidays are not counted), data that starts late or ends early, prices that stay the same for 5+ days, moves larger than 20%, and zero or invalid prices.
3. Calculates total return, excess return over the ETF, annual volatility, beta, correlation and maximum drawdown. Each stock must trade on the same exchange as its ETF, and returns use only dates where both traded.
4. Saves `output/report.md`, `output/summary.csv` and one chart per pair.

## Example output (Jan 2024 to Nov 2026)

| Pair | Stock return | ETF return | Beta | Correlation |
|---|---|---|---|---|
| ExxonMobil vs US Energy (XOM / XLE) | +70.0% | +56.5% | 0.96 | 0.90 |
| JPMorgan vs US Financials (JPM / XLF) | +96.2% | +56.0% | 1.20 | 0.83 |
| NVIDIA vs US Technology (NVDA / XLK) | +210.9% | +69.0% | 1.49 | 0.78 |
| Tencent vs Hang Seng TECH (0700.HK / 3067.HK) | +18.3% | -5.6% | 0.75 | 0.78 |
| Meituan vs Hang Seng TECH (3690.HK / 3067.HK) | -21.0% | -5.6% | 1.06 | 0.74 |

![Tencent vs Hang Seng TECH](output/0700.HK_vs_3067.HK.png)

The data checks on this run flagged two things for a person to look at:

- **NVDA +31.5% from 2026-11-20 to 2026-11-23.** Yahoo shows no stock split on that date, and volume was about twice the usual level. This needs to be checked against news before the number is used.
- **3067.HK missing on 2025-10-24** while other Hong Kong tickers traded. That day is skipped in the comparison.

## How it was built

I built this with two AI coding tools:

1. **Claude Code** wrote the code and the tests. The first real run flagged every US and Hong Kong holiday as "missing data", so the check was changed to compare each ticker with others on the same exchange.
2. **Codex** reviewed the code. It found 10 issues, including an off-by-one in the stale-price check and drawdowns that could miss a low. Each finding and what changed is in [REVIEW_LOG.md](REVIEW_LOG.md).

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python compare.py --start 2024-01-01      # download and compare
python compare.py --prices output/prices.csv   # rerun on saved prices
pytest -q                                  # 12 tests
streamlit run app.py                       # web version
```

Edit `pairs.csv` to compare other stocks. Hong Kong tickers use the `.HK` suffix.

## Limits

- Yahoo Finance data is free but not guaranteed. That is why the checks run first.
- Beta and correlation use daily returns over the whole period, not a rolling window.
- Holidays are found by comparing tickers on the same exchange, not from an official exchange calendar. A ticker with no other ticker from its exchange in the file gets no holiday filtering.
- This is a learning project, not investment advice.
