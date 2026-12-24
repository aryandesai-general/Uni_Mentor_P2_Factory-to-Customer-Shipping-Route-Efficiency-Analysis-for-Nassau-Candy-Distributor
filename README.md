# Factory-to-Customer Shipping Route Efficiency Analysis — Nassau Candy Distributor

**Data Science Internship Project | Unified Mentor**  
Author: **Aryan Desai**

An end-to-end shipping logistics analysis evaluating **10,194 shipment lines**, **5,111 customer orders**, **5 manufacturing plants**, and **59 North American states and provinces** (2021–2024).

## Key Highlights

- **Forensic Date Reconstruction:** Detected and reversed a two-layer date shift in the raw CSV (order years compressed into 2024–2025 + a `+2,000-day` ship-date offset) using the year embedded in `Order ID`. All **547 `Same Day` orders** align to `0` days (`523`) or `1` day (`24`), restoring a realistic mean lead time of **3.96 days** (`0–11` days).
- **Primary Driver:** A Type-II OLS model (`R² = 0.686`) shows **Ship Mode explains 65.6%** of lead-time variance, whereas physical distance (`r = +0.006, p = 0.555`) and origin factory (`0.015%, p = 0.297`) are negligible once mode mix is controlled.
- **Bottlenecks & Split Orders:** Identified **14 high-volume, slower-than-median states** (led by NY, IL, MI, NJ, OR, OK, and DE) and found **1,718 multi-factory split orders (33.6%)** generating **56.5% of total revenue**.

## Repository Structure

```text
.
├── Nassau_Candy_Research_Paper.pdf       # Monochrome academic research paper (8 pages)
├── Nassau_Candy_Research_Paper.docx      # Editable Word / Google Docs version
├── app.py                                # Interactive 5-tab Streamlit BI dashboard
├── .streamlit/config.toml                # Dashboard theme configuration
├── data/
│   ├── Nassau Candy Distributor.csv      # Original raw dataset (untouched)
│   ├── nassau_candy_cleaned.csv          # Cleaned & reconstructed dataset (10,194 rows)
│   ├── nassau_candy_filtered.csv         # Filtered US dataset (9,994 rows)
│   ├── factories.csv                     # 5 factory coordinates
│   ├── product_factory_mapping.csv       # 15 product → factory correlations
│   ├── route_region_metrics.csv          # Factory → Region KPIs
│   ├── route_state_metrics.csv           # Factory → State/Province KPIs
│   └── state_metrics.csv                 # State/Province KPIs + bottleneck class
├── reports/
│   ├── Executive_Summary_Government.pdf  # 2-page plain-language stakeholder brief
│   └── Executive_Summary_Government.docx # Editable version
├── outputs/                              # Publication PNG charts, monochrome paper figures & JSON stats
├── src/                                  # Reproducible Python scripts
│   ├── data_pipeline.py                  # Cleaning, date reconstruction & feature engineering
│   ├── analysis_and_charts.py            # Hypothesis tests, OLS & 8 PNG charts
│   ├── build_academic_paper.py           # Monochrome academic figures & extra stats
│   ├── export_academic_pdf.py            # Academic PDF & DOCX exporter
│   ├── build_reports.py                  # Executive summary PDF & DOCX exporter
│   └── export_front_paper.py             # Alternate styled paper exporter
├── requirements.txt
└── README.md
```

## Dashboard Tabs (`app.py`)

1. **Executive** — On-Time SLA gauge, Ship Mode speed bars, Monthly trend, Factory share donut, and Top 7 Fastest/Slowest routes (2-per-row layout).
2. **Geo Map** — Full-width US choropleth with live factory flow lines, Volume vs. Lead-Time quadrant, and Top 8 Late States.
3. **Simulator** — Interactive What-If upgrade & packing-time simulator.
4. **Orders & Routes** — Sortable route table, Multi-Factory split combinations, and State order timeline.
5. **Route Lab** — Interactive Factory × State scorecard, Product Speed heatmap, and Day × Month busyness heatmap.

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

To rebuild all processed data, charts, and PDF/DOCX deliverables from scratch:

```bash
python3 src/data_pipeline.py
python3 src/analysis_and_charts.py
python3 src/build_academic_paper.py
python3 src/export_academic_pdf.py
python3 src/build_reports.py
```
