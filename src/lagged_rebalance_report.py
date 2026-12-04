"""Lagged-rebalance study, step 3: the dynamic 10% strategy when the monthly trade is delayed.

    python src/lagged_rebalance_report.py
    python src/lagged_rebalance_report.py check    lag 0 must reproduce results_percentile (10%)

The baseline (instant) forms the legs and sets the dynamic weight at the last close of month t-1 and
trades at that same close. Here the decision is the baseline's, unchanged: the same legs and the same
dynamic weight w (IS, OOS and cvol), all from data up to the last close of month t-1. Only the execution
moves: the new legs and w take effect at the close of trading day d of month t (d = 1, 3, 5), and the
previous month's legs and w are held until then. So any difference from the baseline is the cost of
trading late. Everything is computed with the same code as the rebalancing-frequency study
(rebalance_freq_report.py); only the holding periods move.

Output (results_lagged_rebalance/): same files as results_rebalance_freq/, one folder per lag (lag0 ... lag5).
"""
import sys

from config import ROOT, FULL, LAST_20, in_sample
from cutoff_report import _num
from lagged_rebalance_portfolios import BASELINE_LAG, LAGS, OUT, key
from rebalance_freq_report import Study, _sharpe, check_against_baseline, frames, run

KEYS = tuple(key(lag) for lag in LAGS)
BASELINE = key(BASELINE_LAG)
LAG_OF = {key(lag): lag for lag in LAGS}


def _label(lag):
    return "Instant (baseline)" if lag == 0 else f"{lag}-day lag"


def _short(lag):
    return "instant" if lag == 0 else f"{lag}-day lag"


def _describe(lag):
    if lag == 0:
        return ("Instant execution (the baseline): the legs and the dynamic weight are set at the last close of "
                "month t-1 and traded at that close. Identical to results_percentile, 10% cutoff.")
    return (f"Execution lag of {lag} trading day{'s' if lag > 1 else ''}: the legs and the dynamic weight are set "
            f"at the last close of month t-1 and are the baseline's (same stocks, same w), but they are traded at the "
            f"close of trading day {lag} of month t. The previous month's legs and weight are held until then. Value "
            "weights = market caps at the trade-day close; monthly returns compound daily returns. The forecast "
            "regressions below are the baseline's (they set w).")


# Hand-written highlights at the top of summary.md, typed in from the tables below them.
HIGHLIGHTS = (
    "**A 1-day delay costs almost nothing; 3–5 days cost a little for the dynamic strategy.** dyn (OOS) Sharpe "
    "ratio, instant / 1-day / 3-day / 5-day lag: 1.08 / 1.07 / 1.02 / 0.96 (1972–2025) and 0.67 / 0.64 / 0.63 / "
    "0.55 (2006–2025). FF3 alpha (OOS) 21.4 / 21.4 / 20.9 / 19.8 %/yr, still t > 7 at every lag.",
    "**The dynamic strategy still avoids the crash when it trades late.** dyn (OOS) worst month −19.3% / −18.8% / "
    "−20.0% / −19.3% at every lag; max drawdown deepens a little, −33% / −36% / −37% / −40%. In Mar–Apr 2009 "
    "its weight was small, so the lag did not matter (+0.2% and +2.2% with a 5-day lag).",
    "**Standard WML is much more sensitive to the delay.** Sharpe ratio 0.71 / 0.67 / 0.60 / 0.49 (0.33 / 0.24 / "
    "0.15 / −0.00 over 2006–2025), worst month −47% / −56% / −69% / −101%. With a 5-day lag the end-of-Feb-2009 "
    "legs are bought on Fri 6 Mar 2009, the last close before the market bottom; over the next month the losers "
    "gain 106% and the $1-long / $1-short position loses all its capital.",
    "**The cost of delay is concentrated in sharp turns early in the month.** For dyn (OOS) the shortfall versus "
    "instant is −0.1 / −0.7 / −1.7 %/yr; with a 5-day lag, 77% of it comes from 10 months (Jan 1974, Oct 1982, "
    "Aug 1984, Feb 1991, ...), when the old positions were still held through a fast reversal.",
    "**Same trades, same turnover.** Every lag holds the baseline's stocks and dynamic weight (stock turnover "
    "456–461 %/yr per leg), so the differences are the pure cost of trading late, before transaction costs. "
    "Computing the baseline from daily instead of monthly returns changes its Sharpe ratio by less than 0.01.",
)

