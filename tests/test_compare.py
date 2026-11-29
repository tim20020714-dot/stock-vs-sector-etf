import numpy as np
import pandas as pd
import pytest

from compare import check_prices, load_saved_prices, max_drawdown, pair_metrics

DATES = pd.bdate_range("2025-01-01", periods=100)


def series(returns, start=100.0):
    return pd.Series(start * np.cumprod(1 + np.asarray(returns)), index=DATES)


def test_beta_is_two_when_stock_moves_twice_the_etf():
    rng = np.random.default_rng(0)
    etf_r = rng.normal(0, 0.01, len(DATES))
    m = pair_metrics(series(2 * etf_r), series(etf_r))
    assert m["beta"] == pytest.approx(2.0)
    assert m["correlation"] == pytest.approx(1.0)


def test_only_common_dates_are_used():
    stock = series(np.full(len(DATES), 0.001))
    etf = stock.copy()
    etf.iloc[10:15] = np.nan  # e.g. a market holiday on one exchange
    m = pair_metrics(stock, etf)
    assert m["days"] == len(DATES) - 5


def test_max_drawdown():
    prices = pd.Series([100, 120, 90, 130], index=DATES[:4])
    assert max_drawdown(prices) == pytest.approx(-0.25)


def test_checks_flag_gaps_stale_prices_and_jumps():
    s = series(np.full(len(DATES), 0.001))
    s.iloc[20] = np.nan
    s.iloc[40:47] = s.iloc[40]
    s.iloc[60:] = s.iloc[60:] * 1.5
    issues = {i for _, i, _ in check_prices(pd.DataFrame({"X": s}))}
    assert issues == {"missing prices", "price unchanged", "large move"}


def test_holidays_are_not_flagged_but_single_gaps_are():
    us = series(np.full(len(DATES), 0.001))
    hk = us.copy()
    prices = pd.DataFrame({"XOM": us, "XLE": us, "0700.HK": hk, "3067.HK": hk})
    prices.loc[DATES[5], ["XOM", "XLE"]] = np.nan  # US holiday, both missing
    prices.loc[DATES[8], "3067.HK"] = np.nan  # only one HK ticker missing
    issues = check_prices(prices)
    assert [(t, i) for t, i, _ in issues] == [("3067.HK", "missing prices")]


def test_clean_data_has_no_issues():
    s = series(np.full(len(DATES), 0.001))
    assert check_prices(pd.DataFrame({"X": s})) == []


def test_total_return_excess_return_and_volatility():
    stock = pd.Series([100.0, 110.0, 99.0, 121.0], index=DATES[:4])
    etf = pd.Series([100.0, 105.0, 105.0, 110.25], index=DATES[:4])
    m = pair_metrics(stock, etf)
    assert m["stock_return"] == pytest.approx(0.21)
    assert m["etf_return"] == pytest.approx(0.1025)
    assert m["excess_return"] == pytest.approx(0.1075)
    daily = pd.Series([0.10, -0.10, 121 / 99 - 1])
    assert m["stock_vol"] == pytest.approx(daily.std() * np.sqrt(252))


def test_stale_run_counts_identical_prices():
    s = series(np.full(len(DATES), 0.001))
    s.iloc[40:44] = s.iloc[40]  # 4 identical prices: not flagged
    assert check_prices(pd.DataFrame({"X": s})) == []
    s.iloc[44] = s.iloc[40]  # 5 identical prices: flagged
    assert [i for _, i, _ in check_prices(pd.DataFrame({"X": s}))] == ["price unchanged"]


def test_drawdown_keeps_low_on_a_day_the_etf_did_not_trade():
    stock = pd.Series([100.0, 50.0, 100.0, 100.0], index=DATES[:4])
    etf = pd.Series([100.0, np.nan, 100.0, 100.0], index=DATES[:4])
    assert pair_metrics(stock, etf)["stock_max_drawdown"] == pytest.approx(-0.5)


def test_late_start_is_flagged():
    a = series(np.full(len(DATES), 0.001))
    b = a.copy()
    b.iloc[:10] = np.nan  # download began 10 days late
    issues = check_prices(pd.DataFrame({"XOM": a, "XLE": b}))
    assert [(t, i) for t, i, _ in issues] == [("XLE", "missing at start")]


def test_too_little_overlap_or_bad_prices_raise():
    s = series(np.full(len(DATES), 0.001))
    with pytest.raises(ValueError):
        pair_metrics(s.iloc[:2], s.iloc[:2])
    bad = s.copy()
    bad.iloc[5] = 0
    with pytest.raises(ValueError):
        pair_metrics(bad, s)


def test_saved_prices_are_sorted_and_duplicates_rejected(tmp_path):
    p = tmp_path / "p.csv"
    p.write_text("Date,X\n2025-01-03,2\n2025-01-02,1\n")
    assert list(load_saved_prices(p)["X"]) == [1, 2]
    p.write_text("Date,X\n2025-01-02,1\n2025-01-02,2\n")
    with pytest.raises(ValueError):
        load_saved_prices(p)
