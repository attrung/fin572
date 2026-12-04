# Momentum by rebalancing frequency: dynamic 10% strategy (all-firm breakpoints)

## Highlights

- **Weekly rebalancing is the best; monthly, bi-monthly and quarterly are close.** dyn (OOS) Sharpe ratio, weekly / monthly (baseline) / bi-monthly / quarterly: 1.19 / 1.08 / 1.00 / 1.08 (1972–2025) and 0.74 / 0.67 / 0.62 / 0.64 (2006–2025). FF3 alpha (OOS): 23.3 / 21.4 / 20.2 / 20.7 %/yr (t = 7.7 to 8.9).
- **The ranking is not monotone, and the in-sample model barely cares about frequency.** dyn (IS) Sharpe ratio is 1.24 / 1.23 / 1.19 / 1.25: the mean / variance forecast works about as well at every horizon. The OOS differences are small, and bi-monthly < quarterly suggests noise (including which months the slower schedules start in) rather than a clean frequency effect.
- **The dynamic strategy removes the crash at every frequency.** dyn (OOS) max drawdown −35% / −33% / −39% / −37% and worst month −20% / −19% / −23% / −27%, against −85% / −84% / −100% / −92% and −50% / −47% / −99.5% / −58% for standard WML. Skewness stays positive (0.78 / 0.54 / 0.30 / 0.11) but falls as rebalancing slows.
- **Standard WML suffers most from slow re-formation.** Sharpe ratio 0.73 / 0.71 / 0.64 / 0.56 (0.32 / 0.33 / 0.27 / 0.17 over 2006–2025). Without rebalancing, the short position grows as the losers rally: the bi-monthly legs formed at the end of Feb 2009 lost 99.7% of capital over Mar–Apr 2009 (losers ×2.04, winners ×1.04), against −69% with the monthly reset.
- **Faster rebalancing costs a lot more trading.** Stock turnover per leg is 1,070 / 456 / 298 / 234 %/yr, and the dynamic weight changes 8.1 / 3.1 / 2.1 / 1.3 times its average size per year. Quarterly matches the monthly OOS Sharpe ratio over 1972–2025 with half the stock turnover; weekly gains 0.11 in Sharpe ratio for 2.3× the turnover. All results are before trading costs.

## Tables

The dynamic 10% strategy (all-firm breakpoints) with a different **rebalancing frequency**: the legs (top / bottom 10% on past return) are re-formed and the dynamic weight w is updated together, weekly, monthly (the baseline, identical to results_percentile 10%), every two months or every quarter. Between re-formations nothing is traded: the legs are buy-and-hold and the dollar positions drift.

- **Basic WML**: the plain long-short portfolio (w = 1), legs re-formed at the frequency. Means, sd and alphas in %/year; [t-stats] in brackets. Skewness is of log returns. Max drawdown compounds monthly returns. T3 (2) = Table 3 column (2), the change in WML's market beta in bear markets; T5 (4) = Table 5 column (4), WML on bear flag x market variance (both monthly regressions). Turnover = half the sum of absolute weight changes at each re-formation (drifted old weights vs new weights), summed over a year, averaged over the two legs.
- **Dynamic strategy**: weight = forecast mean / forecast variance of the next period's WML return, set at each re-formation. dyn (IS) fits the forecasts on all periods, dyn (OOS) only on past periods (GARCH re-fits from 1970, first weight in Jan 1972, so its "full" period is 1972–2025). cvol (weight = 1 / past vol, updated at the same frequency) is the paper's benchmark. All are scaled to 19%/year volatility over 1960–2025 (Figure 5). "Change in w per year" = average |change in w| at each update, summed over a year, relative to the average |w|: how much the dynamic weight alone trades.

### 1960:01-2025:12 (full)

