"""
Clean builder for the two final polished reports:
  1. Nassau_Candy_Research_Paper.{pdf,docx}          (saved at project root)
  2. reports/Executive_Summary_Government.{pdf,docx} (saved in reports/)
"""

from __future__ import annotations

import base64
import re
import subprocess
from pathlib import Path
import markdown


BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

CSS_BASE = """
@page {
    size: letter;
    margin: 0.42in 0.56in 0.44in 0.56in;
}
body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    color: #1E293B;
    font-size: 8.75pt;
    line-height: 1.42;
    margin: 0;
    padding: 0;
    background: #FFFFFF;
}
.cover {
    background: linear-gradient(125deg, #0F172A 0%, #1E40AF 62%, #0D9488 100%);
    color: #FFFFFF;
    padding: 18px 24px 16px 24px;
    border-radius: 10px;
    margin-bottom: 12px;
    break-inside: avoid;
}
.cover .eyebrow {
    font-size: 7.7pt;
    text-transform: uppercase;
    letter-spacing: 0.12em;
    color: #99F6E4;
    font-weight: 700;
    margin-bottom: 6px;
}
.cover h1 {
    font-size: 20pt;
    line-height: 1.18;
    margin: 0 0 7px 0;
    color: #FFFFFF;
    border: none;
    padding: 0;
}
.cover .subtitle {
    font-size: 10.2pt;
    color: #DBEAFE;
    margin: 0 0 10px 0;
}
.cover .badges {
    border-top: 1px solid rgba(255,255,255,0.22);
    padding-top: 8px;
    font-size: 8pt;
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
    gap: 8px;
    margin: 8px 0 14px 0;
    break-inside: avoid;
}
.kpi {
    flex: 1;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-top: 3px solid #2563EB;
    border-radius: 8px;
    padding: 7px 9px;
}
.kpi.teal { border-top-color: #0D9488; }
.kpi.red  { border-top-color: #DC2626; }
.kpi .lbl { font-size: 6.8pt; text-transform: uppercase; letter-spacing: 0.05em; color: #64748B; font-weight: 700; }
.kpi .val { font-size: 13pt; font-weight: 800; color: #0F172A; margin: 2px 0; }
.kpi .sub { font-size: 7.1pt; color: #475569; }
h2 {
    font-size: 11.4pt;
    color: #0F172A;
    margin: 12px 0 5px 0;
    border-bottom: 2px solid #2563EB;
    padding-bottom: 2px;
    page-break-after: avoid;
}
h3 {
    font-size: 9.8pt;
    color: #0D9488;
    margin: 9px 0 3px 0;
    page-break-after: avoid;
}
p { margin: 0 0 5px 0; }
ul, ol { margin: 3px 0 7px 0; padding-left: 18px; }
li { margin-bottom: 3px; }
blockquote {
    margin: 8px 0 10px 0;
    padding: 8px 13px;
    background: #F0F9FF;
    border-left: 4px solid #2563EB;
    border-radius: 4px;
    color: #0F172A;
    font-style: italic;
}
hr { border: none; border-top: 1px solid #E2E8F0; margin: 12px 0; }
table {
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0 12px 0;
    font-size: 8.2pt;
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
tbody td { padding: 5px 7px; border: 1px solid #E2E8F0; }
tbody tr:nth-child(even) { background: #F8FAFC; }
code {
    font-family: "SFMono-Regular", Menlo, Consolas, monospace;
    background: #F1F5F9;
    padding: 1px 4px;
    border-radius: 3px;
    font-size: 8.3pt;
    color: #0F172A;
}
figure {
    margin: 10px 0 12px 0;
    padding: 7px;
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    page-break-inside: avoid;
    text-align: center;
}
figure img { max-width: 100%; height: auto; border-radius: 4px; }
figcaption { font-size: 7.8pt; color: #475569; margin-top: 4px; font-style: italic; }
.footer {
    margin-top: 14px;
    padding-top: 7px;
    border-top: 1px solid #CBD5E1;
    font-size: 7.6pt;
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


def build_doc(md_path: Path, out_pdf: Path, out_docx: Path, eyebrow: str, title: str, subtitle: str, badges: list[str]) -> None:
    raw = md_path.read_text(encoding="utf-8").replace(r"\$", "$")
    lines = raw.splitlines()
    idx = 0
    while idx < len(lines) and (lines[idx].startswith("# ") or lines[idx].startswith("**") or lines[idx].startswith("*") or lines[idx].strip() in ("", "---")):
        idx += 1
    body_html = embed_images(
        markdown.markdown("\n".join(lines[idx:]), extensions=["tables", "fenced_code", "sane_lists"]),
        md_path.parent,
    )
    badges_html = "".join(f'<span class="badge">{b}</span>' for b in badges)
    html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>{title}</title><style>{CSS_BASE}</style></head>
<body>
<div class="cover">
    <div class="eyebrow">{eyebrow}</div>
    <h1>{title}</h1>
    <p class="subtitle">{subtitle}</p>
    <div class="badges">{badges_html}</div>
</div>
<div class="kpis">
    <div class="kpi teal"><div class="lbl">Avg Days to Ship</div><div class="val">3.96 d</div><div class="sub">Range: 0 to 11 days</div></div>
    <div class="kpi"><div class="lbl">Ship Mode Impact</div><div class="val">65.6%</div><div class="sub">Distance impact: 0.0%</div></div>
    <div class="kpi red"><div class="lbl">Late (&gt; 5 Days)</div><div class="val">18.0%</div><div class="sub">Standard Class only</div></div>
    <div class="kpi"><div class="lbl">Split Orders</div><div class="val">33.6%</div><div class="sub">56.5% of total sales</div></div>
</div>
{body_html}
<div class="footer">Nassau Candy Distributor &bull; Shipping Route Efficiency Project &bull; Interactive dashboard: <code>app.py</code></div>
</body>
</html>"""

    tmp_html = out_pdf.with_suffix(".tmp.html")
    tmp_md = md_path.parent / f"_tmp_{md_path.name}"
    tmp_html.write_text(html, encoding="utf-8")
    tmp_md.write_text(raw, encoding="utf-8")
    try:
        subprocess.run(
            [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
             f"--print-to-pdf={out_pdf}", tmp_html.as_uri()],
            check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        subprocess.run(
            ["pandoc", tmp_md.name, "-o", str(out_docx), "--standalone"],
            cwd=str(md_path.parent), check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    finally:
        if tmp_html.exists():
            tmp_html.unlink()
        if tmp_md.exists():
            tmp_md.unlink()
    print(f"Built: {out_pdf.name} ({out_pdf.stat().st_size//1024} KB) & {out_docx.name} ({out_docx.stat().st_size//1024} KB)")


def main() -> None:
    build_doc(
        REPORTS_DIR / "Executive_Summary_Government.md",
        REPORTS_DIR / "Executive_Summary_Government.pdf",
        REPORTS_DIR / "Executive_Summary_Government.docx",
        "Executive Summary &bull; Government Stakeholders",
        "Nassau Candy Freight &amp; Delivery Summary",
        "A clear, plain-language overview of freight reliability, bottlenecks, and smarter delivery options (2021–2024).",
        ["10,194 Shipments", "5,111 Orders", "US + Canada Scope"],
    )


if __name__ == "__main__":
    main()
