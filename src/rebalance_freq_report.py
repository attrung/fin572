"""Rebalancing-frequency study, step 3: the dynamic 10% strategy at different rebalancing frequencies.

    python src/rebalance_freq_report.py
    python src/rebalance_freq_report.py check     monthly must reproduce results_percentile (10%)

"Rebalancing frequency" changes two things together, at the same frequency (weekly, monthly =
baseline, bi-monthly, quarterly):
  A. how often the dynamic weight w is updated, and
  B. how often the stock legs (top / bottom 10%, all-firm) are re-formed.
At each re-formation day we form the legs and set w for the whole holding period, exactly as the
baseline does each month:
  w = forecast mean / forecast variance of the period's WML return
  * forecast mean: WML period return regressed on IB x var_m, both measured at the formation day
    (monthly-based frequencies: the baseline's monthly IB and var_m; weekly: the same definitions from
    daily market data, i.e. the market return over the past 24 months and the variance of the last
    126 daily market returns)
  * forecast volatility: realized volatility over the period regressed on the GARCH forecast for the
    period and the past 126-day volatility (rebalance_freq_garch.py)
  dyn (IS) fits both regressions on all periods starting 1960-2025; dyn (OOS) only on periods that
  ended before the formation day (first weight in Jan 1972 at every frequency, as in the baseline).
  cvol: w = 1 / past 126-day volatility, updated at the same frequency.

Returns. At the start of each period the strategy puts w dollars long the winners and w short the
losers (per dollar of capital) and does not trade until the next re-formation. The strategy's value
inside a period is 1 + w * (growth of winners - growth of losers); monthly returns compound this. For
monthly rebalancing this is exactly the baseline's w * (Winners - Losers). Basic WML is the same with
w = 1. cvol and dyn are scaled by a constant to 19%/yr monthly volatility over 1960-2025 (OOS:
1972-2025), as in the paper's Figure 5.

The machinery is written for a `Study` (the set of variants, labels, colors and text), so the
lagged-rebalance study (lagged_rebalance_report.py) reuses it with its own Study.

Output (results_rebalance_freq/):
  summary.md                       comparison across frequencies, one table per period
  comparison.csv                   the same numbers, long format
  drawdowns.csv                    deepest drawdown of each strategy: peak, trough, recovery
  <freq>/tables_<freq>.md          full replication report for one frequency (Tables 1-5, Figure 5, Table 7)
  <freq>/table1_<freq>_<start>_<end>.csv
  <freq>/strategies_<freq>.csv     monthly WML / cvol / dyn (IS) / dyn (OOS) returns
  figs/*.png                       comparison figures; figs/<freq>/fig5_dynamic_strategies.png
"""
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import brentq

import dynamic
import figures
import tables
from config import FULL, LAST_20, ROOT, SAMPLES_CUTOFF, in_sample
from cutoff_drawdowns import drawdown_path, max_drawdown as drawdown_episode
from cutoff_report import (BASIC_ROWS, DYNAMIC_ROWS, SUMMARY_SAMPLES, QuietMarkdown, _num, _slide_text,
                           comparison_stats, market)
from rebalance_freq_garch import HORIZON
from rebalance_freq_portfolios import BASELINE, FREQS, OUT
from regression import ols
from report import NOTES, Markdown

PORTFOLIOS = ["Losers", "Winners"]
OOS_FIRST_DAY = pd.Timestamp("1972-01-01")      # first out-of-sample weight, as in the baseline
IS_START, IS_END = pd.Period("1960-01", "M"), pd.Period("2025-12", "M")
FULL_COLOR, RECENT_COLOR = "#2a78d6", "#eb6834"


@dataclass(frozen=True, eq=False)
class Study:
    """One comparison: its variants (keys), where data and results live, and how to label them."""
    name: str                     # "rebalancing frequency" (titles)
    results: Path
    data: Path
    keys: tuple
    baseline: str
    label: dict                   # table columns / Sharpe bars, e.g. "Monthly (baseline)"
    short: dict                   # legends, e.g. "monthly"
    red: dict                     # dynamic lines, darker = first key
    blue: dict                    # standard WML lines
    per_year: dict                # re-formations per year
    horizon: dict                 # GARCH horizon text for the volatility regression
    describe: dict                # first paragraph of <key>/tables_<key>.md
    title: str                    # summary.md title
    intro: str
    highlights: tuple
    extra_rows: tuple             # (label, format) rows at the top of the basic WML group
    extra_stats: dict             # key -> extra numbers for those rows
    column: str                   # name of the key column in the CSV files ("frequency", "lag")
    fig_tag: str                  # "*_sharpe_by_<fig_tag>.png"
    wml_name: str                 # what the standard-WML figures vary ("re-formation frequency")
    daily_steps: frozenset = field(default_factory=frozenset)   # periods cut through months: compound daily
    daily_state: frozenset = field(default_factory=frozenset)   # IB / var_m from daily data at formation
    shared_weights: bool = False  # every variant uses the baseline's weights (same decision, other timing)


