"""
Export the strictly monochrome, academic-formatted research paper
matching the layout and typography of the reference paper:
  - Clean white page, zero color accents/gradients
  - Serif body prose, crisp dark sans-serif title + thin rule
  - Running footer: "Aryan Desai · <page>"
  - Monochrome academic tables & embedded grayscale figures

Outputs:
  - Nassau_Candy_Research_Paper.pdf
  - Nassau_Candy_Research_Paper.docx
  - Nassau_Candy_Research_Paper.md (kept in src/ or root only during build)
"""

from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
OUT_DIR = BASE_DIR / "outputs"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def img_b64(name: str) -> str:
    data = (OUT_DIR / name).read_bytes()
    return base64.b64encode(data).decode("ascii")


CSS = """
@page {
    size: letter;
    margin: 0.72in 0.80in 0.78in 0.80in;
    @bottom-right {
        content: "Aryan Desai  ·  " counter(page);
        font-family: Georgia, "Times New Roman", serif;
        font-size: 9.5pt;
        color: #1F2937;
    }
}

* {
    box-sizing: border-box;
}

body {
    font-family: Georgia, "Liberation Serif", "Times New Roman", serif;
    font-size: 9.8pt;
    line-height: 1.48;
    color: #111827;
    background: #FFFFFF;
    margin: 0;
    padding: 0;
}

h1.paper-title {
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    font-size: 22pt;
    font-weight: 500;
    line-height: 1.2;
    color: #111827;
    margin: 14px 0 12px 0;
    padding: 0;
    border: none;
}

.title-rule {
    border: none;
    border-top: 1.5px solid #374151;
    margin: 0 0 12px 0;
}

.subtitle {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 10.6pt;
    color: #1F2937;
    margin: 0 0 6px 0;
}

.author-line {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 10.2pt;
    color: #1F2937;
    margin: 0 0 16px 0;
}

h2 {
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    font-size: 12.6pt;
    font-weight: 700;
    color: #111827;
    margin: 17px 0 6px 0;
    padding: 0;
    border: none;
    page-break-after: avoid;
}

h3 {
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    font-size: 9.9pt;
    font-weight: 700;
    color: #111827;
    margin: 11px 0 4px 0;
    page-break-after: avoid;
}

h3.abstract-head {
    font-size: 10.6pt;
    margin: 4px 0 5px 0;
}

p {
    margin: 0 0 8.5px 0;
    text-align: left;
    orphans: 3;
    widows: 3;
}

p.keywords {
    font-size: 9.5pt;
    margin: 6px 0 12px 0;
}

.table-caption {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 9.2pt;
    color: #111827;
    margin: 10px 0 4px 0;
    page-break-after: avoid;
}

table {
    width: 100%;
    border-collapse: collapse;
    margin: 0 0 8px 0;
    font-size: 8.5pt;
    page-break-inside: avoid;
}

thead th {
    font-family: -apple-system, BlinkMacSystemFont, "Helvetica Neue", Arial, sans-serif;
    font-weight: 700;
    color: #111827;
    text-align: left;
    padding: 5px 6px;
    border-top: 1.2px solid #1F2937;
    border-bottom: 1.0px solid #374151;
    background: #FFFFFF;
}

thead th.num, tbody td.num {
    text-align: right;
    font-variant-numeric: tabular-nums;
}

tbody td {
    padding: 4px 6px;
    border-bottom: 0.4px solid #D1D5DB;
    vertical-align: top;
    color: #111827;
}

tbody tr:nth-child(odd) {
    background: #F3F4F6;
}

tbody tr:last-child td {
    border-bottom: 1.2px solid #1F2937;
}

.table-note {
    font-size: 8.3pt;
    line-height: 1.38;
    color: #374151;
    margin: 2px 0 11px 0;
}

figure {
    margin: 10px 0 10px 0;
    padding: 0;
    page-break-inside: avoid;
    text-align: center;
}

figure img {
    width: 100%;
    max-width: 6.45in;
    height: auto;
    display: block;
    margin: 0 auto;
}

figcaption {
    font-family: Georgia, "Times New Roman", serif;
    font-size: 8.9pt;
    color: #111827;
    text-align: left;
    margin: 5px 0 0 0;
    line-height: 1.38;
}

p.ref {
    font-size: 9.0pt;
    line-height: 1.42;
    margin: 0 0 6px 0;
    padding-left: 20px;
    text-indent: -20px;
}

.page-break {
    page-break-before: always;
}
"""


