"""Lagged-rebalance study, step 1: the monthly 10% (all-firm) legs, traded d trading days after formation.

    python src/lagged_rebalance_portfolios.py           all lags
    python src/lagged_rebalance_portfolios.py 3         one lag
    python src/lagged_rebalance_portfolios.py check     lag 0 must equal the cutoff study's 10% legs

The baseline forms the legs at the last close of month t-1 and trades at that same close (instant
execution). Here everything that uses information stays at that close: the ranking (return t-12 to t-2),
leg membership, and later the dynamic weight's forecasts. Only the trade moves: the new legs are
bought at the close of trading day d of month t (d = 1, 3, 5). Until then the previous month's legs
are held. So with lag d, the holding period of the legs formed at the end of month t-1 runs from
trading day d+1 of month t to trading day d of month t+1.

Value weights are the market caps at the trade-day close (what a value-weighted fund buys); a stock with
no market cap that day (e.g. delisted since month end) is not bought. Lag 0 is the baseline, unchanged
(market caps at the end of month t-1, monthly CRSP returns).

Output (data/processed/lagged_rebalance):
  periods_lag<d>.parquet        one row per holding period: formation, trade and holding days, R_W, R_L, turnover
  daily_legs_lag<d>.parquet     date, leg (L/W), ret, n
  monthly_legs_lag<d>.parquet   month, leg (L/W), ret, n  (lag 0: monthly CRSP data; lags: daily compounded)
"""
import sys

import numpy as np
import pandas as pd

import rebalance_freq_portfolios as rf
from config import PROCESSED
from cutoff_portfolios import OUT as CUTOFF_DATA

OUT = PROCESSED / "lagged_rebalance"
LAGS = [0, 1, 3, 5]
BASELINE_LAG = 0


def key(lag):
    return f"lag{lag}"


def periods(lag):
    """Holding periods for a lag: formation_day = last close of month t-1 (signal and forecasts),
    trade_day = close of trading day `lag` of month t, holding from the next day to the next trade day."""
    days = rf.trading_days()
    days = pd.Series(days[days <= rf.LAST_DAY])
    month = days.dt.to_period("M")
    nth = days.groupby(month).cumcount()                       # 0 = first trading day of the month
    first = days[nth == lag].reset_index(drop=True)            # first holding day of each period
    p = pd.DataFrame({"first_day": first})
    nxt = list(first.iloc[1:]) + [days.iloc[-1] + pd.Timedelta(days=1)]
    p["last_day"] = [days[days < n].iloc[-1] for n in nxt]
    p["start_month"] = p.first_day.dt.to_period("M")
    month_end = days.groupby(month).max()
    p["formation_day"] = month_end.reindex(p.start_month - 1).values
    pos = days.searchsorted(p.first_day) - 1
    p["trade_day"] = days.iloc[pos].values
    p = p[(p.first_day >= rf.FIRST_DAY) & p.formation_day.notna()].reset_index(drop=True)
    p.index.name = "period"
    return p


def trade_day_caps(p, formation):
    """Replace me0 (cap at the end of month t-1) with the cap at the trade-day close."""
    pieces = []
    for year in sorted(p.trade_day.dt.year.unique()):
        ids = p.index[p.trade_day.dt.year == year]
        days = p.loc[ids, "trade_day"]
        d = rf.daily_stocks(days.min().to_period("M"), days.max().to_period("M"))
        d = d[d.date.isin(days.values)]
        d["period"] = d.date.map(pd.Series(ids, index=days.values))
        pieces.append(d[["period", "permno", "cap"]])
    caps = pd.concat(pieces, ignore_index=True)
    f = formation.drop(columns="me0").merge(caps, on=["period", "permno"], how="inner")
    return f[f.cap > 0].rename(columns={"cap": "me0"})


def build(lag):
    OUT.mkdir(parents=True, exist_ok=True)
    members = rf.universe()
    if lag == 0:                       # the baseline: rebalance_freq's monthly legs, same code
        p = rf.periods("monthly")
        formation = rf.monthly_formation(p, members)
        daily, _ = rf.daily_legs(p, formation)
        monthly, end = rf.monthly_legs(p, formation)
        R = rf.period_returns(p, monthly, "month")
        p["trade_day"] = p.formation_day
    else:
        p = periods(lag)
        formation = trade_day_caps(p, rf.monthly_formation(p, members))
        daily, end = rf.daily_legs(p, formation)
        monthly = rf.weekly_monthly_legs(daily)        # daily leg returns compounded within each month
        R = rf.period_returns(p, daily, "date")
    p = p.loc[sorted(formation.period.unique())]
    to = rf.turnover(formation, end)
    out = p.join(R.rename(columns={"W": "R_W", "L": "R_L"})).join(to.rename(columns={"W": "to_W", "L": "to_L"}))
    out.reset_index().to_parquet(OUT / f"periods_{key(lag)}.parquet", index=False)
    daily.sort_values(["date", "leg"]).to_parquet(OUT / f"daily_legs_{key(lag)}.parquet", index=False)
    monthly.sort_values(["month", "leg"]).to_parquet(OUT / f"monthly_legs_{key(lag)}.parquet", index=False)
    print(f"lag {lag}:", len(out), "periods,", daily.date.min().date(), "to", daily.date.max().date(),
          "| mean turnover per re-formation:", out[["to_W", "to_L"]].mean().round(3).to_dict(), flush=True)


def check():
    for freq, col in [("monthly", "month"), ("daily", "date")]:
        ours = pd.read_parquet(OUT / f"{freq}_legs_lag0.parquet").pivot(index=col, columns="leg", values="ret")
        base = (pd.read_parquet(CUTOFF_DATA / f"{freq}_legs_allfirm.parquet").query("cutoff == 10")
                .pivot(index=col, columns="leg", values="ret"))
        print(f"{freq} legs, lag 0 vs cutoff study 10%: max |diff| =",
              (ours - base.loc[ours.index]).abs().max().to_dict())


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    if arg == "check":
        check()
    else:
        for lag in [int(arg)] if arg else LAGS:
            build(lag)
