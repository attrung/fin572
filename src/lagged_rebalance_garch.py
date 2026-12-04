"""Lagged-rebalance study, step 2: volatility forecasts for the dynamic weight.

    python src/lagged_rebalance_garch.py          lag 0 only (what the study uses)
    python src/lagged_rebalance_garch.py 3        a lag-specific forecast (not used by the report)

The study executes the baseline's decision late, so every lag uses the baseline's dynamic weight, made
from the lag-0 forecasts below (identical to the cutoff study's 10% forecasts). The lag argument only
exists to look at a forecast re-aimed at the later holding period; the report does not use it.

Same model as garch.py (GJR-GARCH(1,1), in-sample and out-of-sample re-fitted from 1970-01). The
forecast is made at the formation day (last close of month t-1, as in the baseline) and covers the
holding period, which starts `lag` trading days later: the variance forecasts for days lag+1 .. lag+22
are summed. For lag 0 this is exactly garch.volatility_table.

Output: data/processed/lagged_rebalance/wml_vol_lag<d>.parquet
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

from garch import DAYS_PER_MONTH, PERCENT, fit_gjr_garch
from lagged_rebalance_portfolios import OUT, key
from rebalance_freq_portfolios import period_of_day

OOS_START = pd.Timestamp("1970-01-01")


def daily_wml(lag):
    d = pd.read_parquet(OUT / f"daily_legs_{key(lag)}.parquet").pivot(index="date", columns="leg", values="ret")
    return (d.W - d.L).dropna()


def load_periods(lag):
    return pd.read_parquet(OUT / f"periods_{key(lag)}.parquet").set_index("period")


def vol_forecast(fit, lag, start=None):
    """Volatility over trading days lag+1 .. lag+22 after each date."""
    f = fit.forecast(horizon=lag + DAYS_PER_MONTH, start=start, reindex=False)
    return np.sqrt(f.variance.iloc[:, lag:].sum(axis=1)) / PERCENT


def forecast_with_data_up_to(args):
    returns, last_day, lag = args
    fit = fit_gjr_garch(returns.loc[:last_day])
    return last_day, float(vol_forecast(fit, lag).iloc[-1])


def volatility_table(lag, workers=None):
    wml = daily_wml(lag)
    p = load_periods(lag)
    pos = wml.index.searchsorted(p.formation_day.values, side="right") - 1
    ok = pos >= 0
    out = pd.DataFrame(index=p.index)
    out["formation_day"] = pd.NaT
    out.loc[ok, "formation_day"] = wml.index[pos[ok]]

    rv126 = np.sqrt((wml ** 2).rolling(126).mean() * DAYS_PER_MONTH)
    out["rv126"] = rv126.reindex(out.formation_day).values
    in_period = wml.index.to_series().map(period_of_day(p))
    out["rv_next"] = np.sqrt((wml ** 2).groupby(in_period.values).sum()).reindex(out.index)

    full_fit = fit_gjr_garch(wml)
    out["garch_is"] = vol_forecast(full_fit, lag, start=wml.index[0]).reindex(out.formation_day).values

    oos = out[(p.first_day >= OOS_START) & out.formation_day.notna()]
    workers = workers or int(os.environ.get("SLURM_CPUS_PER_TASK", os.cpu_count() or 4))
    with Pool(workers) as pool:
        fc = dict(pool.map(forecast_with_data_up_to, [(wml, d, lag) for d in oos.formation_day], chunksize=8))
    out["garch_oos"] = out.formation_day.map(fc)
    return out


def main(lags=(0,)):
    for lag in lags:
        out = volatility_table(lag)
        out.reset_index().to_parquet(OUT / f"wml_vol_{key(lag)}.parquet", index=False)
        print(f"lag {lag} done;", out.drop(columns="formation_day").dropna().mean().round(4).to_dict(), flush=True)


if __name__ == "__main__":
    main([int(a) for a in sys.argv[1:]] or (0,))