# --------------------------------------------------------------------------- data

def _wide(df, time_col):
    w = df.pivot(index=time_col, columns="leg", values="ret").rename(columns={"L": "Losers", "W": "Winners"})
    n = df.pivot(index=time_col, columns="leg", values="n")
    w["n_L"], w["n_W"] = n.L, n.W
    return w


def _daily_market_state(days):
    """Weekly re-formation: IB and var_m on a formation day, from daily market returns."""
    mkt = market()[1].mkt
    var_m = mkt.rolling(126).var() * 252
    logcum = np.log1p(mkt).cumsum()
    at = logcum.index.searchsorted(days, side="right") - 1
    back = logcum.index.searchsorted(days - pd.DateOffset(months=24), side="right") - 1
    mkt24 = np.expm1(logcum.values[at] - logcum.values[back])
    return pd.DataFrame({"IB": (mkt24 < 0).astype(float), "var_m": var_m.values[at]}, index=days)


@lru_cache
def load(study, key):
    """(periods, monthly, daily) for one variant.
    periods: one row per holding period with the period WML return, IB, var_m and volatility forecasts.
    monthly / daily: Losers, Winners, n_L, n_W joined with the market data (as cutoff_report.load)."""
    market_monthly, market_daily = market()
    p = pd.read_parquet(study.data / f"periods_{key}.parquet").set_index("period")
    vol_path = study.data / f"wml_vol_{key}.parquet"
    if vol_path.exists():              # not needed when the variant borrows the baseline's weights
        p = p.join(pd.read_parquet(vol_path).set_index("period").drop(columns="formation_day"))
    p["WML_p"] = p.R_W - p.R_L
    if key in study.daily_state:
        state = _daily_market_state(pd.DatetimeIndex(p.formation_day))
        p["IB"], p["var_m"] = state.IB.values, state.var_m.values
    else:
        p["IB"] = market_monthly.IB.reindex(p.start_month).values
        p["var_m"] = market_monthly.var_m.reindex(p.start_month).values
    p["IB*var_m"] = p.IB * p.var_m

    monthly = _wide(pd.read_parquet(study.data / f"monthly_legs_{key}.parquet"), "month")
    daily = _wide(pd.read_parquet(study.data / f"daily_legs_{key}.parquet"), "date")
    daily["WML"] = daily.Winners - daily.Losers
    daily = daily.join(market_daily, how="inner")
    return p, monthly, daily


# --------------------------------------------------------------------------- weights

def _predict(y, X, x_new):
    A = np.column_stack([np.ones(len(X)), X])
    beta = np.linalg.lstsq(A, y, rcond=None)[0]
    return beta[0] + np.dot(beta[1:], x_new)


def weights(p):
    """Per-period weights of WML, cvol, dyn (IS), dyn (OOS), and the in-sample forecast regressions."""
    s = p[(p.start_month >= IS_START) & (p.start_month <= IS_END)].copy()
    mean_fit = ols(s.WML_p, s[["IB*var_m"]])
    vol_fit = ols(s.rv_next, s[["garch_is", "rv126"]])

    mean_oos = pd.Series(np.nan, index=s.index)
    vol_oos = pd.Series(np.nan, index=s.index)
    for t in s.index[(s.first_day >= OOS_FIRST_DAY) & s.garch_oos.notna()]:
        past = s[s.last_day < s.at[t, "first_day"]]
        m = past.dropna(subset=["WML_p", "IB*var_m"])
        mean_oos[t] = _predict(m.WML_p.values, m[["IB*var_m"]].values, [s.at[t, "IB*var_m"]])
        v = past.dropna(subset=["rv_next", "garch_oos", "rv126"])
        vol_oos[t] = _predict(v.rv_next.values, v[["garch_oos", "rv126"]].values,
                              [s.at[t, "garch_oos"], s.at[t, "rv126"]])

    def fitted(fit, X):
        return fit.params["const"] + X.mul(fit.params.drop("const")).sum(axis=1)

    w = pd.DataFrame({
        "WML": 1.0,
        "cvol": 1 / s.rv126,
        "dyn (IS)": fitted(mean_fit, s[["IB*var_m"]]) / fitted(vol_fit, s[["garch_is", "rv126"]]) ** 2,
        "dyn (OOS)": mean_oos / vol_oos ** 2,
    }, index=s.index)
    return w, mean_fit, vol_fit


