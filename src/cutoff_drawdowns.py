"""Cutoff study: maximum drawdowns of basic WML and the dynamic strategy, by cutoff.

    python src/cutoff_drawdowns.py            both breakpoint versions
    python src/cutoff_drawdowns.py allfirm

Reads results_percentile/<scheme>/strategies_<X>pct.csv (written by cutoff_report.py).
A drawdown compounds monthly returns: wealth = cumprod(1 + r), drawdown = wealth / running peak - 1.
For the deepest one we report the peak, trough and recovery month (first month wealth is back
at the old peak) and its length.

Basic WML is the raw long-short return (its own volatility, ~30%/yr at 10%). dyn and cvol are
scaled to 19%/yr as in Figure 5, so we also show basic 10% WML scaled to 19% for a like-for-like
comparison.

Output:
  results_percentile/drawdowns_<scheme>.csv
  results_percentile/figs/<scheme>/max_drawdowns_table.png      table: basic 10% WML (raw, 19% vol) and dyn (OOS)
  results_percentile/figs/<scheme>/drawdowns_over_time.png      underwater chart, 10% basic vs dyn (OOS)
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import dynamic
import figures
from config import BASELINE_CUTOFF, CUTOFF_RESULTS, CUTOFFS, FULL, LAST_20, in_sample
from cutoff_portfolios import SCHEMES
from cutoff_report import RED, SHADE, name

PERIODS = {"1960-2025": FULL, "2006-2025": LAST_20}
GROUPS = [("Basic WML", "WML"), ("dyn (IS)", "dyn (IS)"), ("dyn (OOS)", "dyn (OOS)")]


def load_strategies(scheme):
    out = {}
    for pct in CUTOFFS:
        df = pd.read_csv(CUTOFF_RESULTS / scheme / f"strategies_{pct}pct.csv", index_col="month")
        df.index = pd.PeriodIndex(df.index, freq="M")
        out[pct] = df
    return out


def drawdown_path(r):
    """Drawdown in each month, starting from wealth 1 just before the first month."""
    wealth = (1 + r).cumprod()
    peak = np.maximum(wealth.cummax(), 1.0)
    return wealth / peak - 1


def max_drawdown(r):
    """Depth, peak, trough, recovery and lengths (months) of the deepest drawdown."""
    r = r.dropna()
    wealth = (1 + r).cumprod()
    dd = drawdown_path(r)
    trough = dd.idxmin()
    before = wealth.loc[:trough]
    peak_level = max(before.max(), 1.0)
    peak = before.idxmax() if before.max() >= 1.0 else r.index[0] - 1   # before the first month
    after = wealth.loc[trough:]
    back = after[after >= peak_level]
    recovery = back.index[0] if len(back) else None
    end = r.index[-1]
    return {
        "max_drawdown": dd.min() * 100,
        "peak": str(peak), "trough": str(trough),
        "recovery": str(recovery) if recovery is not None else "not recovered",
        "peak_to_trough_months": (trough - peak).n,
        "trough_to_recovery_months": (recovery - trough).n if recovery is not None else np.nan,
        "underwater_months": ((recovery if recovery is not None else end) - peak).n,
        "recovered": recovery is not None,
        "first_month": str(r.index[0]), "last_month": str(end),
    }


def drawdown_table(strategies, baseline_scaled):
    rows = []
    for period, sample in PERIODS.items():
        for label, col in GROUPS:
            for pct, df in strategies.items():
                rows.append({"period": period, "strategy": label, "cutoff": pct,
                             **max_drawdown(in_sample(df[col], sample))})
        rows.append({"period": period, "strategy": "Basic WML, 19% vol", "cutoff": BASELINE_CUTOFF,
                     **max_drawdown(in_sample(baseline_scaled, sample))})
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- figures

SCALING_NOTE = ("The dynamic strategies are scaled to 19%/yr volatility (as in the paper's Figure 5), "
                "while raw 10% WML runs at ~30%/yr.\nBasic WML at 19% vol puts it on the same risk budget, so "
                "drawdown depths compare at equal risk; constant scaling changes depth, not timing or Sharpe ratio.")

TABLE_ROWS = ([("Basic WML", BASELINE_CUTOFF, "Basic WML, 10% (baseline)"),
               ("Basic WML, 19% vol", BASELINE_CUTOFF, "Basic WML, 10%, at 19% vol")]
              + [("dyn (OOS)", p, f"Dynamic, {name(p)}") for p in CUTOFFS])   # all dynamic rows are OOS (in title)


def _episode(row):
    end = row.recovery if row.recovered else "not recovered"
    return f"{row.peak} → {row.trough} → {end}"


def drawdown_table_figure(table, path, title):
    """Max drawdown table: one row per strategy, two column groups (1960-2025, 2006-2025), each with
    depth, episode (peak -> trough -> recovery) and years under water."""
    groups = [("1960–2025 (dynamic from 1972)", "1960-2025"), ("Last 20 years, 2006–2025", "2006-2025")]
    sub = ["Max DD", "Peak → trough → recovery", "Years under water"]
    widths = [0.085, 0.215, 0.10]                                  # per sub-column, axes fraction
    label_w = 0.215
    n = len(TABLE_ROWS)

    fig, ax = plt.subplots(figsize=(13, 4.9))
    ax.axis("off")
    ax.set_title(title, loc="left", fontsize=12)
    top, row_h = 0.90, 0.088

    # group headers and sub-headers
    x = label_w
    for g, (gname, _) in enumerate(groups):
        span = sum(widths)
        ax.text(x + span / 2, top, gname, ha="center", va="center", fontsize=10, fontweight="bold",
                color=figures.INK, transform=ax.transAxes)
        ax.plot([x + 0.005, x + span - 0.005], [top - 0.035] * 2, color=figures.GREY, lw=0.8,
                transform=ax.transAxes)
        cx = x
        for w, s in zip(widths, sub):
            ax.text(cx + w / 2, top - 0.075, s, ha="center", va="center", fontsize=8.5, color=figures.GREY,
                    transform=ax.transAxes)
            cx += w
        x += span + 0.01
    header_bottom = top - 0.11
    ax.plot([0, x], [header_bottom] * 2, color=figures.INK, lw=0.8, transform=ax.transAxes)

    for i, (strategy, pct, label) in enumerate(TABLE_ROWS):
        y = header_bottom - row_h * (i + 0.6)
        if i == 2:   # separate basic WML from the dynamic rows
            ax.plot([0, x], [y + row_h * 0.6] * 2, color=figures.GRID, lw=0.8, transform=ax.transAxes)
        color = SHADE[pct] if strategy == "Basic WML" else figures.GREY if "19%" in strategy else RED[pct]
        bold = "bold" if pct == BASELINE_CUTOFF else "normal"
        ax.plot([0.006], [y], "s", ms=9, color=color, transform=ax.transAxes, clip_on=False)
        ax.text(0.02, y, label, va="center", fontsize=9, fontweight=bold, color=figures.INK,
                transform=ax.transAxes)
        gx = label_w
        for _, period in groups:
            row = table[(table.period == period) & (table.strategy == strategy) & (table.cutoff == pct)].iloc[0]
            cells = [f"{row.max_drawdown:.1f}%", _episode(row),
                     f"{row.underwater_months / 12:.1f}" + ("" if row.recovered else "+")]
            cx = gx
            for w, c in zip(widths, cells):
                ax.text(cx + w / 2, y, c, ha="center", va="center", fontsize=9, color=figures.INK,
                        fontweight=bold if c == cells[0] else "normal", transform=ax.transAxes)
                cx += w
            gx += sum(widths) + 0.01
    bottom = header_bottom - row_h * n
    ax.plot([0, x], [bottom] * 2, color=figures.INK, lw=0.8, transform=ax.transAxes)
    ax.text(0, bottom - 0.05,
            SCALING_NOTE + "\nRecovery = first month back at the previous peak; '+' = still under water at "
            "Dec 2025 (years counted to Dec 2025). Dynamic starts in 1972 (first out-of-sample weight).",
            va="top", fontsize=8, color=figures.GREY, transform=ax.transAxes)
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def underwater(strategies, baseline_scaled, path, title):
    """Drawdown through time: basic 10% WML (raw and at 19% vol) vs dyn (OOS) at 5%, 10%, 40%."""
    fig, ax = figures._new_figure(title, "Drawdown from previous peak (%)")
    series = [("Basic WML, 10% (baseline)", in_sample(strategies[BASELINE_CUTOFF].WML, FULL), SHADE[10], "-", 1.6),
              ("Basic WML, 10%, 19% vol", in_sample(baseline_scaled, FULL), figures.GREY, "--", 1.6)]
    series += [(f"Dynamic, {name(p)}", in_sample(strategies[p]["dyn (OOS)"], FULL).dropna(), RED[p], "-",
                2.2 if p == BASELINE_CUTOFF else 1.0) for p in [5, 10, 40]]
    for label, r, color, ls, lw in series:
        dd = drawdown_path(r.dropna()) * 100
        ax.plot(dd.index.to_timestamp(), dd, color=color, ls=ls, lw=lw, label=label)
    ax.axhline(0, color=figures.GREY, lw=0.8)
    ax.legend(frameon=False, fontsize=9, loc="lower left")
    fig.tight_layout()
    ax.text(0, -0.09, SCALING_NOTE, transform=ax.transAxes, va="top", fontsize=8, color=figures.GREY)
    fig.savefig(path, dpi=160, bbox_inches="tight")   # grows the canvas for the note; plot unchanged
    plt.close(fig)


def main(schemes=SCHEMES):
    for scheme in schemes:
        strategies = load_strategies(scheme)
        baseline_scaled = dynamic.scale_to_vol(in_sample(strategies[BASELINE_CUTOFF].WML, FULL),
                                               dynamic.PERFORMANCE_VOL, 12)
        table = drawdown_table(strategies, baseline_scaled)
        table.to_csv(CUTOFF_RESULTS / f"drawdowns_{scheme}.csv", index=False)
        folder = CUTOFF_RESULTS / "figs" / scheme
        drawdown_table_figure(table, folder / "max_drawdowns_table.png",
                              f"Maximum drawdowns: basic WML vs dynamic (OOS), by cutoff ({scheme} breakpoints)")
        underwater(strategies, baseline_scaled, folder / "drawdowns_over_time.png",
                   f"Drawdowns over time: basic WML vs dynamic (OOS) ({scheme} breakpoints)")
        print(scheme, "done", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or SCHEMES)
