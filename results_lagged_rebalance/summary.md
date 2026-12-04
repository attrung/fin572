# Momentum with delayed rebalancing: dynamic 10% strategy (all-firm breakpoints)

## Highlights

- **A 1-day delay costs almost nothing; 3–5 days cost a little for the dynamic strategy.** dyn (OOS) Sharpe ratio, instant / 1-day / 3-day / 5-day lag: 1.08 / 1.07 / 1.02 / 0.96 (1972–2025) and 0.67 / 0.64 / 0.63 / 0.55 (2006–2025). FF3 alpha (OOS) 21.4 / 21.4 / 20.9 / 19.8 %/yr, still t > 7 at every lag.
- **The dynamic strategy still avoids the crash when it trades late.** dyn (OOS) worst month −19.3% / −18.8% / −20.0% / −19.3% at every lag; max drawdown deepens a little, −33% / −36% / −37% / −40%. In Mar–Apr 2009 its weight was small, so the lag did not matter (+0.2% and +2.2% with a 5-day lag).
- **Standard WML is much more sensitive to the delay.** Sharpe ratio 0.71 / 0.67 / 0.60 / 0.49 (0.33 / 0.24 / 0.15 / −0.00 over 2006–2025), worst month −47% / −56% / −69% / −101%. With a 5-day lag the end-of-Feb-2009 legs are bought on Fri 6 Mar 2009, the last close before the market bottom; over the next month the losers gain 106% and the $1-long / $1-short position loses all its capital.
- **The cost of delay is concentrated in sharp turns early in the month.** For dyn (OOS) the shortfall versus instant is −0.1 / −0.7 / −1.7 %/yr; with a 5-day lag, 77% of it comes from 10 months (Jan 1974, Oct 1982, Aug 1984, Feb 1991, ...), when the old positions were still held through a fast reversal.
- **Same trades, same turnover.** Every lag holds the baseline's stocks and dynamic weight (stock turnover 456–461 %/yr per leg), so the differences are the pure cost of trading late, before transaction costs. Computing the baseline from daily instead of monthly returns changes its Sharpe ratio by less than 0.01.

## Tables

The dynamic 10% strategy (all-firm breakpoints, monthly rebalancing) with an **execution lag**: the signal, the legs and the dynamic weight's forecasts all use data up to the last close of month t-1, exactly as in the baseline, but the trade happens at the close of trading day d of month t (d = 0, the baseline, identical to results_percentile 10%; d = 1, 3, 5). Until the trade the previous month's legs and weight are kept. The holding period is therefore trading day d+1 of month t to trading day d of month t+1.

- **Basic WML**: the plain long-short portfolio (w = 1). Means, sd and alphas in %/year; [t-stats] in brackets. Skewness is of log returns. Max drawdown compounds monthly returns. T3 (2) = Table 3 column (2), the change in WML's market beta in bear markets; T5 (4) = Table 5 column (4), WML on bear flag x market variance (both monthly regressions). Turnover = half the sum of absolute weight changes at each re-formation (drifted old weights vs new weights), summed over a year, averaged over the two legs.
- **Dynamic strategy**: the baseline's weights at every lag: w = forecast mean / forecast variance of next month's WML return, from data up to the end of month t-1. dyn (IS) fits the forecasts on all months, dyn (OOS) only on past months (first weight in Jan 1972). cvol (weight = 1 / past vol) is the paper's benchmark. The lag only delays when each month's w (and legs) start to be held. cvol and dyn use the baseline's scale (19%/year volatility over 1960–2025, Figure 5) at every lag, so each lag holds exactly the baseline's positions and its volatility is close to, not exactly, 19%. "Change in w per year" = average |change in w| at each update, summed over a year, relative to the average |w|. Lagged variants compound daily returns into months; the baseline uses monthly CRSP returns (the difference this makes on its own is in the README).

### 1960:01-2025:12 (full)