def build_html() -> str:
    stats = json.loads((OUT_DIR / "summary_stats.json").read_text(encoding="utf-8"))
    extra = json.loads((OUT_DIR / "paper_extra_stats.json").read_text(encoding="utf-8"))
    fig1 = img_b64("paper_bw_fig1_modes.png")
    fig2 = img_b64("paper_bw_fig2_factory_ci.png")
    fig3 = img_b64("paper_bw_fig3_distance.png")

    top10_rows = ""
    for i, r in enumerate(stats["top_10_routes_n30"], start=1):
        res_str = f"{r['Avg_Residual']:+.3f}".replace("-", "&minus;")
        top10_rows += (
            f"<tr><td>{i}</td><td>{r['Route_State']}</td>"
            f"<td class='num'>{r['Shipments']}</td>"
            f"<td class='num'>{r['Avg_Lead_Time']:.2f}</td>"
            f"<td class='num'>{r['Std_Lead_Time']:.2f}</td>"
            f"<td class='num'>{res_str}</td>"
            f"<td class='num'>{r['Standard_Share_Pct']:.1f}%</td>"
            f"<td class='num'>{r['Distance_Miles']:,.0f}</td></tr>\n"
        )

    bot10_rows = ""
    for i, r in enumerate(stats["bottom_10_routes_n30"], start=1):
        rank = 59 - i
        res_str = f"{r['Avg_Residual']:+.3f}".replace("-", "&minus;")
        bot10_rows += (
            f"<tr><td>{rank}</td><td>{r['Route_State']}</td>"
            f"<td class='num'>{r['Shipments']}</td>"
            f"<td class='num'>{r['Avg_Lead_Time']:.2f}</td>"
            f"<td class='num'>{r['Std_Lead_Time']:.2f}</td>"
            f"<td class='num'>{res_str}</td>"
            f"<td class='num'>{r['Standard_Share_Pct']:.1f}%</td>"
            f"<td class='num'>{r['Distance_Miles']:,.0f}</td></tr>\n"
        )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>What Actually Drives Shipping Lead Time at Nassau Candy Distributor?</title>
<style>{CSS}</style>
</head>
<body>

<h1 class="paper-title">What Actually Drives Shipping Lead Time<br>at Nassau Candy Distributor?</h1>
<hr class="title-rule">
<p class="subtitle">A date-reconstruction, variance-decomposition, and route-benchmarking study of 10,194 shipments</p>
<p class="author-line">Aryan Desai &nbsp;|&nbsp; Data Science Internship, Unified Mentor</p>

<h3 class="abstract-head">Abstract</h3>
<p>We evaluated shipping route efficiency across 10,194 order lines fulfilled by five Nassau Candy Distributor factories between 2021 and 2024. Initial validation detected a two-layer date offset in the source file: order years had been compressed into 2024–2025, and every ship date had been shifted forward by exactly 2,000 days, producing an implausible mean raw lead time of 1,320.8 days. Restoring order years from the <code>Order ID</code> prefix and subtracting 2,000 days from <code>Ship Date</code> yielded lead times from 0 to 11 days (mean 3.962, SD 1.744) and placed all 547 Same Day orders on 0 or 1 day. Using the reconstructed dataset, a Type-II ordinary least squares model (R&sup2; = 0.686) showed that ship mode accounted for 65.58% of total lead-time variance, destination state or province accounted for 1.10%, and order month accounted for 0.13%, whereas physical distance (r = +0.006, p = 0.555) and origin factory (0.015%, p = 0.297) were negligible. Apparent factory differences vanished once ship-mode mix was controlled (Standard Class ANOVA F = 1.031, p = 0.390). Finally, 1,718 of 5,111 customer orders (33.61%), generating 56.46% of total revenue, split across two or more plants. Service-tier reliability and order consolidation therefore offer far greater leverage than distance-based route realignment.</p>

<p class="keywords"><b>Keywords:</b> shipping lead time, route efficiency, variance decomposition, Simpson&rsquo;s paradox, split-order fulfillment</p>

<h2>1. Research question</h2>
<p>When a multi-plant distributor experiences late shipments, operators often attribute delays to factory performance or interstate distance. Yet unadjusted corridor averages conflate three distinct forces: the service tier chosen for the order, the location of the customer, and the physical distance between origin and destination. Acting on raw averages without separating those effects risks misallocating carrier negotiations, inventory transfers, or infrastructure budgets.</p>