| Strategy             | Statistic                                       | Weekly          | Monthly (baseline)   | Bi-monthly      | Quarterly       |
|:---------------------|:------------------------------------------------|:----------------|:---------------------|:----------------|:----------------|
| **Basic WML**        | Re-formations per year                          | 52              | 12                   | 6               | 4               |
|                      | Stock turnover per leg, one-way (%/yr)          | 1070            | 456                  | 298             | 234             |
|                      | Stocks per leg (avg)                            | 397             | 398                  | 395             | 392             |
|                      | Winners mean (%/yr)                             | 15.09           | 14.79                | 14.33           | 13.57           |
|                      | Losers mean (%/yr)                              | -5.99           | -6.27                | -6.56           | -5.44           |
|                      | WML mean (%/yr)                                 | 22.48           | 21.06                | 20.82           | 17.39           |
|                      | WML sd (%/yr)                                   | 30.84           | 29.67                | 32.44           | 31.19           |
|                      | WML Sharpe ratio                                | 0.73            | 0.71                 | 0.64            | 0.56            |
|                      | CAPM alpha (%/yr) [t]                           | 26.24 [7.10]    | 24.31 [6.79]         | 24.06 [6.12]    | 20.13 [5.29]    |
|                      | CAPM beta                                       | -0.53           | -0.46                | -0.46           | -0.39           |
|                      | Skewness, monthly (log)                         | -1.65           | -2.10                | -21.12          | -2.43           |
|                      | Skewness, daily (log)                           | -1.32           | -1.20                | -1.20           | -0.96           |
|                      | Worst month (%)                                 | -49.9 (2009-03) | -47.4 (2001-01)      | -99.5 (2009-04) | -58.2 (2009-05) |
|                      | Max drawdown (%)                                | -84.8           | -83.6                | -99.9           | -92.0           |
|                      | Bear-market beta change, T3 (2) [t]             | -1.017 [-6.63]  | -0.978 [-6.58]       | -1.029 [-6.27]  | -0.920 [-5.82]  |
|                      | Bear x variance, T5 (4) [t]                     | -0.641 [-6.16]  | -0.649 [-6.50]       | -0.767 [-7.06]  | -0.665 [-6.33]  |
| **Dynamic strategy** | Sharpe ratio, dyn (IS)                          | 1.24            | 1.23                 | 1.19            | 1.25            |
|                      | Sharpe ratio, dyn (OOS)                         | 1.19            | 1.08                 | 1.00            | 1.08            |
|                      | Sharpe ratio, cvol (benchmark)                  | 1.14            | 1.09                 | 1.09            | 1.00            |
|                      | Mean (%/yr), dyn (IS)                           | 23.58           | 23.44                | 22.60           | 23.66           |
|                      | Mean (%/yr), dyn (OOS)                          | 22.66           | 20.46                | 18.98           | 20.51           |
|                      | sd (%/yr), dyn (IS)                             | 19.00           | 19.00                | 19.00           | 19.00           |
|                      | sd (%/yr), dyn (OOS)                            | 19.00           | 19.00                | 19.00           | 19.00           |
|                      | FF3 alpha (%/yr) [t], dyn (IS)                  | 24.41 [10.29]   | 24.44 [10.33]        | 23.41 [9.87]    | 24.37 [10.28]   |
|                      | FF3 alpha (%/yr) [t], dyn (OOS)                 | 23.30 [8.86]    | 21.43 [8.18]         | 20.24 [7.73]    | 20.73 [7.90]    |
|                      | Skewness, monthly, dyn (IS)                     | 0.50            | 0.65                 | 0.44            | 0.32            |
|                      | Skewness, monthly, dyn (OOS)                    | 0.78            | 0.54                 | 0.30            | 0.11            |
|                      | Worst month (%), dyn (IS)                       | -16.8 (1978-10) | -17.5 (1984-01)      | -21.4 (1985-01) | -21.4 (1978-10) |
|                      | Worst month (%), dyn (OOS)                      | -20.3 (1978-10) | -19.3 (1974-04)      | -22.5 (1978-10) | -27.3 (1991-02) |
|                      | Worst month (%), cvol (benchmark)               | -19.6 (1978-10) | -18.2 (1973-07)      | -21.3 (1991-02) | -21.8 (1991-02) |
|                      | Max drawdown (%), dyn (IS)                      | -32.8           | -32.6                | -38.1           | -31.2           |
|                      | Max drawdown (%), dyn (OOS)                     | -34.9           | -33.3                | -38.5           | -37.2           |
|                      | Change in w per year, dyn (OOS) (x average |w|) | 8.1             | 3.1                  | 2.1             | 1.3             |

### 2006:01-2025:12 (last 20 years)