| Strategy             | Statistic                                       | Instant (baseline)   | 1-day lag       | 3-day lag       | 5-day lag        |
|:---------------------|:------------------------------------------------|:---------------------|:----------------|:----------------|:-----------------|
| **Basic WML**        | Execution lag (trading days)                    | 0                    | 1               | 3               | 5                |
|                      | Stock turnover per leg, one-way (%/yr)          | 456                  | 460             | 460             | 461              |
|                      | Stocks per leg (avg)                            | 398                  | 393             | 393             | 392              |
|                      | Winners mean (%/yr)                             | 14.79                | 14.62           | 14.36           | 14.21            |
|                      | Losers mean (%/yr)                              | -6.27                | -6.16           | -6.05           | -5.49            |
|                      | WML mean (%/yr)                                 | 21.06                | 20.33           | 18.69           | 16.77            |
|                      | WML sd (%/yr)                                   | 29.67                | 30.44           | 31.38           | 34.28            |
|                      | WML Sharpe ratio                                | 0.71                 | 0.67            | 0.60            | 0.49             |
|                      | CAPM alpha (%/yr) [t]                           | 24.31 [6.79]         | 23.64 [6.42]    | 22.16 [5.84]    | 20.59 [4.97]     |
|                      | CAPM beta                                       | -0.46                | -0.46           | -0.48           | -0.53            |
|                      | Skewness, monthly (log)                         | -2.10                | -2.73           | -3.65           | nan              |
|                      | Skewness, daily (log)                           | -1.20                | -1.22           | -1.23           | -1.25            |
|                      | Worst month (%)                                 | -47.4 (2001-01)      | -55.5 (2009-03) | -69.1 (2009-04) | -100.8 (2009-04) |
|                      | Max drawdown (%)                                | -83.6                | -88.9           | -94.4           | -100.2           |
|                      | Bear-market beta change, T3 (2) [t]             | -0.978 [-6.58]       | -1.007 [-6.60]  | -1.106 [-7.09]  | -1.201 [-7.05]   |
|                      | Bear x variance, T5 (4) [t]                     | -0.649 [-6.50]       | -0.796 [-7.87]  | -0.951 [-9.23]  | -1.197 [-10.84]  |
| **Dynamic strategy** | Sharpe ratio, dyn (IS)                          | 1.23                 | 1.23            | 1.19            | 1.15             |
|                      | Sharpe ratio, dyn (OOS)                         | 1.08                 | 1.07            | 1.02            | 0.96             |
|                      | Sharpe ratio, cvol (benchmark)                  | 1.09                 | 1.08            | 1.05            | 1.03             |
|                      | Mean (%/yr), dyn (IS)                           | 23.44                | 23.59           | 23.25           | 22.76            |
|                      | Mean (%/yr), dyn (OOS)                          | 20.46                | 20.37           | 19.76           | 18.75            |
|                      | sd (%/yr), dyn (IS)                             | 19.00                | 19.24           | 19.49           | 19.74            |
|                      | sd (%/yr), dyn (OOS)                            | 19.00                | 19.12           | 19.32           | 19.50            |
|                      | FF3 alpha (%/yr) [t], dyn (IS)                  | 24.44 [10.33]        | 24.53 [10.23]   | 24.18 [9.95]    | 23.66 [9.61]     |
|                      | FF3 alpha (%/yr) [t], dyn (OOS)                 | 21.43 [8.18]         | 21.35 [8.10]    | 20.90 [7.86]    | 19.83 [7.38]     |
|                      | Skewness, monthly, dyn (IS)                     | 0.65                 | 0.73            | 0.76            | 0.84             |
|                      | Skewness, monthly, dyn (OOS)                    | 0.54                 | 0.58            | 0.58            | 0.52             |
|                      | Worst month (%), dyn (IS)                       | -17.5 (1984-01)      | -17.2 (1984-01) | -18.6 (1985-01) | -19.9 (1985-01)  |
|                      | Worst month (%), dyn (OOS)                      | -19.3 (1974-04)      | -18.8 (1974-04) | -20.0 (1974-04) | -19.3 (1974-04)  |
|                      | Worst month (%), cvol (benchmark)               | -18.2 (1973-07)      | -21.0 (2001-01) | -18.4 (1974-01) | -20.2 (2001-01)  |
|                      | Max drawdown (%), dyn (IS)                      | -32.6                | -32.4           | -32.0           | -33.7            |
|                      | Max drawdown (%), dyn (OOS)                     | -33.3                | -35.7           | -36.9           | -40.1            |
|                      | Change in w per year, dyn (OOS) (x average |w|) | 3.1                  | 3.1             | 3.1             | 3.1              |

### 2006:01-2025:12 (last 20 years)