<p>This study asks three focused questions. First, are the archived order and ship timestamps internally consistent enough to support valid lead-time measurement? Second, after controlling for ship mode, how much variation in shipping lead time is explained by origin factory, destination state or province, physical distance, and seasonality? Third, which high-volume corridors represent genuine operational bottlenecks, and how frequently do single customer orders fragment across multiple factories? The unit of analysis is the shipment line item for lead-time modeling and the 14-character base order identifier for split-order analysis [1].</p>

<h2>2. Data and methods</h2>

<h3>From order lines to reconstructed lead times</h3>
<p>The source archive contains 10,194 shipment lines, 18 columns, zero missing values, and zero exact duplicate rows. Records span 5,111 unique base customer orders (identified by the first 14 characters of <code>Order ID</code>, e.g., <code>US-2021-103800</code>), 5,044 distinct customer IDs, 38,654 units sold, and $141,783.63 in revenue (overall gross margin 65.91%). Geographically, 9,994 lines (98.04%) terminate in 49 U.S. jurisdictions (48 contiguous states plus the District of Columbia) and 200 lines (1.96%) terminate in 10 Canadian provinces. Accounting checks confirmed exact arithmetic consistency across all rows (maximum absolute difference between <code>Sales</code> and <code>Gross Profit + Cost</code> below 10<sup>&minus;14</sup>). Every product mapped without loss to one of five factories via the stakeholder correlation table; the exact raw key <code>Wonka Bar -Scrumdiddlyumptious</code> (missing space after the hyphen) was preserved during joins so no lines became unmapped. Six lines for <code>Fizzy Lifting Drinks</code> carry Division <code>Sugar</code> in the CSV versus <code>Other</code> in the reference sheet; both labels were retained for audit traceability [1].</p>

<h3>Date reconstruction and integrity checks</h3>
<p>All dates parsed strictly in <code>DD-MM-YYYY</code> format with zero parsing errors. However, raw lead time (<code>Ship Date &minus; Order Date</code>) ranged from 904 to 1,642 days (mean 1,320.84 days) and clustered sharply by order year. Cross-tabulating <code>Order Date</code> against the four-digit year embedded inside <code>Order ID</code> exposed two deterministic offsets: original 2021&ndash;2022 orders appeared in 2024, original 2023&ndash;2024 orders appeared in 2025, and every <code>Ship Date</code> stood exactly 2,000 calendar days ahead of its original position relative to the <code>Order ID</code> year. Reversing both shifts produced no negative lead times and restored identical distributions across all four annual cohorts. Four shipment lines (two Standard Class orders) remained at 8 days or longer and were retained with outlier flags: <code>CA-2021-153623</code> (2 lines, 11 days, Newfoundland and Labrador) and <code>US-2024-136007</code> (2 lines, 8 days, Washington).</p>

<h3>Route definitions, residual adjustment, and statistical modeling</h3>
<p>Routes are defined as <code>Factory &rarr; Region</code> (20 pairs) and <code>Factory &rarr; State/Province</code> (196 pairs, of which 58 contain at least 30 shipments and enter the benchmark rankings to limit small-sample noise). Great-circle distance in statute miles was computed via the haversine formula from stakeholder-supplied factory coordinates to state or province centroids. To compare routes and factories fairly across differing service-tier mixes, we computed each shipment&rsquo;s <em>ship-mode-adjusted residual</em> by subtracting the sample mean lead time of its own ship mode; negative residuals indicate faster-than-peer performance.</p>

<p>Mode-specific SLA targets were set at nominal tier expectations (Same Day: 0 days; First Class: 2 days; Second Class: 3 days; Standard Class: 5 days), alongside a uniform 5-day delay threshold. Group differences were assessed with one-way ANOVA, Kruskal&ndash;Wallis H tests, and Welch&rsquo;s unequal-variance t-test [2]. Simultaneous variance contributions were quantified via Type-II sums of squares from an ordinary least squares (OLS) model predicting lead time from ship mode, destination state or province, origin factory, haversine distance, order month, and order day of week. Geographic bottlenecks were classified by crossing median state volume (66 shipments) with median state mean lead time (4.00 days).</p>

<h2 class="page-break">3. Results</h2>