| Strategy             | Statistic                                       | Weekly          | Monthly (baseline)   | Bi-monthly      | Quarterly       |
|:---------------------|:------------------------------------------------|:----------------|:---------------------|:----------------|:----------------|
| **Basic WML**        | Re-formations per year                          | 52              | 12                   | 6               | 4               |
|                      | Stock turnover per leg, one-way (%/yr)          | 1079            | 457                  | 300             | 235             |
|                      | Stocks per leg (avg)                            | 368             | 369                  | 367             | 365             |
|                      | Winners mean (%/yr)                             | 13.07           | 13.68                | 13.11           | 12.34           |
|                      | Losers mean (%/yr)                              | 0.62            | 2.28                 | -0.49           | 2.69            |
|                      | WML mean (%/yr)                                 | 12.08           | 11.40                | 10.78           | 6.13            |
|                      | WML sd (%/yr)                                   | 37.61           | 34.81                | 39.92           | 35.52           |
|                      | WML Sharpe ratio                                | 0.32            | 0.33                 | 0.27            | 0.17            |
|                      | CAPM alpha (%/yr) [t]                           | 20.77 [2.59]    | 19.93 [2.71]         | 19.20 [2.23]    | 13.48 [1.75]    |
|                      | CAPM beta                                       | -0.86           | -0.84                | -0.83           | -0.72           |
|                      | Skewness, monthly (log)                         | -1.85           | -2.08                | -13.73          | -2.94           |
|                      | Skewness, daily (log)                           | -1.27           | -1.19                | -1.22           | -1.00           |
|                      | Worst month (%)                                 | -49.9 (2009-03) | -45.2 (2009-04)      | -99.5 (2009-04) | -58.2 (2009-05) |
|                      | Max drawdown (%)                                | -84.8           | -83.6                | -99.9           | -90.9           |
|                      | Bear-market beta change, T3 (2) [t]             | -0.762 [-2.50]  | -0.602 [-2.15]       | -0.840 [-2.57]  | -0.609 [-2.10]  |
|                      | Bear x variance, T5 (4) [t]                     | -0.647 [-4.64]  | -0.660 [-5.17]       | -0.855 [-5.93]  | -0.636 [-4.85]  |
| **Dynamic strategy** | Sharpe ratio, dyn (IS)                          | 0.73            | 0.72                 | 0.69            | 0.72            |
|                      | Sharpe ratio, dyn (OOS)                         | 0.74            | 0.67                 | 0.62            | 0.64            |
|                      | Sharpe ratio, cvol (benchmark)                  | 0.67            | 0.59                 | 0.66            | 0.54            |
|                      | Mean (%/yr), dyn (IS)                           | 8.62            | 9.44                 | 9.85            | 10.47           |
|                      | Mean (%/yr), dyn (OOS)                          | 8.05            | 7.57                 | 6.11            | 6.86            |
|                      | sd (%/yr), dyn (IS)                             | 11.81           | 13.12                | 14.31           | 14.52           |
|                      | sd (%/yr), dyn (OOS)                            | 10.86           | 11.25                | 9.87            | 10.69           |
|                      | FF3 alpha (%/yr) [t], dyn (IS)                  | 8.12 [3.04]     | 8.62 [2.91]          | 8.92 [2.74]     | 9.39 [2.86]     |
|                      | FF3 alpha (%/yr) [t], dyn (OOS)                 | 8.03 [3.29]     | 7.39 [2.95]          | 6.18 [2.86]     | 6.23 [2.60]     |
|                      | Skewness, monthly, dyn (IS)                     | 0.42            | 1.12                 | 1.23            | 0.58            |
|                      | Skewness, monthly, dyn (OOS)                    | 1.01            | 0.42                 | 0.56            | 0.33            |
|                      | Worst month (%), dyn (IS)                       | -15.2 (2009-02) | -13.8 (2010-12)      | -15.4 (2009-02) | -13.7 (2012-01) |
|                      | Worst month (%), dyn (OOS)                      | -7.4 (2006-08)  | -13.8 (2010-12)      | -9.1 (2008-01)  | -10.6 (2012-01) |
|                      | Worst month (%), cvol (benchmark)               | -13.3 (2020-04) | -13.5 (2010-12)      | -14.4 (2012-01) | -15.6 (2012-01) |
|                      | Max drawdown (%), dyn (IS)                      | -16.7           | -17.7                | -23.1           | -29.5           |
|                      | Max drawdown (%), dyn (OOS)                     | -12.4           | -16.9                | -15.4           | -23.2           |
|                      | Change in w per year, dyn (OOS) (x average |w|) | 9.4             | 3.7                  | 2.2             | 1.8             |

### 1960:01-2013:03 (paper overlap)

