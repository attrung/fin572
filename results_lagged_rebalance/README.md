# Momentum with delayed rebalancing (execution lag)

The baseline is the **dynamic 10% strategy** of the cutoff study (`results_percentile/`, all-firm breakpoints,
top / bottom 10% = D10 − D1). At the last close of month t−1 it ranks stocks, forms the legs, sets the
dynamic weight w, and trades at that same close (**instant** execution, the usual academic convention).

Here the **decision stays exactly the baseline's**: the same stocks in each leg, the same w (IS, OOS and cvol)
and the same 19%-vol scale, all from data up to the last close of month t−1. **Only the trade is delayed** to
the close of trading day d of month t. Until then the previous month's legs and w are held.

| Execution lag | Trade at the close of | Holding period of the month-t decision |
|---|---|---|
| **Instant (baseline)** | last trading day of month t−1 | all of month t |
| 1-day lag | trading day 1 of month t | trading day 2 of t → day 1 of t+1 |
| 3-day lag | trading day 3 of month t | trading day 4 of t → day 3 of t+1 |
| 5-day lag | trading day 5 of month t | trading day 6 of t → day 5 of t+1 |

Value weights are the market caps at the trade-day close; a stock with no market cap that day (e.g. delisted
since month end) is not bought. Monthly returns of the lagged strategies compound daily returns, since the
holding periods cut through months. So any difference from the baseline is the pure cost of trading late,
before transaction costs.

## Checks

| Check | Result |
|---|---|
| Lag 0 legs (monthly and daily) vs `data/processed/cutoffs/*_legs_allfirm` (10%) | identical (difference 0) |
| Lag 0 WML, cvol, dyn (IS), dyn (OOS) vs `results_percentile/allfirm/strategies_10pct.csv` | largest difference 6e-13 |
| Lag 0 from daily instead of monthly CRSP returns (method alone) | Sharpe ratio changes by +0.003 to +0.008 |
| Lagged legs and w vs the baseline's | same stocks and same w for every month; only the dates move |

## Headline numbers

| | Instant (baseline) | 1-day lag | 3-day lag | 5-day lag |
|---|---|---|---|---|
| **dyn (OOS) Sharpe ratio, 1972–2025** | **1.08** | 1.07 | 1.02 | 0.96 |
| dyn (OOS) Sharpe ratio, 2006–2025 | **0.67** | 0.64 | 0.63 | 0.55 |
| dyn (IS) Sharpe ratio, 1960–2025 | 1.23 | 1.23 | 1.19 | 1.15 |
| cvol Sharpe ratio, 1960–2025 | 1.09 | 1.08 | 1.05 | 1.03 |
| dyn (OOS) FF3 alpha, 1972–2025 (%/yr) [t] | 21.4 [8.2] | 21.4 [8.1] | 20.9 [7.9] | 19.8 [7.4] |
| dyn (OOS) max drawdown, 1972–2025 (%) | −33.3 | −35.7 | −36.9 | −40.1 |
| dyn (OOS) worst month, 1972–2025 (%) | −19.3 | −18.8 | −20.0 | −19.3 |
| Standard WML Sharpe ratio, 1960–2025 | 0.71 | 0.67 | 0.60 | 0.49 |
| Standard WML Sharpe ratio, 2006–2025 | 0.33 | 0.24 | 0.15 | −0.00 |
| Standard WML worst month (%) | −47.4 | −55.5 | −69.1 | −100.8 |
| Standard WML max drawdown (%) | −83.6 | −88.9 | −94.4 | −100.2 |
| Stock turnover per leg, one-way (%/yr) | 456 | 460 | 460 | 461 |

The full set (all four periods, alpha, skewness, Table 3 / 5 coefficients, IS and OOS) is in `summary.md`.

## What we find

1. **A 1-day delay costs almost nothing; 3 to 5 days cost a little.** The dynamic (OOS) Sharpe ratio goes
   from 1.08 to 1.07 / 1.02 / 0.96 (1972–2025), and its alpha stays above 19%/yr with t > 7 at every lag.
2. **The dynamic strategy still avoids the crash.** Its worst month is about −19% at every lag; its max
   drawdown deepens a little (−33% to −40%). In Mar–Apr 2009 its weight was small, so even a 5-day lag
   gained (+0.2% and +2.2%).
3. **Standard WML is much more sensitive to the delay.** Its Sharpe ratio falls from 0.71 to 0.49, and since
   2006 to zero. With a 5-day lag, the legs formed at the end of Feb 2009 are bought on Friday 6 Mar 2009,
   the last close before the market bottom. Over the next month the losers gain 106%, and the $1-long /
   $1-short position loses all its capital (−100.8% in April 2009). In the cumulative figure its line stops
   there (marked ×), because a loss of 100% or more has no log return. Its monthly log skewness is undefined
   for any period that includes that month (shown as nan).
4. **The cost is concentrated in sharp turns early in the month.** For dyn (OOS), the shortfall versus instant
   is −0.1 / −0.7 / −1.7 %/yr. With a 5-day lag, 77% of it comes from 10 months (Jan 1974, Oct 1982,
   Aug 1984, Feb 1991, ...), when the old positions were still held through a fast reversal. With a 1-day
   lag the shortfall is noise: the lag does worse in only about half the months.

**Caveats.**
- The trades are the same at every lag, so the differences are before any transaction costs.
- Trades happen at the close of day d. The data has no opening or intraday prices, so spreading trades
  through the day can't be modelled.

## Files

| Path | Content |
|---|---|
| `summary.md` | highlights and the comparison table for 1960–2025, 2006–2025, 1960–2013, 2013–2025 |
| `comparison.csv` | the same numbers, long format |
| `drawdowns.csv` | deepest drawdown of each strategy and lag: peak, trough, recovery |
| `lag<d>/tables_lag<d>.md` | full replication report for one lag (Tables 1–5, Figure 5 numbers, Table 7) |
| `lag<d>/strategies_lag<d>.csv` | monthly WML / cvol / dyn (IS) / dyn (OOS) returns |
| `figs/dyn_oos_cumulative_*.png`, `figs/dyn_is_cumulative_*.png` | dynamic strategy at every lag, with standard instant WML |
| `figs/*_sharpe_by_lag.png` | Sharpe ratio by lag, full period vs last 20 years |
| `figs/wml_cumulative_*.png` | standard WML at every lag (raw and 19% vol) |
| `figs/drawdowns_over_time.png` | underwater chart: standard instant WML vs dynamic (OOS) at every lag |

Code: `src/lagged_rebalance_portfolios.py` (legs), `src/lagged_rebalance_garch.py` (the baseline's volatility
forecasts), `src/lagged_rebalance_report.py` (strategies, tables, figures, using the shared machinery in
`src/rebalance_freq_report.py`; `check` reproduces the baseline).