<h3>Date-shift audit and ship-mode performance</h3>
<p>Table 1 summarizes the raw versus reconstructed lead-time ranges across all four <code>Order ID</code> cohorts. Once restored, cohort means stabilize tightly between 3.91 and 4.01 days. Crucially, every one of the 547 Same Day shipments lands at either 0 days (523 lines, 95.6%) or 1 day (24 lines, 4.4%), leaving zero Same Day records outside {0, 1}.</p>

<p class="table-caption">Table 1. Raw and reconstructed shipping lead times by <code>Order ID</code> cohort year (n = 10,194) [1].</p>
<table>
<thead>
<tr><th>Order ID year</th><th class="num">Lines</th><th>Raw order year</th><th class="num">Raw range (d)</th><th class="num">True range (d)</th><th class="num">True mean (d)</th></tr>
</thead>
<tbody>
<tr><td>2021</td><td class="num">2,051</td><td>2024</td><td class="num">904&ndash;915</td><td class="num">0&ndash;11</td><td class="num">4.002</td></tr>
<tr><td>2022</td><td class="num">2,130</td><td>2024</td><td class="num">1,269&ndash;1,277</td><td class="num">0&ndash;7</td><td class="num">4.014</td></tr>
<tr><td>2023</td><td class="num">2,634</td><td>2025</td><td class="num">1,269&ndash;1,276</td><td class="num">0&ndash;7</td><td class="num">3.953</td></tr>
<tr><td>2024</td><td class="num">3,379</td><td>2025</td><td class="num">1,634&ndash;1,642</td><td class="num">0&ndash;8</td><td class="num">3.911</td></tr>
</tbody>
</table>

<p>Across the full reconstructed dataset, mean lead time is 3.962 days (median 4.0, IQR 2.0), with 18.04% exceeding 5 days and 32.41% breaching their nominal ship-mode SLA. Table 2 separates performance by service tier. Pooled expedited tiers (Same Day, First Class, and Second Class; n = 4,074) average 2.408 days versus 4.996 days for Standard Class (n = 6,120), saving 2.589 days on average (Welch t = 100.22, p &lt; 0.001). Every shipment exceeding 5 days occurs in Standard Class. Yet nominal SLA adherence is poorest inside First Class (40.37% over 2 days) and Second Class (41.23% over 3 days). Because the source file reports product manufacturing cost rather than carrier freight fees, gross margins remain nearly constant across modes (65.71%&ndash;66.08%), making cost-per-day-saved comparisons purely descriptive.</p>

<p class="table-caption">Table 2. Reconstructed lead-time and SLA metrics by ship mode (n = 10,194) [1].</p>
<table>
<thead>
<tr><th>Ship mode</th><th class="num">Lines</th><th class="num">Share</th><th class="num">Mean (d)</th><th class="num">SD (d)</th><th class="num">Target</th><th class="num">SLA breach</th><th class="num">&gt;5 d</th><th class="num">Margin</th></tr>
</thead>
<tbody>
<tr><td>Same Day</td><td class="num">547</td><td class="num">5.37%</td><td class="num">0.044</td><td class="num">0.205</td><td class="num">0 d</td><td class="num">4.39%</td><td class="num">0.00%</td><td class="num">66.08%</td></tr>
<tr><td>First Class</td><td class="num">1,548</td><td class="num">15.19%</td><td class="num">2.182</td><td class="num">0.771</td><td class="num">2 d</td><td class="num">40.37%</td><td class="num">0.00%</td><td class="num">65.72%</td></tr>
<tr><td>Second Class</td><td class="num">1,979</td><td class="num">19.41%</td><td class="num">3.237</td><td class="num">1.192</td><td class="num">3 d</td><td class="num">41.23%</td><td class="num">0.00%</td><td class="num">65.71%</td></tr>
<tr><td>Standard Class</td><td class="num">6,120</td><td class="num">60.04%</td><td class="num">4.996</td><td class="num">1.020</td><td class="num">5 d</td><td class="num">30.05%</td><td class="num">30.05%</td><td class="num">66.00%</td></tr>
</tbody>
</table>

<figure>
  <img src="data:image/png;base64,{fig1}" alt="Lead-time distribution by ship mode">
  <figcaption>Figure 1. Reconstructed order-to-ship lead time within each ship mode. Dots mark medians, thick slate bars span the interquartile range (middle 50% of shipments), and thin light bars span the full observed range. Standard Class accounts for all shipments above the 5-day dotted benchmark.</figcaption>
</figure>