| Strategy             | Statistic                                       | Instant (baseline)   | 1-day lag       | 3-day lag       | 5-day lag        |
|:---------------------|:------------------------------------------------|:---------------------|:----------------|:----------------|:-----------------|
| **Basic WML**        | Execution lag (trading days)                    | 0                    | 1               | 3               | 5                |
|                      | Stock turnover per leg, one-way (%/yr)          | 457                  | 463             | 463             | 463              |
|                      | Stocks per leg (avg)                            | 369                  | 365             | 365             | 364              |
|                      | Winners mean (%/yr)                             | 13.68                | 13.03           | 12.80           | 12.28            |
|                      | Losers mean (%/yr)                              | 2.28                 | 2.60            | 2.67            | 4.26             |
|                      | WML mean (%/yr)                                 | 11.40                | 8.79            | 5.92            | -0.03            |
|                      | WML sd (%/yr)                                   | 34.81                | 35.94           | 38.39           | 45.10            |
|                      | WML Sharpe ratio                                | 0.33                 | 0.24            | 0.15            | -0.00            |
|                      | CAPM alpha (%/yr) [t]                           | 19.93 [2.71]         | 17.17 [2.24]    | 14.79 [1.81]    | 10.03 [1.04]     |
|                      | CAPM beta                                       | -0.84                | -0.82           | -0.87           | -0.99            |
|                      | Skewness, monthly (log)                         | -2.08                | -2.82           | -4.09           | nan              |
|                      | Skewness, daily (log)                           | -1.19                | -1.22           | -1.23           | -1.26            |
|                      | Worst month (%)                                 | -45.2 (2009-04)      | -55.5 (2009-03) | -69.1 (2009-04) | -100.8 (2009-04) |
|                      | Max drawdown (%)                                | -83.6                | -88.4           | -94.4           | -100.2           |
|                      | Bear-market beta change, T3 (2) [t]             | -0.602 [-2.15]       | -0.712 [-2.46]  | -0.856 [-2.79]  | -1.131 [-3.15]   |
|                      | Bear x variance, T5 (4) [t]                     | -0.660 [-5.17]       | -0.824 [-6.41]  | -0.974 [-7.24]  | -1.287 [-8.39]   |
| **Dynamic strategy** | Sharpe ratio, dyn (IS)                          | 0.72                 | 0.70            | 0.69            | 0.60             |
|                      | Sharpe ratio, dyn (OOS)                         | 0.67                 | 0.64            | 0.63            | 0.55             |
|                      | Sharpe ratio, cvol (benchmark)                  | 0.59                 | 0.53            | 0.51            | 0.44             |
|                      | Mean (%/yr), dyn (IS)                           | 9.44                 | 9.64            | 9.64            | 8.85             |
|                      | Mean (%/yr), dyn (OOS)                          | 7.57                 | 7.25            | 7.09            | 6.14             |
|                      | sd (%/yr), dyn (IS)                             | 13.12                | 13.74           | 14.05           | 14.73            |
|                      | sd (%/yr), dyn (OOS)                            | 11.25                | 11.26           | 11.19           | 11.13            |
|                      | FF3 alpha (%/yr) [t], dyn (IS)                  | 8.62 [2.91]          | 8.66 [2.78]     | 8.52 [2.67]     | 7.54 [2.26]      |
|                      | FF3 alpha (%/yr) [t], dyn (OOS)                 | 7.39 [2.95]          | 7.02 [2.80]     | 6.86 [2.76]     | 5.85 [2.37]      |
|                      | Skewness, monthly, dyn (IS)                     | 1.12                 | 1.76            | 1.92            | 2.64             |
|                      | Skewness, monthly, dyn (OOS)                    | 0.42                 | 0.55            | 0.58            | 0.23             |
|                      | Worst month (%), dyn (IS)                       | -13.8 (2010-12)      | -12.5 (2010-12) | -10.5 (2010-12) | -12.3 (2010-12)  |
|                      | Worst month (%), dyn (OOS)                      | -13.8 (2010-12)      | -12.5 (2010-12) | -10.4 (2010-12) | -12.3 (2010-12)  |
|                      | Worst month (%), cvol (benchmark)               | -13.5 (2010-12)      | -13.4 (2008-01) | -15.4 (2008-01) | -17.8 (2008-01)  |
|                      | Max drawdown (%), dyn (IS)                      | -17.7                | -20.1           | -18.4           | -18.9            |
|                      | Max drawdown (%), dyn (OOS)                     | -16.9                | -19.5           | -17.5           | -17.2            |
|                      | Change in w per year, dyn (OOS) (x average |w|) | 3.7                  | 3.7             | 3.7             | 3.7              |

### 1960:01-2013:03 (paper overlap)