INTRO = """The dynamic 10% strategy (all-firm breakpoints, monthly rebalancing) with an **execution lag**: \
the signal, the legs and the dynamic weight's forecasts all use data up to the last close of month t-1, \
exactly as in the baseline, but the trade happens at the close of trading day d of month t (d = 0, the \
baseline, identical to results_percentile 10%; d = 1, 3, 5). Until the trade the previous month's legs and \
weight are kept. The holding period is therefore trading day d+1 of month t to trading day d of month t+1.

- **Basic WML**: the plain long-short portfolio (w = 1). Means, sd and alphas in %/year; [t-stats] in \
brackets. Skewness is of log returns. Max drawdown compounds monthly returns. T3 (2) = Table 3 column (2), \
the change in WML's market beta in bear markets; T5 (4) = Table 5 column (4), WML on bear flag x market \
variance (both monthly regressions). Turnover = half the sum of absolute weight changes at each re-formation \
(drifted old weights vs new weights), summed over a year, averaged over the two legs.
- **Dynamic strategy**: the baseline's weights at every lag: w = forecast mean / forecast variance of next \
month's WML return, from data up to the end of month t-1. dyn (IS) fits the forecasts on all months, dyn (OOS) \
only on past months (first weight in Jan 1972). cvol (weight = 1 / past vol) is the paper's benchmark. The lag \
only delays when each month's w (and legs) start to be held. cvol and dyn use the baseline's scale (19%/year \
volatility over 1960–2025, Figure 5) at every lag, so each lag holds exactly the baseline's positions and its \
volatility is close to, not exactly, 19%. \
"Change in w per year" = average |change in w| at each update, summed over a year, relative to the average \
|w|. Lagged variants compound daily returns into months; the baseline uses monthly CRSP returns (the \
difference this makes on its own is in the README)."""

LAG_STUDY = Study(
    name="execution lag",
    results=ROOT / "results_lagged_rebalance",
    data=OUT,
    keys=KEYS,
    baseline=BASELINE,
    label={key(l): _label(l) for l in LAGS},
    short={key(l): _short(l) for l in LAGS},
    red=dict(zip(KEYS, ["#b02a2a", "#e34948", "#ec7a79", "#f4b4b3"])),
    blue=dict(zip(KEYS, ["#1c5cab", "#3987e5", "#6da7ec", "#a9cbf4"])),
    per_year={k: 12 for k in KEYS},
    horizon={k: "22-day horizon, the baseline's forecast" for k in KEYS},
    describe={key(l): _describe(l) for l in LAGS},
    title="Momentum with delayed rebalancing: dynamic 10% strategy (all-firm breakpoints)",
    intro=INTRO,
    highlights=HIGHLIGHTS,
    extra_rows=(("Execution lag (trading days)", _num("lag_days", 0)),),
    extra_stats={key(l): {"lag_days": l} for l in LAGS},
    column="lag",
    fig_tag="lag",
    wml_name="execution lag",
    daily_steps=frozenset(k for k in KEYS if k != BASELINE),
    shared_weights=True,
)


def check():
    """Lag 0 must equal the baseline; also report what compounding daily returns alone does to lag 0."""
    check_against_baseline(LAG_STUDY, BASELINE)
    *_, monthly_crsp = frames(LAG_STUDY, BASELINE)
    *_, daily_comp = frames(LAG_STUDY, BASELINE, daily_steps=True)
    for sample, name in [(FULL, "1960/1972-2025"), (LAST_20, "2006-2025")]:
        a, b = in_sample(monthly_crsp, sample), in_sample(daily_comp, sample)
        print(f"lag 0, {name}, Sharpe ratio monthly CRSP vs daily compounded:",
              {c: f"{_sharpe(a[c].dropna()):.3f} vs {_sharpe(b[c].dropna()):.3f}" for c in a.columns})


if __name__ == "__main__":
    check() if sys.argv[1:] == ["check"] else run(LAG_STUDY)
