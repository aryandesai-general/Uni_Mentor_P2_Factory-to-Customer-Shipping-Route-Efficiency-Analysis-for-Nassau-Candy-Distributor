"""
Export the clear, front-facing research paper directly to the root of Project 2:
  - Nassau_Candy_Research_Paper.pdf
  - Nassau_Candy_Research_Paper.docx
  - Nassau_Candy_Research_Paper.html
"""

from __future__ import annotations

import base64
import re
import subprocess
from pathlib import Path
import markdown


BASE_DIR = Path(__file__).resolve().parent.parent
MD_FILE = BASE_DIR / "Nassau_Candy_Research_Paper.md"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CSS = """
@page {
    size: letter;
    margin: 0.58in 0.65in 0.62in 0.65in;
}
body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    color: #1E293B;
    font-size: 9.6pt;
    line-height: 1.55;
    margin: 0;
    padding: 0;
    background: #FFFFFF;
}
.cover {
    background: linear-gradient(125deg, #0F172A 0%, #1E40AF 62%, #0D9488 100%);
    color: #FFFFFF;
    padding: 26px 30px 22px 30px;
    border-radius: 12px;
    margin-bottom: 18px;
    break-inside: avoid;
}
.cover .eyebrow {
    font-size: 7.8pt;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: #99F6E4;
    font-weight: 700;
    margin-bottom: 7px;
}
.cover h1 {
    font-size: 21pt;
    line-height: 1.18;
    margin: 0 0 8px 0;
    color: #FFFFFF;
    border: none;
    padding: 0;
}
.cover .subtitle {
    font-size: 10.6pt;
    color: #DBEAFE;
    margin: 0 0 12px 0;
}
.cover .badges {
    border-top: 1px solid rgba(255,255,255,0.22);
    padding-top: 9px;
    font-size: 8.1pt;
    color: #E0F2FE;
}
.cover .badge {
    display: inline-block;
    background: rgba(255,255,255,0.14);
    border: 1px solid rgba(255,255,255,0.3);
    border-radius: 999px;
    padding: 2px 9px;
    margin-right: 7px;
    font-weight: 600;
}
.kpis {
    display: flex;
    gap: 9px;
    margin: 10px 0 16px 0;
    break-inside: avoid;
}
.kpi {
    flex: 1;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-top: 3px solid #2563EB;
    border-radius: 8px;
    padding: 8px 10px;
}
.kpi.teal { border-top-color: #0D9488; }
.kpi.red  { border-top-color: #DC2626; }
.kpi .lbl { font-size: 6.9pt; text-transform: uppercase; letter-spacing: 0.05em; color: #64748B; font-weight: 700; }
.kpi .val { font-size: 13.5pt; font-weight: 800; color: #0F172A; margin: 2px 0; }
.kpi .sub { font-size: 7.2pt; color: #475569; }
h2 {
    font-size: 12.6pt;
    color: #0F172A;
    margin: 18px 0 7px 0;
    border-bottom: 2px solid #2563EB;
    padding-bottom: 3px;
    page-break-after: avoid;
}
h3 {
    font-size: 10.3pt;
    color: #0D9488;
    margin: 12px 0 5px 0;
    page-break-after: avoid;
}
p { margin: 0 0 8px 0; }
ul, ol { margin: 4px 0 10px 0; padding-left: 20px; }
li { margin-bottom: 4px; }
hr { border: none; border-top: 1px solid #E2E8F0; margin: 14px 0; }
table {
    width: 100%;
    border-collapse: collapse;
    margin: 9px 0 13px 0;
    font-size: 8.3pt;
    page-break-inside: avoid;
}
thead th {
    background: #0F172A;
    color: #FFFFFF;
    font-weight: 600;
    text-align: left;
    padding: 6px 7px;
    border: 1px solid #0F172A;
}
tbody td {
    padding: 5px 7px;
    border: 1px solid #E2E8F0;
}
tbody tr:nth-child(even) { background: #F8FAFC; }
code {
    font-family: "SFMono-Regular", Menlo, Consolas, monospace;
    background: #F1F5F9;
    padding: 1px 4px;
    border-radius: 3px;
    font-size: 8.4pt;
    color: #0F172A;
}
figure {
    margin: 11px 0 13px 0;
    padding: 8px;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    page-break-inside: avoid;
    text-align: center;
}
figure img { max-width: 100%; height: auto; border-radius: 4px; }
figcaption { font-size: 7.9pt; color: #475569; margin-top: 4px; font-style: italic; }
.footer {
    margin-top: 16px;
    padding-top: 8px;
    border-top: 1px solid #CBD5E1;
    font-size: 7.7pt;
    color: #64748B;
    text-align: center;
}
"""