# --------------------------------------------------------------------------- returns

def _steps(p, monthly, daily, daily_steps):
    """Leg returns per step (month if every period is made of whole months, else day) and each step's period."""
    if daily_steps:
        steps = daily[["Winners", "Losers"]]
        period = pd.Series(np.searchsorted(p.first_day.values, steps.index.values, side="right") - 1,
                           index=steps.index)
        period = period.map(dict(enumerate(p.index)))
    else:
        steps = monthly[["Winners", "Losers"]]
        k = int(p.n_months.iloc[0])
        month_period = pd.Series(p.index.repeat(k),
                                 index=pd.PeriodIndex([m + i for m in p.start_month for i in range(k)], freq="M"))
        period = month_period.reindex(steps.index)
    keep = period.notna()
    return steps[keep], period[keep].astype(int)


def _step_returns(steps, period, w, c=1.0):
    """Hold c*w long winners / short losers from the start of each period, no trading inside it."""
    g_w = (1 + steps.Winners).groupby(period).cumprod()
    g_l = (1 + steps.Losers).groupby(period).cumprod()
    value = 1 + c * period.map(w) * (g_w - g_l)
    before = value.groupby(period).shift(1).fillna(1.0)
    return value / before - 1


def _to_monthly(r):
    if isinstance(r.index, pd.PeriodIndex):
        return r
    month = r.index.to_period("M")
    out = (1 + r).groupby(month).prod() - 1
    return out.where(r.isna().groupby(month).sum() == 0)


def monthly_returns(p, monthly, daily, w, daily_steps, scales=None):
    """Monthly returns of each strategy and the scale c used for each. cvol and dyn are scaled to 19%/yr,
    unless `scales` gives c (then positions are exactly those scales times w). With one-month periods returns
    are linear in c (the baseline); otherwise compounding inside a period makes them slightly non-linear,
    so c is found numerically."""
    steps, period = _steps(p, monthly, daily, daily_steps)
    linear = not daily_steps and int(p.n_months.iloc[0]) == 1
    out, used = {}, {}
    for name in w.columns:
        def at(c):
            return _to_monthly(_step_returns(steps, period, w[name], c))
        if name == "WML" or scales is not None:
            used[name] = 1.0 if name == "WML" else scales[name]
            out[name] = at(used[name])
            continue
        # first guess from a tiny c, where returns are linear in c (c = 1 can blow up when w is large)
        eps = 1e-6
        base = in_sample(at(eps), FULL).dropna() / eps
        c0 = dynamic.PERFORMANCE_VOL / (base.std() * np.sqrt(12))

        def gap(c):
            return in_sample(at(c), FULL).dropna().std() * np.sqrt(12) - dynamic.PERFORMANCE_VOL
        c = c0 if linear else brentq(gap, c0 / 3, c0 * 3, xtol=1e-12)
        used[name] = c
        out[name] = at(c)
    r = pd.DataFrame(out)
    r.index.name = "month"
    return in_sample(r, FULL), used


def daily_returns(p, daily, w):
    """Table 7: w of the period times each day's WML, scaled to WML's own volatility (as dynamic.daily_returns)."""
    d = daily.loc[p.loc[w.index[0], "first_day"]:p.loc[w.index[-1], "last_day"]]
    period = np.searchsorted(p.first_day.values, d.index.values, side="right") - 1
    w_daily = w.reindex(p.index[period]).set_axis(d.index)
    r = w_daily.mul(d.WML, axis=0)
    return dynamic.scale_to_vol(r, d.WML.std() * np.sqrt(252), 252)


@lru_cache
def baseline_decision(study):
    """The baseline's weights (per holding month), forecast regressions and 19%-vol scales."""
    p, legs_m, daily = load(study, study.baseline)
    w, mean_fit, vol_fit = weights(p)
    _, scales = monthly_returns(p, legs_m, daily, w, study.baseline in study.daily_steps)
    return w.set_axis(p.loc[w.index, "start_month"]), mean_fit, vol_fit, scales


