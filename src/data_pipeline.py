"""
Data cleaning, forensic date reconstruction, and feature engineering pipeline
for the Nassau Candy Distributor shipping route efficiency project.

Usage:
    python3 src/data_pipeline.py
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"

RAW_CSV = DATA_DIR / "Nassau Candy Distributor.csv"

# Reference table 1: Factory coordinates (provided by stakeholder)
FACTORIES_DATA = [
    ("Lot's O' Nuts", 32.881893, -111.768036, "Casa Grande, AZ"),
    ("Wicked Choccy's", 32.076176, -81.088371, "Savannah, GA"),
    ("Sugar Shack", 48.119140, -96.181150, "Thief River Falls, MN"),
    ("Secret Factory", 41.446333, -90.565487, "Rock Island, IL"),
    ("The Other Factory", 35.117500, -89.971107, "Memphis, TN"),
]

# Reference table 2: Product -> Factory correlation (provided by stakeholder)
PRODUCT_FACTORY_DATA = [
    ("Chocolate", "Wonka Bar - Nutty Crunch Surprise", "Lot's O' Nuts"),
    ("Chocolate", "Wonka Bar - Fudge Mallows", "Lot's O' Nuts"),
    ("Chocolate", "Wonka Bar -Scrumdiddlyumptious", "Lot's O' Nuts"),
    ("Chocolate", "Wonka Bar - Milk Chocolate", "Wicked Choccy's"),
    ("Chocolate", "Wonka Bar - Triple Dazzle Caramel", "Wicked Choccy's"),
    ("Sugar", "Laffy Taffy", "Sugar Shack"),
    ("Sugar", "SweeTARTS", "Sugar Shack"),
    ("Sugar", "Nerds", "Sugar Shack"),
    ("Sugar", "Fun Dip", "Sugar Shack"),
    ("Other", "Fizzy Lifting Drinks", "Sugar Shack"),
    ("Sugar", "Everlasting Gobstopper", "Secret Factory"),
    ("Sugar", "Hair Toffee", "The Other Factory"),
    ("Other", "Lickable Wallpaper", "Secret Factory"),
    ("Other", "Wonka Gum", "Secret Factory"),
    ("Other", "Kazookles", "The Other Factory"),
]

# State/Province abbreviation & approximate geographic centroids for choropleth + haversine distance
STATE_META = {
    # United States (48 contiguous + DC)
    "Alabama": ("AL", 32.8067, -86.7911),
    "Arizona": ("AZ", 33.7298, -111.4312),
    "Arkansas": ("AR", 34.9697, -92.3731),
    "California": ("CA", 36.1162, -119.6816),
    "Colorado": ("CO", 39.0598, -105.3111),
    "Connecticut": ("CT", 41.5978, -72.7554),
    "Delaware": ("DE", 39.3185, -75.5071),
    "District of Columbia": ("DC", 38.9072, -77.0369),
    "Florida": ("FL", 27.7663, -81.6868),
    "Georgia": ("GA", 33.0406, -83.6431),
    "Idaho": ("ID", 44.2405, -114.4788),
    "Illinois": ("IL", 40.3495, -88.9861),
    "Indiana": ("IN", 39.8494, -86.2583),
    "Iowa": ("IA", 42.0115, -93.2105),
    "Kansas": ("KS", 38.5266, -96.7265),
    "Kentucky": ("KY", 37.6681, -84.6701),
    "Louisiana": ("LA", 31.1695, -91.8678),
    "Maine": ("ME", 44.6939, -69.3819),
    "Maryland": ("MD", 39.0639, -76.8021),
    "Massachusetts": ("MA", 42.2302, -71.5301),
    "Michigan": ("MI", 43.3266, -84.5361),
    "Minnesota": ("MN", 45.6945, -93.9002),
    "Mississippi": ("MS", 32.7416, -89.6787),
    "Missouri": ("MO", 38.4561, -92.2884),
    "Montana": ("MT", 46.9219, -110.4544),
    "Nebraska": ("NE", 41.1254, -98.2681),
    "Nevada": ("NV", 38.3135, -117.0554),
    "New Hampshire": ("NH", 43.4525, -71.5639),
    "New Jersey": ("NJ", 40.2989, -74.5210),
    "New Mexico": ("NM", 34.8405, -106.2485),
    "New York": ("NY", 42.1657, -74.9481),
    "North Carolina": ("NC", 35.6301, -79.8064),
    "North Dakota": ("ND", 47.5289, -99.7840),
    "Ohio": ("OH", 40.3888, -82.7649),
    "Oklahoma": ("OK", 35.5653, -96.9289),
    "Oregon": ("OR", 44.5720, -122.0709),
    "Pennsylvania": ("PA", 40.5908, -77.2098),
    "Rhode Island": ("RI", 41.6809, -71.5118),
    "South Carolina": ("SC", 33.8569, -80.9450),
    "South Dakota": ("SD", 44.2998, -99.4388),
    "Tennessee": ("TN", 35.7478, -86.6923),
    "Texas": ("TX", 31.0545, -97.5635),
    "Utah": ("UT", 40.1500, -111.8624),
    "Vermont": ("VT", 44.0459, -72.7107),
    "Virginia": ("VA", 37.7693, -78.1700),
    "Washington": ("WA", 47.4009, -121.4905),
    "West Virginia": ("WV", 38.4912, -80.9545),
    "Wisconsin": ("WI", 44.2685, -89.6165),
    "Wyoming": ("WY", 42.7559, -107.3025),
    # Canada (10 provinces)
    "Alberta": ("AB", 53.9333, -116.5765),
    "British Columbia": ("BC", 53.7267, -127.6476),
    "Manitoba": ("MB", 53.7609, -98.8139),
    "New Brunswick": ("NB", 46.5653, -66.4619),
    "Newfoundland and Labrador": ("NL", 53.1355, -57.6604),
    "Nova Scotia": ("NS", 44.6820, -63.7443),
    "Ontario": ("ON", 51.2538, -85.3232),
    "Prince Edward Island": ("PE", 46.5107, -63.4168),
    "Quebec": ("QC", 52.9399, -73.5491),
    "Saskatchewan": ("SK", 52.9399, -106.4509),
}

# Standard SLA benchmark days by Ship Mode (used for SLA adherence flags)
MODE_SLA_TARGET = {
    "Same Day": 0,
    "First Class": 2,
    "Second Class": 3,
    "Standard Class": 5,
}


def haversine_miles(lat1: np.ndarray, lon1: np.ndarray, lat2: np.ndarray, lon2: np.ndarray) -> np.ndarray:
    """Great-circle distance between pairs of latitude/longitude points in statute miles."""
    r = 3958.7613
    lat1_r, lon1_r = np.radians(lat1), np.radians(lon1)
    lat2_r, lon2_r = np.radians(lat2), np.radians(lon2)
    dlat = lat2_r - lat1_r
    dlon = lon2_r - lon1_r
    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1_r) * np.cos(lat2_r) * np.sin(dlon / 2.0) ** 2
    return r * 2.0 * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0)))


def replace_year_safe(dates: pd.Series, years: pd.Series) -> pd.Series:
    rebuilt = []
    for dt, yr in zip(dates, years):
        yr_int = int(yr)
        try:
            rebuilt.append(dt.replace(year=yr_int))
        except ValueError:
            rebuilt.append(dt.replace(year=yr_int, day=28))
    return pd.to_datetime(rebuilt)


def minmax_efficiency(series: pd.Series) -> pd.Series:
    """Inverted min-max scaling: fastest lead time = 100, slowest = 0."""
    span = series.max() - series.min()
    if span == 0 or pd.isna(span):
        return pd.Series(100.0, index=series.index)
    return 100.0 * (series.max() - series) / span


def build_pipeline(default_delay_threshold: int = 5) -> dict:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Save reference lookup CSVs cleanly inside data/
    factories_df = pd.DataFrame(
        FACTORIES_DATA, columns=["Factory", "Factory_Lat", "Factory_Lon", "Factory_City_Ref"]
    )
    prod_factory_df = pd.DataFrame(
        PRODUCT_FACTORY_DATA, columns=["Division_Ref", "Product Name", "Factory"]
    )
    factories_df.to_csv(DATA_DIR / "factories.csv", index=False)
    prod_factory_df.to_csv(DATA_DIR / "product_factory_mapping.csv", index=False)

    # Load raw data
    raw = pd.read_csv(RAW_CSV)
    raw_count = len(raw)
    audit: dict = {
        "raw_rows": int(raw_count),
        "raw_columns": int(raw.shape[1]),
        "missing_values_total": int(raw.isna().sum().sum()),
        "exact_duplicate_rows": int(raw.duplicated().sum()),
        "duplicate_row_ids": int(raw["Row ID"].duplicated().sum()),
    }

    df = raw.copy()

    # Standardize text & geographic fields (preserve exact Product Name key while stripping outer spaces)
    for col in ["Ship Mode", "Country/Region", "City", "State/Province", "Division", "Region", "Product Name", "Postal Code"]:
        df[col] = df[col].astype(str).str.strip()

    # Standardize display product name while keeping raw join key
    df["Product_Name_Clean"] = df["Product Name"].str.replace(
        "Wonka Bar -Scrumdiddlyumptious", "Wonka Bar - Scrumdiddlyumptious", regex=False
    )

    # Parse dates strictly as DD-MM-YYYY and log any parsing failures
    df["Order_Date_Raw"] = pd.to_datetime(df["Order Date"], format="%d-%m-%Y", errors="coerce")
    df["Ship_Date_Raw"] = pd.to_datetime(df["Ship Date"], format="%d-%m-%Y", errors="coerce")
    audit["invalid_order_dates"] = int(df["Order_Date_Raw"].isna().sum())
    audit["invalid_ship_dates"] = int(df["Ship_Date_Raw"].isna().sum())
    df = df.dropna(subset=["Order_Date_Raw", "Ship_Date_Raw"]).copy()

    # Compute raw (uncorrected) lead time to document the forensic anomaly
    df["Raw_Lead_Time_Days"] = (df["Ship_Date_Raw"] - df["Order_Date_Raw"]).dt.days
    audit["raw_lead_time_min"] = int(df["Raw_Lead_Time_Days"].min())
    audit["raw_lead_time_mean"] = round(float(df["Raw_Lead_Time_Days"].mean()), 2)
    audit["raw_lead_time_max"] = int(df["Raw_Lead_Time_Days"].max())

    # Forensic reconstruction of original dates:
    # 1) Order ID prefix (US-YYYY-... / CA-YYYY-...) preserves true order year (2021-2024).
    # 2) Raw Order Date years were compressed into 2024-2025 (2021-2022 -> 2024, 2023-2024 -> 2025).
    # 3) Raw Ship Date was shifted forward by exactly +2,000 days relative to true Ship Date.
    df["Order_ID_Year"] = df["Order ID"].str.slice(3, 7).astype(int)
    df["Base_Order_ID"] = df["Order ID"].str.slice(0, 14)
    df["Order_Date"] = replace_year_safe(df["Order_Date_Raw"], df["Order_ID_Year"])
    df["Ship_Date"] = df["Ship_Date_Raw"] - pd.Timedelta(days=2000)
    df["Lead_Time_Days"] = (df["Ship_Date"] - df["Order_Date"]).dt.days

    # Validation checks on reconstructed lead time
    invalid_lead = df["Lead_Time_Days"] < 0
    audit["negative_lead_times_after_fix"] = int(invalid_lead.sum())
    df = df.loc[~invalid_lead].copy()

    # Check Same Day proof metric
    sd_proof = df[df["Ship Mode"] == "Same Day"]["Lead_Time_Days"]
    audit["same_day_proof"] = {
        "total": int(len(sd_proof)),
        "exact_0_days": int((sd_proof == 0).sum()),
        "exact_1_day": int((sd_proof == 1).sum()),
        "other_days": int((~sd_proof.isin([0, 1])).sum()),
    }

    # Check exact date-shift consistency across all 4 cohort years
    audit["date_shift_by_order_year"] = {}
    for yr, grp in df.groupby("Order_ID_Year"):
        raw_yr_vals = sorted(grp["Order_Date_Raw"].dt.year.unique().tolist())
        audit["date_shift_by_order_year"][str(yr)] = {
            "count": int(len(grp)),
            "raw_order_years": raw_yr_vals,
            "raw_lead_min": int(grp["Raw_Lead_Time_Days"].min()),
            "raw_lead_max": int(grp["Raw_Lead_Time_Days"].max()),
            "true_lead_min": int(grp["Lead_Time_Days"].min()),
            "true_lead_max": int(grp["Lead_Time_Days"].max()),
            "true_lead_mean": round(float(grp["Lead_Time_Days"].mean()), 3),
        }

    # Join Product -> Factory and Factory coordinates
    df = df.merge(prod_factory_df, on="Product Name", how="left")
    df = df.merge(factories_df, on="Factory", how="left")
    audit["unmapped_factories"] = int(df["Factory"].isna().sum())

    # Audit Division discrepancies between raw CSV and stakeholder reference table
    div_mismatch = df["Division"] != df["Division_Ref"]
    audit["division_mismatches"] = {
        "count": int(div_mismatch.sum()),
        "details": (
            df.loc[div_mismatch, ["Product Name", "Division", "Division_Ref"]]
            .drop_duplicates()
            .to_dict(orient="records")
        ),
    }

    # Map State/Province abbreviations & centroids + compute Haversine distance
    df["State_Code"] = df["State/Province"].map(lambda s: STATE_META[s][0])
    df["Dest_Lat"] = df["State/Province"].map(lambda s: STATE_META[s][1])
    df["Dest_Lon"] = df["State/Province"].map(lambda s: STATE_META[s][2])
    df["Distance_Miles"] = haversine_miles(
        df["Factory_Lat"].to_numpy(),
        df["Factory_Lon"].to_numpy(),
        df["Dest_Lat"].to_numpy(),
        df["Dest_Lon"].to_numpy(),
    ).round(1)

    # Financial sanity check
    df["Margin_Pct"] = np.where(df["Sales"] > 0, (df["Gross Profit"] / df["Sales"]) * 100.0, np.nan)
    df["Unit_Price"] = np.where(df["Units"] > 0, df["Sales"] / df["Units"], np.nan)
    audit["max_accounting_discrepancy"] = float(
        (df["Sales"] - (df["Gross Profit"] + df["Cost"])).abs().max()
    )

    # Feature engineering: routes, ship-mode tiers, calendar features, residuals
    df["Route_Region"] = df["Factory"] + " → " + df["Region"]
    df["Route_State"] = df["Factory"] + " → " + df["State/Province"]
    df["Ship_Mode_Tier"] = np.where(df["Ship Mode"] == "Standard Class", "Standard", "Expedited")
    df["SLA_Target_Days"] = df["Ship Mode"].map(MODE_SLA_TARGET)
    df["SLA_Variance_Days"] = df["Lead_Time_Days"] - df["SLA_Target_Days"]
    df["Exceeded_Mode_SLA"] = (df["Lead_Time_Days"] > df["SLA_Target_Days"]).astype(int)
    df["Delayed_5d"] = (df["Lead_Time_Days"] > default_delay_threshold).astype(int)

    # Ship-mode-adjusted lead time residual (isolates route/state effect from ship-mode mix)
    mode_means = df.groupby("Ship Mode")["Lead_Time_Days"].transform("mean")
    df["Lead_Time_Residual"] = df["Lead_Time_Days"] - mode_means

    # Outlier flag (extreme tail relative to each Ship Mode: e.g., lead > 7 days or z-score > 3)
    df["Is_Extreme_Outlier"] = (df["Lead_Time_Days"] >= 8).astype(int)
    audit["extreme_outliers_ge_8d"] = int(df["Is_Extreme_Outlier"].sum())

    # Temporal features (from reconstructed true Order Date)
    df["Order_Year"] = df["Order_Date"].dt.year
    df["Order_Quarter"] = df["Order_Date"].dt.to_period("Q").astype(str)
    df["Order_Month"] = df["Order_Date"].dt.month
    df["Order_Month_Name"] = df["Order_Date"].dt.strftime("%b")
    df["Order_YearMonth"] = df["Order_Date"].dt.to_period("M").astype(str)
    df["Order_DayOfWeek"] = df["Order_Date"].dt.day_name()
    df["Is_Weekend_Order"] = df["Order_Date"].dt.dayofweek.isin([5, 6]).astype(int)

    # Multi-factory split-order intelligence (same Base_Order_ID shipping from >1 factory)
    order_factory_counts = df.groupby("Base_Order_ID")["Factory"].nunique().rename("Factories_In_Order")
    order_line_counts = df.groupby("Base_Order_ID")["Row ID"].count().rename("Lines_In_Order")
    df = df.merge(order_factory_counts, on="Base_Order_ID", how="left")
    df = df.merge(order_line_counts, on="Base_Order_ID", how="left")
    df["Is_Multi_Factory_Order"] = (df["Factories_In_Order"] > 1).astype(int)

    # Final column ordering
    ordered_cols = [
        "Row ID", "Order ID", "Base_Order_ID", "Customer ID",
        "Order Date", "Ship Date", "Order_Date", "Ship_Date",
        "Raw_Lead_Time_Days", "Lead_Time_Days", "Lead_Time_Residual",
        "SLA_Target_Days", "SLA_Variance_Days", "Exceeded_Mode_SLA", "Delayed_5d",
        "Is_Extreme_Outlier",
        "Ship Mode", "Ship_Mode_Tier",
        "Country/Region", "Region", "State/Province", "State_Code", "City", "Postal Code",
        "Dest_Lat", "Dest_Lon",
        "Division", "Division_Ref", "Product ID", "Product Name", "Product_Name_Clean",
        "Factory", "Factory_City_Ref", "Factory_Lat", "Factory_Lon",
        "Distance_Miles",
        "Route_Region", "Route_State",
        "Sales", "Units", "Gross Profit", "Cost", "Margin_Pct", "Unit_Price",
        "Factories_In_Order", "Lines_In_Order", "Is_Multi_Factory_Order",
        "Order_Year", "Order_Quarter", "Order_Month", "Order_Month_Name",
        "Order_YearMonth", "Order_DayOfWeek", "Is_Weekend_Order",
    ]
    df = df[ordered_cols].copy()

    # Record clean counts
    audit["clean_rows"] = int(len(df))
    audit["rows_removed"] = int(raw_count - len(df))
    audit["unique_base_orders"] = int(df["Base_Order_ID"].nunique())
    audit["unique_line_order_ids"] = int(df["Order ID"].nunique())
    audit["unique_customers"] = int(df["Customer ID"].nunique())
    audit["us_rows"] = int((df["Country/Region"] == "United States").sum())
    audit["canada_rows"] = int((df["Country/Region"] == "Canada").sum())
    audit["us_states"] = int(df.loc[df["Country/Region"] == "United States", "State/Province"].nunique())
    audit["canada_provinces"] = int(df.loc[df["Country/Region"] == "Canada", "State/Province"].nunique())
    audit["multi_factory_orders"] = int((order_factory_counts > 1).sum())
    audit["multi_factory_order_pct"] = round(float((order_factory_counts > 1).mean() * 100.0), 2)

    # Save cleaned dataset
    df.to_csv(DATA_DIR / "nassau_candy_cleaned.csv", index=False)

    # Aggregated tables
    route_region = (
        df.groupby(["Route_Region", "Factory", "Region"], as_index=False)
        .agg(
            Shipments=("Row ID", "count"),
            Unique_Orders=("Base_Order_ID", "nunique"),
            Avg_Lead_Time=("Lead_Time_Days", "mean"),
            Median_Lead_Time=("Lead_Time_Days", "median"),
            Std_Lead_Time=("Lead_Time_Days", "std"),
            IQR_Lead_Time=("Lead_Time_Days", lambda s: s.quantile(0.75) - s.quantile(0.25)),
            Min_Lead_Time=("Lead_Time_Days", "min"),
            Max_Lead_Time=("Lead_Time_Days", "max"),
            Avg_Residual=("Lead_Time_Residual", "mean"),
            Delay_Rate_5d_Pct=("Delayed_5d", lambda s: s.mean() * 100.0),
            Mode_SLA_Breach_Pct=("Exceeded_Mode_SLA", lambda s: s.mean() * 100.0),
            Standard_Share_Pct=("Ship_Mode_Tier", lambda s: (s == "Standard").mean() * 100.0),
            Avg_Distance_Miles=("Distance_Miles", "mean"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Gross Profit", "sum"),
            Total_Units=("Units", "sum"),
        )
    )
    route_region["Std_Lead_Time"] = route_region["Std_Lead_Time"].fillna(0.0)
    route_region["Efficiency_Score"] = minmax_efficiency(route_region["Avg_Lead_Time"]).round(2)
    route_region["Adjusted_Efficiency_Score"] = minmax_efficiency(route_region["Avg_Residual"]).round(2)
    route_region = route_region.sort_values(["Avg_Lead_Time", "Std_Lead_Time"]).reset_index(drop=True)
    route_region["Efficiency_Rank"] = route_region.index + 1
    route_region.to_csv(DATA_DIR / "route_region_metrics.csv", index=False)

    route_state = (
        df.groupby(
            ["Route_State", "Factory", "Country/Region", "Region", "State/Province", "State_Code"],
            as_index=False,
        )
        .agg(
            Shipments=("Row ID", "count"),
            Unique_Orders=("Base_Order_ID", "nunique"),
            Avg_Lead_Time=("Lead_Time_Days", "mean"),
            Median_Lead_Time=("Lead_Time_Days", "median"),
            Std_Lead_Time=("Lead_Time_Days", "std"),
            IQR_Lead_Time=("Lead_Time_Days", lambda s: s.quantile(0.75) - s.quantile(0.25)),
            Min_Lead_Time=("Lead_Time_Days", "min"),
            Max_Lead_Time=("Lead_Time_Days", "max"),
            Avg_Residual=("Lead_Time_Residual", "mean"),
            Delay_Rate_5d_Pct=("Delayed_5d", lambda s: s.mean() * 100.0),
            Mode_SLA_Breach_Pct=("Exceeded_Mode_SLA", lambda s: s.mean() * 100.0),
            Standard_Share_Pct=("Ship_Mode_Tier", lambda s: (s == "Standard").mean() * 100.0),
            Distance_Miles=("Distance_Miles", "mean"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Gross Profit", "sum"),
            Total_Units=("Units", "sum"),
        )
    )
    route_state["Std_Lead_Time"] = route_state["Std_Lead_Time"].fillna(0.0)
    route_state["Efficiency_Score"] = minmax_efficiency(route_state["Avg_Lead_Time"]).round(2)
    route_state["Adjusted_Efficiency_Score"] = minmax_efficiency(route_state["Avg_Residual"]).round(2)
    route_state = route_state.sort_values(["Avg_Lead_Time", "Std_Lead_Time"]).reset_index(drop=True)
    route_state["Efficiency_Rank_All"] = route_state.index + 1

    # Flag statistically reliable routes (n >= 30) for Top-10 / Bottom-10 leaderboard
    route_state["Is_Stat_Reliable"] = (route_state["Shipments"] >= 30).astype(int)
    route_state.to_csv(DATA_DIR / "route_state_metrics.csv", index=False)

    # State-level metrics & bottleneck quadrant classification
    state_df = (
        df.groupby(["Country/Region", "Region", "State/Province", "State_Code", "Dest_Lat", "Dest_Lon"], as_index=False)
        .agg(
            Shipments=("Row ID", "count"),
            Unique_Orders=("Base_Order_ID", "nunique"),
            Avg_Lead_Time=("Lead_Time_Days", "mean"),
            Median_Lead_Time=("Lead_Time_Days", "median"),
            Std_Lead_Time=("Lead_Time_Days", "std"),
            Avg_Residual=("Lead_Time_Residual", "mean"),
            Delay_Rate_5d_Pct=("Delayed_5d", lambda s: s.mean() * 100.0),
            Mode_SLA_Breach_Pct=("Exceeded_Mode_SLA", lambda s: s.mean() * 100.0),
            Standard_Share_Pct=("Ship_Mode_Tier", lambda s: (s == "Standard").mean() * 100.0),
            Avg_Distance_Miles=("Distance_Miles", "mean"),
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Gross Profit", "sum"),
        )
    )
    state_df["Std_Lead_Time"] = state_df["Std_Lead_Time"].fillna(0.0)
    state_df["Efficiency_Score"] = minmax_efficiency(state_df["Avg_Lead_Time"]).round(2)
    state_df["Adjusted_Efficiency_Score"] = minmax_efficiency(state_df["Avg_Residual"]).round(2)

    vol_med = state_df["Shipments"].median()
    lead_med = state_df["Avg_Lead_Time"].median()

    def classify_bottleneck(row: pd.Series) -> str:
        high_vol = row["Shipments"] >= vol_med
        slow = row["Avg_Lead_Time"] >= lead_med
        if high_vol and slow:
            return "Critical Bottleneck (High Vol, Slow)"
        if high_vol and not slow:
            return "Core Efficient Hub (High Vol, Fast)"
        if not high_vol and slow:
            return "Tail Delay Risk (Low Vol, Slow)"
        return "Low-Volume Efficient (Low Vol, Fast)"

    state_df["Bottleneck_Segment"] = state_df.apply(classify_bottleneck, axis=1)
    state_df.to_csv(DATA_DIR / "state_metrics.csv", index=False)

    # Save audit snapshot
    with open(OUTPUT_DIR / "data_audit.json", "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2)

    print("=== PIPELINE COMPLETE ===")
    print(f"Raw rows: {audit['raw_rows']:,} -> Clean rows: {audit['clean_rows']:,}")
    print(f"Exact duplicate rows: {audit['exact_duplicate_rows']} | Missing values: {audit['missing_values_total']}")
    print(f"Raw lead time (days): min={audit['raw_lead_time_min']}, mean={audit['raw_lead_time_mean']}, max={audit['raw_lead_time_max']}")
    print(f"Reconstructed lead time (days): min={df['Lead_Time_Days'].min()}, mean={df['Lead_Time_Days'].mean():.3f}, max={df['Lead_Time_Days'].max()}")
    print(f"Same Day proof: {audit['same_day_proof']}")
    print(f"Unmapped factories: {audit['unmapped_factories']} | Division mismatches: {audit['division_mismatches']['count']}")
    print(f"Unique base orders: {audit['unique_base_orders']:,} | Multi-factory orders: {audit['multi_factory_orders']:,} ({audit['multi_factory_order_pct']}%)")
    print(f"Factory->Region routes: {len(route_region)} | Factory->State routes: {len(route_state)} (n>=30: {route_state['Is_Stat_Reliable'].sum()})")
    print(f"Saved outputs to {DATA_DIR} and {OUTPUT_DIR}")
    return audit


if __name__ == "__main__":
    build_pipeline()
