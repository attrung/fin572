"""Rebalancing-frequency study, step 1: the 10% (all-firm) momentum legs re-formed at different frequencies.

    python src/rebalance_freq_portfolios.py            all frequencies
    python src/rebalance_freq_portfolios.py weekly     one frequency
    python src/rebalance_freq_portfolios.py check      monthly must equal the cutoff study's 10% legs

The baseline (results_percentile, 10% cutoff) re-forms the legs every month: rank at the end of month
t-1 on the return from t-12 to t-2, value weights at t-1, hold one month. Here the legs are re-formed
every week, month (baseline), two months or quarter. Everything else stays the same: the same stocks
(eligibility filters of the month the holding period starts in), all-firm breakpoints, top / bottom 10%,
value weights at formation, buy-and-hold weights until the next re-formation.

  monthly / bimonthly / quarterly  formed at a month end from the baseline's own ranking
      (data/processed/cutoffs/members.parquet); bi-monthly periods start in Jan, Mar, ...,
      quarterly in Jan, Apr, Jul, Oct. The stocks are held, buy-and-hold, for 1 / 2 / 3 months.
  weekly  formed at the last trading day of each week (Friday), on the daily-data version of the
      same signal: the sum of daily log returns from 252 to 21 trading days back (about months t-12 to
      t-2), value weights = market cap that day. A stock needs at least half of those 231 daily returns.

Output (data/processed/rebalance_freq):
  periods_<freq>.parquet        one row per holding period: dates, period returns R_W, R_L, turnover
  daily_legs_<freq>.parquet     date, leg (L/W), ret, n
  monthly_legs_<freq>.parquet   month, leg (L/W), ret, n   (monthly CRSP data, buy-and-hold over the period;
                                weekly: daily leg returns compounded within the month)
"""
import sys
from functools import lru_cache

import numpy as np
import pandas as pd

from build_portfolios import load_crsp_monthly
from config import PROCESSED, RAW
from cutoff_portfolios import OUT as CUTOFF_DATA, all_firm_legs

OUT = PROCESSED / "rebalance_freq"
PCT = 10                          # the baseline cutoff
LEG_COL = f"allfirm_{PCT}"
FIRST_DAY = pd.Timestamp("1959-02-01")      # first holding month of the baseline legs
LAST_DAY = pd.Timestamp("2025-12-31")

# frequency -> months per period (None = weekly)
MONTHS_PER_PERIOD = {"weekly": None, "monthly": 1, "bimonthly": 2, "quarterly": 3}
FREQS = list(MONTHS_PER_PERIOD)
BASELINE = "monthly"

# weekly signal: daily log returns from SIGNAL_START to SIGNAL_SKIP trading days back
SIGNAL_START, SIGNAL_SKIP = 252, 21
MIN_DAYS = (SIGNAL_START - SIGNAL_SKIP) // 2


# --------------------------------------------------------------------------- calendar

@lru_cache
def trading_days():
    ff = pd.read_parquet(RAW / "ff" / "factors_daily.parquet", columns=["date"])
    return pd.DatetimeIndex(pd.to_datetime(ff.date)).sort_values()


def periods(freq):
    """One row per holding period: first and last holding day, formation day (the trading day before),
    the month the period starts in, and (monthly-based) the months it covers."""
    days = trading_days()
    days = days[days <= LAST_DAY]              # CRSP ends here (the last week is cut short)
    if freq == "weekly":
        key = days.to_period("W-FRI")
    else:                       # periods start in months 1, 1 + k, 1 + 2k, ... of each year
        month = days.to_period("M")
        k = MONTHS_PER_PERIOD[freq]
        key = pd.PeriodIndex.from_ordinals(month.asi8 - (month.month - 1) % k, freq="M")
    s = pd.Series(days, index=days).groupby(key)
    p = pd.DataFrame({"first_day": s.min(), "last_day": s.max()}).reset_index(drop=True)
    p["formation_day"] = [days[days.get_loc(d) - 1] if days.get_loc(d) > 0 else pd.NaT for d in p.first_day]
    p = p[(p.first_day >= FIRST_DAY) & (p.last_day <= LAST_DAY)].reset_index(drop=True)
    p.index.name = "period"
    p["start_month"] = p.first_day.dt.to_period("M")
    if freq != "weekly":
        p["n_months"] = MONTHS_PER_PERIOD[freq]
    return p


def period_of_day(p):
    """Series: trading day -> period id."""
    days = trading_days()
    days = days[(days >= p.first_day.iloc[0]) & (days <= p.last_day.iloc[-1])]
    idx = np.searchsorted(p.first_day.values, days.values, side="right") - 1
    return pd.Series(p.index.values[idx], index=days)


# --------------------------------------------------------------------------- daily stock data