<h3>Factory and regional profiles</h3>
<p>Two chocolate facilities, Lot&rsquo;s O&rsquo; Nuts (Casa Grande, AZ) and Wicked Choccy&rsquo;s (Savannah, GA), handle 96.57% of shipments and $131,692.90 (92.88%) of sales (Table 3). In unadjusted averages, Sugar Shack (4.364 days) appears noticeably slower than The Other Factory (3.690 days) and Secret Factory (3.710 days), yielding a modest unadjusted ANOVA difference (F = 3.252, p = 0.011). However, Sugar Shack handles only 33 shipments, and 69.70% of them traveled via Standard Class compared with 53.46% at Secret Factory. Within Standard Class alone, factory differences disappear entirely (F = 1.031, p = 0.390; Kruskal&ndash;Wallis p = 0.338). A separate financial anomaly merits note: The Other Factory posts an 11.87% gross margin ($152.25 profit on $1,282.25 sales), versus 65.13%&ndash;69.13% at the chocolate plants.</p>

<p class="table-caption">Table 3. Shipment volume, unadjusted lead time, ship-mode mix, residual, and margin by factory and region [1].</p>
<table>
<thead>
<tr><th>Group</th><th class="num">Lines</th><th class="num">Mean (d)</th><th class="num">SD (d)</th><th class="num">Residual (d)<sup>1</sup></th><th class="num">Std. share</th><th class="num">&gt;5 d</th><th class="num">Sales ($)</th><th class="num">Margin</th></tr>
</thead>
<tbody>
<tr><td>The Other Factory (TN)</td><td class="num">100</td><td class="num">3.690</td><td class="num">1.751</td><td class="num">&minus;0.112</td><td class="num">55.0%</td><td class="num">16.0%</td><td class="num">1,282</td><td class="num">11.9%</td></tr>
<tr><td>Secret Factory (IL)</td><td class="num">217</td><td class="num">3.710</td><td class="num">1.651</td><td class="num">&minus;0.078</td><td class="num">53.5%</td><td class="num">12.4%</td><td class="num">8,588</td><td class="num">50.6%</td></tr>
<tr><td>Lot&rsquo;s O&rsquo; Nuts (AZ)</td><td class="num">5,692</td><td class="num">3.938</td><td class="num">1.749</td><td class="num">&minus;0.007</td><td class="num">59.3%</td><td class="num">17.7%</td><td class="num">76,340</td><td class="num">69.1%</td></tr>
<tr><td>Wicked Choccy&rsquo;s (GA)</td><td class="num">4,152</td><td class="num">4.011</td><td class="num">1.742</td><td class="num">+0.015</td><td class="num">61.4%</td><td class="num">18.8%</td><td class="num">55,353</td><td class="num">65.1%</td></tr>
<tr><td>Sugar Shack (MN)</td><td class="num">33</td><td class="num">4.364</td><td class="num">1.558</td><td class="num">+0.125</td><td class="num">69.7%</td><td class="num">27.3%</td><td class="num">221</td><td class="num">54.9%</td></tr>
<tr><td><em>Atlantic region</em></td><td class="num">2,986</td><td class="num">3.913</td><td class="num">1.727</td><td class="num">&minus;0.030</td><td class="num">59.7%</td><td class="num">17.0%</td><td class="num">41,197</td><td class="num">&mdash;</td></tr>
<tr><td><em>Pacific region</em></td><td class="num">3,253</td><td class="num">3.942</td><td class="num">1.801</td><td class="num">+0.017</td><td class="num">58.9%</td><td class="num">18.6%</td><td class="num">46,302</td><td class="num">&mdash;</td></tr>
<tr><td><em>Gulf region</em></td><td class="num">1,620</td><td class="num">3.959</td><td class="num">1.738</td><td class="num">&minus;0.020</td><td class="num">60.1%</td><td class="num">17.5%</td><td class="num">22,247</td><td class="num">&mdash;</td></tr>
<tr><td><em>Interior region</em></td><td class="num">2,335</td><td class="num">4.054</td><td class="num">1.687</td><td class="num">+0.028</td><td class="num">62.0%</td><td class="num">19.0%</td><td class="num">32,038</td><td class="num">&mdash;</td></tr>
</tbody>
</table>
<p class="table-note"><sup>1</sup> Ship-mode-adjusted residual equals observed lead time minus the mean lead time of that shipment&rsquo;s ship mode. Negative values indicate faster-than-peer performance.</p>