def frames(study, key, daily_steps=None):
    """Everything one variant needs: periods, weights, monthly / daily tables and strategies.
    With study.shared_weights every variant holds the baseline's decision: for the period that starts in
    month t, the baseline's w of month t and the baseline's scale c (the same positions, other timing)."""
    p, legs_m, daily = load(study, key)
    scales = None
    if study.shared_weights and key != study.baseline:
        w_month, mean_fit, vol_fit, scales = baseline_decision(study)
        w = w_month.reindex(p.start_month).set_axis(p.index)
        w = w[w.WML.notna()]
    else:
        w, mean_fit, vol_fit = weights(p)
    market_monthly, _ = market()
    if daily_steps is None:
        daily_steps = key in study.daily_steps
    strategies, _ = monthly_returns(p, legs_m, daily, w, daily_steps, scales)
    monthly = legs_m.join(strategies.WML).join(market_monthly, how="inner")
    return p, w, mean_fit, vol_fit, monthly, daily, strategies


# --------------------------------------------------------------------------- one variant

def variant_report(study, key, p, w, mean_fit, vol_fit, monthly, daily, strategies):
    folder = study.results / key
    fig_folder = study.results / "figs" / key
    fig_folder.mkdir(parents=True, exist_ok=True)
    folder.mkdir(parents=True, exist_ok=True)

    md = QuietMarkdown()
    md.text(f"# Momentum 10% (all-firm), {study.name}: {study.label[key]}\n")
    md.text(study.describe[key] + "\n")
    md.text(NOTES)
    for sample, (start, end) in SAMPLES_CUTOFF.items():
        m = in_sample(monthly, sample)
        md.text(f"\n## {sample}")
        stats = tables.portfolio_stats(m, daily, PORTFOLIOS)
        stats.to_csv(folder / f"table1_{key}_{start}_{end}.csv")
        md.table(stats, "Table 1: momentum portfolios",
                 "mean, sd, alpha in %/year over the risk-free rate. sk = skewness of log returns.")
        md.table(m[["n_L", "n_W"]].mean().rename({"n_L": "Losers", "n_W": "Winners"}).to_frame("stocks").T,
                 "Average number of stocks per leg", floatfmt=".0f")
        md.table(tables.worst_months(m), "Table 2: worst 15 WML months (%)", floatfmt=".1f")
        md.table(tables.market_timing(m), "Table 3: market timing regressions")
        md.table(tables.optionality(m, "IB", PORTFOLIOS), "Table 4A: optionality in bear markets")
        md.table(tables.optionality(m, "IL", PORTFOLIOS), "Table 4B: optionality in bull markets")
        md.table(tables.forecasting(m), "Table 5: WML returns and market variance")
        md.table(tables.market_states(m), "Extra: WML in bull and bear markets")

    strategies.to_csv(folder / f"strategies_{key}.csv")
    md.text("\n## Dynamic strategy (Section 4)")
    mean_table, vol_table = dynamic.forecast_regressions(mean_fit, vol_fit)
    md.table(mean_table, "Expected return: WML holding-period return on IB*var_m (const x100, % per period)")
    md.table(vol_table, f"Expected volatility: realized WML vol over the period on GARCH ({study.horizon[key]}) "
                        "and 126-day vol")
    for sample in SAMPLES_CUTOFF:
        md.table(dynamic.performance(strategies, monthly, sample), f"Figure 5 numbers, {sample}",
                 "cvol and dyn scaled to 19%/year volatility. OOS starts in 1972 and only uses past data.")
    daily_strategies = daily_returns(p, daily, w)
    for dyn in ["dyn (IS)", "dyn (OOS)"]:
        panel_a, panel_b = dynamic.spanning(daily_strategies, daily, dyn)
        md.table(panel_a, f"Table 7A: alpha of {dyn} (daily regressions)")
        md.table(panel_b, f"Table 7B: alpha of cvol (daily regressions, using {dyn})")
    figures.strategies_over_time(strategies, fig_folder)
    md.save(folder / f"tables_{key}.md")


# --------------------------------------------------------------------------- comparison

def variant_stats(study, key, p, w, monthly, daily, strategies, sample):
    s = comparison_stats(monthly, daily, strategies, sample)
    m = in_sample(monthly, sample)
    if (m.WML + m.rf <= -1).any():     # a month that lost all capital has no log return: skewness undefined
        s["skew_monthly"] = np.nan
    start, end = SAMPLES_CUTOFF[sample]
    q = p[(p.start_month >= pd.Period(start, "M")) & (p.start_month <= pd.Period(end, "M"))]
    per_year = study.per_year[key]
    s.update(study.extra_stats.get(key, {}))
    s["turnover"] = (q.to_W + q.to_L).mean() / 2 * per_year * 100
    wo = w["dyn (OOS)"].reindex(q.index).dropna()
    s["dyn_weight_change"] = wo.diff().abs().mean() / wo.abs().mean() * per_year if len(wo) > 1 else np.nan
    return s