| Strategy             | Statistic                                       | Instant (baseline)   | 1-day lag       | 3-day lag       | 5-day lag        |
|:---------------------|:------------------------------------------------|:---------------------|:----------------|:----------------|:-----------------|
| **Basic WML**        | Execution lag (trading days)                    | 0                    | 1               | 3               | 5                |
|                      | Stock turnover per leg, one-way (%/yr)          | 458                  | 461             | 461             | 461              |
|                      | Stocks per leg (avg)                            | 409                  | 404             | 403             | 403              |
|                      | Winners mean (%/yr)                             | 14.11                | 13.96           | 13.72           | 13.71            |
|                      | Losers mean (%/yr)                              | -7.95                | -7.84           | -7.77           | -7.38            |
|                      | WML mean (%/yr)                                 | 22.07                | 21.26           | 19.73           | 17.88            |
|                      | WML sd (%/yr)                                   | 28.73                | 29.62           | 30.79           | 34.43            |
|                      | WML Sharpe ratio                                | 0.77                 | 0.72            | 0.64            | 0.52             |
|                      | CAPM alpha (%/yr) [t]                           | 24.24 [6.25]         | 23.53 [5.88]    | 22.16 [5.33]    | 20.64 [4.44]     |
|                      | CAPM beta                                       | -0.38                | -0.39           | -0.41           | -0.47            |
|                      | Skewness, monthly (log)                         | -2.37                | -3.18           | -4.26           | nan              |
|                      | Skewness, daily (log)                           | -1.44                | -1.47           | -1.48           | -1.50            |
|                      | Worst month (%)                                 | -47.4 (2001-01)      | -55.5 (2009-03) | -69.1 (2009-04) | -100.8 (2009-04) |
|                      | Max drawdown (%)                                | -83.6                | -88.9           | -94.4           | -100.2           |
|                      | Bear-market beta change, T3 (2) [t]             | -1.046 [-6.79]       | -1.063 [-6.69]  | -1.195 [-7.32]  | -1.353 [-7.44]   |
|                      | Bear x variance, T5 (4) [t]                     | -0.581 [-5.85]       | -0.728 [-7.20]  | -0.899 [-8.70]  | -1.181 [-10.46]  |
| **Dynamic strategy** | Sharpe ratio, dyn (IS)                          | 1.34                 | 1.33            | 1.30            | 1.26             |
|                      | Sharpe ratio, dyn (OOS)                         | 1.19                 | 1.17            | 1.13            | 1.06             |
|                      | Sharpe ratio, cvol (benchmark)                  | 1.19                 | 1.18            | 1.15            | 1.12             |
|                      | Mean (%/yr), dyn (IS)                           | 27.28                | 27.43           | 27.10           | 26.74            |
|                      | Mean (%/yr), dyn (OOS)                          | 24.82                | 24.66           | 23.95           | 22.90            |
|                      | sd (%/yr), dyn (IS)                             | 20.32                | 20.60           | 20.89           | 21.20            |
|                      | sd (%/yr), dyn (OOS)                            | 20.88                | 21.04           | 21.29           | 21.53            |
|                      | FF3 alpha (%/yr) [t], dyn (IS)                  | 28.40 [10.00]        | 28.52 [9.90]    | 28.12 [9.62]    | 27.73 [9.35]     |
|                      | FF3 alpha (%/yr) [t], dyn (OOS)                 | 25.89 [7.79]         | 25.82 [7.71]    | 25.33 [7.49]    | 24.18 [7.06]     |
|                      | Skewness, monthly, dyn (IS)                     | 0.52                 | 0.60            | 0.63            | 0.70             |
|                      | Skewness, monthly, dyn (OOS)                    | 0.37                 | 0.40            | 0.41            | 0.35             |
|                      | Worst month (%), dyn (IS)                       | -17.5 (1984-01)      | -17.2 (1984-01) | -18.6 (1985-01) | -19.9 (1985-01)  |
|                      | Worst month (%), dyn (OOS)                      | -19.3 (1974-04)      | -18.8 (1974-04) | -20.0 (1974-04) | -19.3 (1974-04)  |
|                      | Worst month (%), cvol (benchmark)               | -18.2 (1973-07)      | -21.0 (2001-01) | -18.4 (1974-01) | -20.2 (2001-01)  |
|                      | Max drawdown (%), dyn (IS)                      | -32.6                | -32.4           | -32.0           | -33.7            |
|                      | Max drawdown (%), dyn (OOS)                     | -33.3                | -35.7           | -36.9           | -40.1            |
|                      | Change in w per year, dyn (OOS) (x average |w|) | 3.0                  | 3.0             | 3.0             | 3.0              |

### 2013:04-2025:12 (after the paper)

