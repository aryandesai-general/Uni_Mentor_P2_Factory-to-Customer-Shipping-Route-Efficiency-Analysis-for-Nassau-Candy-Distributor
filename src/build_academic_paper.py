"""
Generate strictly monochrome, publication-grade academic figures
matching the clean minimalist style of the reference paper.
Saved under outputs/paper_bw_*.png so dashboard charts remain untouched.
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import stats


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

DARK = "#111827"
MID = "#4B5563"
BAR = "#7B909B"       # Muted slate-gray (matches reference Figure 1 tone)
LIGHT = "#D1D5DB"
GRID = "#E5E7EB"


def style_axes(ax: plt.Axes) -> None:
    ax.set_facecolor("white")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color(DARK)
    ax.spines["bottom"].set_linewidth(0.9)
    ax.xaxis.grid(True, color=GRID, linewidth=0.7, zorder=0)
    ax.yaxis.grid(False)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", colors=DARK, labelsize=8.8)
    ax.tick_params(axis="y", length=3, color=DARK)


def main() -> None:
    df = pd.read_csv(DATA_DIR / "nassau_candy_cleaned.csv", parse_dates=["Order_Date", "Ship_Date"])
    route_state = pd.read_csv(DATA_DIR / "route_state_metrics.csv")

    # Compute exact extra stats needed for the detailed paper
    order_pairs = (
        df.groupby("Base_Order_ID")["Factory"]
        .apply(lambda s: " + ".join(sorted(s.unique())))
        .value_counts()
        .to_dict()
    )
    # Country comparison within Standard Class
    std_us = df[(df["Ship Mode"] == "Standard Class") & (df["Country/Region"] == "United States")]["Lead_Time_Days"]
    std_ca = df[(df["Ship Mode"] == "Standard Class") & (df["Country/Region"] == "Canada")]["Lead_Time_Days"]
    t_usca, p_usca = stats.ttest_ind(std_us, std_ca, equal_var=False)

    # Check exact Python/package versions for reproducibility note
    import sklearn, scipy, statsmodels
    extra = {
        "top_factory_combos": {k: int(v) for k, v in list(order_pairs.items())[:8]},
        "std_us_n": int(len(std_us)),
        "std_us_mean": round(float(std_us.mean()), 3),
        "std_us_std": round(float(std_us.std()), 3),
        "std_ca_n": int(len(std_ca)),
        "std_ca_mean": round(float(std_ca.mean()), 3),
        "std_ca_std": round(float(std_ca.std()), 3),
        "std_us_ca_welch_t": round(float(t_usca), 3),
        "std_us_ca_welch_p": float(p_usca),
        "versions": {
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "statsmodels": statsmodels.__version__,
            "scikit_learn": sklearn.__version__,
        },
        "lead_quantiles_by_mode": {
            m: {
                "p25": float(df.loc[df["Ship Mode"] == m, "Lead_Time_Days"].quantile(0.25)),
                "p50": float(df.loc[df["Ship Mode"] == m, "Lead_Time_Days"].quantile(0.50)),
                "p75": float(df.loc[df["Ship Mode"] == m, "Lead_Time_Days"].quantile(0.75)),
                "min": int(df.loc[df["Ship Mode"] == m, "Lead_Time_Days"].min()),
                "max": int(df.loc[df["Ship Mode"] == m, "Lead_Time_Days"].max()),
                "mean": round(float(df.loc[df["Ship Mode"] == m, "Lead_Time_Days"].mean()), 3),
            }
            for m in ["Same Day", "First Class", "Second Class", "Standard Class"]
        },
    }
    (OUTPUT_DIR / "paper_extra_stats.json").write_text(json.dumps(extra, indent=2), encoding="utf-8")

    # ------------------------------------------------------------------
    # Figure 1: Horizontal median + IQR/range bars by Ship Mode (exact ref style)
    # ------------------------------------------------------------------
    modes = ["Same Day", "First Class", "Second Class", "Standard Class"]
    fig, ax = plt.subplots(figsize=(6.8, 2.75))
    fig.patch.set_facecolor("white")
    style_axes(ax)

    for i, m in enumerate(modes):
        vals = df.loc[df["Ship Mode"] == m, "Lead_Time_Days"]
        q1, med, q3 = vals.quantile(0.25), vals.quantile(0.50), vals.quantile(0.75)
        vmin, vmax = vals.min(), vals.max()
        # Thin full-range line
        ax.plot([vmin, vmax], [i, i], color="#CBD5E1", lw=2.0, zorder=2, solid_capstyle="round")
        # Thick IQR bar (matches reference Figure 1)
        ax.plot([q1, q3], [i, i], color=BAR, lw=7.5, zorder=3, solid_capstyle="round")
        # Dark median dot
        ax.scatter([med], [i], color=DARK, s=36, zorder=4)

    ax.axvline(5, color=MID, linestyle=":", lw=1.0, zorder=1)
    ax.text(5.08, 0.08, "5-day benchmark", fontsize=7.6, color=MID, va="center")
    ax.set_yticks(range(len(modes)))
    ax.set_yticklabels(modes)
    ax.invert_yaxis()
    ax.set_xlim(-0.4, 11.4)
    ax.set_xticks(range(0, 12, 1))
    ax.set_xlabel("Reconstructed order-to-ship lead time (days)", fontsize=9.2, color=DARK, labelpad=6)
    plt.tight_layout()
    fig.savefig(OUTPUT_DIR / "paper_bw_fig1_modes.png", dpi=260, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 2: Factory mean residual with 95% CI (monochrome, all cross zero)
    # ------------------------------------------------------------------
    f_order = (
        df.groupby("Factory")
        .agg(
            n=("Row ID", "count"),
            mu=("Lead_Time_Residual", "mean"),
            se=("Lead_Time_Residual", lambda s: s.std() / np.sqrt(len(s))),
        )
        .sort_values("mu")
        .reset_index()
    )
    fig, ax = plt.subplots(figsize=(6.8, 2.7))
    fig.patch.set_facecolor("white")
    style_axes(ax)
    ax.axvline(0, color=DARK, lw=1.0, linestyle="--", zorder=2)

    for i, r in f_order.iterrows():
        lo, hi = r["mu"] - 1.96 * r["se"], r["mu"] + 1.96 * r["se"]
        ax.plot([lo, hi], [i, i], color=BAR, lw=6.5, zorder=3, solid_capstyle="round")
        ax.scatter([r["mu"]], [i], color=DARK, s=36, zorder=4)
        ax.text(hi + 0.018, i, f"{r['mu']:+.3f} d (n={int(r['n']):,})", fontsize=7.8, color=MID, va="center")

    ax.set_yticks(range(len(f_order)))
    ax.set_yticklabels(f_order["Factory"])
    ax.invert_yaxis()
    ax.set_xlim(-0.46, 0.62)
    ax.set_xlabel("Ship-mode-adjusted lead-time residual (days vs. mode mean, 95% CI)", fontsize=9.0, color=DARK, labelpad=6)
    plt.tight_layout()
    fig.savefig(OUTPUT_DIR / "paper_bw_fig2_factory_ci.png", dpi=260, bbox_inches="tight")
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 3: Distance bins vs mean lead time (Standard Class vs All)
    # ------------------------------------------------------------------
    bins = [0, 500, 1000, 1500, 2000, 3500]
    labels = ["0–500", "500–1,000", "1,000–1,500", "1,500–2,000", "2,000+"]
    d_all = df.assign(dist_bin=pd.cut(df["Distance_Miles"], bins=bins, labels=labels))
    d_std = d_all[d_all["Ship Mode"] == "Standard Class"]
    g_all = d_all.groupby("dist_bin", observed=True)["Lead_Time_Days"].agg(["mean", "sem"])
    g_std = d_std.groupby("dist_bin", observed=True)["Lead_Time_Days"].agg(["mean", "sem"])

    fig, ax = plt.subplots(figsize=(6.8, 2.7))
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(DARK)
    ax.spines["bottom"].set_color(DARK)
    ax.yaxis.grid(True, color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)

    x = np.arange(len(labels))
    ax.errorbar(x, g_std["mean"], yerr=1.96 * g_std["sem"], fmt="o-", color=DARK, lw=1.6, markersize=5.5, capsize=3.5, label="Standard Class only (r = −0.001, p = 0.929)")
    ax.errorbar(x, g_all["mean"], yerr=1.96 * g_all["sem"], fmt="s--", color=BAR, lw=1.6, markersize=5.2, capsize=3.5, label="All ship modes (r = +0.006, p = 0.555)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.8)
    ax.set_ylim(3.2, 5.45)
    ax.set_xlabel("Great-circle distance: factory to state/province centroid (miles)", fontsize=9.0, color=DARK, labelpad=6)
    ax.set_ylabel("Mean lead time (days)", fontsize=9.0, color=DARK)
    ax.legend(frameon=False, fontsize=8.0, loc="center right")
    plt.tight_layout()
    fig.savefig(OUTPUT_DIR / "paper_bw_fig3_distance.png", dpi=260, bbox_inches="tight")
    plt.close(fig)

    print("Saved 3 monochrome academic figures + paper_extra_stats.json")
    print("Top factory combos:", extra["top_factory_combos"])
    print("Std US vs CA:", extra["std_us_mean"], "vs", extra["std_ca_mean"], "p=", extra["std_us_ca_welch_p"])
    print("Versions:", extra["versions"])


if __name__ == "__main__":
    main()
