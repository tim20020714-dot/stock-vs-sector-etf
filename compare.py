"""Compare stocks with their sector ETFs and flag data problems before trusting the numbers.

Usage:
    python compare.py                      # download prices for pairs.csv from Yahoo Finance
    python compare.py --prices prices.csv  # use a saved price file instead (date column + one column per ticker)
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

TRADING_DAYS = 252
OUT = Path("output")


def load_pairs(path="pairs.csv"):
    return pd.read_csv(path)


def download_prices(tickers, start, end):
    import yfinance as yf  # only needed when downloading

    data = yf.download(sorted(set(tickers)), start=start, end=end, auto_adjust=True, progress=False)
    return data["Close"]


def load_saved_prices(path):
    prices = pd.read_csv(path, index_col=0, parse_dates=True)
    dup = prices.index[prices.index.duplicated()]
    if len(dup):
        raise ValueError(f"duplicate dates in {path}, e.g. {dup[0].date()}")
    return prices.sort_index()


def market(ticker):
    # "0700.HK" -> "HK", "XOM" -> "US"
    return ticker.rsplit(".", 1)[1] if "." in ticker else "US"


def check_prices(prices, stale_days=5, jump=0.20):
    """Return a list of issues a person should look at before using the data."""
    issues = []
    for t in prices.columns:
        s = prices[t]
        first, last = s.first_valid_index(), s.last_valid_index()
        if first is None:
            issues.append((t, "no data", ""))
            continue
        # a gap only counts if another ticker on the same exchange traded that day (otherwise it is a holiday)
        peers = [c for c in prices.columns if c != t and market(c) == market(t)]
        # with no peer to confirm the calendar, every row counts as a possible trading day
        traded = prices[peers].notna().any(axis=1) if peers else pd.Series(True, index=s.index)
        missing = s.isna() & traded
        for label, part in [("missing at start", missing[:first]), ("missing prices", missing[first:last]),
                            ("missing at end", missing[last:])]:
            if part.any():
                issues.append((t, label, f"{part.sum()} day(s), e.g. {part[part].index[0].date()}"))
        bad = s[~np.isfinite(s) & s.notna() | (s <= 0)]
        if len(bad):
            issues.append((t, "invalid price", f"{bad.iloc[0]} on {bad.index[0].date()}"))
        # stale prices: count identical prices on trading days, a real gap breaks the run
        on_days = s[traded | s.notna()]
        same = (on_days.diff() == 0).astype(int)
        longest = same.groupby((same == 0).cumsum()).sum().max()
        if longest + 1 >= stale_days:
            issues.append((t, "price unchanged", f"{longest + 1} days in a row"))
        valid = s.dropna()
        moves = valid.pct_change()
        for d in moves.index[moves.abs() > jump]:
            prev = valid.index[valid.index.get_loc(d) - 1]
            issues.append((t, "large move", f"{prev.date()} to {d.date()} {moves[d]:+.1%} (check for split or bad tick)"))
    return issues


def max_drawdown(prices):
    peak = prices.cummax()
    return (prices / peak - 1).min()


def pair_metrics(stock, etf):
    """Metrics for one stock vs its ETF, using only dates where both traded.

    Both returns then cover the same interval, so beta and correlation compare like with like.
    """
    both = pd.concat([stock, etf], axis=1, keys=["stock", "etf"]).dropna()
    if len(both) < 3:
        raise ValueError(f"only {len(both)} common dates")
    if not (np.isfinite(both) & (both > 0)).all().all():
        raise ValueError("invalid (non-positive or non-finite) prices")
    r = both.pct_change().dropna()
    beta = r["stock"].cov(r["etf"]) / r["etf"].var() if r["etf"].var() > 0 else np.nan
    with np.errstate(invalid="ignore", divide="ignore"):  # a flat series has no correlation
        corr = r["stock"].corr(r["etf"])
    window = slice(both.index[0], both.index[-1])
    total = both.iloc[-1] / both.iloc[0] - 1
    return {
        "start": both.index[0].date(),
        "end": both.index[-1].date(),
        "days": len(both),
        "stock_return": total["stock"],
        "etf_return": total["etf"],
        "excess_return": total["stock"] - total["etf"],
        "stock_vol": r["stock"].std() * np.sqrt(TRADING_DAYS),
        "etf_vol": r["etf"].std() * np.sqrt(TRADING_DAYS),
        "beta": beta,
        "correlation": corr,
        # drawdown uses each fund's own trading days, so a low on a day the other did not trade is kept
        "stock_max_drawdown": max_drawdown(stock.dropna().loc[window]),
        "etf_max_drawdown": max_drawdown(etf.dropna().loc[window]),
    }


def plot_pair(stock, etf, title, path):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    both = pd.concat([stock, etf], axis=1).dropna()
    rebased = both / both.iloc[0] * 100
    ax = rebased.plot(figsize=(8, 4), title=title)
    ax.set_ylabel("Rebased to 100")
    ax.set_xlabel("")
    plt.tight_layout()
    plt.savefig(path, dpi=120)
    plt.close()


def write_report(summary, issues, path, source):
    pct = ["stock_return", "etf_return", "excess_return", "stock_vol", "etf_vol", "stock_max_drawdown", "etf_max_drawdown"]
    shown = summary.copy()
    for c in pct:
        shown[c] = shown[c].map("{:+.1%}".format)
    shown["beta"] = shown["beta"].map("{:.2f}".format)
    shown["correlation"] = shown["correlation"].map("{:.2f}".format)
    lines = ["# Stock vs sector ETF report", "", shown.to_markdown(index=False), "", "## Data checks", ""]
    if issues:
        lines += ["| Ticker | Issue | Detail |", "|---|---|---|"] + [f"| {t} | {i} | {d} |" for t, i, d in issues]
    else:
        lines.append("No issues found.")
    lines += ["", f"Price source: {source}. Not investment advice."]
    Path(path).write_text("\n".join(lines) + "\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pairs", default="pairs.csv")
    p.add_argument("--prices", help="saved price CSV instead of downloading")
    p.add_argument("--start", default="2024-01-01")
    p.add_argument("--end", default=None)
    a = p.parse_args()

    pairs = load_pairs(a.pairs)
    tickers = list(pairs["stock"]) + list(pairs["etf"])
    for _, row in pairs.iterrows():
        if market(row["stock"]) != market(row["etf"]):
            raise ValueError(f"{row['stock']} and {row['etf']} trade on different exchanges")
    if a.prices:
        prices = load_saved_prices(a.prices)
        source = f"saved file {a.prices} (assumed adjusted close)"
    else:
        prices = download_prices(tickers, a.start, a.end)
        source = "Yahoo Finance adjusted close"
    OUT.mkdir(exist_ok=True)
    prices.to_csv(OUT / "prices.csv")

    issues = check_prices(prices[tickers].loc[:, lambda df: ~df.columns.duplicated()])
    rows = []
    for _, row in pairs.iterrows():
        try:
            m = pair_metrics(prices[row["stock"]], prices[row["etf"]])
        except ValueError as e:
            issues.append((f"{row['stock']} / {row['etf']}", "pair skipped", str(e)))
            continue
        rows.append({"stock": row["stock"], "etf": row["etf"], "name": row["name"], **m})
        plot_pair(prices[row["stock"]], prices[row["etf"]], f"{row['name']}: {row['stock']} vs {row['etf']}",
                  OUT / f"{row['stock']}_vs_{row['etf']}.png")
    summary = pd.DataFrame(rows)
    summary.to_csv(OUT / "summary.csv", index=False)
    write_report(summary, issues, OUT / "report.md", source)
    print(f"{len(rows)} pairs, {len(issues)} data issues. See {OUT}/report.md")


if __name__ == "__main__":
    main()
