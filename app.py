"""Web version of compare.py. Run locally with: streamlit run app.py"""
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from compare import (LIMITS, check_prices, download_prices, load_pairs, load_saved_prices, market,
                     pair_metrics, watchlist)

SAMPLE = "output/prices.csv"  # saved prices, used when Yahoo Finance does not respond
DELAY_NOTE = "Free Yahoo Finance data, usually delayed about 15 minutes. Not a real-time feed."

st.set_page_config(page_title="Stock vs Sector ETF", layout="wide")
st.title("Stock vs Sector ETF")
st.caption("Watch a list of stocks against their sector ETFs. The price data is checked before any number is shown. "
           "Not investment advice.")


@st.cache_data(ttl=900, show_spinner=False)
def get_prices(tickers, start):
    """Prices for the tickers that have data. A ticker with no data comes back as an all-blank column."""
    tickers = list(tickers)
    try:
        prices = download_prices(tickers, start, None)
    except Exception:
        prices = pd.DataFrame()
    if not prices.empty and prices.notna().any().any():
        return prices.reindex(columns=tickers), "Yahoo Finance adjusted close"
    # Yahoo returned nothing at all: fall back to the saved sample for the tickers it has
    saved = load_saved_prices(SAMPLE)
    if not set(tickers) & set(saved.columns):
        return None, None
    return saved.loc[str(start):].reindex(columns=tickers), "saved sample data (Yahoo Finance did not respond)"


@st.cache_data(ttl=60, show_spinner=False)
def get_daily_close(tickers):
    """Unadjusted daily closes, so 'vs previous close' matches the quoted price."""
    import yfinance as yf

    data = yf.download(list(tickers), period="10d", auto_adjust=False, progress=False)
    return data["Close"] if not data.empty else None


@st.cache_data(ttl=60, show_spinner=False)
def get_intraday(tickers):
    import yfinance as yf

    data = yf.download(list(tickers), period="1d", interval="5m", progress=False)
    return data["Close"] if not data.empty else None


def pct(x):
    return None if pd.isna(x) else x * 100


with st.sidebar:
    st.header("Alert limits")
    lag = st.slider("Behind its ETF over 20 days by at least (%)", 5, 30, int(-LIMITS["lag_20d"] * 100))
    off = st.slider("Below its 3-month high by at least (%)", 10, 50, int(-LIMITS["off_high_3m"] * 100))
    move = st.slider("Moved in the latest session by at least (%)", 2, 20, int(LIMITS["day_move"] * 100))
    limits = {"lag_20d": -lag / 100, "off_high_3m": -off / 100, "day_move": move / 100}
    st.caption("Common sector ETFs. US: XLK tech, XLF financials, XLE energy, XLV health care, XLY consumer, "
               "XLI industrials. Hong Kong: 3067.HK Hang Seng TECH, 2800.HK Hang Seng Index, 2828.HK H-shares.")

tab_watch, tab_pair, tab_live = st.tabs(["Watchlist", "Pair detail", "Intraday"])