<h3 class="page-break">Corridor benchmarking (n &ge; 30)</h3>
<p>Table 4 lists the ten fastest and ten slowest corridors among the 58 <code>Factory &rarr; State/Province</code> pairs with at least 30 shipments. Comparing raw averages alongside adjusted residuals illustrates why raw ranking alone can mislead. Lot&rsquo;s O&rsquo; Nuts &rarr; Rhode Island ranks first in raw speed (3.20 days), yet only 26.7% of its orders used Standard Class (residual &minus;0.120 days). By contrast, Wicked Choccy&rsquo;s &rarr; Ontario averages 3.53 days despite 86.7% Standard Class (residual &minus;1.229 days), and Lot&rsquo;s O&rsquo; Nuts &rarr; Pennsylvania (n = 331, not shown in top 10 raw) posts a &minus;0.249-day residual at large scale. At the slow end, Wicked Choccy&rsquo;s &rarr; Tennessee averages 4.49 days over just 409 miles purely due to its 79.1% Standard Class mix (residual &minus;0.026 days), whereas Wicked Choccy&rsquo;s &rarr; Minnesota (+0.510 days) and Lot&rsquo;s O&rsquo; Nuts &rarr; Oklahoma (+0.494 days) lag well behind mode expectations.</p>

<p class="table-caption">Table 4. Top 10 fastest and bottom 10 slowest <code>Factory &rarr; State/Province</code> routes (n &ge; 30; 58 eligible corridors).</p>
<table>
<thead>
<tr><th>Rank</th><th>Route (Factory &rarr; State/Province)</th><th class="num">Lines</th><th class="num">Mean (d)</th><th class="num">SD (d)</th><th class="num">Residual (d)</th><th class="num">Std. share</th><th class="num">Miles</th></tr>
</thead>
<tbody>
{top10_rows}
{bot10_rows}
</tbody>
</table>
<p class="table-note">Rows 1&ndash;10 show fastest mean lead times; rows 49&ndash;58 show slowest mean lead times. Residuals control for each corridor&rsquo;s ship-mode mix.</p>

<h2>4. Variance decomposition and structural tests</h2>

<p>To test whether factory, distance, or timing independently shift lead time once ship mode is held fixed, we estimated a multivariate OLS model (R&sup2; = 0.6863, adjusted R&sup2; = 0.6837) and computed Type-II sums of squares (Table 5). Ship mode accounts for nearly two-thirds (65.58%) of total variation in lead time. Destination state or province accounts for a statistically significant but small 1.10% (p &lt; 0.001), while order month accounts for 0.13%. Origin factory (0.015%, p = 0.297), day of week (0.009%, p = 0.832), and haversine distance (0.000%, p = 0.929) show no practically or statistically meaningful effect. The remaining 31.37% reflects unmeasured fulfillment queues, cut-off times, and carrier handling variance.</p>

<figure>
  <img src="data:image/png;base64,{fig2}" alt="Ship-mode-adjusted factory residuals">
  <figcaption>Figure 2. Mean ship-mode-adjusted lead-time residual for each factory with 95% confidence intervals. All five intervals cross zero, confirming that unadjusted plant gaps reflect ship-mode mix and small sample size (n = 33 at Sugar Shack).</figcaption>
</figure>

<p class="table-caption">Table 5. Type-II OLS variance decomposition of reconstructed lead time (n = 10,194; model R&sup2; = 0.6863).</p>
<table>
<thead>
<tr><th>Predictor</th><th class="num">Sum of squares</th><th class="num">Share of total SS</th><th class="num">F-statistic</th><th class="num">p-value</th></tr>
</thead>
<tbody>
<tr><td>Ship mode (4 tiers)</td><td class="num">20,332.81</td><td class="num">65.577%</td><td class="num">7,044.17</td><td class="num">&lt;0.001</td></tr>
<tr><td>Destination state/province (59 levels)</td><td class="num">342.20</td><td class="num">1.104%</td><td class="num">6.13</td><td class="num">&lt;0.001</td></tr>
<tr><td>Order month (12 levels)</td><td class="num">39.13</td><td class="num">0.126%</td><td class="num">3.70</td><td class="num">&lt;0.001</td></tr>
<tr><td>Origin factory (5 levels)</td><td class="num">4.73</td><td class="num">0.015%</td><td class="num">1.23</td><td class="num">0.297</td></tr>
<tr><td>Order day of week (7 levels)</td><td class="num">2.70</td><td class="num">0.009%</td><td class="num">0.47</td><td class="num">0.832</td></tr>
<tr><td>Physical distance (miles)</td><td class="num">0.01</td><td class="num">0.000%</td><td class="num">0.01</td><td class="num">0.929</td></tr>
<tr><td>Unexplained residual</td><td class="num">9,727.41</td><td class="num">31.373%</td><td class="num">&mdash;</td><td class="num">&mdash;</td></tr>
</tbody>
</table>

