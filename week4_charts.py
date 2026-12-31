"""
TradeSight Export Analytics - Week 4 Core Analysis & 4 Visual Charts (Python)
Generates 4 publication-ready SVG & PNG charts directly from da_b2b_orders.csv:
  1. Trend: Monthly Realized Revenue & Gross Profit (Jan 2025 - Feb 2026)
  2. Distribution: Gross Margin % Distribution (Compliant vs Flagged)
  3. Comparison: 12-Country Realized Revenue & Net FX Impact
  4. Correlation: FX Drift % vs Gross Profit Margin % (r = 0.2431, p < 0.0001)

Pure Python standard library + Microsoft Edge headless SVG-to-PNG rendering.
"""

import csv
import math
import os
import statistics
import subprocess
from collections import defaultdict

CSV_PATH = "da_b2b_orders.csv"
CHARTS_DIR = "charts"


def load_orders():
    with open(CSV_PATH, "r", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def render_svg_to_png(svg_path, png_path, width=960, height=540):
    edges = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    edge = next((p for p in edges if os.path.exists(p)), None)
    if not edge:
        return False
    abs_svg = os.path.abspath(svg_path).replace("\\", "/")
    abs_png = os.path.abspath(png_path)
    cmd = (
        f'"{edge}" --headless --disable-gpu --hide-scrollbars '
        f'--window-size={width},{height} --screenshot="{abs_png}" "file:///{abs_svg}"'
    )
    subprocess.run(cmd, shell=True, capture_output=True, timeout=30)
    return os.path.exists(abs_png) and os.path.getsize(abs_png) > 1000


def build_trend_chart(orders):
    by_m = defaultdict(lambda: {"rev": 0.0, "prof": 0.0})
    for r in orders:
        ym = r["order_date"][:7]
        by_m[ym]["rev"] += float(r["order_value_inr_realized"]) / 1e6
        by_m[ym]["prof"] += float(r["gross_profit_inr"]) / 1e6
    months = sorted(by_m.keys())
    revs = [by_m[m]["rev"] for m in months]
    profs = [by_m[m]["prof"] for m in months]

    W, H = 960, 540
    L, R, T, B = 80, 40, 75, 85
    pw, ph = W - L - R, H - T - B
    max_y = 200.0

    def px(i):
        return L + (i / (len(months) - 1)) * pw

    def py(val):
        return T + ph - (val / max_y) * ph

    grid = []
    for yv in [0, 50, 100, 150, 200]:
        yy = py(yv)
        grid.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        grid.append(f'<text x="{L-10}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">INR {yv}M</text>')

    rev_pts = " ".join(f"{px(i):.1f},{py(v):.1f}" for i, v in enumerate(revs))
    prof_pts = " ".join(f"{px(i):.1f},{py(v):.1f}" for i, v in enumerate(profs))
    area_pts = f"{px(0):.1f},{py(0):.1f} {rev_pts} {px(len(months)-1):.1f},{py(0):.1f}"

    dots_and_labels = []
    for i, m in enumerate(months):
        cx, cy_r, cy_p = px(i), py(revs[i]), py(profs[i])
        dots_and_labels.append(f'<circle cx="{cx:.1f}" cy="{cy_r:.1f}" r="4.5" fill="#007f86"/>')
        dots_and_labels.append(f'<circle cx="{cx:.1f}" cy="{cy_p:.1f}" r="4" fill="#9abf00"/>')
        anchor = "start" if i == 0 else ("end" if i == len(months) - 1 else "middle")
        dots_and_labels.append(f'<text x="{cx:.1f}" y="{cy_r-9:.1f}" text-anchor="{anchor}" font-size="10" fill="#0d2b33">{revs[i]:.0f}M</text>')
        dots_and_labels.append(f'<text x="{cx:.1f}" y="{H-B+20}" text-anchor="middle" font-size="10" fill="#334155">{m}</text>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="background:#ffffff;font-family:Arial,sans-serif">
  <text x="{L}" y="32" font-size="18" font-weight="bold" fill="#0d2b33">Chart 1 (Trend): Monthly Realized Revenue vs. Gross Profit (14 Months)</text>
  <text x="{L}" y="52" font-size="12" fill="#64748b">Source: da_b2b_orders.csv (n=1,250 shipments) | Peak month: Dec 2025 (INR 184.42M)</text>
  {''.join(grid)}
  <line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
  <line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
  <polygon points="{area_pts}" fill="rgba(0,127,134,0.10)"/>
  <polyline fill="none" stroke="#007f86" stroke-width="3" points="{rev_pts}"/>
  <polyline fill="none" stroke="#9abf00" stroke-width="3" points="{prof_pts}"/>
  {''.join(dots_and_labels)}
  <rect x="{W-250}" y="22" width="14" height="4" fill="#007f86"/>
  <text x="{W-230}" y="27" font-size="11" fill="#0d2b33">Realized Revenue (INR M)</text>
  <rect x="{W-250}" y="40" width="14" height="4" fill="#9abf00"/>
  <text x="{W-230}" y="45" font-size="11" fill="#0d2b33">Gross Profit (INR M)</text>
</svg>"""
    return svg


def build_distribution_chart(orders):
    bins = [
        ("<20%", -100, 20),
        ("20-25%", 20, 25),
        ("25-30%", 25, 30),
        ("30-35%", 30, 35),
        ("35-40%", 35, 40),
        (">=40%", 40, 200),
    ]
    comp_counts = [0] * len(bins)
    flag_counts = [0] * len(bins)
    for r in orders:
        m = float(r["profit_margin_pct"])
        is_exc = r["compliance_status"] == "Exception Flagged"
        for idx, (_, lo, hi) in enumerate(bins):
            if lo <= m < hi:
                if is_exc:
                    flag_counts[idx] += 1
                else:
                    comp_counts[idx] += 1
                break

    W, H = 960, 540
    L, R, T, B = 80, 40, 75, 85
    pw, ph = W - L - R, H - T - B
    max_y = 500.0
    bw = pw / len(bins) * 0.56

    elems = []
    for yv in [0, 100, 200, 300, 400, 500]:
        yy = T + ph - (yv / max_y) * ph
        elems.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        elems.append(f'<text x="{L-10}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{yv}</text>')

    for idx, (lbl, _, _) in enumerate(bins):
        cx = L + (idx + 0.5) * (pw / len(bins))
        x0 = cx - bw / 2
        hc = (comp_counts[idx] / max_y) * ph
        hf = (flag_counts[idx] / max_y) * ph
        yc = T + ph - hc
        yf = yc - hf
        elems.append(f'<rect x="{x0:.1f}" y="{yc:.1f}" width="{bw:.1f}" height="{hc:.1f}" fill="#007f86"/>')
        elems.append(f'<rect x="{x0:.1f}" y="{yf:.1f}" width="{bw:.1f}" height="{hf:.1f}" fill="#ef4444"/>')
        tot = comp_counts[idx] + flag_counts[idx]
        elems.append(f'<text x="{cx:.1f}" y="{yf-6:.1f}" text-anchor="middle" font-size="11" font-weight="bold" fill="#0d2b33">{tot} ({flag_counts[idx]} exc)</text>')
        lbl_esc = lbl.replace("<", "&lt;").replace(">", "&gt;")
        elems.append(f'<text x="{cx:.1f}" y="{H-B+22}" text-anchor="middle" font-size="12" fill="#334155">{lbl_esc}</text>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="background:#ffffff;font-family:Arial,sans-serif">
  <text x="{L}" y="30" font-size="16" font-weight="bold" fill="#0d2b33">Chart 2 (Distribution): Gross Margin % by Compliance Status</text>
  <text x="{L}" y="50" font-size="12" fill="#64748b">Compliant Mean: 30.94% (n=1,052) vs. Flagged Mean: 27.47% (n=198) | Tail &lt;20% has 28 orders</text>
  {''.join(elems)}
  <line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
  <line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
  <rect x="{W-215}" y="18" width="12" height="12" fill="#007f86"/>
  <text x="{W-197}" y="28" font-size="11" fill="#0d2b33">Compliant Orders (1,052)</text>
  <rect x="{W-215}" y="36" width="12" height="12" fill="#ef4444"/>
  <text x="{W-197}" y="46" font-size="11" fill="#0d2b33">Compliance Flagged (198)</text>
</svg>"""
    return svg


def build_comparison_chart(orders):
    by_c = defaultdict(lambda: {"rev": 0.0, "fx": 0.0})
    for r in orders:
        c = r["destination_country"]
        by_c[c]["rev"] += float(r["order_value_inr_realized"]) / 1e6
        by_c[c]["fx"] += float(r["fx_gain_loss_inr"]) / 1e3
    ranked = sorted(by_c.items(), key=lambda x: x[1]["rev"], reverse=True)

    W, H = 960, 560
    L, R, T, B = 155, 110, 75, 45
    pw, ph = W - L - R, H - T - B
    max_rev = 210.0

    elems = []
    for xv in [0, 50, 100, 150, 200]:
        xx = L + (xv / max_rev) * pw
        elems.append(f'<line x1="{xx:.1f}" y1="{T}" x2="{xx:.1f}" y2="{H-B}" stroke="#e2e8f0"/>')
        elems.append(f'<text x="{xx:.1f}" y="{H-B+18}" text-anchor="middle" font-size="11" fill="#475569">INR {xv}M</text>')

    row_h = ph / len(ranked)
    bh = row_h * 0.62
    for idx, (c, vals) in enumerate(ranked):
        cy = T + (idx + 0.5) * row_h
        y0 = cy - bh / 2
        bw = (vals["rev"] / max_rev) * pw
        fx_col = "#15803d" if vals["fx"] >= 0 else "#dc2626"
        fx_str = f"{vals['fx']:+.1f}k FX"
        bar_col = "#0d2b33" if idx == 0 else "#007f86"
        elems.append(f'<text x="{L-10}" y="{cy+4:.1f}" text-anchor="end" font-size="11.5" font-weight="bold" fill="#1e293b">{c}</text>')
        elems.append(f'<rect x="{L}" y="{y0:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{bar_col}" rx="2"/>')
        elems.append(f'<text x="{L+bw+8:.1f}" y="{cy+4:.1f}" font-size="11" fill="#0d2b33">INR {vals["rev"]:.2f}M</text>')
        elems.append(f'<text x="{W-12}" y="{cy+4:.1f}" text-anchor="end" font-size="11" font-weight="bold" fill="{fx_col}">{fx_str}</text>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="background:#ffffff;font-family:Arial,sans-serif">
  <text x="30" y="32" font-size="18" font-weight="bold" fill="#0d2b33">Chart 3 (Comparison): 12-Country Realized Revenue &amp; Net FX Impact</text>
  <text x="30" y="52" font-size="12" fill="#64748b">Japan leads revenue (INR 189.23M); France (-INR 799.3k) &amp; Germany (-INR 682.2k) drive largest FX losses</text>
  {''.join(elems)}
  <line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
</svg>"""
    return svg


def build_correlation_chart(orders):
    pts = []
    for r in orders:
        bfx = float(r["booking_fx_rate"])
        sfx = float(r["settlement_fx_rate"])
        drift = ((sfx - bfx) / bfx) * 100.0
        margin = float(r["profit_margin_pct"])
        pts.append((drift, margin, r["compliance_status"] == "Exception Flagged"))

    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    intercept = my - slope * mx
    r_val = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(
        sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)
    )

    W, H = 960, 540
    L, R, T, B = 80, 40, 75, 80
    pw, ph = W - L - R, H - T - B
    xmin, xmax = -6.0, 6.0
    ymin, ymax = -15.0, 50.0

    def px(x):
        return L + ((x - xmin) / (xmax - xmin)) * pw

    def py(y):
        return T + ph - ((y - ymin) / (ymax - ymin)) * ph

    elems = []
    for yv in [-10, 0, 10, 20, 30, 40, 50]:
        yy = py(yv)
        elems.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        elems.append(f'<text x="{L-10}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{yv}%</text>')
    for xv in [-6, -4, -2, 0, 2, 4, 6]:
        xx = px(xv)
        elems.append(f'<line x1="{xx:.1f}" y1="{T}" x2="{xx:.1f}" y2="{H-B}" stroke="#e2e8f0"/>')
        elems.append(f'<text x="{xx:.1f}" y="{H-B+18}" text-anchor="middle" font-size="11" fill="#475569">{xv:+d}%</text>')

    # Draw points
    for x, y, exc in pts:
        cx = max(L, min(W - R, px(x)))
        cy = max(T, min(H - B, py(y)))
        col = "rgba(239,68,68,0.65)" if exc else "rgba(0,127,134,0.38)"
        elems.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.2" fill="{col}"/>')

    # Regression line
    x1, x2 = -5.5, 5.5
    y1, y2 = intercept + slope * x1, intercept + slope * x2
    elems.append(f'<line x1="{px(x1):.1f}" y1="{py(y1):.1f}" x2="{px(x2):.1f}" y2="{py(y2):.1f}" stroke="#0d2b33" stroke-width="3" stroke-dasharray="6,4"/>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="background:#ffffff;font-family:Arial,sans-serif">
  <text x="{L}" y="32" font-size="18" font-weight="bold" fill="#0d2b33">Chart 4 (Correlation): FX Spot Drift % vs. Gross Profit Margin % (n=1,250)</text>
  <text x="{L}" y="52" font-size="12" fill="#64748b">Pearson r = {r_val:.4f} (p &lt; 0.0001) | OLS Slope: +{slope:.2f} pp margin per +1% favorable FX drift</text>
  {''.join(elems)}
  <line x1="{px(0):.1f}" y1="{T}" x2="{px(0):.1f}" y2="{H-B}" stroke="#64748b" stroke-width="1.2"/>
  <text x="{L+pw/2:.1f}" y="{H-25}" text-anchor="middle" font-size="12" font-weight="bold" fill="#1e293b">FX Spot Rate Drift % (Settlement vs. Booking)</text>
  <text x="22" y="{T+ph/2:.1f}" text-anchor="middle" font-size="12" font-weight="bold" fill="#1e293b" transform="rotate(-90, 22, {T+ph/2:.1f})">Gross Profit Margin %</text>
</svg>"""
    return svg


def main():
    os.makedirs(CHARTS_DIR, exist_ok=True)
    orders = load_orders()
    specs = [
        ("chart1_monthly_trend", build_trend_chart(orders), 960, 540),
        ("chart2_margin_distribution", build_distribution_chart(orders), 960, 540),
        ("chart3_country_comparison", build_comparison_chart(orders), 960, 560),
        ("chart4_fx_margin_correlation", build_correlation_chart(orders), 960, 540),
    ]
    for name, svg, w, h in specs:
        svg_p = os.path.join(CHARTS_DIR, f"{name}.svg")
        png_p = os.path.join(CHARTS_DIR, f"{name}.png")
        with open(svg_p, "w", encoding="utf-8") as f:
            f.write(svg)
        ok = render_svg_to_png(svg_p, png_p, w, h)
        print(f"Generated {name}: svg={os.path.exists(svg_p)}, png={ok} ({os.path.getsize(png_p) if ok else 0} bytes)")


if __name__ == "__main__":
    main()