# ---------- Watchlist: one table, alerts first ----------
with tab_watch:
    results = st.container()  # filled after the editor below has been read, but shown above it
    with st.expander("Edit watchlist (add or remove stocks)"):
        st.caption("Add a row for any US or Hong Kong stock, with a sector ETF from the same market.")
        pairs = st.data_editor(load_pairs()[["stock", "etf"]], num_rows="dynamic", hide_index=True,
                               column_config={"stock": "Stock", "etf": "Sector ETF"}, key="pairs")
    with results:
        pairs = pairs.dropna().apply(lambda c: c.str.strip().str.upper())
        pairs = pairs[(pairs["stock"] != "") & (pairs["etf"] != "") & (pairs["stock"] != pairs["etf"])]
        mixed = pairs[pairs["stock"].map(market) != pairs["etf"].map(market)]
        if len(mixed):
            st.warning("Skipped, stock and ETF trade on different exchanges: "
                       + ", ".join(f"{s} / {e}" for s, e in mixed.values))
            pairs = pairs.drop(mixed.index)
        if pairs.empty:
            st.info("Add at least one stock and ETF.")
            st.stop()

        tickers = tuple(dict.fromkeys(list(pairs["stock"]) + list(pairs["etf"])))
        with st.spinner("Loading one year of prices..."):
            prices, source = get_prices(tickers, date.today() - timedelta(days=400))
        if prices is None:
            st.error("No price data. Check the tickers on Yahoo Finance.")
            st.stop()
        missing = [t for t in tickers if prices[t].isna().all()]
        if missing:
            st.warning("No data for " + ", ".join(missing) + ". Those rows are skipped, check the tickers.")
            pairs = pairs[~pairs["stock"].isin(missing) & ~pairs["etf"].isin(missing)]
            if pairs.empty:
                st.stop()

        table = watchlist(prices, pairs.reset_index(drop=True), limits)
        flagged = table[table["alerts"] != ""]
        st.subheader(f"{len(flagged)} of {len(table)} stocks need a look")
        for _, r in flagged.iterrows():
            st.markdown(f"- **{r['stock']}** (vs {r['etf']}): {r['alerts']}")

        shown = pd.DataFrame({
            "Stock": table["stock"], "ETF": table["etf"], "Last date": table["last_date"],
            "Last price": table["last_price"], "Latest session %": table["day_change"].map(pct),
            "Excess 20d %": table["excess_20d"].map(pct), "Excess 3m %": table["excess_3m"].map(pct),
            "Excess 1y %": table["excess_1y"].map(pct), "Beta 1y": table["beta_1y"],
            "Off 3m high %": table["off_high_3m"].map(pct), "Alerts": table["alerts"],
        })
        styled = shown.style.apply(
            lambda r: ["background-color: rgba(255, 75, 75, 0.15)" if r["Alerts"] else "" for _ in r], axis=1
        ).format({"Last price": "{:.2f}", "Latest session %": "{:+.1f}", "Excess 20d %": "{:+.1f}", "Excess 3m %": "{:+.1f}",
                  "Excess 1y %": "{:+.1f}", "Beta 1y": "{:.2f}", "Off 3m high %": "{:.1f}"}, na_rep="-")
        st.dataframe(styled, hide_index=True, width="stretch", height=35 * (len(shown) + 1) + 3)
        st.caption(f"Source: {source}. Excess = stock return minus ETF return over the same days. "
                   "During market hours the latest session is still in progress. A dash means not enough history "
                   f"(for example, beta needs a full year). Prices refresh every 15 minutes. {DELAY_NOTE}")

pair_names = [f"{s} vs {e}" for s, e in pairs.values]
CUSTOM = "Custom: type any two tickers"


def pick_pair(key):
    """A pair from the watchlist, or any two tickers typed in. Returns (stock, etf) or None if not usable."""
    choice = st.selectbox("Pair", pair_names + [CUSTOM], key=key)
    if choice != CUSTOM:
        return tuple(choice.split(" vs "))
    c1, c2 = st.columns(2)
    stock = c1.text_input("Stock ticker", "0700.HK", key=key + "_stock").strip().upper()
    etf = c2.text_input("Sector ETF ticker", "3067.HK", key=key + "_etf").strip().upper()
    st.caption("Hong Kong tickers end in .HK, for example 0700.HK. The stock and ETF must trade on the same exchange.")
    if not stock or not etf or stock == etf:
        st.info("Enter two different tickers.")
        return None
    if market(stock) != market(etf):
        st.error(f"{stock} and {etf} trade on different exchanges. Pick an ETF from the same market.")
        return None
    return stock, etf