| Strategy             | Statistic                                       | Instant (baseline)   | 1-day lag       | 3-day lag       | 5-day lag       |
|:---------------------|:------------------------------------------------|:---------------------|:----------------|:----------------|:----------------|
| **Basic WML**        | Execution lag (trading days)                    | 0                    | 1               | 3               | 5               |
|                      | Stock turnover per leg, one-way (%/yr)          | 452                  | 459             | 459             | 459             |
|                      | Stocks per leg (avg)                            | 353                  | 349             | 348             | 348             |
|                      | Winners mean (%/yr)                             | 17.63                | 17.39           | 17.05           | 16.27           |
|                      | Losers mean (%/yr)                              | 0.79                 | 0.84            | 1.14            | 2.42            |
|                      | WML mean (%/yr)                                 | 16.84                | 16.48           | 14.33           | 12.14           |
|                      | WML sd (%/yr)                                   | 33.38                | 33.71           | 33.82           | 33.72           |
|                      | WML Sharpe ratio                                | 0.50                 | 0.49            | 0.42            | 0.36            |
|                      | CAPM alpha (%/yr) [t]                           | 27.28 [3.03]         | 26.56 [2.90]    | 24.45 [2.66]    | 22.35 [2.45]    |
|                      | CAPM beta                                       | -0.82                | -0.79           | -0.80           | -0.80           |
|                      | Skewness, monthly (log)                         | -1.25                | -1.20           | -1.03           | -0.79           |
|                      | Skewness, daily (log)                           | -0.75                | -0.77           | -0.75           | -0.77           |
|                      | Worst month (%)                                 | -35.7 (2023-01)      | -34.7 (2023-01) | -33.2 (2023-01) | -31.2 (2023-01) |
|                      | Max drawdown (%)                                | -55.1                | -56.6           | -63.1           | -68.8           |
|                      | Bear-market beta change, T3 (2) [t]             | -0.841 [-1.51]       | -0.972 [-1.72]  | -0.926 [-1.62]  | -0.532 [-0.93]  |
|                      | Bear x variance, T5 (4) [t]                     | -2.248 [-4.42]       | -2.427 [-4.78]  | -2.282 [-4.44]  | -1.833 [-3.49]  |
| **Dynamic strategy** | Sharpe ratio, dyn (IS)                          | 0.68                 | 0.69            | 0.66            | 0.58            |
|                      | Sharpe ratio, dyn (OOS)                         | 0.65                 | 0.66            | 0.63            | 0.55            |
|                      | Sharpe ratio, cvol (benchmark)                  | 0.60                 | 0.59            | 0.56            | 0.54            |
|                      | Mean (%/yr), dyn (IS)                           | 7.43                 | 7.56            | 7.19            | 6.15            |
|                      | Mean (%/yr), dyn (OOS)                          | 6.38                 | 6.50            | 6.21            | 5.32            |
|                      | sd (%/yr), dyn (IS)                             | 10.89                | 10.92           | 10.88           | 10.66           |
|                      | sd (%/yr), dyn (OOS)                            | 9.87                 | 9.83            | 9.79            | 9.62            |
|                      | FF3 alpha (%/yr) [t], dyn (IS)                  | 7.40 [2.48]          | 7.46 [2.48]     | 7.29 [2.44]     | 6.33 [2.17]     |
|                      | FF3 alpha (%/yr) [t], dyn (OOS)                 | 6.42 [2.38]          | 6.49 [2.40]     | 6.38 [2.38]     | 5.53 [2.10]     |
|                      | Skewness, monthly, dyn (IS)                     | 0.76                 | 0.83            | 0.80            | 0.70            |
|                      | Skewness, monthly, dyn (OOS)                    | 0.81                 | 0.81            | 0.80            | 0.75            |
|                      | Worst month (%), dyn (IS)                       | -8.7 (2014-03)       | -8.8 (2014-03)  | -9.2 (2014-03)  | -8.7 (2017-11)  |
|                      | Worst month (%), dyn (OOS)                      | -8.1 (2014-03)       | -8.2 (2014-03)  | -8.6 (2014-03)  | -7.9 (2017-11)  |
|                      | Worst month (%), cvol (benchmark)               | -10.7 (2020-04)      | -12.0 (2020-04) | -11.6 (2020-04) | -8.6 (2020-04)  |
|                      | Max drawdown (%), dyn (IS)                      | -12.1                | -12.3           | -13.3           | -12.7           |
|                      | Max drawdown (%), dyn (OOS)                     | -11.2                | -11.4           | -12.4           | -11.7           |
|                      | Change in w per year, dyn (OOS) (x average |w|) | 4.3                  | 4.3             | 4.3             | 4.3             |