@lru_cache(maxsize=40)
def daily_month(ym):
    """Daily returns and market caps of all stocks in one month (compact)."""
    path = RAW / "crsp.dsf_v2" / f"{ym.strftime('%Y%m')}.parquet"
    if not path.exists():
        return None
    d = pd.read_parquet(path, columns=["permno", "dlycaldt", "dlyret", "dlycap"])
    return pd.DataFrame({"permno": d.permno.astype("int64"),
                         "date": pd.to_datetime(d.dlycaldt),
                         "ret": pd.to_numeric(d.dlyret, errors="coerce"),
                         "cap": pd.to_numeric(d.dlycap, errors="coerce")})


def daily_stocks(first_month, last_month):
    parts = [daily_month(m) for m in pd.period_range(first_month, last_month, freq="M")]
    return pd.concat([x for x in parts if x is not None], ignore_index=True)


# --------------------------------------------------------------------------- formation

def universe():
    """Stocks the baseline can hold in each month (eligibility known at the previous month end)."""
    return pd.read_parquet(CUTOFF_DATA / "members.parquet", columns=["month", "permno", "me", LEG_COL])


def monthly_formation(p, members):
    """Monthly-based frequencies: the baseline's 10% legs of the period's first month."""
    m = members[members[LEG_COL] != 0]
    f = p[["start_month"]].reset_index().merge(m, left_on="start_month", right_on="month")
    f["leg"] = np.where(f[LEG_COL] > 0, "W", "L")
    return f[["period", "permno", "leg", "me"]].rename(columns={"me": "me0"})


def weekly_formation(p, members):
    """Weekly: rank on the daily signal at each formation day, among the month's eligible stocks."""
    eligible = members.groupby("month").permno.apply(np.asarray)
    pieces = []
    for year in sorted(p.first_day.dt.year.unique()):
        py = p[p.first_day.dt.year == year]
        d = daily_stocks(pd.Period(f"{year - 2}-11", "M"), pd.Period(f"{year}-12", "M"))
        ret = d.pivot(index="date", columns="permno", values="ret").sort_index()
        cap = d.pivot(index="date", columns="permno", values="cap").sort_index().ffill(limit=5)
        logret = np.log1p(ret.clip(lower=-0.9999))
        S = logret.fillna(0).cumsum()
        C = ret.notna().cumsum()
        for period, row in py.iterrows():
            i = ret.index.searchsorted(row.formation_day, side="right") - 1
            if i < SIGNAL_START or row.start_month not in eligible.index:
                continue
            x = pd.DataFrame({"signal": S.iloc[i - SIGNAL_SKIP] - S.iloc[i - SIGNAL_START],
                              "days": C.iloc[i - SIGNAL_SKIP] - C.iloc[i - SIGNAL_START],
                              "me0": cap.iloc[i]})
            x = x.reindex(eligible[row.start_month])
            x = x[(x.days >= MIN_DAYS) & (x.me0 > 0) & x.signal.notna()]
            leg = all_firm_legs(x.signal, PCT)
            x = x[leg != 0].assign(leg=np.where(leg[leg != 0] > 0, "W", "L"), period=period)
            pieces.append(x.rename_axis("permno").reset_index()[["period", "permno", "leg", "me0"]])
        print("weekly formation", year, flush=True)
    return pd.concat(pieces, ignore_index=True)


# --------------------------------------------------------------------------- returns

def _buy_and_hold(df, step_col):
    """Value-weighted leg returns per step, with weights me0 grown by each stock's return since the
    period started (same rule as the baseline's daily legs). Also each stock's growth over the period."""
    df = df.sort_values(["permno", "period", step_col])
    key = [df.permno, df.period]
    growth = (1 + df.ret.fillna(0)).groupby(key).cumprod()
    df["w"] = df.me0 * growth.groupby(key).shift(1).fillna(1.0)
    end = growth.groupby(key).last().rename("growth").reset_index()
    held = df[df.ret.notna()].assign(w_ret=lambda x: x.w * x.ret)
    g = held.groupby([step_col, "leg"]).agg(w_ret=("w_ret", "sum"), w=("w", "sum"), n=("permno", "size"))
    g["ret"] = g.w_ret / g.w
    return g[["ret", "n"]].reset_index(), end


def daily_legs(p, formation):
    day_period = period_of_day(p)
    pieces, ends = [], []
    for year in sorted(p.first_day.dt.year.unique()):
        ids = p.index[p.first_day.dt.year == year]
        last = p.loc[ids, "last_day"].max().to_period("M")
        d = daily_stocks(pd.Period(f"{year}-01", "M"), last)
        d["period"] = d.date.map(day_period)
        d = d[d.period.isin(ids)].merge(formation, on=["period", "permno"])
        legs, end = _buy_and_hold(d, "date")
        pieces.append(legs)
        ends.append(end)
    return pd.concat(pieces, ignore_index=True), pd.concat(ends, ignore_index=True)