TURNOVER_ROW = ("Stock turnover per leg, one-way (%/yr)", _num("turnover", 0))
DYNAMIC_EXTRA = [("Change in w per year, dyn (OOS) (x average |w|)", _num("dyn_weight_change", 1))]


def comparison_table(study, stats_by_key):
    rows = []
    for group, specs in [("**Basic WML**", list(study.extra_rows) + [TURNOVER_ROW] + BASIC_ROWS),
                         ("**Dynamic strategy**", DYNAMIC_ROWS + DYNAMIC_EXTRA)]:
        for i, (label, fmt) in enumerate(specs):
            row = {"Strategy": group if i == 0 else "", "Statistic": label}
            for col, s in stats_by_key.items():
                try:
                    row[col] = fmt(s)
                except KeyError:
                    row[col] = ""
            rows.append(row)
    return pd.DataFrame(rows)


def drawdown_table(study, strategies, baseline_scaled):
    rows = []
    for period, sample in {"1960-2025": FULL, "2006-2025": LAST_20}.items():
        for key, df in strategies.items():
            for col in ["WML", "cvol", "dyn (IS)", "dyn (OOS)"]:
                rows.append({"period": period, study.column: key, "strategy": col,
                             **drawdown_episode(in_sample(df[col], sample))})
        rows.append({"period": period, study.column: study.baseline, "strategy": "WML, 19% vol",
                     **drawdown_episode(in_sample(baseline_scaled, sample))})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- figures

def _sharpe(r):
    return r.mean() / r.std() * np.sqrt(12)


def dynamic_by_variant(study, strategies, which, sample, path, title):
    """Running performance of the dynamic strategy for every variant, plus basic WML of the baseline
    (no dynamic weights), scaled to 19% vol over 1960-2025 and starting with the dynamic lines."""
    fig, ax = figures._new_figure(title, "Cumulative log return")
    start = None
    for key, strat in strategies.items():
        r = in_sample(strat[which], sample).dropna()
        start = r.index[0] if start is None else min(start, r.index[0])
        base = key == study.baseline
        ax.plot(r.index.to_timestamp(), figures.cumulative(r), color=study.red[key], lw=2.6 if base else 1.6,
                label=f"Dynamic, {study.short[key]}  (SR {_sharpe(r):.2f})", zorder=3 if base else 2)
    wml = dynamic.scale_to_vol(in_sample(strategies[study.baseline].WML, FULL), dynamic.PERFORMANCE_VOL, 12)
    wml = in_sample(wml, sample).loc[start:]
    ax.plot(wml.index.to_timestamp(), figures.cumulative(wml), color=figures.GREY, lw=2, ls="--",
            label=f"Standard WML, {study.short[study.baseline]}  (SR {_sharpe(wml):.2f})", zorder=4)
    ax.axhline(0, color=figures.GREY, lw=0.8)
    _slide_text(fig, ax, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, columnspacing=1.2)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def wml_by_variant(study, strategies, sample, path, title, target_vol=None):
    """Running performance of basic WML (w = 1) for every variant."""
    fig, ax = figures._new_figure(title, "Cumulative log return")
    for key, strat in strategies.items():
        r = in_sample(strat.WML, FULL)
        if target_vol:
            r = dynamic.scale_to_vol(r, target_vol, 12)
        r = in_sample(r, sample).dropna()
        base = key == study.baseline
        label = f"{study.label[key]}  (SR {_sharpe(r):.2f})"
        wiped = r.index[r <= -1]           # capital lost in full: no log return, so the line stops there
        shown = r.loc[:wiped[0] - 1] if len(wiped) else r
        if len(wiped):
            label += f", wiped out {wiped[0]:%b %Y}"
        ax.plot(shown.index.to_timestamp(), figures.cumulative(shown), color=study.blue[key],
                lw=2.6 if base else 1.6, label=label, zorder=3 if base else 2)
        if len(wiped):
            ax.plot(shown.index[-1].to_timestamp(), figures.cumulative(shown).iloc[-1], "x", ms=9, mew=2,
                    color=study.blue[key], zorder=5)
    ax.axhline(0, color=figures.GREY, lw=0.8)
    figures._save(fig, ax, path)


