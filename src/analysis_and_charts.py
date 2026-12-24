"""
Statistical analysis, variance decomposition, and publication-grade charts
for the Nassau Candy Distributor shipping route efficiency study.

Usage:
    MPLCONFIGDIR=/tmp/mpl_cache python3 src/analysis_and_charts.py
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.ticker as mtick
from matplotlib.gridspec import GridSpec
import seaborn as sns


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

# Refined, cohesive editorial palette (executive confectionery logistics theme)
PALETTE = {
    "navy": "#1E293B",
    "slate": "#475569",
    "teal": "#0F766E",
    "teal_light": "#5EEAD4",
    "amber": "#D97706",
    "terracotta": "#B45309",
    "crimson": "#BE123C",
    "rose_light": "#FECDD3",
    "blue": "#2563EB",
    "indigo": "#4338CA",
    "bg": "#FAF9F7",
    "grid": "#E2E8F0",
    "muted": "#94A3B8",
    "cocoa": "#6B4423",
}

MODE_ORDER = ["Same Day", "First Class", "Second Class", "Standard Class"]
MODE_COLORS = {
    "Same Day": "#0F766E",
    "First Class": "#2563EB",
    "Second Class": "#D97706",
    "Standard Class": "#BE123C",
}

REGION_ORDER = ["Atlantic", "Pacific", "Gulf", "Interior"]


def setup_style() -> None:
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "axes.grid": True,
        "grid.color": "#E2E8F0",
        "grid.linewidth": 0.6,
        "grid.linestyle": "-",
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlecolor": "#0F172A",
        "axes.labelsize": 10.5,
        "axes.labelcolor": "#334155",
        "xtick.color": "#475569",
        "ytick.color": "#475569",
        "legend.frameon": True,
        "legend.facecolor": "white",
        "legend.edgecolor": "#E2E8F0",
    })


def add_footer(fig: plt.Figure, text: str) -> None:
    fig.text(
        0.015, 0.01, text,
        fontsize=8, color="#64748B", style="italic",
        ha="left", va="bottom"
    )


def compute_summary_stats(
    df: pd.DataFrame,
    route_region: pd.DataFrame,
    route_state: pd.DataFrame,
    state_df: pd.DataFrame,
) -> dict:
    """Compute and verify every statistic reported in the paper & executive brief."""
    summary: dict = {}

    # 1. Headline KPIs
    summary["overview"] = {
        "total_shipments": int(len(df)),
        "unique_base_orders": int(df["Base_Order_ID"].nunique()),
        "unique_customers": int(df["Customer ID"].nunique()),
        "date_range_true": [str(df["Order_Date"].min().date()), str(df["Order_Date"].max().date())],
        "date_range_raw_order": [str(pd.to_datetime(df["Order Date"], format="%d-%m-%Y").min().date()),
                                 str(pd.to_datetime(df["Order Date"], format="%d-%m-%Y").max().date())],
        "date_range_raw_ship": [str(pd.to_datetime(df["Ship Date"], format="%d-%m-%Y").min().date()),
                                str(pd.to_datetime(df["Ship Date"], format="%d-%m-%Y").max().date())],
        "raw_mean_lead_time": round(float(df["Raw_Lead_Time_Days"].mean()), 2),
        "raw_min_lead_time": int(df["Raw_Lead_Time_Days"].min()),
        "raw_max_lead_time": int(df["Raw_Lead_Time_Days"].max()),
        "mean_lead_time": round(float(df["Lead_Time_Days"].mean()), 3),
        "median_lead_time": float(df["Lead_Time_Days"].median()),
        "std_lead_time": round(float(df["Lead_Time_Days"].std()), 3),
        "iqr_lead_time": float(df["Lead_Time_Days"].quantile(0.75) - df["Lead_Time_Days"].quantile(0.25)),
        "min_lead_time": int(df["Lead_Time_Days"].min()),
        "max_lead_time": int(df["Lead_Time_Days"].max()),
        "delay_rate_gt_5d_pct": round(float((df["Lead_Time_Days"] > 5).mean() * 100.0), 2),
        "delay_rate_gt_4d_pct": round(float((df["Lead_Time_Days"] > 4).mean() * 100.0), 2),
        "mode_sla_breach_pct": round(float(df["Exceeded_Mode_SLA"].mean() * 100.0), 2),
        "total_sales": round(float(df["Sales"].sum()), 2),
        "total_gross_profit": round(float(df["Gross Profit"].sum()), 2),
        "total_cost": round(float(df["Cost"].sum()), 2),
        "overall_margin_pct": round(float(df["Gross Profit"].sum() / df["Sales"].sum() * 100.0), 2),
        "total_units": int(df["Units"].sum()),
        "us_shipments": int((df["Country/Region"] == "United States").sum()),
        "canada_shipments": int((df["Country/Region"] == "Canada").sum()),
    }

    # 2. Ship Mode breakdown
    mode_rows = []
    for m in MODE_ORDER:
        sub = df[df["Ship Mode"] == m]
        mode_rows.append({
            "ship_mode": m,
            "tier": "Standard" if m == "Standard Class" else "Expedited",
            "shipments": int(len(sub)),
            "share_pct": round(float(len(sub) / len(df) * 100.0), 2),
            "mean_lead": round(float(sub["Lead_Time_Days"].mean()), 3),
            "median_lead": float(sub["Lead_Time_Days"].median()),
            "std_lead": round(float(sub["Lead_Time_Days"].std()), 3),
            "min_lead": int(sub["Lead_Time_Days"].min()),
            "max_lead": int(sub["Lead_Time_Days"].max()),
            "sla_target": int(sub["SLA_Target_Days"].iloc[0]),
            "sla_breach_pct": round(float(sub["Exceeded_Mode_SLA"].mean() * 100.0), 2),
            "delay_gt_5d_pct": round(float((sub["Lead_Time_Days"] > 5).mean() * 100.0), 2),
            "avg_sales_per_line": round(float(sub["Sales"].mean()), 2),
            "total_sales": round(float(sub["Sales"].sum()), 2),
            "margin_pct": round(float(sub["Gross Profit"].sum() / sub["Sales"].sum() * 100.0), 2),
        })
    summary["ship_modes"] = mode_rows

    # Standard vs Expedited tier comparison
    tier_comp = {}
    for t in ["Expedited", "Standard"]:
        sub = df[df["Ship_Mode_Tier"] == t]
        tier_comp[t] = {
            "shipments": int(len(sub)),
            "share_pct": round(float(len(sub) / len(df) * 100.0), 2),
            "mean_lead": round(float(sub["Lead_Time_Days"].mean()), 3),
            "std_lead": round(float(sub["Lead_Time_Days"].std()), 3),
            "median_lead": float(sub["Lead_Time_Days"].median()),
            "delay_gt_5d_pct": round(float((sub["Lead_Time_Days"] > 5).mean() * 100.0), 2),
            "margin_pct": round(float(sub["Gross Profit"].sum() / sub["Sales"].sum() * 100.0), 2),
        }
    exp_l = df.loc[df["Ship_Mode_Tier"] == "Expedited", "Lead_Time_Days"]
    std_l = df.loc[df["Ship_Mode_Tier"] == "Standard", "Lead_Time_Days"]
    t_stat, t_p = stats.ttest_ind(std_l, exp_l, equal_var=False)
    tier_comp["welch_t"] = round(float(t_stat), 2)
    tier_comp["welch_p"] = float(t_p)
    tier_comp["mean_days_saved_by_expedited"] = round(float(std_l.mean() - exp_l.mean()), 3)
    summary["tier_comparison"] = tier_comp

    # 3. Factory breakdown (raw vs ship-mode adjusted)
    fact_rows = []
    for f_name, grp in df.groupby("Factory"):
        fact_rows.append({
            "factory": f_name,
            "shipments": int(len(grp)),
            "share_pct": round(float(len(grp) / len(df) * 100.0), 2),
            "mean_lead": round(float(grp["Lead_Time_Days"].mean()), 3),
            "std_lead": round(float(grp["Lead_Time_Days"].std()), 3),
            "mean_residual": round(float(grp["Lead_Time_Residual"].mean()), 4),
            "standard_share_pct": round(float((grp["Ship_Mode_Tier"] == "Standard").mean() * 100.0), 2),
            "delay_gt_5d_pct": round(float((grp["Lead_Time_Days"] > 5).mean() * 100.0), 2),
            "avg_distance_miles": round(float(grp["Distance_Miles"].mean()), 1),
            "total_sales": round(float(grp["Sales"].sum()), 2),
            "total_profit": round(float(grp["Gross Profit"].sum()), 2),
            "margin_pct": round(float(grp["Gross Profit"].sum() / grp["Sales"].sum() * 100.0), 2),
        })
    summary["factories"] = sorted(fact_rows, key=lambda x: x["mean_lead"])

    # 4. Region breakdown
    reg_rows = []
    for r_name in REGION_ORDER:
        grp = df[df["Region"] == r_name]
        reg_rows.append({
            "region": r_name,
            "shipments": int(len(grp)),
            "share_pct": round(float(len(grp) / len(df) * 100.0), 2),
            "mean_lead": round(float(grp["Lead_Time_Days"].mean()), 3),
            "std_lead": round(float(grp["Lead_Time_Days"].std()), 3),
            "mean_residual": round(float(grp["Lead_Time_Residual"].mean()), 4),
            "standard_share_pct": round(float((grp["Ship_Mode_Tier"] == "Standard").mean() * 100.0), 2),
            "delay_gt_5d_pct": round(float((grp["Lead_Time_Days"] > 5).mean() * 100.0), 2),
            "avg_distance_miles": round(float(grp["Distance_Miles"].mean()), 1),
            "total_sales": round(float(grp["Sales"].sum()), 2),
        })
    summary["regions"] = reg_rows

    # 5. Statistical tests (Overall vs Within Standard Class)
    tests = {}
    for label, sub in [("all_shipments", df), ("standard_class_only", df[df["Ship Mode"] == "Standard Class"])]:
        tests[label] = {}
        for col in ["Ship Mode", "Factory", "Region", "Division", "Country/Region", "State/Province", "Order_DayOfWeek"]:
            if label == "standard_class_only" and col == "Ship Mode":
                continue
            groups = [g["Lead_Time_Days"].values for _, g in sub.groupby(col)]
            f_val, f_p = stats.f_oneway(*groups)
            kw_val, kw_p = stats.kruskal(*groups)
            # Compute eta-squared = SS_between / SS_total
            grand = sub["Lead_Time_Days"].mean()
            ss_between = sum(len(g) * (np.mean(g) - grand) ** 2 for g in groups)
            ss_total = np.sum((sub["Lead_Time_Days"] - grand) ** 2)
            eta2 = ss_between / ss_total if ss_total > 0 else 0.0
            tests[label][col] = {
                "anova_F": round(float(f_val), 3),
                "anova_p": float(f_p),
                "kruskal_H": round(float(kw_val), 3),
                "kruskal_p": float(kw_p),
                "eta_squared": round(float(eta2), 5),
            }
    summary["hypothesis_tests"] = tests

    # 6. OLS Variance Decomposition (Type-II ANOVA)
    model_df = df.copy()
    model_df["Ship_Mode"] = model_df["Ship Mode"]
    model_df["State"] = model_df["State/Province"]
    model_df["Order_Month_Cat"] = model_df["Order_Month"].astype(str)
    ols = smf.ols(
        "Lead_Time_Days ~ C(Ship_Mode) + C(State) + C(Factory) + Distance_Miles + C(Order_Month_Cat) + C(Order_DayOfWeek)",
        data=model_df,
    ).fit()
    anova_tbl = sm.stats.anova_lm(ols, typ=2)
    total_ss = float(((model_df["Lead_Time_Days"] - model_df["Lead_Time_Days"].mean()) ** 2).sum())
    summary["ols_variance_decomp"] = {
        "r_squared": round(float(ols.rsquared), 4),
        "adj_r_squared": round(float(ols.rsquared_adj), 4),
        "factors": {
            idx: {
                "sum_sq": round(float(row["sum_sq"]), 2),
                "pct_total_variance": round(float(row["sum_sq"] / total_ss * 100.0), 3),
                "F": round(float(row["F"]), 3) if pd.notna(row["F"]) else None,
                "p_value": float(row["PR(>F)"]) if pd.notna(row["PR(>F)"]) else None,
            }
            for idx, row in anova_tbl.iterrows()
        },
    }

    # 7. Distance vs Lead Time correlation
    r_all, p_all = stats.pearsonr(df["Distance_Miles"], df["Lead_Time_Days"])
    r_res, p_res = stats.pearsonr(df["Distance_Miles"], df["Lead_Time_Residual"])
    std_only = df[df["Ship Mode"] == "Standard Class"]
    r_std, p_std = stats.pearsonr(std_only["Distance_Miles"], std_only["Lead_Time_Days"])
    summary["distance_correlation"] = {
        "overall_r": round(float(r_all), 4),
        "overall_p": float(p_all),
        "residual_r": round(float(r_res), 4),
        "residual_p": float(p_res),
        "standard_class_r": round(float(r_std), 4),
        "standard_class_p": float(p_std),
    }

    # 8. Top 10 & Bottom 10 reliable Factory -> State routes (n >= 30)
    rel = route_state[route_state["Is_Stat_Reliable"] == 1].sort_values(["Avg_Lead_Time", "Std_Lead_Time"])
    summary["reliable_routes_count"] = int(len(rel))
    summary["top_10_routes_n30"] = rel.head(10)[
        ["Route_State", "Shipments", "Avg_Lead_Time", "Std_Lead_Time", "Avg_Residual", "Standard_Share_Pct", "Distance_Miles", "Efficiency_Score"]
    ].round(3).to_dict(orient="records")
    summary["bottom_10_routes_n30"] = rel.tail(10).sort_values("Avg_Lead_Time", ascending=False)[
        ["Route_State", "Shipments", "Avg_Lead_Time", "Std_Lead_Time", "Avg_Residual", "Standard_Share_Pct", "Distance_Miles", "Efficiency_Score"]
    ].round(3).to_dict(orient="records")

    # Adjusted Top 5 / Bottom 5 (fair comparison after controlling for ship mode!)
    rel_adj = rel.sort_values("Avg_Residual")
    summary["top_5_adjusted_routes"] = rel_adj.head(5)[
        ["Route_State", "Shipments", "Avg_Lead_Time", "Avg_Residual", "Standard_Share_Pct", "Adjusted_Efficiency_Score"]
    ].round(3).to_dict(orient="records")
    summary["bottom_5_adjusted_routes"] = rel_adj.tail(5).sort_values("Avg_Residual", ascending=False)[
        ["Route_State", "Shipments", "Avg_Lead_Time", "Avg_Residual", "Standard_Share_Pct", "Adjusted_Efficiency_Score"]
    ].round(3).to_dict(orient="records")

    # 9. Geographic Bottlenecks (Critical = High Vol + Slow)
    crit = state_df[state_df["Bottleneck_Segment"] == "Critical Bottleneck (High Vol, Slow)"].sort_values(
        ["Shipments", "Avg_Lead_Time"], ascending=[False, False]
    )
    summary["critical_bottleneck_states"] = crit[
        ["State/Province", "Country/Region", "Region", "Shipments", "Avg_Lead_Time", "Avg_Residual", "Delay_Rate_5d_Pct", "Standard_Share_Pct", "Total_Sales"]
    ].round(3).to_dict(orient="records")

    # 10. Multi-factory split-order stats
    order_grp = df.groupby("Base_Order_ID").agg(
        factories=("Factory", "nunique"),
        lines=("Row ID", "count"),
        sales=("Sales", "sum"),
        lead_span=("Lead_Time_Days", lambda s: s.max() - s.min()),
    )
    summary["split_orders"] = {
        "total_base_orders": int(len(order_grp)),
        "single_factory_orders": int((order_grp["factories"] == 1).sum()),
        "multi_factory_orders": int((order_grp["factories"] > 1).sum()),
        "multi_factory_pct": round(float((order_grp["factories"] > 1).mean() * 100.0), 2),
        "three_plus_factory_orders": int((order_grp["factories"] >= 3).sum()),
        "multi_factory_sales_share_pct": round(
            float(order_grp.loc[order_grp["factories"] > 1, "sales"].sum() / order_grp["sales"].sum() * 100.0), 2
        ),
        "distribution": order_grp["factories"].value_counts().sort_index().to_dict(),
    }

    # 11. Extreme outliers (lead >= 8 days)
    outliers = df[df["Lead_Time_Days"] >= 8]
    summary["extreme_outliers"] = outliers[
        ["Row ID", "Order ID", "Order_Date", "Ship_Date", "Ship Mode", "Lead_Time_Days", "Factory", "State/Province", "Product_Name_Clean"]
    ].assign(Order_Date=lambda d: d["Order_Date"].astype(str), Ship_Date=lambda d: d["Ship_Date"].astype(str)).to_dict(orient="records")

    # 12. Yearly & seasonal stats
    summary["by_year"] = (
        df.groupby("Order_Year")
        .agg(
            shipments=("Row ID", "count"),
            avg_lead=("Lead_Time_Days", "mean"),
            delay_gt_5d_pct=("Delayed_5d", lambda s: s.mean() * 100.0),
            sales=("Sales", "sum"),
        )
        .round(3)
        .reset_index()
        .to_dict(orient="records")
    )

    with open(OUTPUT_DIR / "summary_stats.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary


def chart_01_date_audit(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.8, 5.4), gridspec_kw={"width_ratios": [1.0, 1.1]})
    fig.patch.set_facecolor("white")

    # Left: Crisp stacked cluster bars by cohort year (width=38 days so spikes read clearly)
    cohort_info = [
        (2021, "#0F766E", 909, "2021 cohort\n904–915 d\n(n=2,051)"),
        (2022, "#2563EB", 1274, "2022 cohort\n1,269–1,277 d\n(n=2,130)"),
        (2023, "#D97706", 1274, "2023 cohort\n1,269–1,276 d\n(n=2,634)"),
        (2024, "#BE123C", 1639, "2024 cohort\n1,634–1,642 d\n(n=3,379)"),
    ]
    y21 = int((df["Order_Year"] == 2021).sum())
    y22 = int((df["Order_Year"] == 2022).sum())
    y23 = int((df["Order_Year"] == 2023).sum())
    y24 = int((df["Order_Year"] == 2024).sum())
    axes[0].bar([909], [y21], width=95, color="#0F766E", alpha=0.88, edgecolor="white", label="Order ID 2021 (n=2,051)")
    axes[0].bar([1274], [y22], width=95, color="#2563EB", alpha=0.88, edgecolor="white", label="Order ID 2022 (n=2,130)")
    axes[0].bar([1274], [y23], bottom=[y22], width=95, color="#D97706", alpha=0.88, edgecolor="white", label="Order ID 2023 (n=2,634)")
    axes[0].bar([1639], [y24], width=95, color="#BE123C", alpha=0.88, edgecolor="white", label="Order ID 2024 (n=3,379)")
    axes[0].text(909, y21 + 120, "904–915 d\n(2,051)", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#0F766E")
    axes[0].text(1274, y22 + y23 + 120, "1,269–1,277 d\n(4,764)", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#1E293B")
    axes[0].text(1639, y24 + 120, "1,634–1,642 d\n(3,379)", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color="#9F1239")
    axes[0].set_xlim(780, 1780)
    axes[0].set_ylim(0, 5850)
    axes[0].set_xticks([909, 1274, 1639])
    axes[0].set_xticklabels(["~909 d\n(~2.5 yrs)", "~1,274 d\n(~3.5 yrs)", "~1,639 d\n(~4.5 yrs)"], fontsize=9)
    axes[0].set_title("Before Fix: Raw Date Lead Time\n(Corrupted by Year Compression + 2,000-Day Shift)", pad=12, fontsize=11.8)
    axes[0].set_xlabel("Raw (Ship Date − Order Date) Clusters")
    axes[0].set_ylabel("Number of Shipments")
    axes[0].legend(fontsize=8.1, title="Cohort Year", title_fontsize=8.6, loc="upper left")

    # Right: Reconstructed true lead time by Ship Mode
    for m in MODE_ORDER:
        sub = df[df["Ship Mode"] == m]
        counts = sub["Lead_Time_Days"].value_counts().sort_index()
        axes[1].bar(
            counts.index, counts.values, width=0.68, alpha=0.86,
            color=MODE_COLORS[m], label=f"{m} (mean {sub['Lead_Time_Days'].mean():.2f} d)",
            edgecolor="white", linewidth=0.5,
        )
    axes[1].set_title("After Reconstruction: True Shipping Lead Time\n(Restored Order ID Year & Ship Date − 2,000 Days)", pad=12, fontsize=11.8)
    axes[1].set_xlabel("Reconstructed Lead Time (Days)")
    axes[1].set_ylabel("Number of Shipments")
    axes[1].set_xlim(-0.7, 11.7)
    axes[1].set_ylim(0, 2850)
    axes[1].set_xticks(range(0, 12))
    axes[1].legend(fontsize=8.2, title="Ship Mode", title_fontsize=8.7, loc="upper right")
    axes[1].annotate(
        "Same Day proof:\n523 of 547 orders = 0 d\n24 orders = 1 d (0 others)",
        xy=(0.05, 535), xytext=(5.8, 1480),
        fontsize=8.2, color="#064E3B", fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", fc="#ECFDF5", ec="#6EE7B7", lw=0.8),
        arrowprops=dict(arrowstyle="->", color="#0F766E", lw=1.0),
    )

    fig.suptitle("Forensic Data Quality Audit: Recovering True Shipping Lead Times", fontsize=15, fontweight="bold", y=1.01, color="#0F172A")
    add_footer(fig, "Source: Nassau Candy Distributor CSV (n = 10,194 shipment lines, 2021–2024 order cohorts). Mean raw lead time = 1,320.8 d; reconstructed mean = 3.96 d.")
    plt.tight_layout(rect=[0, 0.03, 1, 0.96])
    fig.savefig(OUTPUT_DIR / "01_date_corruption_audit.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def chart_02_ship_mode(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.4), gridspec_kw={"width_ratios": [1.15, 0.95]})

    # Left: Violin/strip-free clean box + mean dot plot
    data_list = [df.loc[df["Ship Mode"] == m, "Lead_Time_Days"].values for m in MODE_ORDER]
    parts = axes[0].violinplot(data_list, positions=range(len(MODE_ORDER)), showmeans=False, showmedians=False, showextrema=False, widths=0.68)
    for idx, pc in enumerate(parts["bodies"]):
        m = MODE_ORDER[idx]
        pc.set_facecolor(MODE_COLORS[m])
        pc.set_alpha(0.32)
        pc.set_edgecolor(MODE_COLORS[m])
        pc.set_linewidth(1.2)

    bp = axes[0].boxplot(
        data_list, positions=range(len(MODE_ORDER)), widths=0.22,
        patch_artist=True, showfliers=True,
        flierprops=dict(marker="o", markersize=3.5, alpha=0.5, markeredgecolor="#BE123C", markerfacecolor="#FECDD3"),
        medianprops=dict(color="#0F172A", linewidth=2.0),
    )
    for idx, box in enumerate(bp["boxes"]):
        box.set_facecolor(MODE_COLORS[MODE_ORDER[idx]])
        box.set_alpha(0.85)
        box.set_edgecolor("#0F172A")

    # Add mean markers & labels
    for idx, m in enumerate(MODE_ORDER):
        mu = df.loc[df["Ship Mode"] == m, "Lead_Time_Days"].mean()
        sd = df.loc[df["Ship Mode"] == m, "Lead_Time_Days"].std()
        n = (df["Ship Mode"] == m).sum()
        axes[0].scatter([idx], [mu], color="white", edgecolor="#0F172A", s=55, zorder=5, linewidth=1.3)
        axes[0].text(idx, 9.6 if idx < 3 else 11.45, f"μ = {mu:.2f} d\nσ = {sd:.2f}\nn = {n:,}",
                     ha="center", va="center", fontsize=8.3, color="#1E293B",
                     bbox=dict(boxstyle="round,pad=0.25", fc="#F8FAFC", ec="#CBD5E1", lw=0.6))

    axes[0].axhline(5, color="#BE123C", linestyle="--", linewidth=1.1, alpha=0.75, label="5-Day Delay Threshold")
    axes[0].set_xticks(range(len(MODE_ORDER)))
    axes[0].set_xticklabels(MODE_ORDER, fontsize=10)
    axes[0].set_ylabel("Lead Time (Days)")
    axes[0].set_ylim(-0.5, 12.6)
    axes[0].set_title("Lead-Time Distribution by Ship Mode\n(ANOVA F = 7,012.4, p < 0.001)", pad=12)
    axes[0].legend(loc="upper left", fontsize=8.5)

    # Right: Mode SLA Breach % vs Share of Total Shipments
    sla_rates = [df.loc[df["Ship Mode"] == m, "Exceeded_Mode_SLA"].mean() * 100.0 for m in MODE_ORDER]
    delay_5d = [(df.loc[df["Ship Mode"] == m, "Lead_Time_Days"] > 5).mean() * 100.0 for m in MODE_ORDER]
    y_pos = np.arange(len(MODE_ORDER))
    h = 0.35
    b1 = axes[1].barh(y_pos + h / 2, sla_rates, height=h, color="#0F766E", label="Exceeded Mode SLA Target*")
    b2 = axes[1].barh(y_pos - h / 2, delay_5d, height=h, color="#BE123C", alpha=0.85, label="Exceeded Global 5-Day Threshold")
    for bar in b1:
        w = bar.get_width()
        axes[1].text(w + 0.9, bar.get_y() + bar.get_height() / 2, f"{w:.1f}%", va="center", fontsize=8.7, fontweight="bold", color="#0F766E")
    for bar in b2:
        w = bar.get_width()
        axes[1].text(w + 0.9, bar.get_y() + bar.get_height() / 2, f"{w:.1f}%", va="center", fontsize=8.7, color="#9F1239")

    axes[1].set_yticks(y_pos)
    axes[1].set_yticklabels(MODE_ORDER, fontsize=10)
    axes[1].set_xlabel("Percentage of Shipments Delayed (%)")
    axes[1].set_xlim(0, 52)
    axes[1].set_title("Service-Tier Delay Rates\n(Mode SLA vs. 5-Day Benchmark)", pad=12)
    axes[1].legend(loc="upper center", bbox_to_anchor=(0.48, -0.15), ncol=2, fontsize=8.3)
    axes[1].invert_yaxis()

    fig.suptitle("Ship Mode Performance: Service Tier Is the Primary Driver of Delivery Speed", fontsize=15, fontweight="bold", y=1.01, color="#0F172A")
    add_footer(fig, "*Mode SLA Targets: Same Day = 0 d, First Class = 2 d, Second Class = 3 d, Standard Class = 5 d. Expedited avg = 2.41 d vs. Standard avg = 5.00 d (−2.59 d).")
    plt.tight_layout(rect=[0, 0.05, 1, 0.96])
    fig.savefig(OUTPUT_DIR / "02_lead_time_by_ship_mode.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def chart_03_route_benchmark(route_state: pd.DataFrame) -> None:
    rel = route_state[route_state["Is_Stat_Reliable"] == 1].sort_values(["Avg_Lead_Time", "Std_Lead_Time"])
    top10 = rel.head(10).copy()
    bot10 = rel.tail(10).sort_values("Avg_Lead_Time", ascending=True).copy()

    fig, axes = plt.subplots(1, 2, figsize=(15, 6.4), sharex=True)

    # Top 10 fastest
    y1 = np.arange(len(top10))
    axes[0].barh(y1, top10["Avg_Lead_Time"], color="#0F766E", alpha=0.88, height=0.65, edgecolor="white")
    axes[0].errorbar(
        top10["Avg_Lead_Time"], y1, xerr=top10["Std_Lead_Time"] * 0.5,
        fmt="none", ecolor="#0F172A", elinewidth=1.0, capsize=2.5, alpha=0.6, label="±0.5 SD spread"
    )
    for i, row in enumerate(top10.itertuples()):
        axes[0].text(row.Avg_Lead_Time + 0.06, i, f"{row.Avg_Lead_Time:.2f} d (n={row.Shipments})", va="center", fontsize=8.5, color="#0F172A", fontweight="bold")
    axes[0].axvline(route_state["Avg_Lead_Time"].median(), color="#64748B", linestyle="--", lw=1.0, label="Median Route")
    axes[0].set_yticks(y1)
    axes[0].set_yticklabels(top10["Route_State"], fontsize=9.2)
    axes[0].invert_yaxis()
    axes[0].set_title("Top 10 Most Efficient Routes (Fastest)", pad=10, color="#0F766E")
    axes[0].set_xlabel("Average Lead Time (Days)")
    axes[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=8.2)

    # Bottom 10 slowest
    y2 = np.arange(len(bot10))
    axes[1].barh(y2, bot10["Avg_Lead_Time"], color="#BE123C", alpha=0.85, height=0.65, edgecolor="white")
    axes[1].errorbar(
        bot10["Avg_Lead_Time"], y2, xerr=bot10["Std_Lead_Time"] * 0.5,
        fmt="none", ecolor="#0F172A", elinewidth=1.0, capsize=2.5, alpha=0.6, label="±0.5 SD spread"
    )
    for i, row in enumerate(bot10.itertuples()):
        axes[1].text(row.Avg_Lead_Time + 0.06, i, f"{row.Avg_Lead_Time:.2f} d (n={row.Shipments})", va="center", fontsize=8.5, color="#0F172A", fontweight="bold")
    axes[1].axvline(route_state["Avg_Lead_Time"].median(), color="#64748B", linestyle="--", lw=1.0, label="Median Route")
    axes[1].set_yticks(y2)
    axes[1].set_yticklabels(bot10["Route_State"], fontsize=9.2)
    axes[1].set_title("Bottom 10 Least Efficient Routes (Slowest)", pad=10, color="#BE123C")
    axes[1].set_xlabel("Average Lead Time (Days)")
    axes[1].set_xlim(0, 6.35)
    axes[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, fontsize=8.2)

    fig.suptitle("Factory → State Route Efficiency Leaderboard (Statistically Reliable Routes, n ≥ 30)", fontsize=15, fontweight="bold", y=1.01, color="#0F172A")
    add_footer(fig, f"Showing top & bottom 10 among {len(rel)} Factory → State corridors with ≥ 30 shipments (excludes sparse routes to prevent small-sample noise).")
    plt.tight_layout(rect=[0, 0.05, 1, 0.96])
    fig.savefig(OUTPUT_DIR / "03_route_efficiency_benchmark.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def chart_04_bottleneck_matrix(state_df: pd.DataFrame, df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(15, 6.2), gridspec_kw={"width_ratios": [1.18, 0.95]})

    # Left: Volume vs Avg Lead Time quadrant bubble plot (all 59 US+CA jurisdictions)
    seg_colors = {
        "Critical Bottleneck (High Vol, Slow)": "#BE123C",
        "Core Efficient Hub (High Vol, Fast)": "#0F766E",
        "Tail Delay Risk (Low Vol, Slow)": "#D97706",
        "Low-Volume Efficient (Low Vol, Fast)": "#64748B",
    }
    vol_med = state_df["Shipments"].median()
    lead_med = state_df["Avg_Lead_Time"].median()

    # Shaded critical quadrant aligned exactly to median lines
    max_x = state_df["Shipments"].max() * 1.35
    axes[0].fill_between([vol_med, max_x], lead_med, 8.15, color="#FEF2F2", alpha=0.85, zorder=0)
    axes[0].set_xlim(0.75, max_x)
    axes[0].set_ylim(2.65, 8.15)

    for seg, col in seg_colors.items():
        sub = state_df[state_df["Bottleneck_Segment"] == seg]
        axes[0].scatter(
            sub["Shipments"], sub["Avg_Lead_Time"],
            s=np.clip(sub["Total_Sales"] / 20.0, 32, 560),
            color=col, alpha=0.78, edgecolor="white", linewidth=0.9, label=f"{seg} ({len(sub)})", zorder=3
        )

    axes[0].axvline(vol_med, color="#334155", linestyle="--", lw=1.0, alpha=0.7)
    axes[0].axhline(lead_med, color="#334155", linestyle="--", lw=1.0, alpha=0.7)

    # Annotate key states
    highlight_states = ["California", "New York", "Texas", "Pennsylvania", "Washington", "Ohio", "Illinois",
                        "Florida", "Michigan", "North Carolina", "New Jersey", "Tennessee", "Oklahoma", "Alberta", "Louisiana", "Minnesota"]
    for row in state_df.itertuples():
        if row._3 in highlight_states:  # State/Province
            offset_y = 0.09 if row.Avg_Lead_Time >= lead_med else -0.10
            axes[0].text(
                row.Shipments, row.Avg_Lead_Time + offset_y, row.State_Code,
                fontsize=7.8, fontweight="bold", color="#0F172A", ha="center", va="center", zorder=4
            )

    axes[0].set_xscale("log")
    axes[0].set_title("Geographic Bottleneck Quadrant Matrix\n(Bubble Size = Total Sales Revenue)", pad=12)
    axes[0].set_xlabel("Shipment Volume (Log Scale)")
    axes[0].set_ylabel("Average Lead Time (Days)")
    lg = axes[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=7.6, framealpha=0.95, markerscale=0.55)
    axes[0].text(1200, 6.2, "CRITICAL PRIORITY\nHigh Volume + Slow", fontsize=8.4, color="#9F1239", fontweight="bold", ha="center")

    # Right: Top 12 Critical Bottleneck States by Shipment Volume (impact = Volume × Delay)
    crit = (
        state_df[state_df["Bottleneck_Segment"] == "Critical Bottleneck (High Vol, Slow)"]
        .assign(Excess_Days=lambda d: d["Shipments"] * (d["Avg_Lead_Time"] - df["Lead_Time_Days"].mean()))
        .sort_values("Excess_Days", ascending=False)
        .head(12)
    )
    y = np.arange(len(crit))
    bars = axes[1].barh(y, crit["Avg_Lead_Time"], color="#BE123C", alpha=0.84, height=0.64, label="Actual Avg Lead Time")
    axes[1].axvline(df["Lead_Time_Days"].mean(), color="#0F172A", linestyle="--", lw=1.2, label=f"Network Mean ({df['Lead_Time_Days'].mean():.2f} d)")
    for i, row in enumerate(crit.itertuples()):
        axes[1].text(row.Avg_Lead_Time + 0.05, i, f"{row.Avg_Lead_Time:.2f} d  |  n={row.Shipments:,}  |  +{row.Excess_Days:.0f} d*",
                     va="center", fontsize=8.0, color="#1E293B", fontweight="bold")
    axes[1].set_yticks(y)
    axes[1].set_yticklabels(crit["State/Province"], fontsize=9.2)
    axes[1].invert_yaxis()
    axes[1].set_xlim(0, 6.65)
    axes[1].set_xlabel("Average Shipping Lead Time (Days)")
    axes[1].set_title("Highest-Impact Bottleneck States\n(Ranked by Excess Shipment-Days Above Mean)", pad=12)
    axes[1].legend(loc="upper center", bbox_to_anchor=(0.48, -0.13), ncol=2, fontsize=8.1)

    fig.suptitle("Geographic Bottleneck Analysis: Where Delays Affect the Most Orders", fontsize=15, fontweight="bold", y=1.01, color="#0F172A")
    add_footer(fig, "*Excess Shipment-Days = Volume × (State Avg Lead Time − Network Mean 3.96 d). Dashed dividers mark median state volume (n = 66) and median lead time (4.00 d).")
    plt.tight_layout(rect=[0, 0.06, 1, 0.96])
    fig.savefig(OUTPUT_DIR / "04_us_geographic_bottlenecks.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def chart_05_simpsons_paradox(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.6))

    # Left: Factory raw mean lead time vs Standard-Class-only mean (exposes confounding!)
    fact_summary = (
        df.groupby("Factory")
        .agg(
            n=("Row ID", "count"),
            raw_mean=("Lead_Time_Days", "mean"),
            raw_se=("Lead_Time_Days", lambda s: s.std() / np.sqrt(len(s))),
            std_share=("Ship_Mode_Tier", lambda s: (s == "Standard").mean() * 100.0),
            adj_mean=("Lead_Time_Residual", "mean"),
            adj_se=("Lead_Time_Residual", lambda s: s.std() / np.sqrt(len(s))),
        )
        .sort_values("raw_mean")
        .reset_index()
    )
    y = np.arange(len(fact_summary))
    axes[0].barh(y, fact_summary["raw_mean"], color="#D97706", alpha=0.85, height=0.55, edgecolor="white")
    axes[0].errorbar(fact_summary["raw_mean"], y, xerr=1.96 * fact_summary["raw_se"], fmt="none", ecolor="#0F172A", capsize=4, lw=1.2, label="95% CI")
    axes[0].axvline(df["Lead_Time_Days"].mean(), color="#0F172A", linestyle="--", lw=1.1, label="Network Mean (3.96 d)")
    for i, r in fact_summary.iterrows():
        x_end = r["raw_mean"] + 1.96 * r["raw_se"]
        axes[0].text(x_end + 0.05, i, f"{r['raw_mean']:.2f} d  (Std {r['std_share']:.0f}%, n={int(r['n']):,})",
                     va="center", fontsize=8.0, color="#1E293B", fontweight="bold")
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(fact_summary["Factory"], fontsize=9.8)
    axes[0].invert_yaxis()
    axes[0].set_xlim(2.5, 6.25)
    axes[0].set_xlabel("Unadjusted Average Lead Time (Days)")
    axes[0].set_title("Raw Factory Averages Look Different\n(Unadjusted ANOVA p = 0.011 — Confounded!)", pad=12)
    axes[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2, fontsize=8.2)

    # Right: Ship-Mode-Adjusted Lead Time Residual (95% CI crosses zero for every factory!)
    colors_adj = ["#0F766E" if v < 0 else "#BE123C" for v in fact_summary["adj_mean"]]
    axes[1].barh(y, fact_summary["adj_mean"], color=colors_adj, alpha=0.82, height=0.55, edgecolor="white")
    axes[1].errorbar(fact_summary["adj_mean"], y, xerr=1.96 * fact_summary["adj_se"], fmt="none", ecolor="#0F172A", capsize=4, lw=1.2, label="95% CI")
    axes[1].axvline(0, color="#0F172A", linestyle="-", lw=1.2)
    for i, r in fact_summary.iterrows():
        x_txt = r["adj_mean"] + (0.02 if r["adj_mean"] >= 0 else -0.02)
        ha = "left" if r["adj_mean"] >= 0 else "right"
        axes[1].text(x_txt, i - 0.35, f"{r['adj_mean']:+.3f} d", va="center", ha=ha, fontsize=8.2, color="#1E293B", fontweight="bold")
    axes[1].set_yticks(y)
    axes[1].set_yticklabels(fact_summary["Factory"], fontsize=9.8)
    axes[1].invert_yaxis()
    axes[1].set_xlim(-0.56, 0.56)
    axes[1].set_xlabel("Ship-Mode-Adjusted Lead Time Residual (Days vs. Mode Mean)")
    axes[1].set_title("After Controlling for Ship Mode, Gap Vanishes\n(Standard-Class-Only ANOVA F = 1.03, p = 0.390)", pad=12)
    axes[1].legend(loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=1, fontsize=8.2)
    axes[1].text(
        -0.53, 2.55,
        "Every 95% CI crosses 0!\nSugar Shack looks slow\nonly because 69.7% of its\n33 orders used Standard.",
        fontsize=7.9, color="#064E3B", fontweight="bold", va="center",
        bbox=dict(boxstyle="round,pad=0.35", fc="#ECFDF5", ec="#6EE7B7", lw=0.8),
    )

    fig.suptitle("Avoiding Simpson's Paradox: Factory Performance Before vs. After Ship-Mode Adjustment", fontsize=14.5, fontweight="bold", y=1.01, color="#0F172A")
    add_footer(fig, "Error bars show 95% confidence intervals of the mean. Residual = Lead Time − Ship Mode Mean (0 = exactly on par with mode benchmark).")
    plt.tight_layout(rect=[0, 0.06, 1, 0.96])
    fig.savefig(OUTPUT_DIR / "05_simpsons_paradox_factory.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def chart_06_distance_and_splits(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.4))

    # Left: Distance bin vs mean lead time (overall & Standard Class only)
    bins = [0, 500, 1000, 1500, 2000, 3500]
    labels = ["0–500\nmi", "500–1,000\nmi", "1,000–1,500\nmi", "1,500–2,000\nmi", "2,000+\nmi"]
    d_all = df.assign(dist_bin=pd.cut(df["Distance_Miles"], bins=bins, labels=labels))
    d_std = d_all[d_all["Ship Mode"] == "Standard Class"]

    g_all = d_all.groupby("dist_bin", observed=True)["Lead_Time_Days"].agg(["mean", "sem", "count"])
    g_std = d_std.groupby("dist_bin", observed=True)["Lead_Time_Days"].agg(["mean", "sem", "count"])

    x = np.arange(len(labels))
    axes[0].errorbar(x - 0.08, g_all["mean"], yerr=1.96 * g_all["sem"], fmt="o-", color="#2563EB", lw=2.2, markersize=7, capsize=4, label="All Ship Modes")
    axes[0].errorbar(x + 0.08, g_std["mean"], yerr=1.96 * g_std["sem"], fmt="s-", color="#BE123C", lw=2.2, markersize=7, capsize=4, label="Standard Class Only")
    r_val, p_val = stats.pearsonr(df["Distance_Miles"], df["Lead_Time_Days"])
    r_std, p_std = stats.pearsonr(d_std["Distance_Miles"], d_std["Lead_Time_Days"])
    axes[0].text(
        0.04, 0.14,
        f"Pearson correlation:\n• All modes: r = {r_val:+.3f} (p = {p_val:.3f})\n• Standard only: r = {r_std:+.3f} (p = {p_std:.3f})\n→ Distance barely affects lead time!",
        transform=axes[0].transAxes, fontsize=8.4, color="#1E293B",
        bbox=dict(boxstyle="round,pad=0.35", fc="#F8FAFC", ec="#CBD5E1", lw=0.8),
    )
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels, fontsize=9)
    axes[0].set_ylim(3.0, 5.6)
    axes[0].set_ylabel("Mean Lead Time ± 95% CI (Days)")
    axes[0].set_xlabel("Great-Circle Distance (Factory → State Centroid)")
    axes[0].set_title("Does Physical Distance Drive Delays?\n(Nearly Flat Curve Across 3,000 Miles)", pad=12)
    axes[0].legend(loc="center right", fontsize=8.5)

    # Right: Multi-factory split-order breakdown
    order_grp = df.groupby("Base_Order_ID")["Factory"].nunique()
    vc = order_grp.value_counts().sort_index()
    bars = axes[1].bar(
        [f"{k} Factor{'y' if k == 1 else 'ies'}" for k in vc.index],
        vc.values,
        color=["#0F766E", "#D97706", "#BE123C", "#7F1D1D"][:len(vc)],
        width=0.58, edgecolor="white", alpha=0.88
    )
    total_ord = len(order_grp)
    for bar in bars:
        h = bar.get_height()
        pct = h / total_ord * 100.0
        axes[1].text(bar.get_x() + bar.get_width() / 2, h + 75, f"{h:,}\n({pct:.1f}%)", ha="center", va="bottom", fontsize=9, fontweight="bold", color="#0F172A")
    axes[1].set_ylim(0, vc.max() * 1.18)
    axes[1].set_ylabel("Number of Customer Orders (Base Order IDs)")
    axes[1].set_title(f"Hidden Logistics Cost: Multi-Factory Split Orders\n({(order_grp > 1).sum():,} of {total_ord:,} Orders Ship from 2+ Factories)", pad=12)
    axes[1].annotate(
        "Consolidation opportunity:\n1 in 3 customer orders (33.6%)\ntriggers multiple separate\nplant-to-door shipments!",
        xy=(1, vc.iloc[1]), xytext=(1.35, 2500),
        fontsize=8.3, color="#78350F", fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.35", fc="#FFFBEB", ec="#FCD34D", lw=0.8),
        arrowprops=dict(arrowstyle="->", color="#D97706", lw=1.0),
    )

    fig.suptitle("Structural Network Insights: Distance Insensitivity & Multi-Factory Split Orders", fontsize=14.5, fontweight="bold", y=1.01, color="#0F172A")
    add_footer(fig, "Haversine distances computed from provided factory lat/lon to state/province centroids. Multi-factory counts group line items by Base Order ID (e.g., US-2021-112326).")
    plt.tight_layout(rect=[0, 0.03, 1, 0.96])
    fig.savefig(OUTPUT_DIR / "06_distance_vs_lead_time.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def chart_07_temporal(df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.2), gridspec_kw={"width_ratios": [1.35, 0.85]})

    # Left: Monthly shipment volume + 5-day delay rate (2021-2024)
    monthly = (
        df.groupby("Order_YearMonth")
        .agg(shipments=("Row ID", "count"), delay_pct=("Delayed_5d", lambda s: s.mean() * 100.0), avg_lead=("Lead_Time_Days", "mean"))
        .reset_index()
    )
    x = np.arange(len(monthly))
    axes[0].bar(x, monthly["shipments"], color="#CBD5E1", width=0.72, label="Monthly Shipments", zorder=2)
    axes[0].set_ylabel("Shipments per Month", color="#475569")
    tick_idx = np.arange(0, len(monthly), 4)
    axes[0].set_xticks(tick_idx)
    axes[0].set_xticklabels(monthly["Order_YearMonth"].iloc[tick_idx], rotation=30, ha="right", fontsize=8.8)

    ax2 = axes[0].twinx()
    ax2.plot(x, monthly["avg_lead"], color="#BE123C", lw=2.0, marker="o", markersize=3.5, label="Avg Lead Time (Days)", zorder=4)
    ax2.axhline(df["Lead_Time_Days"].mean(), color="#BE123C", linestyle=":", lw=1.0, alpha=0.6)
    ax2.set_ylabel("Average Lead Time (Days)", color="#BE123C")
    ax2.set_ylim(2.8, 5.1)
    ax2.spines["top"].set_visible(False)

    h1, l1 = axes[0].get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    axes[0].legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8.5)
    axes[0].set_title("Monthly Order Volume & Average Lead Time (2021–2024)\n(Sharp Q4 Peak in Volume; Stable Transit Time)", pad=12)

    # Right: Seasonality profile (averaged across 4 years by month)
    season = (
        df.groupby("Order_Month")
        .agg(shipments=("Row ID", "count"), avg_lead=("Lead_Time_Days", "mean"), std_share=("Ship_Mode_Tier", lambda s: (s == "Standard").mean() * 100.0))
        .reset_index()
    )
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    bar_colors = ["#BE123C" if m in [9, 10, 11, 12] else "#0F766E" for m in season["Order_Month"]]
    axes[1].bar(month_names, season["shipments"], color=bar_colors, alpha=0.85, edgecolor="white")
    axes[1].set_title("Seasonal Demand Concentration\n(Sep–Dec = 47.4% of Annual Volume)", pad=12)
    axes[1].set_ylabel("Cumulative Shipments (2021–2024)")
    axes[1].tick_params(axis="x", rotation=30)
    sep_dec_share = df[df["Order_Month"].isin([9, 10, 11, 12])].shape[0] / len(df) * 100.0
    axes[1].set_title(f"Seasonal Demand Concentration\n(Sep–Dec = {sep_dec_share:.1f}% of Total Volume)", pad=12)
    p_peak = mpatches.Patch(color="#BE123C", alpha=0.85, label="Peak Season (Sep–Dec)")
    p_norm = mpatches.Patch(color="#0F766E", alpha=0.85, label="Regular Season (Jan–Aug)")
    axes[1].legend(handles=[p_peak, p_norm], loc="upper left", fontsize=8.2)

    fig.suptitle("Temporal Trends & Seasonality: Strong Q4 Demand Surge Without Transit Degradation", fontsize=14.5, fontweight="bold", y=1.01, color="#0F172A")
    add_footer(fig, "Timeline uses reconstructed true Order Dates (2021–2024). Annual volume grew from 2,051 shipments (2021) to 3,379 shipments (2024), +64.7%.")
    plt.tight_layout(rect=[0, 0.03, 1, 0.96])
    fig.savefig(OUTPUT_DIR / "07_temporal_seasonality.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def chart_08_variance_decomposition(summary: dict) -> None:
    factors = summary["ols_variance_decomp"]["factors"]
    label_map = {
        "C(Ship_Mode)": "Ship Mode\n(Service Tier)",
        "Residual": "Unexplained Variance\n(Carrier/Handling/Queue)",
        "C(State)": "Destination\nState / Province",
        "C(Order_Month_Cat)": "Order Month\n(Seasonality)",
        "C(Order_DayOfWeek)": "Day of Week",
        "C(Factory)": "Origin Factory",
        "Distance_Miles": "Physical Distance\n(Miles)",
    }
    rows = []
    for k, v in factors.items():
        if k in label_map:
            rows.append((label_map[k], v["pct_total_variance"], v["p_value"]))
    rows.sort(key=lambda r: r[1], reverse=True)

    fig, ax = plt.subplots(figsize=(11.5, 5.2))
    labels = [r[0] for r in rows]
    vals = [r[1] for r in rows]
    colors = [
        "#0F766E" if "Ship Mode" in l
        else "#94A3B8" if "Unexplained" in l
        else "#2563EB" if "State" in l
        else "#D97706"
        for l in labels
    ]
    y = np.arange(len(labels))
    bars = ax.barh(y, vals, color=colors, height=0.62, edgecolor="white", alpha=0.9)
    for bar, (_, v, p) in zip(bars, rows):
        sig = ""
        if p is not None:
            sig = " (p < 0.001)" if p < 0.001 else f" (p = {p:.3f})"
        ax.text(v + 0.8, bar.get_y() + bar.get_height() / 2, f"{v:.2f}%{sig}", va="center", fontsize=9.2, fontweight="bold", color="#0F172A")

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.8)
    ax.invert_yaxis()
    ax.set_xlim(0, 82)
    ax.set_xlabel("Share of Total Lead-Time Variance Explained (Type-II Partial SS / Total SS, %)")
    ax.set_title(
        f"What Actually Drives Shipping Lead Time?\nMultivariate OLS Variance Decomposition (Model R² = {summary['ols_variance_decomp']['r_squared']:.3f})",
        pad=12, fontsize=13.5
    )
    add_footer(fig, "Type-II ANOVA decomposition controls simultaneously for all predictors (n = 10,194). Residual reflects unmeasured fulfillment queue & carrier variance.")
    plt.tight_layout(rect=[0, 0.04, 1, 0.96])
    fig.savefig(OUTPUT_DIR / "08_variance_decomposition.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    setup_style()
    df = pd.read_csv(DATA_DIR / "nassau_candy_cleaned.csv", parse_dates=["Order_Date", "Ship_Date"])
    route_region = pd.read_csv(DATA_DIR / "route_region_metrics.csv")
    route_state = pd.read_csv(DATA_DIR / "route_state_metrics.csv")
    state_df = pd.read_csv(DATA_DIR / "state_metrics.csv")

    summary = compute_summary_stats(df, route_region, route_state, state_df)

    # Re-attach Order_ID_Year for chart_01
    df["Order_ID_Year"] = df["Order_Year"]
    chart_01_date_audit(df)
    chart_02_ship_mode(df)
    chart_03_route_benchmark(route_state)
    chart_04_bottleneck_matrix(state_df, df)
    chart_05_simpsons_paradox(df)
    chart_06_distance_and_splits(df)
    chart_07_temporal(df)
    chart_08_variance_decomposition(summary)

    print("=== ANALYSIS & CHARTS COMPLETE ===")
    print(f"OLS R²: {summary['ols_variance_decomp']['r_squared']} | Adj R²: {summary['ols_variance_decomp']['adj_r_squared']}")
    print("Variance shares (%):")
    for k, v in summary["ols_variance_decomp"]["factors"].items():
        print(f"  {k:22s}: {v['pct_total_variance']:6.3f}%  (p={v['p_value']})")
    print(f"Reliable routes (n>=30): {summary['reliable_routes_count']}")
    print(f"Critical bottleneck states: {len(summary['critical_bottleneck_states'])}")
    print(f"Multi-factory orders: {summary['split_orders']['multi_factory_orders']:,} ({summary['split_orders']['multi_factory_pct']}%)")
    print(f"Saved 8 charts and summary_stats.json to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