| Strategy             | Statistic                                       | Weekly          | Monthly (baseline)   | Bi-monthly      | Quarterly       |
|:---------------------|:------------------------------------------------|:----------------|:---------------------|:----------------|:----------------|
| **Basic WML**        | Re-formations per year                          | 52              | 12                   | 6               | 4               |
|                      | Stock turnover per leg, one-way (%/yr)          | 1075            | 458                  | 299             | 235             |
|                      | Stocks per leg (avg)                            | 409             | 409                  | 406             | 402             |
|                      | Winners mean (%/yr)                             | 14.85           | 14.11                | 13.37           | 12.84           |
|                      | Losers mean (%/yr)                              | -7.28           | -7.95                | -8.01           | -7.08           |
|                      | WML mean (%/yr)                                 | 23.95           | 22.07                | 20.98           | 17.88           |
|                      | WML sd (%/yr)                                   | 29.70           | 28.73                | 32.51           | 30.90           |
|                      | WML Sharpe ratio                                | 0.81            | 0.77                 | 0.65            | 0.58            |
|                      | CAPM alpha (%/yr) [t]                           | 26.67 [6.72]    | 24.24 [6.25]         | 23.36 [5.32]    | 19.75 [4.70]    |
|                      | CAPM beta                                       | -0.48           | -0.38                | -0.42           | -0.33           |
|                      | Skewness, monthly (log)                         | -1.86           | -2.37                | -20.14          | -2.72           |
|                      | Skewness, daily (log)                           | -1.42           | -1.44                | -1.43           | -1.09           |
|                      | Worst month (%)                                 | -49.9 (2009-03) | -47.4 (2001-01)      | -99.5 (2009-04) | -58.2 (2009-05) |
|                      | Max drawdown (%)                                | -84.8           | -83.6                | -99.9           | -92.0           |
|                      | Bear-market beta change, T3 (2) [t]             | -1.015 [-6.42]  | -1.046 [-6.79]       | -1.156 [-6.61]  | -0.968 [-5.77]  |
|                      | Bear x variance, T5 (4) [t]                     | -0.558 [-5.42]  | -0.581 [-5.85]       | -0.750 [-6.72]  | -0.587 [-5.48]  |
| **Dynamic strategy** | Sharpe ratio, dyn (IS)                          | 1.34            | 1.34                 | 1.29            | 1.34            |
|                      | Sharpe ratio, dyn (OOS)                         | 1.31            | 1.19                 | 1.10            | 1.18            |
|                      | Sharpe ratio, cvol (benchmark)                  | 1.24            | 1.19                 | 1.16            | 1.08            |
|                      | Mean (%/yr), dyn (IS)                           | 27.38           | 27.28                | 26.28           | 27.17           |
|                      | Mean (%/yr), dyn (OOS)                          | 27.48           | 24.82                | 23.17           | 24.89           |
|                      | sd (%/yr), dyn (IS)                             | 20.47           | 20.32                | 20.32           | 20.21           |
|                      | sd (%/yr), dyn (OOS)                            | 20.96           | 20.88                | 21.06           | 21.05           |
|                      | FF3 alpha (%/yr) [t], dyn (IS)                  | 28.19 [9.83]    | 28.40 [10.00]        | 26.93 [9.46]    | 27.94 [9.88]    |
|                      | FF3 alpha (%/yr) [t], dyn (OOS)                 | 27.91 [8.34]    | 25.89 [7.79]         | 24.63 [7.36]    | 25.23 [7.54]    |
|                      | Skewness, monthly, dyn (IS)                     | 0.36            | 0.52                 | 0.31            | 0.20            |
|                      | Skewness, monthly, dyn (OOS)                    | 0.58            | 0.37                 | 0.13            | -0.06           |
|                      | Worst month (%), dyn (IS)                       | -16.8 (1978-10) | -17.5 (1984-01)      | -21.4 (1985-01) | -21.4 (1978-10) |
|                      | Worst month (%), dyn (OOS)                      | -20.3 (1978-10) | -19.3 (1974-04)      | -22.5 (1978-10) | -27.3 (1991-02) |
|                      | Worst month (%), cvol (benchmark)               | -19.6 (1978-10) | -18.2 (1973-07)      | -21.3 (1991-02) | -21.8 (1991-02) |
|                      | Max drawdown (%), dyn (IS)                      | -32.8           | -32.6                | -38.1           | -31.2           |
|                      | Max drawdown (%), dyn (OOS)                     | -34.9           | -33.3                | -38.5           | -37.2           |
|                      | Change in w per year, dyn (OOS) (x average |w|) | 7.9             | 3.0                  | 2.1             | 1.2             |

### 2013:04-2025:12 (after the paper)