def sharpe_by_variant(study, strategies, which, path, title):
    """Sharpe ratio by variant: full period vs the last 20 years."""
    fig, ax = figures._new_figure(title, "Sharpe ratio (annualized)")
    x = np.arange(len(strategies))
    width = 0.36
    first = min(in_sample(s[which], FULL).first_valid_index() for s in strategies.values()).year
    for i, (sample, color, label) in enumerate([(FULL, FULL_COLOR, f"{first}–2025"),
                                                (LAST_20, RECENT_COLOR, "2006–2025 (last 20 years)")]):
        sr = [_sharpe(in_sample(s[which], sample).dropna()) for s in strategies.values()]
        bars = ax.bar(x + (i - 0.5) * width, sr, width * 0.92, color=color, label=label)
        ax.bar_label(bars, fmt="%.2f", fontsize=10, color=figures.INK, padding=2)
    ax.set_xticks(x, [study.label[k] for k in strategies])
    ax.axhline(0, color=figures.GREY, lw=0.8)
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.08)
    # legend below the axis, so it never covers a bar label
    _slide_text(fig, ax, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, columnspacing=1.5)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def underwater(study, strategies, baseline_scaled, path, title):
    """Drawdown through time: basic baseline WML at 19% vol vs dyn (OOS) for every variant."""
    fig, ax = figures._new_figure(title, "Drawdown from previous peak (%)")
    dd = drawdown_path(in_sample(baseline_scaled, FULL).dropna()) * 100
    ax.plot(dd.index.to_timestamp(), dd, color=figures.GREY, ls="--", lw=1.6,
            label=f"Standard WML, {study.short[study.baseline]}, 19% vol")
    for key, strat in strategies.items():
        dd = drawdown_path(in_sample(strat["dyn (OOS)"], FULL).dropna()) * 100
        ax.plot(dd.index.to_timestamp(), dd, color=study.red[key], lw=2.2 if key == study.baseline else 1.1,
                label=f"Dynamic (OOS), {study.short[key]}")
    ax.axhline(0, color=figures.GREY, lw=0.8)
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def slide_cumulative(study, strategies, path, title):
    """For slides: the dynamic (OOS) strategy only, every variant against the baseline, 1972-2025.
    The legend says "Baseline" / the variant, without IS / OOS."""
    fig, ax = figures._new_figure(title, "Cumulative log return")
    for key, strat in strategies.items():
        r = in_sample(strat["dyn (OOS)"], FULL).dropna()
        base = key == study.baseline
        name = f"Baseline ({study.short[key]})" if base else study.label[key]
        ax.plot(r.index.to_timestamp(), figures.cumulative(r), color=figures.INK if base else study.red[key],
                lw=2.4 if base else 1.5, ls="--" if base else "-", label=f"{name}  (SR {_sharpe(r):.2f})",
                zorder=4 if base else 2)
    ax.axhline(0, color=figures.GREY, lw=0.8)
    _slide_text(fig, ax, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, columnspacing=1.2)
    fig.savefig(path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def comparison_figures(study, strategies, baseline_scaled):
    folder = study.results / "figs"
    folder.mkdir(parents=True, exist_ok=True)
    first = in_sample(strategies[study.baseline]["dyn (OOS)"], FULL).first_valid_index().year
    slide_cumulative(study, strategies, folder / f"slide_dynamic_cumulative_{first}-2025.png",
                     f"Dynamic strategy by {study.name}, {first}–2025 (19% vol)")
    for which, tag in [("dyn (IS)", "dyn_is"), ("dyn (OOS)", "dyn_oos")]:
        first = in_sample(strategies[study.baseline][which], FULL).first_valid_index().year
        kind = which.replace("dyn ", "")
        dynamic_by_variant(study, strategies, which, FULL, folder / f"{tag}_cumulative_{first}-2025.png",
                           f"Dynamic {kind} by {study.name}, {first}–2025 (19% vol)")
        dynamic_by_variant(study, strategies, which, LAST_20, folder / f"{tag}_cumulative_2006-2025.png",
                           f"Dynamic {kind} by {study.name}, 2006–2025 (19% vol)")
        sharpe_by_variant(study, strategies, which, folder / f"{tag}_sharpe_by_{study.fig_tag}.png",
                          f"Dynamic {kind} Sharpe ratio by {study.name}")
    sharpe_by_variant(study, strategies, "WML", folder / f"wml_sharpe_by_{study.fig_tag}.png",
                      f"Standard WML Sharpe ratio by {study.wml_name}")
    for sample, years in [(FULL, "1960-2025"), (LAST_20, "2006-2025")]:
        nice = years.replace("-", "–")
        wml_by_variant(study, strategies, sample, folder / f"wml_cumulative_{years}.png",
                       f"Standard WML by {study.wml_name}, {nice}")
        wml_by_variant(study, strategies, sample, folder / f"wml_cumulative_{years}_19vol.png",
                       f"Standard WML by {study.wml_name}, each scaled to 19% vol, {nice}", 0.19)
    underwater(study, strategies, baseline_scaled, folder / "drawdowns_over_time.png",
               f"Drawdowns over time: standard WML vs dynamic (OOS) by {study.name}")


# --------------------------------------------------------------------------- main

def run(study):
    stats = {sample: {} for sample in SUMMARY_SAMPLES}
    rows, strategies = [], {}
    for key in study.keys:
        p, w, mean_fit, vol_fit, monthly, daily, strat = frames(study, key)
        variant_report(study, key, p, w, mean_fit, vol_fit, monthly, daily, strat)
        strategies[key] = strat
        for sample in SUMMARY_SAMPLES:
            s = variant_stats(study, key, p, w, monthly, daily, strat, sample)
            stats[sample][study.label[key]] = s
            rows.append({study.column: key, "sample": sample, **s})
        print(key, "done", flush=True)

    pd.DataFrame(rows).to_csv(study.results / "comparison.csv", index=False)
    baseline_scaled = dynamic.scale_to_vol(in_sample(strategies[study.baseline].WML, FULL),
                                           dynamic.PERFORMANCE_VOL, 12)
    drawdown_table(study, strategies, baseline_scaled).to_csv(study.results / "drawdowns.csv", index=False)
    comparison_figures(study, strategies, baseline_scaled)

    md = Markdown()
    md.text(f"# {study.title}\n")
    if study.highlights:
        md.text("## Highlights\n")
        for point in study.highlights:
            md.text(f"- {point}")
    md.text("\n## Tables\n")
    md.text(study.intro)
    for sample in SUMMARY_SAMPLES:
        md.text(f"\n### {sample}\n")
        md.text(comparison_table(study, stats[sample]).to_markdown(index=False))
    md.save(study.results / "summary.md")
    return strategies


def check_against_baseline(study, key):
    """The baseline variant must reproduce the cutoff study's 10% strategies."""
    *_, strat = frames(study, key)
    base = pd.read_csv(ROOT / "results_percentile" / "allfirm" / "strategies_10pct.csv", index_col="month")
    base.index = pd.PeriodIndex(base.index, freq="M")
    diff = (strat - base.loc[strat.index]).abs().max()
    print(f"{key} vs results_percentile/allfirm/strategies_10pct.csv, max |diff|:", diff.to_dict())


# --------------------------------------------------------------------------- this study

PER_YEAR = {"weekly": 52, "monthly": 12, "bimonthly": 6, "quarterly": 4}

# Hand-written highlights at the top of summary.md, typed in from the tables below them.
HIGHLIGHTS = (
    "**Weekly rebalancing is the best; monthly, bi-monthly and quarterly are close.** dyn (OOS) Sharpe ratio, "
    "weekly / monthly (baseline) / bi-monthly / quarterly: 1.19 / 1.08 / 1.00 / 1.08 (1972–2025) and "
    "0.74 / 0.67 / 0.62 / 0.64 (2006–2025). FF3 alpha (OOS): 23.3 / 21.4 / 20.2 / 20.7 %/yr (t = 7.7 to 8.9).",
    "**The ranking is not monotone, and the in-sample model barely cares about frequency.** dyn (IS) Sharpe ratio "
    "is 1.24 / 1.23 / 1.19 / 1.25: the mean / variance forecast works about as well at every horizon. The OOS "
    "differences are small, and bi-monthly < quarterly suggests noise (including which months the slower "
    "schedules start in) rather than a clean frequency effect.",
    "**The dynamic strategy removes the crash at every frequency.** dyn (OOS) max drawdown −35% / −33% / −39% / "
    "−37% and worst month −20% / −19% / −23% / −27%, against −85% / −84% / −100% / −92% and −50% / −47% / "
    "−99.5% / −58% for standard WML. Skewness stays positive (0.78 / 0.54 / 0.30 / 0.11) but falls as "
    "rebalancing slows.",
    "**Standard WML suffers most from slow re-formation.** Sharpe ratio 0.73 / 0.71 / 0.64 / 0.56 (0.32 / 0.33 / "
    "0.27 / 0.17 over 2006–2025). Without rebalancing, the short position grows as the losers rally: the "
    "bi-monthly legs formed at the end of Feb 2009 lost 99.7% of capital over Mar–Apr 2009 (losers ×2.04, "
    "winners ×1.04), against −69% with the monthly reset.",
    "**Faster rebalancing costs a lot more trading.** Stock turnover per leg is 1,070 / 456 / 298 / 234 %/yr, "
    "and the dynamic weight changes 8.1 / 3.1 / 2.1 / 1.3 times its average size per year. Quarterly matches "
    "the monthly OOS Sharpe ratio over 1972–2025 with half the stock turnover; weekly gains 0.11 in Sharpe ratio "
    "for 2.3× the turnover. All results are before trading costs.",
)

INTRO = """The dynamic 10% strategy (all-firm breakpoints) with a different **rebalancing frequency**: the legs \
(top / bottom 10% on past return) are re-formed and the dynamic weight w is updated together, weekly, monthly \
(the baseline, identical to results_percentile 10%), every two months or every quarter. Between re-formations \
nothing is traded: the legs are buy-and-hold and the dollar positions drift.

- **Basic WML**: the plain long-short portfolio (w = 1), legs re-formed at the frequency. Means, sd and alphas \
in %/year; [t-stats] in brackets. Skewness is of log returns. Max drawdown compounds monthly returns. T3 (2) = \
Table 3 column (2), the change in WML's market beta in bear markets; T5 (4) = Table 5 column (4), WML on bear \
flag x market variance (both monthly regressions). Turnover = half the sum of absolute weight changes at each \
re-formation (drifted old weights vs new weights), summed over a year, averaged over the two legs.
- **Dynamic strategy**: weight = forecast mean / forecast variance of the next period's WML return, set at \
each re-formation. dyn (IS) fits the forecasts on all periods, dyn (OOS) only on past periods (GARCH re-fits \
from 1970, first weight in Jan 1972, so its "full" period is 1972–2025). cvol (weight = 1 / past vol, updated \
at the same frequency) is the paper's benchmark. All are scaled to 19%/year volatility over 1960–2025 (Figure \
5). "Change in w per year" = average |change in w| at each update, summed over a year, relative to the \
average |w|: how much the dynamic weight alone trades."""

LABEL = {"weekly": "Weekly", "monthly": "Monthly (baseline)", "bimonthly": "Bi-monthly", "quarterly": "Quarterly"}
SHORT = {"weekly": "weekly", "monthly": "monthly", "bimonthly": "bi-monthly", "quarterly": "quarterly"}

FREQ_STUDY = Study(
    name="rebalancing frequency",
    results=ROOT / "results_rebalance_freq",
    data=OUT,
    keys=tuple(FREQS),
    baseline=BASELINE,
    label=LABEL,
    short=SHORT,
    red={"weekly": "#7a1b1b", "monthly": "#b02a2a", "bimonthly": "#e34948", "quarterly": "#f09c9b"},
    blue={"weekly": "#0d366b", "monthly": "#1c5cab", "bimonthly": "#3987e5", "quarterly": "#86b6ef"},
    per_year=PER_YEAR,
    horizon={f: f"{HORIZON[f]}-day horizon" for f in FREQS},
    describe={f: f"Legs re-formed and dynamic weight updated {SHORT[f]} ({PER_YEAR[f]} times a year). "
                 "Winners / Losers = top / bottom 10% on past return, value-weighted, buy-and-hold between "
                 "re-formations. WML = the long-short strategy with $1 long and $1 short at each re-formation; "
                 "monthly returns compound inside the holding period." for f in FREQS},
    title="Momentum by rebalancing frequency: dynamic 10% strategy (all-firm breakpoints)",
    intro=INTRO,
    highlights=HIGHLIGHTS,
    extra_rows=(("Re-formations per year", _num("reformations_per_year", 0)),),
    extra_stats={f: {"reformations_per_year": PER_YEAR[f]} for f in FREQS},
    column="frequency",
    fig_tag="frequency",
    wml_name="re-formation frequency",
    daily_steps=frozenset({"weekly"}),
    daily_state=frozenset({"weekly"}),
)


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        check_against_baseline(FREQ_STUDY, BASELINE)
    else:
        run(FREQ_STUDY)