def embed_images(html: str, root: Path) -> str:
    pattern = re.compile(r'<p><img alt="([^"]*)" src="([^"]+)"\s*/?></p>')

    def repl(m: re.Match) -> str:
        alt, src = m.group(1), m.group(2)
        p = (root / src).resolve()
        if not p.exists():
            return m.group(0)
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        return f'<figure><img src="data:image/png;base64,{b64}" alt="{alt}"><figcaption>{alt}</figcaption></figure>'

    return pattern.sub(repl, html)


def main() -> None:
    raw = MD_FILE.read_text(encoding="utf-8").replace(r"\$", "$")
    lines = raw.splitlines()
    idx = 0
    while idx < len(lines) and (lines[idx].startswith("# ") or lines[idx].startswith("**") or lines[idx].startswith("*") or lines[idx].strip() in ("", "---")):
        idx += 1
    body_md = "\n".join(lines[idx:])
    body_html = embed_images(
        markdown.markdown(body_md, extensions=["tables", "fenced_code", "sane_lists"]),
        BASE_DIR,
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>How Fast Does Nassau Candy Ship? — Research Paper</title>
<style>{CSS}</style>
</head>
<body>
<div class="cover">
    <div class="eyebrow">Research Paper &bull; Nassau Candy Distributor</div>
    <h1>How Fast Does Nassau Candy Ship?</h1>
    <p class="subtitle">A clear, data-driven study of shipping routes, delivery speed, and bottlenecks across the US and Canada (2021–2024).</p>
    <div class="badges">
        <span class="badge">10,194 Shipments</span>
        <span class="badge">5,111 Orders</span>
        <span class="badge">5 Factories</span>
        <span class="badge">59 States &amp; Provinces</span>
    </div>
</div>
<div class="kpis">
    <div class="kpi teal"><div class="lbl">Avg Days to Ship</div><div class="val">3.96 d</div><div class="sub">Range: 0 to 11 days</div></div>
    <div class="kpi"><div class="lbl">Ship Mode Impact</div><div class="val">65.6%</div><div class="sub">Distance impact: 0.0%</div></div>
    <div class="kpi red"><div class="lbl">Late (&gt; 5 Days)</div><div class="val">18.0%</div><div class="sub">Standard Class only</div></div>
    <div class="kpi"><div class="lbl">Split Orders</div><div class="val">33.6%</div><div class="sub">56.5% of total sales</div></div>
</div>
{body_html}
<div class="footer">
    Nassau Candy Distributor &bull; Shipping Route Efficiency Research Paper &bull; Companion dashboard: <code>app.py</code>
</div>
</body>
</html>
"""

    html_path = BASE_DIR / "Nassau_Candy_Research_Paper.html"
    pdf_path = BASE_DIR / "Nassau_Candy_Research_Paper.pdf"
    docx_path = BASE_DIR / "Nassau_Candy_Research_Paper.docx"
    tmp_md = BASE_DIR / "_tmp_paper.md"

    html_path.write_text(html, encoding="utf-8")

    # Export PDF via headless Chrome
    subprocess.run(
        [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
         f"--print-to-pdf={pdf_path}", html_path.as_uri()],
        check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )

    # Export editable DOCX via pandoc
    tmp_md.write_text(raw, encoding="utf-8")
    try:
        subprocess.run(
            ["pandoc", tmp_md.name, "-o", docx_path.name, "--standalone"],
            cwd=str(BASE_DIR), check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    finally:
        if tmp_md.exists():
            tmp_md.unlink()

    print(f"PDF:  {pdf_path.name} ({pdf_path.stat().st_size//1024} KB)")
    print(f"DOCX: {docx_path.name} ({docx_path.stat().st_size//1024} KB)")
    print(f"HTML: {html_path.name} ({html_path.stat().st_size//1024} KB)")


if __name__ == "__main__":
    main()
