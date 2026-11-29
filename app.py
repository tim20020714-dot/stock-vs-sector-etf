"""Web version of compare.py. Run locally with: streamlit run app.py"""
from datetime import date

import pandas as pd
import streamlit as st

from compare import check_prices, download_prices, load_pairs, load_saved_prices, market, pair_metrics

SAMPLE = "output/prices.csv"  # saved prices, used when Yahoo Finance does not respond

st.set_page_config(page_title="Stock vs Sector ETF", layout="wide")
st.title("Stock vs Sector ETF")
st.caption("Compare a stock with its sector ETF. The price data is checked before any number is shown. "
           "Not investment advice.")


@st.cache_data(ttl=3600, show_spinner=False)
def get_prices(stock, etf, start):
    try:
        prices = download_prices([stock, etf], start, None)
        if not prices.empty and prices[[stock, etf]].notna().any().all():
            return prices[[stock, etf]], "Yahoo Finance adjusted close"
    except Exception:
        pass
    saved = load_saved_prices(SAMPLE)
    if {stock, etf} <= set(saved.columns):
        return saved.loc[str(start):, [stock, etf]], "saved sample data (Yahoo Finance did not respond)"
    return None, None


pairs = load_pairs()
presets = {f"{r['name']} ({r['stock']} / {r['etf']})": (r["stock"], r["etf"]) for _, r in pairs.iterrows()}

with st.sidebar:
    choice = st.selectbox("Example pair", list(presets) + ["Custom"])
    default_stock, default_etf = presets.get(choice, ("", ""))
    stock = st.text_input("Stock ticker", default_stock).strip().upper()
    etf = st.text_input("Sector ETF ticker", default_etf).strip().upper()
    start = st.date_input("Start date", date(2024, 1, 1), min_value=date(2010, 1, 1), max_value=date.today())
    st.caption("Hong Kong tickers end in .HK, for example 0700.HK. The stock and ETF must trade on the same exchange.")

if not stock or not etf or stock == etf:
    st.info("Enter two different tickers in the sidebar.")
    st.stop()
if market(stock) != market(etf):
    st.error(f"{stock} and {etf} trade on different exchanges. Pick an ETF from the same market.")
    st.stop()

with st.spinner("Loading prices..."):
    prices, source = get_prices(stock, etf, start)
if prices is None:
    st.error(f"No price data found for {stock} or {etf}. Check the tickers on Yahoo Finance.")
    st.stop()

# 1. data checks come first
issues = check_prices(prices)
st.subheader("1. Data checks")
if issues:
    st.warning(f"{len(issues)} {'issue' if len(issues) == 1 else 'issues'} to look at before trusting the numbers.")
    st.dataframe(pd.DataFrame(issues, columns=["Ticker", "Issue", "Detail"]), hide_index=True, width="stretch")
else:
    st.success("No data issues found.")

# 2. metrics
try:
    m = pair_metrics(prices[stock], prices[etf])
except ValueError as e:
    st.error(f"Cannot compare this pair: {e}.")
    st.stop()

st.subheader("2. Results")
st.caption(f"{m['start']} to {m['end']}, {m['days']} common trading days. Source: {source}.")
# three per row so long numbers like +213.4% are not cut off
rows = [
    [(f"{stock} return", f"{m['stock_return']:+.1%}"), (f"{etf} return", f"{m['etf_return']:+.1%}"),
     ("Excess return", f"{m['excess_return']:+.1%}")],
    [(f"{stock} volatility", f"{m['stock_vol']:.1%}"), (f"{etf} volatility", f"{m['etf_vol']:.1%}"),
     ("Beta", f"{m['beta']:.2f}")],
    [(f"{stock} max drawdown", f"{m['stock_max_drawdown']:.1%}"), (f"{etf} max drawdown", f"{m['etf_max_drawdown']:.1%}"),
     ("Correlation", f"{m['correlation']:.2f}")],
]
for row in rows:
    for col, (label, value) in zip(st.columns(3), row):
        col.metric(label, value)

st.subheader("3. Price chart (rebased to 100)")
both = prices[[stock, etf]].dropna()
st.line_chart(both / both.iloc[0] * 100)
st.caption("Each line starts at 100 on the first common date, so the chart compares growth, not price levels.")

if st.toggle("Show actual prices"):
    table = prices[[stock, etf]].dropna(how="all").sort_index(ascending=False)
    table.index = table.index.date
    st.caption(f"Daily closing prices from {source}. Newest first. Blank means no trade that day.")
    st.dataframe(table.round(2), width="stretch", height=300)
    st.download_button("Download prices (CSV)", table.to_csv(index_label="Date"),
                       file_name=f"{stock}_{etf}_prices.csv", mime="text/csv")

with st.expander("How to read this"):
    st.markdown(
        "- **Excess return**: how much more (or less) the stock returned than its sector ETF.\n"
        "- **Beta**: how much the stock tends to move when the ETF moves 1%. Above 1 means it swings more than its sector.\n"
        "- **Correlation**: how closely the two move together, from -1 to 1.\n"
        "- **Max drawdown**: the largest fall from a previous high.\n"
        "- **Data checks**: missing days, prices that do not change, very large moves and invalid prices. "
        "A large move can be real news or a data error, so it is worth checking before using the result."
    )
st.caption("Source code, tests and review log: [github.com/tim20020714-dot/stock-vs-sector-etf]"
           "(https://github.com/tim20020714-dot/stock-vs-sector-etf)")