<p>Figure 3 illustrates the near-zero distance gradient directly across five mileage bins. Overall Pearson correlation between distance and lead time is r = +0.0058 (p = 0.555); within Standard Class it is r = &minus;0.0011 (p = 0.929). Across the four-year horizon, annual shipment volume expanded by 64.75% (from 2,051 lines in 2021 to 3,379 in 2024), with 50.87% arriving from September through December. Average lead time did not degrade during peak demand, drifting modestly from 4.002 days in 2021 to 3.911 days in 2024.</p>

<figure>
  <img src="data:image/png;base64,{fig3}" alt="Distance bins versus lead time">
  <figcaption>Figure 3. Mean shipping lead time (with 95% confidence intervals) across five great-circle distance bands from factory coordinates to destination centroids. Both curves remain flat across roughly 3,000 miles.</figcaption>
</figure>

<h3>Multi-factory order fragmentation</h3>
<p>Re-aggregating shipment lines back to the 5,111 base customer orders reveals substantial structural splitting (Table 6). Exactly 1,718 orders (33.61%) draw inventory from two or more factories on the same order date, accounting for 56.46% of total portfolio revenue. Of those split orders, 1,483 (86.3%) combine Lot&rsquo;s O&rsquo; Nuts (Arizona) and Wicked Choccy&rsquo;s (Georgia), triggering parallel long-haul outbound parcels to the same customer.</p>

<p class="table-caption">Table 6. Distribution of base customer orders by number of originating factories (n = 5,111 orders) [1].</p>
<table>
<thead>
<tr><th>Factories per base order</th><th class="num">Orders</th><th class="num">Share of orders</th><th>Dominant plant combination</th></tr>
</thead>
<tbody>
<tr><td>1 factory</td><td class="num">3,393</td><td class="num">66.39%</td><td>Lot&rsquo;s O&rsquo; Nuts alone (1,978); Wicked Choccy&rsquo;s alone (1,320)</td></tr>
<tr><td>2 factories</td><td class="num">1,597</td><td class="num">31.25%</td><td>Lot&rsquo;s O&rsquo; Nuts + Wicked Choccy&rsquo;s (1,483)</td></tr>
<tr><td>3 factories</td><td class="num">113</td><td class="num">2.21%</td><td>AZ + GA + Secret Factory (78)</td></tr>
<tr><td>4 factories</td><td class="num">8</td><td class="num">0.16%</td><td>Four-plant mixed novelty orders (8)</td></tr>
</tbody>
</table>

<h2>5. Discussion</h2>

<p>The empirical evidence overturns two common operational instincts. First, blaming Sugar Shack or other individual factories for slower raw averages exemplifies Simpson&rsquo;s paradox [3]: unequal ship-mode proportions and small volumes create an illusion of plant underperformance that disappears under stratified comparison. Second, the flat mileage curve indicates that Nassau Candy operates inside a zone-independent SLA parcel framework where dispatch queues and tier commitments govern timing far more tightly than physical transit distance.</p>

<p>Crossing median jurisdiction volume (66 lines) with median mean lead time (4.00 days) identifies 14 high-volume, slower-than-median jurisdictions. New York (1,128 lines, 4.056 d, 20.7% &gt;5 d) and Illinois (492 lines, 4.122 d, 17.3% &gt;5 d) carry the largest total volume exposure, while Oklahoma (33.3%), Oregon (30.6%), Delaware (30.2%), Michigan (29.4%), and New Jersey (29.2%) show the highest late-shipment shares among busy states. One unexpected cross-border finding deserves follow-up: within Standard Class, Canadian shipments ({extra['std_ca_n']} lines) averaged {extra['std_ca_mean']:.3f} days (SD {extra['std_ca_std']:.3f}), significantly faster than U.S. shipments ({extra['std_us_n']:,} lines, mean {extra['std_us_mean']:.3f}, SD {extra['std_us_std']:.3f}; Welch t = {extra['std_us_ca_welch_t']:.2f}, p &lt; 0.001). Because cross-border customs normally lengthens transit, this gap may reflect consolidated batch dispatch or an artifact of the synthetic underlying dataset.</p>