| Strategy             | Statistic                                       | Weekly          | Monthly (baseline)   | Bi-monthly      | Quarterly       |
|:---------------------|:------------------------------------------------|:----------------|:---------------------|:----------------|:----------------|
| **Basic WML**        | Re-formations per year                          | 52              | 12                   | 6               | 4               |
|                      | Stock turnover per leg, one-way (%/yr)          | 1046            | 452                  | 294             | 234             |
|                      | Stocks per leg (avg)                            | 351             | 353                  | 351             | 349             |
|                      | Winners mean (%/yr)                             | 16.06           | 17.63                | 18.37           | 16.58           |
|                      | Losers mean (%/yr)                              | -0.57           | 0.79                 | -0.51           | 1.41            |
|                      | WML mean (%/yr)                                 | 16.36           | 16.84                | 20.13           | 15.34           |
|                      | WML sd (%/yr)                                   | 35.24           | 33.38                | 32.25           | 32.46           |
|                      | WML Sharpe ratio                                | 0.46            | 0.50                 | 0.62            | 0.47            |
|                      | CAPM alpha (%/yr) [t]                           | 26.32 [2.73]    | 27.28 [3.03]         | 28.56 [3.21]    | 23.86 [2.67]    |
|                      | CAPM beta                                       | -0.78           | -0.82                | -0.66           | -0.67           |
|                      | Skewness, monthly (log)                         | -1.05           | -1.25                | -1.16           | -1.33           |
|                      | Skewness, daily (log)                           | -1.01           | -0.75                | -0.76           | -0.68           |
|                      | Worst month (%)                                 | -37.0 (2023-01) | -35.7 (2023-01)      | -35.7 (2023-01) | -35.7 (2023-01) |
|                      | Max drawdown (%)                                | -70.1           | -55.1                | -56.4           | -55.7           |
|                      | Bear-market beta change, T3 (2) [t]             | -1.389 [-2.35]  | -0.841 [-1.51]       | -0.401 [-0.71]  | -0.764 [-1.39]  |
|                      | Bear x variance, T5 (4) [t]                     | -2.599 [-4.91]  | -2.248 [-4.42]       | -1.251 [-2.45]  | -2.434 [-5.01]  |
| **Dynamic strategy** | Sharpe ratio, dyn (IS)                          | 0.80            | 0.68                 | 0.65            | 0.76            |
|                      | Sharpe ratio, dyn (OOS)                         | 0.78            | 0.65                 | 0.63            | 0.73            |
|                      | Sharpe ratio, cvol (benchmark)                  | 0.65            | 0.60                 | 0.72            | 0.64            |
|                      | Mean (%/yr), dyn (IS)                           | 7.74            | 7.43                 | 7.22            | 9.00            |
|                      | Mean (%/yr), dyn (OOS)                          | 7.08            | 6.38                 | 5.40            | 6.32            |
|                      | sd (%/yr), dyn (IS)                             | 9.64            | 10.89                | 11.03           | 11.92           |
|                      | sd (%/yr), dyn (OOS)                            | 9.04            | 9.87                 | 8.64            | 8.63            |
|                      | FF3 alpha (%/yr) [t], dyn (IS)                  | 7.66 [2.89]     | 7.40 [2.48]          | 7.79 [2.63]     | 8.57 [2.59]     |
|                      | FF3 alpha (%/yr) [t], dyn (OOS)                 | 7.06 [2.83]     | 6.42 [2.38]          | 5.83 [2.51]     | 6.02 [2.51]     |
|                      | Skewness, monthly, dyn (IS)                     | 0.64            | 0.76                 | 0.73            | 0.79            |
|                      | Skewness, monthly, dyn (OOS)                    | 0.65            | 0.81                 | 0.74            | 0.80            |
|                      | Worst month (%), dyn (IS)                       | -6.9 (2015-04)  | -8.7 (2014-03)       | -7.8 (2014-03)  | -8.9 (2014-12)  |
|                      | Worst month (%), dyn (OOS)                      | -6.6 (2015-04)  | -8.1 (2014-03)       | -6.3 (2014-03)  | -6.7 (2014-12)  |
|                      | Worst month (%), cvol (benchmark)               | -13.3 (2020-04) | -10.7 (2020-04)      | -8.7 (2019-01)  | -11.4 (2020-04) |
|                      | Max drawdown (%), dyn (IS)                      | -10.8           | -12.1                | -13.2           | -10.4           |
|                      | Max drawdown (%), dyn (OOS)                     | -10.1           | -11.2                | -11.0           | -7.5            |
|                      | Change in w per year, dyn (OOS) (x average |w|) | 9.8             | 4.3                  | 2.3             | 1.7             |