def monthly_legs(p, formation):
    """Monthly-based frequencies, from CRSP monthly returns (as the baseline's monthly legs)."""
    crsp = load_crsp_monthly()[["permno", "month", "mthret"]].rename(columns={"mthret": "ret"})
    k = p.n_months.iloc[0]
    months = pd.DataFrame([(period, m + i) for period, m in p.start_month.items() for i in range(k)],
                          columns=["period", "month"])
    df = formation.merge(months[["period", "month"]], on="period").merge(crsp, on=["permno", "month"], how="left")
    return _buy_and_hold(df, "month")


def weekly_monthly_legs(daily):
    """Weekly: leg returns of each month = daily leg returns compounded within the month."""
    d = daily.assign(month=daily.date.dt.to_period("M"))
    g = d.groupby(["month", "leg"])
    return pd.DataFrame({"ret": g.ret.apply(lambda r: np.prod(1 + r) - 1), "n": g.n.mean()}).reset_index()


# --------------------------------------------------------------------------- period table

def turnover(formation, end):
    """One-way turnover of each leg at each re-formation: half the sum of |new weight - drifted old weight|."""
    f = formation.merge(end, on=["period", "permno"], how="left").fillna({"growth": 1.0})
    f["w0"] = f.me0 / f.groupby(["period", "leg"]).me0.transform("sum")
    f["w_end"] = f.w0 * f.growth
    f["w_end"] /= f.groupby(["period", "leg"]).w_end.transform("sum")
    ids = sorted(f.period.unique())
    next_period = dict(zip(ids[:-1], ids[1:]))
    new = f[["period", "leg", "permno", "w0"]]
    old = f[["period", "leg", "permno", "w_end"]].assign(period=lambda x: x.period.map(next_period))
    both = new.merge(old, on=["period", "leg", "permno"], how="outer").fillna(0)
    to = (both.w0 - both.w_end).abs().groupby([both.period, both.leg]).sum() / 2
    to = to.unstack("leg")
    return to.drop(index=ids[0], errors="ignore")      # no previous portfolio to trade from


def period_returns(p, steps, step_col):
    """Buy-and-hold return of each leg over each period (compound the step returns)."""
    if step_col == "date":
        key = steps.date.map(period_of_day(p))
    else:
        month_period = pd.Series(p.index.repeat(p.n_months),
                                 index=[m + i for m, k in zip(p.start_month, p.n_months) for i in range(k)])
        key = steps.month.map(month_period)
    r = (1 + steps.ret).groupby([key.rename("period"), steps.leg]).prod() - 1
    return r.unstack("leg")


def build(freq):
    OUT.mkdir(parents=True, exist_ok=True)
    p = periods(freq)
    members = universe()
    formation = weekly_formation(p, members) if freq == "weekly" else monthly_formation(p, members)
    p = p.loc[sorted(formation.period.unique())]

    daily, end_daily = daily_legs(p, formation)
    if freq == "weekly":
        monthly, end = weekly_monthly_legs(daily), end_daily
        R = period_returns(p, daily, "date")
    else:
        monthly, end = monthly_legs(p, formation)
        R = period_returns(p, monthly, "month")
    to = turnover(formation, end)

    out = p.join(R.rename(columns={"W": "R_W", "L": "R_L"})).join(to.rename(columns={"W": "to_W", "L": "to_L"}))
    out.reset_index().to_parquet(OUT / f"periods_{freq}.parquet", index=False)
    daily.sort_values(["date", "leg"]).to_parquet(OUT / f"daily_legs_{freq}.parquet", index=False)
    monthly.sort_values(["month", "leg"]).to_parquet(OUT / f"monthly_legs_{freq}.parquet", index=False)
    print(freq, len(out), "periods,", daily.date.min().date(), "to", daily.date.max().date(),
          "| mean turnover per re-formation:", out[["to_W", "to_L"]].mean().round(3).to_dict(), flush=True)


# --------------------------------------------------------------------------- check

def check():
    """Monthly re-formation must give exactly the cutoff study's 10% legs."""
    for freq in ["monthly", "daily"]:
        col = "month" if freq == "monthly" else "date"
        ours = pd.read_parquet(OUT / f"{freq}_legs_monthly.parquet").pivot(index=col, columns="leg", values="ret")
        base = (pd.read_parquet(CUTOFF_DATA / f"{freq}_legs_allfirm.parquet").query("cutoff == @PCT")
                .pivot(index=col, columns="leg", values="ret"))
        diff = (ours - base.loc[ours.index]).abs().max()
        print(f"{freq} legs, monthly re-formation vs cutoff study 10%: max |diff| = {diff.to_dict()} "
              f"over {len(ours)} rows (baseline has {len(base)})")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    if arg == "check":
        check()
    else:
        for f in [arg] if arg else FREQS:
            build(f)
