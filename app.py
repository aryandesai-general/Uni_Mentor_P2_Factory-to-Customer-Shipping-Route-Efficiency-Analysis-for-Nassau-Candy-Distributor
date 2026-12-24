"""
Nassau Candy Distributor — Logistics BI Dashboard
Theme: Deep Graphite Pine + Mint (#10B981) + Amber (#F59E0B) + Cyan (#22D3EE) + Coral (#F43F5E)
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


st.set_page_config(
    page_title="Nassau Candy | Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

MODE_ORDER = ["Same Day", "First Class", "Second Class", "Standard Class"]
MODE_COLORS = {
    "Same Day": "#10B981",       # Mint
    "First Class": "#22D3EE",    # Cyan
    "Second Class": "#F59E0B",   # Amber
    "Standard Class": "#F43F5E", # Coral
}
QUAD_COLORS = {
    "Critical": "#F43F5E",
    "Top Hub": "#10B981",
    "Watch": "#F59E0B",
    "Low-Vol OK": "#22D3EE",
}

st.markdown(
    """
    <style>
    .stApp { background-color: #0E1416; color: #EDF2F4; }
    section[data-testid="stSidebar"] {
        background-color: #131B1E;
        border-right: 1px solid #243238;
    }
    .block-container {
        padding-top: 3.15rem;
        padding-bottom: 1.8rem;
        max-width: 100%;
    }
    .topbar {
        display: flex;
        flex-direction: column;
        align-items: center;
        text-align: center;
        background: #161F23;
        border: 1px solid #243238;
        border-radius: 10px;
        padding: 0.9rem 1.25rem 0.75rem 1.25rem;
        margin-bottom: 0.85rem;
        gap: 0.45rem;
    }
    .tb-title { font-size: 1.45rem; font-weight: 700; color: #F8FAFC; margin: 0; text-align: center; }
    .tb-sub { font-size: 0.86rem; color: #9BB0B8; margin: 0.15rem auto 0 auto; max-width: 680px; text-align: center; }
    .metric-tile {
        background: #161F23;
        border: 1px solid #243238;
        border-left: 3px solid #10B981;
        border-radius: 10px;
        padding: 0.75rem 0.95rem;
        height: 100%;
    }
    .metric-tile.cyan  { border-left-color: #22D3EE; }
    .metric-tile.amber { border-left-color: #F59E0B; }
    .metric-tile.coral { border-left-color: #F43F5E; }
    .mt-lbl { font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.06em; color: #8BA0A9; font-weight: 600; }
    .mt-val { font-size: 1.55rem; font-weight: 700; color: #F8FAFC; margin: 0.12rem 0; line-height: 1.15; }
    .mt-badge {
        display: inline-block;
        font-size: 0.72rem;
        font-weight: 600;
        color: #34D399;
    }
    .mt-badge.amber { color: #FBBF24; }
    .mt-badge.coral { color: #FB7185; }
    .mt-badge.cyan  { color: #67E8F9; }
    .panel-title {
        font-size: 0.86rem;
        font-weight: 700;
        color: #EDF2F4;
        letter-spacing: 0.02em;
        margin: 0.15rem 0 0.2rem 0;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background: #161F23;
        padding: 5px;
        border-radius: 10px;
        border: 1px solid #243238;
        margin-bottom: 0.75rem;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 0.42rem 0.95rem;
        border-radius: 7px;
        color: #8BA0A9;
        font-weight: 600;
        font-size: 0.86rem;
    }
    .stTabs [aria-selected="true"] {
        background: #1F2E33;
        color: #10B981;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def load_data():
    df = pd.read_csv(DATA_DIR / "nassau_candy_cleaned.csv", parse_dates=["Order_Date", "Ship_Date"])
    factories = pd.read_csv(DATA_DIR / "factories.csv")
    return df, factories


def score_0_100(s: pd.Series) -> pd.Series:
    if len(s) == 0:
        return pd.Series(dtype=float)
    span = s.max() - s.min()
    return pd.Series(100.0, index=s.index) if (span == 0 or pd.isna(span)) else 100.0 * (s.max() - s) / span


def tile(label: str, value: str, badge: str, variant: str = "") -> str:
    return (
        f'<div class="metric-tile {variant}">'
        f'<div class="mt-lbl">{label}</div>'
        f'<div class="mt-val">{value}</div>'
        f'<span class="mt-badge {variant}">{badge}</span>'
        f"</div>"
    )


def style_fig(fig: go.Figure, height: int = 290) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        height=height,
        paper_bgcolor="#161F23",
        plot_bgcolor="#161F23",
        font=dict(color="#CBD5D9", size=11.5),
        margin=dict(l=14, r=18, t=30, b=22),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10.5, color="#CBD5D9")),
    )
    fig.update_xaxes(gridcolor="#243238", zerolinecolor="#2E3F47")
    fig.update_yaxes(gridcolor="#243238", zerolinecolor="#2E3F47")
    return fig


try:
    df_all, factories_df = load_data()
except FileNotFoundError:
    st.error("Cleaned data not found in data/. Run `python3 src/data_pipeline.py` first.")
    st.stop()


# --- Persistent Slim Control Sidebar ---
st.sidebar.markdown("### Dashboard Filters")
scope = st.sidebar.radio("Region Scope", ["United States", "US + Canada"], horizontal=True, index=0)
base_df = df_all[df_all["Country/Region"] == "United States"].copy() if scope == "United States" else df_all.copy()

min_d, max_d = base_df["Order_Date"].min().date(), base_df["Order_Date"].max().date()
date_range = st.sidebar.date_input("Date Range", value=(min_d, max_d), min_value=min_d, max_value=max_d)
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
else:
    start_date, end_date = pd.to_datetime(min_d), pd.to_datetime(max_d)

regions = sorted(base_df["Region"].unique().tolist())
sel_regions = st.sidebar.multiselect("Region", regions, default=regions)
states = sorted(base_df.loc[base_df["Region"].isin(sel_regions), "State/Province"].unique().tolist())
sel_states = st.sidebar.multiselect("State", states, default=[], placeholder="All states")
sel_modes = st.sidebar.multiselect("Ship Mode", MODE_ORDER, default=MODE_ORDER)
factories = sorted(base_df["Factory"].unique().tolist())
sel_factories = st.sidebar.multiselect("Factory", factories, default=factories)
delay_limit = st.sidebar.slider("Delay Threshold (days)", 1, 10, 5)
min_vol = st.sidebar.slider("Min Route Orders", 1, 100, 30, step=5)

df = base_df[
    (base_df["Order_Date"] >= start_date)
    & (base_df["Order_Date"] <= end_date)
    & (base_df["Region"].isin(sel_regions))
    & (base_df["Ship Mode"].isin(sel_modes))
    & (base_df["Factory"].isin(sel_factories))
].copy()
if sel_states:
    df = df[df["State/Province"].isin(sel_states)].copy()

st.sidebar.markdown("---")
st.sidebar.caption(f"Active rows: **{len(df):,} / {len(df_all):,}**")

if df.empty:
    st.warning("No matching shipments. Adjust sidebar filters.")
    st.stop()


# --- KPIs ---
total_ship = len(df)
base_ord = df["Base_Order_ID"].nunique()
avg_d = df["Lead_Time_Days"].mean()
late_n = int((df["Lead_Time_Days"] > delay_limit).sum())
late_pct = late_n / total_ship * 100.0
on_time_pct = 100.0 - late_pct
sales = df["Sales"].sum()
split_pct = df.groupby("Base_Order_ID")["Factory"].nunique().gt(1).mean() * 100.0

# --- Compact Top Bar ---
st.markdown(
    '<div class="topbar">'
    '<div class="tb-title">Nassau Candy Delivery &amp; Route Overview</div>'
    '<div class="tb-sub">See how fast orders leave each factory, spot where delays build up, and compare shipping options at a glance.</div>'
    '</div>',
    unsafe_allow_html=True,
)

# --- 5 Compact Metric Tiles ---
c1, c2, c3, c4, c5 = st.columns(5)
c1.markdown(tile("Shipments", f"{total_ship:,}", f"{base_ord:,} unique orders", "cyan"), unsafe_allow_html=True)
c2.markdown(tile("Avg Lead Time", f"{avg_d:.2f} d", f"Range {int(df['Lead_Time_Days'].min())}–{int(df['Lead_Time_Days'].max())} d", "amber"), unsafe_allow_html=True)
c3.markdown(tile("On-Time Rate", f"{on_time_pct:.1f}%", f"▲ {total_ship - late_n:,} on time", ""), unsafe_allow_html=True)
c4.markdown(tile(f"Late (> {delay_limit}d)", f"{late_pct:.1f}%", f"▼ {late_n:,} delayed", "coral"), unsafe_allow_html=True)
c5.markdown(tile("Revenue", f"${sales:,.0f}", f"{split_pct:.1f}% split orders", "cyan"), unsafe_allow_html=True)

st.markdown("<div style='height:0.55rem'></div>", unsafe_allow_html=True)

# --- Route Aggregation ---
routes = (
    df.groupby(["Route_State", "Factory", "Region", "State/Province"], as_index=False)
    .agg(
        Orders=("Row ID", "count"),
        Avg_Days=("Lead_Time_Days", "mean"),
        Late_Pct=("Lead_Time_Days", lambda s: (s > delay_limit).mean() * 100.0),
        Sales=("Sales", "sum"),
    )
)
routes["Score"] = score_0_100(routes["Avg_Days"]).round(1)
rel = routes[routes["Orders"] >= min_vol].copy()


# --- 5 Dense Dashboard Tabs ---
t1, t2, t3, t4, t5 = st.tabs(["Executive", "Geo Map", "Simulator", "Orders & Routes", "Route Lab"])


# ======================= TAB 1: EXECUTIVE =======================
with t1:
    # Row 1: Gauge + Ship Mode (2 roomy charts per row)
    g1, g2 = st.columns(2)

    with g1:
        st.markdown(f'<div class="panel-title">On-Time SLA (≤ {delay_limit}d)</div>', unsafe_allow_html=True)
        fig_g = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=on_time_pct,
                number={"suffix": "%", "font": {"size": 42, "color": "#EDF2F4"}},
                gauge={
                    "axis": {"range": [0, 100], "tickcolor": "#64748B"},
                    "bar": {"color": "#10B981" if on_time_pct >= 80 else "#F59E0B"},
                    "bgcolor": "#1E2A2F",
                    "borderwidth": 0,
                    "steps": [
                        {"range": [0, 60], "color": "rgba(244,63,94,0.18)"},
                        {"range": [60, 80], "color": "rgba(245,158,11,0.18)"},
                        {"range": [80, 100], "color": "rgba(16,185,129,0.18)"},
                    ],
                },
            )
        )
        st.plotly_chart(style_fig(fig_g, 330).update_layout(margin=dict(l=32, r=36, t=28, b=18)), width="stretch")

    with g2:
        st.markdown('<div class="panel-title">Avg Days by Ship Mode</div>', unsafe_allow_html=True)
        md = df.groupby("Ship Mode", as_index=False).agg(Orders=("Row ID", "count"), Avg=("Lead_Time_Days", "mean"))
        fig_m = px.bar(
            md, x="Avg", y="Ship Mode", orientation="h", color="Ship Mode",
            category_orders={"Ship Mode": MODE_ORDER},
            color_discrete_map=MODE_COLORS,
            text=md.apply(lambda r: f"{r['Avg']:.2f}d ({int(r['Orders']):,})", axis=1),
        )
        fig_m.update_traces(textposition="outside", cliponaxis=False)
        fig_m.update_xaxes(range=[0, max(md["Avg"].max() * 1.4, 6.2)], title="Average Days")
        fig_m.update_yaxes(title="")
        fig_m.update_layout(showlegend=False)
        st.plotly_chart(style_fig(fig_m, 330), width="stretch")

    # Row 2: Monthly Trend + Factory Volume Share (2 per row)
    m1, m2 = st.columns([1.3, 1.0])
    with m1:
        st.markdown('<div class="panel-title">Monthly Volume & Lead-Time Trend</div>', unsafe_allow_html=True)
        mo = df.groupby("Order_YearMonth", as_index=False).agg(Orders=("Row ID", "count"), Avg=("Lead_Time_Days", "mean")).sort_values("Order_YearMonth")
        fig_tr = go.Figure()
        fig_tr.add_trace(go.Scatter(x=mo["Order_YearMonth"], y=mo["Orders"], fill="tozeroy", name="Orders", line=dict(color="#22D3EE", width=2.0), fillcolor="rgba(34,211,238,0.14)"))
        fig_tr.add_trace(go.Scatter(x=mo["Order_YearMonth"], y=mo["Avg"], yaxis="y2", name="Avg Days", line=dict(color="#F59E0B", width=2.2)))
        fig_tr.update_layout(yaxis=dict(title="Orders"), yaxis2=dict(title="Avg Days", overlaying="y", side="right", range=[0, 6], showgrid=False))
        st.plotly_chart(style_fig(fig_tr, 335), width="stretch")

    with m2:
        st.markdown('<div class="panel-title">Volume Share by Factory</div>', unsafe_allow_html=True)
        fd = df.groupby("Factory", as_index=False).agg(Orders=("Row ID", "count"))
        fig_d = px.pie(fd, values="Orders", names="Factory", hole=0.55, color_discrete_sequence=["#10B981", "#22D3EE", "#F59E0B", "#F43F5E", "#8BA0A9"])
        fig_d.update_traces(textposition="outside", textinfo="percent", textfont=dict(size=11))
        fig_d.update_layout(showlegend=True, legend=dict(orientation="h", y=-0.14, x=0.5, xanchor="center", font=dict(size=10.5)))
        st.plotly_chart(style_fig(fig_d, 335), width="stretch")

    # Row 3: Fastest Routes + Slowest Routes (2 per row)
    r1, r2 = st.columns(2)
    with r1:
        st.markdown(f'<div class="panel-title">Top 7 Fastest Routes (n ≥ {min_vol})</div>', unsafe_allow_html=True)
        top7 = (rel if len(rel) >= 2 else routes).sort_values("Avg_Days").head(7)
        fig_t = px.bar(top7, x="Avg_Days", y="Route_State", orientation="h", text=top7.apply(lambda r: f"{r['Avg_Days']:.2f}d ({int(r['Orders'])})", axis=1), color_discrete_sequence=["#10B981"])
        fig_t.update_traces(textposition="outside", cliponaxis=False)
        fig_t.update_xaxes(range=[0, max(top7["Avg_Days"].max() * 1.4, 5.2)], title="Avg Days")
        fig_t.update_yaxes(title="", autorange="reversed")
        st.plotly_chart(style_fig(fig_t, 340), width="stretch")

    with r2:
        st.markdown(f'<div class="panel-title">Top 7 Slowest Routes (n ≥ {min_vol})</div>', unsafe_allow_html=True)
        bot7 = (rel if len(rel) >= 2 else routes).sort_values("Avg_Days", ascending=False).head(7)
        fig_b = px.bar(bot7, x="Avg_Days", y="Route_State", orientation="h", text=bot7.apply(lambda r: f"{r['Avg_Days']:.2f}d ({int(r['Orders'])})", axis=1), color_discrete_sequence=["#F43F5E"])
        fig_b.update_traces(textposition="outside", cliponaxis=False)
        fig_b.update_xaxes(range=[0, max(bot7["Avg_Days"].max() * 1.4, 5.2)], title="Avg Days")
        fig_b.update_yaxes(title="", autorange="reversed")
        st.plotly_chart(style_fig(fig_b, 340), width="stretch")


# ======================= TAB 2: GEO MAP =======================
with t2:
    st_df = (
        df.groupby(["Country/Region", "Region", "State/Province", "State_Code", "Dest_Lat", "Dest_Lon"], as_index=False)
        .agg(
            Orders=("Row ID", "count"),
            Avg_Days=("Lead_Time_Days", "mean"),
            Late_N=("Lead_Time_Days", lambda s: int((s > delay_limit).sum())),
            Late_Pct=("Lead_Time_Days", lambda s: (s > delay_limit).mean() * 100.0),
            Sales=("Sales", "sum"),
        )
    )
    vm, dm = st_df["Orders"].median(), st_df["Avg_Days"].median()
    st_df["Segment"] = np.select(
        [(st_df["Orders"] >= vm) & (st_df["Avg_Days"] >= dm), st_df["Orders"] >= vm, st_df["Avg_Days"] >= dm],
        ["Critical", "Top Hub", "Watch"], default="Low-Vol OK",
    )

    # Full-width US Map on top for maximum visibility
    opt1, opt2 = st.columns([2, 1])
    metric = opt1.selectbox("Metric", [("Avg_Days", "Avg Days", [[0, "#10B981"], [0.5, "#F59E0B"], [1, "#F43F5E"]]), ("Late_Pct", f"Late % (>{delay_limit}d)", "Reds")], format_func=lambda x: x[1], label_visibility="collapsed")
    arcs_on = opt2.toggle("Flow Lines", value=True)

    us_st = st_df[st_df["Country/Region"] == "United States"]
    if not us_st.empty:
        fmap = go.Figure()
        fmap.add_trace(
            go.Choropleth(
                locations=us_st["State_Code"], z=us_st[metric[0]], locationmode="USA-states", colorscale=metric[2],
                colorbar=dict(title=dict(text=metric[1], font=dict(color="#CBD5D9", size=11)), tickfont=dict(color="#CBD5D9", size=10), thickness=12),
                text=us_st.apply(lambda r: f"<b>{r['State/Province']}</b><br>Orders: {int(r['Orders']):,}<br>Avg: {r['Avg_Days']:.2f}d<br>Late: {r['Late_Pct']:.1f}%", axis=1),
                hoverinfo="text", marker_line_color="#0E1416", marker_line_width=0.9,
            )
        )
        if arcs_on:
            arcs = df[df["Country/Region"] == "United States"].groupby(["Factory", "Factory_Lat", "Factory_Lon", "State/Province", "Dest_Lat", "Dest_Lon"], as_index=False).agg(n=("Row ID", "count"), avg=("Lead_Time_Days", "mean")).sort_values("n", ascending=False).head(25)
            for r in arcs.itertuples():
                fmap.add_trace(go.Scattergeo(locationmode="USA-states", lon=[r.Factory_Lon, r.Dest_Lon], lat=[r.Factory_Lat, r.Dest_Lat], mode="lines", line=dict(width=max(1.0, min(4.0, r.n / 100.0)), color="#F43F5E" if r.avg >= dm else "#10B981"), opacity=0.45, hoverinfo="text", text=f"{r.Factory} → {r._4}: {r.n}", showlegend=False))
        af = factories_df[factories_df["Factory"].isin(sel_factories)]
        fmap.add_trace(go.Scattergeo(locationmode="USA-states", lon=af["Factory_Lon"], lat=af["Factory_Lat"], mode="markers+text", text=af["Factory"], textposition="top center", textfont=dict(size=10.5, color="#F8FAFC"), marker=dict(size=11, color="#F59E0B", symbol="diamond", line=dict(width=1.5, color="#0E1416")), name="Factory"))
        fmap.update_layout(geo=dict(scope="usa", projection_type="albers usa", showlakes=True, lakecolor="#0E1416", landcolor="#1E2A2F", bgcolor="rgba(0,0,0,0)"), height=470, margin=dict(l=0, r=0, t=8, b=0), paper_bgcolor="#161F23", font=dict(color="#CBD5D9"), legend=dict(font=dict(color="#CBD5D9")))
        st.plotly_chart(fmap, width="stretch")

    # 2 roomy charts side-by-side underneath
    mcol1, mcol2 = st.columns(2)
    with mcol1:
        st.markdown('<div class="panel-title">Volume vs. Lead-Time Quadrant</div>', unsafe_allow_html=True)
        fq = px.scatter(st_df, x="Orders", y="Avg_Days", size="Sales", color="Segment", color_discrete_map=QUAD_COLORS, hover_name="State/Province", log_x=True, size_max=30)
        fq.add_vline(x=vm, line_dash="dash", line_color="#475569")
        fq.add_hline(y=dm, line_dash="dash", line_color="#475569")
        st.plotly_chart(style_fig(fq, 360), width="stretch")

    with mcol2:
        st.markdown(f'<div class="panel-title">Top 8 Late States (>{delay_limit}d)</div>', unsafe_allow_html=True)
        lt = st_df.sort_values("Late_N", ascending=False).head(8)
        fl = px.bar(lt, x="Late_N", y="State/Province", orientation="h", text=lt.apply(lambda r: f"{int(r['Late_N'])} ({r['Late_Pct']:.0f}%)", axis=1), color_discrete_sequence=["#F43F5E"])
        fl.update_traces(textposition="outside", cliponaxis=False)
        fl.update_xaxes(range=[0, max(lt["Late_N"].max() * 1.38, 5)], title="Late Shipments")
        fl.update_yaxes(title="", autorange="reversed")
        st.plotly_chart(style_fig(fl, 360), width="stretch")


# ======================= TAB 3: SIMULATOR =======================
with t3:
    sc1, sc2 = st.columns(2)
    up_pct = sc1.slider("Upgrade Standard Class → First Class (%)", 0, 100, 30, step=5)
    save_hr = sc2.slider("Packing Time Saved (hours)", 0, 36, 12, step=6)

    rng = np.random.default_rng(42)
    sim = df["Lead_Time_Days"].astype(float).to_numpy().copy()
    std_idx = np.where((df["Ship Mode"] == "Standard Class").to_numpy())[0]
    n_up = int(len(std_idx) * up_pct / 100.0)
    if n_up > 0:
        pick = rng.choice(std_idx, size=n_up, replace=False)
        pool = df_all.loc[df_all["Ship Mode"] == "First Class", "Lead_Time_Days"].to_numpy()
        sim[pick] = rng.choice(pool, size=n_up, replace=True)
    sim = np.maximum(0.0, sim - save_hr / 24.0)

    new_avg, new_late = sim.mean(), int((sim > delay_limit).sum())
    new_ot = (sim <= delay_limit).mean() * 100.0

    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(tile("Projected Avg", f"{new_avg:.2f} d", f"{new_avg - avg_d:+.2f} d delta", ""), unsafe_allow_html=True)
    k2.markdown(tile("Projected On-Time", f"{new_ot:.1f}%", f"{new_ot - on_time_pct:+.1f}% delta", "cyan"), unsafe_allow_html=True)
    k3.markdown(tile("Late Avoided", f"{max(0, late_n - new_late):,}", f"{late_n:,} → {new_late:,}", "amber"), unsafe_allow_html=True)
    k4.markdown(tile("Upgraded Orders", f"{n_up:,}", f"{up_pct}% of Standard", "coral"), unsafe_allow_html=True)

    st.markdown("<div style='height:0.5rem'></div>", unsafe_allow_html=True)
    hdf = pd.DataFrame({"Days": np.concatenate([df["Lead_Time_Days"].to_numpy(), np.round(sim)]), "Scenario": ["Baseline"] * len(df) + ["Simulated"] * len(df)}).groupby(["Days", "Scenario"], as_index=False).size().rename(columns={"size": "Orders"})
    fs = px.bar(hdf, x="Days", y="Orders", color="Scenario", barmode="group", color_discrete_map={"Baseline": "#4B5E67", "Simulated": "#10B981"})
    fs.add_vline(x=delay_limit + 0.5, line_dash="dash", line_color="#F43F5E")
    fs.update_xaxes(dtick=1)
    st.plotly_chart(style_fig(fs, 360), width="stretch")


# ======================= TAB 4: ORDERS & ROUTES =======================
with t4:
    p1, p2 = st.columns([1.25, 1.0])
    with p1:
        st.markdown(f'<div class="panel-title">Route Performance Table (n ≥ {min_vol})</div>', unsafe_allow_html=True)
        rt = (rel if not rel.empty else routes)[["Route_State", "Region", "Orders", "Avg_Days", "Late_Pct", "Score", "Sales"]].sort_values("Avg_Days").reset_index(drop=True)
        rt.index = rt.index + 1
        st.dataframe(
            rt, width="stretch", height=290,
            column_config={
                "Route_State": "Route",
                "Orders": st.column_config.NumberColumn("Orders", format="%d"),
                "Avg_Days": st.column_config.NumberColumn("Avg (d)", format="%.2f"),
                "Late_Pct": st.column_config.NumberColumn(f">{delay_limit}d %", format="%.1f%%"),
                "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.0f"),
                "Sales": st.column_config.NumberColumn("Sales", format="$%,.0f"),
            },
        )
    with p2:
        st.markdown('<div class="panel-title">Multi-Factory Split Combinations</div>', unsafe_allow_html=True)
        cc = df.groupby("Base_Order_ID")["Factory"].apply(lambda s: " + ".join(sorted(s.unique()))).value_counts().head(7).reset_index()
        cc.columns = ["Plants", "Orders"]
        cc["Split"] = np.where(cc["Plants"].str.contains(r"\+"), "2+ Plants", "1 Plant")
        fc = px.bar(cc, x="Orders", y="Plants", orientation="h", color="Split", color_discrete_map={"1 Plant": "#22D3EE", "2+ Plants": "#F59E0B"}, text_auto=True)
        fc.update_traces(textposition="outside", cliponaxis=False)
        fc.update_xaxes(range=[0, cc["Orders"].max() * 1.28], title="")
        fc.update_yaxes(title="", autorange="reversed")
        st.plotly_chart(style_fig(fc, 290), width="stretch")

    st.markdown('<div class="panel-title">State Order Timeline</div>', unsafe_allow_html=True)
    tc1, tc2 = st.columns(2)
    pick_st = tc1.selectbox("State", sorted(df["State/Province"].unique().tolist()), label_visibility="collapsed")
    pick_srt = tc2.radio("Sort", ["Slowest 18", "Latest 18"], horizontal=True, label_visibility="collapsed")
    sd = df[df["State/Province"] == pick_st].copy()
    tl = (sd.sort_values(["Lead_Time_Days", "Order_Date"], ascending=[False, False]).head(18) if pick_srt.startswith("Slowest") else sd.sort_values("Order_Date", ascending=False).head(18)).copy()
    tl["End"] = np.where(tl["Ship_Date"] == tl["Order_Date"], tl["Ship_Date"] + pd.Timedelta(hours=10), tl["Ship_Date"])
    tl["Status"] = np.where(tl["Lead_Time_Days"] > delay_limit, "Late", "On Time")
    tl["Order"] = tl["Order ID"].str.slice(0, 14) + " · " + tl["Ship Mode"] + " (#" + tl["Row ID"].astype(str) + ")"
    ftl = px.timeline(tl, x_start="Order_Date", x_end="End", y="Order", color="Status", color_discrete_map={"Late": "#F43F5E", "On Time": "#10B981"}, hover_data={"Factory": True, "Product_Name_Clean": True, "Lead_Time_Days": True, "End": False})
    ftl.update_yaxes(autorange="reversed", title="")
    ftl.update_xaxes(title="")
    st.plotly_chart(style_fig(ftl, 320), width="stretch")


# ======================= TAB 5: ROUTE LAB (NEW!) =======================
with t5:
    # 1. Interactive Factory + State Head-to-Head Scorecard
    st.markdown('<div class="panel-title">Route Scorecard — Compare Any Factory &amp; State</div>', unsafe_allow_html=True)
    rl1, rl2 = st.columns(2)
    lab_fac = rl1.selectbox("Origin Factory", sorted(df["Factory"].unique().tolist()), key="lab_fac")
    lab_st = rl2.selectbox("Destination State", sorted(df["State/Province"].unique().tolist()), key="lab_st")

    pair_df = df[(df["Factory"] == lab_fac) & (df["State/Province"] == lab_st)]
    same_state_df = df[df["State/Province"] == lab_st]

    if pair_df.empty:
        st.info(f"No orders from {lab_fac} to {lab_st} under the current filters.")
    else:
        p_avg = pair_df["Lead_Time_Days"].mean()
        p_ot = (pair_df["Lead_Time_Days"] <= delay_limit).mean() * 100.0
        p_dist = pair_df["Distance_Miles"].mean()
        mode_means = pair_df.groupby("Ship Mode")["Lead_Time_Days"].mean()
        best_mode = mode_means.idxmin()
        best_mode_d = mode_means.min()

        sc1, sc2, sc3, sc4 = st.columns(4)
        sc1.markdown(tile("Avg Lead Time", f"{p_avg:.2f} d", f"{p_avg - avg_d:+.2f} d vs. network", "amber" if p_avg > avg_d else ""), unsafe_allow_html=True)
        sc2.markdown(tile("On-Time Rate", f"{p_ot:.1f}%", f"{len(pair_df):,} shipments", "" if p_ot >= 80 else "coral"), unsafe_allow_html=True)
        sc3.markdown(tile("Distance", f"{p_dist:,.0f} mi", "Factory → state center", "cyan"), unsafe_allow_html=True)
        sc4.markdown(tile("Fastest Mode", best_mode, f"{best_mode_d:.2f} d average", ""), unsafe_allow_html=True)

        st.markdown("<div style='height:0.35rem'></div>", unsafe_allow_html=True)
        alt = same_state_df.groupby("Factory", as_index=False).agg(Avg_Days=("Lead_Time_Days", "mean"), Orders=("Row ID", "count")).sort_values("Avg_Days")
        alt["Highlight"] = np.where(alt["Factory"] == lab_fac, "Selected", "Other Factory")
        fig_alt = px.bar(
            alt, x="Avg_Days", y="Factory", orientation="h", color="Highlight",
            color_discrete_map={"Selected": "#10B981", "Other Factory": "#334155"},
            text=alt.apply(lambda r: f"{r['Avg_Days']:.2f}d ({int(r['Orders'])})", axis=1),
            title=f"All Factories Shipping to {lab_st}",
        )
        fig_alt.update_traces(textposition="outside", cliponaxis=False)
        fig_alt.update_xaxes(range=[0, max(alt["Avg_Days"].max() * 1.35, 5)], title="")
        fig_alt.update_yaxes(title="", autorange="reversed")
        st.plotly_chart(style_fig(fig_alt, 230), width="stretch")

    # 2. Two Brand-New Heatmaps Side-by-Side
    hm1, hm2 = st.columns(2)
    with hm1:
        st.markdown('<div class="panel-title">Product Speed Heatmap (Avg Days by Mode)</div>', unsafe_allow_html=True)
        piv_p = df.pivot_table(index="Product_Name_Clean", columns="Ship Mode", values="Lead_Time_Days", aggfunc="mean")
        cols_keep = [m for m in MODE_ORDER if m in piv_p.columns]
        piv_p = piv_p[cols_keep]
        fig_hp = px.imshow(
            piv_p, text_auto=".1f", aspect="auto",
            color_continuous_scale=[[0, "#10B981"], [0.5, "#F59E0B"], [1, "#F43F5E"]],
        )
        fig_hp.update_xaxes(title="")
        fig_hp.update_yaxes(title="")
        fig_hp.update_layout(coloraxis_colorbar=dict(title=dict(text="Days", font=dict(color="#CBD5D9", size=10)), tickfont=dict(color="#CBD5D9", size=9), thickness=10))
        st.plotly_chart(style_fig(fig_hp, 460), width="stretch")

    with hm2:
        st.markdown('<div class="panel-title">Busyness Heatmap (Orders: Day × Month)</div>', unsafe_allow_html=True)
        dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        m_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        piv_cal = df.pivot_table(index="Order_DayOfWeek", columns="Order_Month", values="Row ID", aggfunc="count", fill_value=0)
        piv_cal = piv_cal.reindex([d for d in dow_order if d in piv_cal.index])
        piv_cal.columns = [m_names[m - 1] for m in piv_cal.columns]
        fig_hc = px.imshow(
            piv_cal, text_auto=True, aspect="auto",
            color_continuous_scale=[[0, "#162429"], [0.5, "#0D9488"], [1, "#F59E0B"]],
        )
        fig_hc.update_xaxes(title="")
        fig_hc.update_yaxes(title="")
        fig_hc.update_layout(coloraxis_colorbar=dict(title=dict(text="Orders", font=dict(color="#CBD5D9", size=10)), tickfont=dict(color="#CBD5D9", size=9), thickness=10))
        st.plotly_chart(style_fig(fig_hc, 460), width="stretch")