# ---------- Pair detail: checks, metrics, chart, prices ----------
with tab_pair:
    picked = pick_pair("pair_choice")
    stock, etf = picked if picked else (None, None)
    start = st.date_input("Start date", date(2024, 1, 1), min_value=date(2010, 1, 1), max_value=date.today())
    pp = None
    if picked:
        with st.spinner("Loading prices..."):
            pp, psource = get_prices((stock, etf), start)
        if pp is None or pp.isna().all().any():
            st.error(f"No price data found for {stock} or {etf}. Check the tickers on Yahoo Finance.")
            pp = None
    if pp is not None:
        issues = check_prices(pp)
        st.subheader("1. Data checks")
        if issues:
            st.warning(f"{len(issues)} {'issue' if len(issues) == 1 else 'issues'} to look at before trusting the numbers.")
            st.dataframe(pd.DataFrame(issues, columns=["Ticker", "Issue", "Detail"]), hide_index=True, width="stretch")
        else:
            st.success("No data issues found.")
        try:
            m = pair_metrics(pp[stock], pp[etf])
        except ValueError as e:
            st.error(f"Cannot compare this pair: {e}.")
        else:
            st.subheader("2. Results")
            st.caption(f"{m['start']} to {m['end']}, {m['days']} common trading days. Source: {psource}.")
            # three per row so long numbers like +213.4% are not cut off
            rows = [
                [(f"{stock} return", f"{m['stock_return']:+.1%}"), (f"{etf} return", f"{m['etf_return']:+.1%}"),
                 ("Excess return", f"{m['excess_return']:+.1%}")],
                [(f"{stock} volatility", f"{m['stock_vol']:.1%}"), (f"{etf} volatility", f"{m['etf_vol']:.1%}"),
                 ("Beta", f"{m['beta']:.2f}")],
                [(f"{stock} max drawdown", f"{m['stock_max_drawdown']:.1%}"),
                 (f"{etf} max drawdown", f"{m['etf_max_drawdown']:.1%}"), ("Correlation", f"{m['correlation']:.2f}")],
            ]
            for row in rows:
                for col, (label, value) in zip(st.columns(3), row):
                    col.metric(label, value)

            st.subheader("3. Price chart (rebased to 100)")
            both = pp[[stock, etf]].dropna()
            st.line_chart(both / both.iloc[0] * 100)
            st.caption("Each line starts at 100 on the first common date, so the chart compares growth, not price levels.")
            if st.toggle("Show actual prices"):
                prices_table = pp[[stock, etf]].dropna(how="all").sort_index(ascending=False)
                prices_table.index = prices_table.index.date
                st.caption(f"Daily closing prices from {psource}. Newest first. Blank means no trade that day.")
                st.dataframe(prices_table.round(2), width="stretch", height=300)
                st.download_button("Download prices (CSV)", prices_table.to_csv(index_label="Date"),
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

# ---------- Intraday: latest session in 5-minute steps, refreshed every minute ----------
with tab_live:
    live_picked = pick_pair("live_choice")
    lstock, letf = live_picked if live_picked else (None, None)

    @st.fragment(run_every="60s")
    def intraday():
        data = get_intraday((lstock, letf))
        if data is None or not {lstock, letf} <= set(data.columns):
            st.info(f"No intraday data for {lstock} and {letf} right now. Markets may be closed, or a ticker may be wrong.")
            return
        data = data[[lstock, letf]].ffill().dropna()
        if data.empty:
            st.info(f"No overlapping intraday data for {lstock} and {letf} yet.")
            return
        daily = get_daily_close((lstock, letf))
        session = data.index[-1].date()
        # only once the session has ended is the daily close final and safe to compare with
        ended = pd.Timestamp.now(tz="UTC") - data.index[-1] > pd.Timedelta(minutes=30)
        for col, t in zip(st.columns(2), [lstock, letf]):
            last = data[t].iloc[-1]
            closes = daily[t].dropna() if daily is not None and t in daily.columns else pd.Series(dtype=float)
            prev = closes[closes.index.date < session]
            change = f"{last / prev.iloc[-1] - 1:+.2%} vs previous close" if len(prev) else None
            col.metric(f"{t} latest", f"{last:.2f}", change)
            # the 5-minute feed can stop early or miss the closing auction
            same_day = closes[closes.index.date == session]
            if ended and len(same_day) and abs(last / same_day.iloc[-1] - 1) > 0.005:
                col.warning(f"Last 5-minute price differs from the official close ({same_day.iloc[-1]:.2f}) by "
                            f"{last / same_day.iloc[-1] - 1:+.1%}. The intraday feed may be incomplete.")
        import altair as alt

        rebased = (data / data.iloc[0] * 100).rename_axis("Time").reset_index()
        rebased = rebased.melt(id_vars="Time", var_name="Ticker", value_name="Rebased")
        # intraday moves are small, so the y-axis must not start at zero or the lines look flat
        chart = alt.Chart(rebased).mark_line().encode(
            x=alt.X("Time:T", title=None), y=alt.Y("Rebased:Q", scale=alt.Scale(zero=False), title="Rebased to 100"),
            color="Ticker:N")
        st.altair_chart(chart, use_container_width=True)
        last_bar = data.index[-1].tz_convert("UTC") if data.index[-1].tzinfo else data.index[-1]
        st.caption(f"Latest session in 5-minute steps, rebased to 100 at the first bar. Last bar: "
                   f"{last_bar:%Y-%m-%d %H:%M} UTC. Refreshes every minute. {DELAY_NOTE}")

    if live_picked:
        intraday()

st.caption("Source code, tests and review log: [github.com/tim20020714-dot/stock-vs-sector-etf]"
           "(https://github.com/tim20020714-dot/stock-vs-sector-etf)")
