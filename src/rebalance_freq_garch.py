"""Rebalancing-frequency study, step 2: volatility forecasts of each frequency's daily WML.

    python src/rebalance_freq_garch.py              all frequencies
    python src/rebalance_freq_garch.py weekly

Same model as garch.py (GJR-GARCH(1,1) on daily WML, in-sample and out-of-sample re-fitted from
1970-01), but the forecast is made at every re-formation day and covers the next holding period:
HORIZON trading days (5 weekly, 22 monthly, 44 bi-monthly, 66 quarterly). For monthly this is
exactly garch.volatility_table.

For each holding period:
  rv126      realized volatility over the last 126 trading days, scaled to the horizon
  garch_is   GJR-GARCH forecast over the horizon, model fitted once on the full sample
  garch_oos  same, model re-fitted on data up to the formation day (periods from 1970-01)
  rv_next    realized volatility inside the period (what we try to forecast)

Output: data/processed/rebalance_freq/wml_vol_<freq>.parquet
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

from garch import PERCENT, fit_gjr_garch
from rebalance_freq_portfolios import FREQS, OUT, period_of_day

HORIZON = {"weekly": 5, "monthly": 22, "bimonthly": 44, "quarterly": 66}
OOS_START = pd.Timestamp("1970-01-01")


def daily_wml(freq):
    d = pd.read_parquet(OUT / f"daily_legs_{freq}.parquet").pivot(index="date", columns="leg", values="ret")
    return (d.W - d.L).dropna()


def load_periods(freq):
    return pd.read_parquet(OUT / f"periods_{freq}.parquet").set_index("period")


def vol_forecast(fit, horizon, start=None):
    f = fit.forecast(horizon=horizon, start=start, reindex=False)
    return np.sqrt(f.variance.sum(axis=1)) / PERCENT


def forecast_with_data_up_to(args):
    returns, last_day, horizon = args
    fit = fit_gjr_garch(returns.loc[:last_day])
    return last_day, float(vol_forecast(fit, horizon).iloc[-1])


def volatility_table(freq, workers=None):
    wml = daily_wml(freq)
    p = load_periods(freq)
    h = HORIZON[freq]
    # the formation day as it appears in the WML series (the last WML day before the period)
    pos = wml.index.searchsorted(p.first_day.values, side="left") - 1
    ok = pos >= 0
    out = pd.DataFrame(index=p.index)
    out["formation_day"] = pd.NaT
    out.loc[ok, "formation_day"] = wml.index[pos[ok]]

    rv126 = np.sqrt((wml ** 2).rolling(126).mean() * h)
    out["rv126"] = rv126.reindex(out.formation_day).values
    in_period = wml.index.to_series().map(period_of_day(p))
    out["rv_next"] = np.sqrt((wml ** 2).groupby(in_period.values).sum()).reindex(out.index)

    full_fit = fit_gjr_garch(wml)
    out["garch_is"] = vol_forecast(full_fit, h, start=wml.index[0]).reindex(out.formation_day).values

    oos = out[(p.first_day >= OOS_START) & out.formation_day.notna()]
    workers = workers or int(os.environ.get("SLURM_CPUS_PER_TASK", os.cpu_count() or 4))
    with Pool(workers) as pool:
        fc = dict(pool.map(forecast_with_data_up_to, [(wml, d, h) for d in oos.formation_day], chunksize=8))
    out["garch_oos"] = out.formation_day.map(fc)
    return out


def main(freqs=FREQS):
    for freq in freqs:
        out = volatility_table(freq)
        out.reset_index().to_parquet(OUT / f"wml_vol_{freq}.parquet", index=False)
        print(freq, "done;", out.drop(columns="formation_day").dropna().mean().round(4).to_dict(), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or FREQS)