<p>From a cost and sustainability standpoint, the 33.61% multi-factory split-order rate—covering 56.46% of sales—represents the clearest structural opportunity in the dataset. Dual-sourcing high-volume chocolate SKUs between Arizona and Georgia, or routing paired orders through a single central cross-dock, could eliminate hundreds of redundant outbound shipments annually without altering customer ship-mode choices.</p>

<h3>Limitations and next study</h3>
<p>Four constraints bound these conclusions. First, the archive records order-to-ship dispatch intervals rather than final door-to-door delivery confirmation; carrier last-mile transit remains unobserved. Second, carrier identifiers and freight invoice amounts are absent, so trade-offs between shipping fees and days saved cannot be priced directly. Third, haversine distances rely on state and province centroids rather than postal-code coordinates, introducing coarse spatial resolution inside large states. Fourth, while the exact alignment of all 547 Same Day orders validates the +2,000-day date reconstruction, operational reporting should rely strictly on audited ERP timestamps. A follow-up study linking parcel scan milestones, freight charges, and zip-level coordinates would decompose the 31.37% unexplained residual into warehouse dwell versus carrier transit time.</p>

<h2>6. Conclusion</h2>
<p>After reversing a deterministic two-layer date shift in the raw archive, Nassau Candy Distributor&rsquo;s shipping network demonstrates consistent dispatch speed (mean 3.962 days) across a 64.75% growth period and sharp fall/winter demand peaks. Ship mode dominates delivery timing (65.58% of variance), while distance and factory identity contribute negligibly once mode mix is controlled. Operational gains are therefore best pursued by tightening First Class and Second Class SLA adherence, auditing carrier handoffs inside high-exposure bottleneck states (led by New York, Illinois, Michigan, New Jersey, Oregon, and Oklahoma), consolidating the 33.61% of orders split across multiple plants, and enforcing automated date-integrity checks at data ingestion.</p>

<h2>References and reproducibility</h2>
<p class="ref">[1] Desai, A. (2026). Nassau Candy Distributor Shipping Route Efficiency Project. Pipeline and analytical outputs: <code>src/data_pipeline.py</code>, <code>src/analysis_and_charts.py</code>, <code>src/build_academic_paper.py</code>, <code>data/nassau_candy_cleaned.csv</code>, <code>outputs/data_audit.json</code>, and <code>outputs/summary_stats.json</code>. Environment: Python 3.14, pandas {extra['versions']['pandas']}, NumPy {extra['versions']['numpy']}, SciPy {extra['versions']['scipy']}, statsmodels {extra['versions']['statsmodels']}, scikit-learn {extra['versions']['scikit_learn']}.</p>
<p class="ref">[2] Welch, B. L. (1947). The generalization of &ldquo;Student&rsquo;s&rdquo; problem when several different population variances are involved. <em>Biometrika</em>, 34(1/2), 28&ndash;35. doi:10.2307/2332510.</p>
<p class="ref">[3] Simpson, E. H. (1951). The interpretation of interaction in contingency tables. <em>Journal of the Royal Statistical Society: Series B</em>, 13(2), 238&ndash;241.</p>

</body>
</html>"""
    return html


def main() -> None:
    html_path = BASE_DIR / "_academic_paper.tmp.html"
    pdf_path = BASE_DIR / "Nassau_Candy_Research_Paper.pdf"
    docx_path = BASE_DIR / "Nassau_Candy_Research_Paper.docx"

    html_content = build_html()
    html_path.write_text(html_content, encoding="utf-8")

    try:
        subprocess.run(
            [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
             "--no-pdf-header-footer", f"--print-to-pdf={pdf_path}", html_path.as_uri()],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        subprocess.run(
            ["pandoc", html_path.name, "-o", docx_path.name, "--from=html", "--to=docx", "--standalone"],
            cwd=str(BASE_DIR), check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    finally:
        if html_path.exists():
            html_path.unlink()

    print(f"Saved monochrome academic paper: {pdf_path.name} ({pdf_path.stat().st_size//1024} KB), {docx_path.name} ({docx_path.stat().st_size//1024} KB)")


if __name__ == "__main__":
    main()
