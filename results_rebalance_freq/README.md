# Momentum by rebalancing frequency

The baseline is the **dynamic 10% strategy** of the cutoff study (`results_percentile/`, all-firm breakpoints,
top / bottom 10% = D10 − D1). It rebalances monthly. Here we change the **rebalancing frequency**, which
moves two things together, at the same frequency:

- **A.** how often the dynamic weight w is updated, and
- **B.** how often the stock legs (top / bottom 10%) are re-formed.

| Rebalancing frequency | Re-formations per year | Legs formed at | Held until |
|---|---|---|---|
| Weekly | 52 | the last trading day of each week | the next week |
| **Monthly (baseline)** | 12 | each month end | the next month end |
| Bi-monthly | 6 | the end of Dec, Feb, Apr, Jun, Aug, Oct | 2 months later |
| Quarterly | 4 | the end of Dec, Mar, Jun, Sep | 3 months later |

Everything else is as in the baseline: same stocks and filters, same signal (return from t-12 to t-2;
weekly uses the daily version: daily log returns from 252 to 21 trading days back), value weights at
formation, the same GARCH / regression forecasts of the dynamic weight, IS and OOS versions, cvol
benchmark, and 19% vol scaling (Figure 5). Between re-formations **nothing is traded**: the legs are
buy-and-hold and the dollar positions drift.

## How the dynamic weight is set at each frequency

At each re-formation day: w = forecast mean / forecast variance of the next period's WML return.

- **Mean**: the period's WML return regressed on bear flag × market variance (IB × var_m) at the formation
  day. Monthly-based frequencies use the baseline's monthly IB and var_m. Weekly uses the same definitions
  from daily data (market return over the past 24 months, variance of the last 126 daily market returns).
- **Variance**: realized WML volatility over the period regressed on a GJR-GARCH forecast for the period
  (5 / 22 / 44 / 66 trading days) and the past 126-day volatility.
- **dyn (IS)** fits both regressions on all periods; **dyn (OOS)** only on periods that ended before the
  formation day, with GARCH re-fitted at every re-formation from 1970. The first OOS weight is in Jan 1972 at
  every frequency, as in the baseline.

Monthly returns compound the strategy's value inside each period: 1 + w × (growth of winners − growth of
losers). For monthly rebalancing this is exactly the baseline's w × (Winners − Losers).

## Check: monthly is the baseline

| Check | Result |
|---|---|
| Monthly and daily legs vs `data/processed/cutoffs/*_legs_allfirm` (10%) | identical (difference 0) |
| GARCH / realized-vol table vs `wml_vol_allfirm_10` | identical (difference 0) |
| WML, cvol, dyn (IS), dyn (OOS) vs `results_percentile/allfirm/strategies_10pct.csv` | largest difference 6e-13 |

So any difference between frequencies comes from the frequency alone.

## Headline numbers

| | Weekly | Monthly (baseline) | Bi-monthly | Quarterly |
|---|---|---|---|---|
| **dyn (OOS) Sharpe ratio, 1972–2025** | **1.19** | 1.08 | 1.00 | 1.08 |
| dyn (OOS) Sharpe ratio, 2006–2025 | **0.74** | 0.67 | 0.62 | 0.64 |
| dyn (IS) Sharpe ratio, 1960–2025 | 1.24 | 1.23 | 1.19 | 1.25 |
| cvol Sharpe ratio, 1960–2025 | 1.14 | 1.09 | 1.09 | 1.00 |
| dyn (OOS) max drawdown, 1972–2025 (%) | −34.9 | −33.3 | −38.5 | −37.2 |
| dyn (OOS) worst month, 1972–2025 (%) | −20.3 | −19.3 | −22.5 | −27.3 |
| Standard WML Sharpe ratio, 1960–2025 | 0.73 | 0.71 | 0.64 | 0.56 |
| Standard WML Sharpe ratio, 2006–2025 | 0.32 | 0.33 | 0.27 | 0.17 |
| Standard WML max drawdown, 1960–2025 (%) | −84.8 | −83.6 | −99.9 | −92.0 |
| Stock turnover per leg, one-way (%/yr) | 1,070 | 456 | 298 | 234 |
| Change in dynamic w per year (× average \|w\|) | 8.1 | 3.1 | 2.1 | 1.3 |

The full set (all four periods, alpha, skewness, Table 3 / 5 coefficients, IS and OOS) is in `summary.md`.

## What we find

1. **Weekly rebalancing is the best; the slower schedules are close to the baseline.** The OOS Sharpe ratio is
   1.19 weekly vs 1.08 monthly over 1972–2025, and 0.74 vs 0.67 over 2006–2025. Bi-monthly and quarterly are
   within 0.08 of monthly.
2. **There is no clean frequency trend.** The in-sample Sharpe ratio is flat (1.19–1.25), so the forecast works
   about as well at every horizon. Bi-monthly does worse than quarterly, which points to noise, including
   the choice of start months, rather than a steady cost of rebalancing less often.
3. **The dynamic strategy removes the crash at every frequency.** Max drawdown stays at −33% to −39% and
   the worst month at −19% to −27%, against −84% to −100% and −47% to −99.5% for standard WML.
4. **Standard WML is hurt most by slow re-formation.** Its Sharpe ratio falls from 0.71 (monthly) to 0.56
   (quarterly). Without a monthly reset, the short position grows as the losers rally. The bi-monthly legs
   formed at the end of Feb 2009 lost 99.7% of capital over Mar–Apr 2009 (losers ×2.04, winners ×1.04),
   against −69% with the monthly reset. The dynamic weight was small then, so the dynamic strategy avoids this.
5. **Faster rebalancing costs much more trading.** Weekly needs 2.3× the monthly stock turnover and 2.6× the
   changes in w. Quarterly matches the monthly OOS Sharpe ratio over 1972–2025 with about half the turnover.

**Caveats.**
- All returns are before trading costs; with costs, the slower schedules gain on the faster ones.
- Bi-monthly and quarterly results depend on the months the schedule starts in. Only one start (January) is run.
- Weekly uses a daily version of the signal, so its legs differ slightly from the monthly signal's, not only in timing.
- The OOS volatility regression at quarterly frequency starts with only 8 past periods, so its early weights are noisy.

## Files

| Path | Content |
|---|---|
| `summary.md` | highlights and the comparison table for 1960–2025, 2006–2025, 1960–2013, 2013–2025 |
| `comparison.csv` | the same numbers, long format |
| `drawdowns.csv` | deepest drawdown of each strategy and frequency: peak, trough, recovery |
| `<freq>/tables_<freq>.md` | full replication report for one frequency (Tables 1–5, Figure 5 numbers, Table 7) |
| `<freq>/strategies_<freq>.csv` | monthly WML / cvol / dyn (IS) / dyn (OOS) returns |
| `figs/dyn_oos_cumulative_*.png`, `figs/dyn_is_cumulative_*.png` | dynamic strategy at every frequency, with standard monthly WML |
| `figs/*_sharpe_by_frequency.png` | Sharpe ratio by frequency, full period vs last 20 years |
| `figs/wml_cumulative_*.png` | standard WML re-formed at every frequency (raw and 19% vol) |
| `figs/drawdowns_over_time.png` | underwater chart: standard monthly WML vs dynamic (OOS) at every frequency |

Code: `src/rebalance_freq_portfolios.py` (legs), `src/rebalance_freq_garch.py` (volatility forecasts),
`src/rebalance_freq_report.py` (strategies, tables, figures; `check` reproduces the baseline).
