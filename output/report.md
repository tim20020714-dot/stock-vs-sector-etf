# Stock vs sector ETF report

| stock   | etf     | name                      | start      | end        |   days | stock_return   | etf_return   | excess_return   | stock_vol   | etf_vol   |   beta |   correlation | stock_max_drawdown   | etf_max_drawdown   |
|:--------|:--------|:--------------------------|:-----------|:-----------|-------:|:---------------|:-------------|:----------------|:------------|:----------|-------:|--------------:|:---------------------|:-------------------|
| XOM     | XLE     | ExxonMobil vs US Energy   | 2024-01-02 | 2026-11-25 |    729 | +70.0%         | +56.5%       | +13.4%          | +23.7%      | +22.3%    |   0.96 |          0.9  | -20.1%               | -20.1%             |
| JPM     | XLF     | JPMorgan vs US Financials | 2024-01-02 | 2026-11-25 |    729 | +96.2%         | +56.0%       | +40.1%          | +23.8%      | +16.5%    |   1.2  |          0.83 | -24.4%               | -15.5%             |
| NVDA    | XLK     | NVIDIA vs US Technology   | 2024-01-02 | 2026-11-25 |    729 | +210.9%        | +69.0%       | +141.8%         | +52.1%      | +27.4%    |   1.49 |          0.78 | -47.5%               | -26.2%             |
| 0700.HK | 3067.HK | Tencent vs Hang Seng TECH | 2024-01-02 | 2026-11-26 |    714 | +18.3%         | -5.6%        | +23.9%          | +32.7%      | +34.2%    |   0.75 |          0.78 | -49.6%               | -49.2%             |
| 3690.HK | 3067.HK | Meituan vs Hang Seng TECH | 2024-01-02 | 2026-11-26 |    714 | -21.0%         | -5.6%        | -15.4%          | +48.9%      | +34.2%    |   1.06 |          0.74 | -71.2%               | -49.2%             |

## Data checks

| Ticker | Issue | Detail |
|---|---|---|
| NVDA | large move | 2026-11-20 to 2026-11-23 +31.5% (check for split or bad tick) |
| 3067.HK | missing prices | 1 day(s), e.g. 2025-10-24 |

Price source: saved file output/prices.csv (assumed adjusted close). Not investment advice.
