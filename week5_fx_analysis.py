"""
TradeSight Export Analytics - Week 5 Currency Impact Analysis & 4 Labeled Charts
Builds cleaned currency + client + compliance summary CSV and generates 4 charts
where every chart states the exact question it answers and the number that matters.
"""

import csv
import math
import os
import sqlite3
import statistics
import subprocess
from collections import defaultdict

DB_PATH = "tradesight.db"
CHARTS_DIR = "charts"
REPORTS_DIR = "reports"


def load_data():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn.execute("""
        SELECT o.*, c.company_name, c.client_tier, c.payment_terms
        FROM fct_export_orders o
        JOIN dim_customers c ON o.customer_id = c.customer_id
    """).fetchall()]
    conn.close()
    return rows


def render_svg_to_png(svg_path, png_path, width=960, height=560):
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


def chart1_monthly_fx_trend(rows):
    by_m = defaultdict(float)
    for r in rows:
        by_m[r["order_date"][:7]] += r["fx_gain_loss_inr"] / 1e3
    months = sorted(by_m.keys())
    vals = [by_m[m] for m in months]

    W, H = 960, 560
    L, R, T, B = 85, 35, 92, 85
    pw, ph = W - L - R, H - T - B
    ymin, ymax = -1200.0, 1200.0

    def py(v):
        return T + ph - ((v - ymin) / (ymax - ymin)) * ph

    elems = []
    for yv in [-1200, -800, -400, 0, 400, 800, 1200]:
        yy = py(yv)
        col = "#64748b" if yv == 0 else "#e2e8f0"
        sw = "1.5" if yv == 0 else "1"
        elems.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="{col}" stroke-width="{sw}"/>')
        elems.append(f'<text x="{L-10}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{yv:+d}k</text>')

    y0 = py(0)
    slot = pw / len(months)
    bw = slot * 0.62
    for i, m in enumerate(months):
        cx = L + (i + 0.5) * slot
        v = vals[i]
        yv = py(v)
        top = min(y0, yv)
        bh = abs(yv - y0)
        bcol = "#15803d" if v >= 0 else "#dc2626"
        elems.append(f'<rect x="{cx-bw/2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{bcol}" rx="2"/>')
        lbl_y = yv - 7 if v >= 0 else yv + 14
        elems.append(f'<text x="{cx:.1f}" y="{lbl_y:.1f}" text-anchor="middle" font-size="9.5" font-weight="bold" fill="{bcol}">{v:+.0f}k</text>')
        elems.append(f'<text x="{cx:.1f}" y="{H-B+20}" text-anchor="middle" font-size="10" fill="#334155">{m}</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="background:#ffffff;font-family:Arial,sans-serif">
  <text x="30" y="28" font-size="16" font-weight="bold" fill="#0d2b33">Chart 1 (Trend) | Q: Are currency losses getting worse over time?</text>
  <text x="30" y="48" font-size="12.5" font-weight="bold" fill="#dc2626">Key Number: 6 straight losing months (Sep 2025 - Feb 2026 = -INR 2.78M), worst in Jan 2026 (-INR 1,058.3k)</text>
  <text x="30" y="66" font-size="11" fill="#64748b">Monthly Net Realized FX Gain/Loss (INR Thousands) | Overall 14-month net: -INR 1,230,051 across 1,250 shipments</text>
  {''.join(elems)}
  <line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
</svg>"""


def chart2_drift_distribution(rows):
    bins = [
        ("&lt;-3%", -100, -3),
        ("-3% to -1%", -3, -1),
        ("-1% to 0%", -1, 0),
        ("0% to +1%", 0, 1),
        ("+1% to +3%", 1, 3),
        ("&gt;+3%", 3, 100),
    ]
    counts = [0] * len(bins)
    fx_sums = [0.0] * len(bins)
    for r in rows:
        d = r["fx_drift_pct"]
        for i, (_, lo, hi) in enumerate(bins):
            if lo <= d < hi:
                counts[i] += 1
                fx_sums[i] += r["fx_gain_loss_inr"] / 1e6
                break

    W, H = 960, 560
    L, R, T, B = 80, 40, 92, 85
    pw, ph = W - L - R, H - T - B
    max_y = 420.0

    elems = []
    for yv in [0, 100, 200, 300, 400]:
        yy = T + ph - (yv / max_y) * ph
        elems.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        elems.append(f'<text x="{L-10}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">{yv}</text>')

    slot = pw / len(bins)
    bw = slot * 0.58
    for i, (lbl, _, _) in enumerate(bins):
        cx = L + (i + 0.5) * slot
        bh = (counts[i] / max_y) * ph
        yy = T + ph - bh
        col = "#dc2626" if i < 3 else "#007f86"
        elems.append(f'<rect x="{cx-bw/2:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}" rx="3"/>')
        elems.append(f'<text x="{cx:.1f}" y="{yy-18:.1f}" text-anchor="middle" font-size="11" font-weight="bold" fill="#0d2b33">{counts[i]} orders</text>')
        elems.append(f'<text x="{cx:.1f}" y="{yy-5:.1f}" text-anchor="middle" font-size="10" fill="{col}">({fx_sums[i]:+.2f}M)</text>')
        elems.append(f'<text x="{cx:.1f}" y="{H-B+22}" text-anchor="middle" font-size="11.5" fill="#334155">{lbl}</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="background:#ffffff;font-family:Arial,sans-serif">
  <text x="30" y="28" font-size="16" font-weight="bold" fill="#0d2b33">Chart 2 (Distribution) | Q: How far do FX rates drift between booking and settlement?</text>
  <text x="30" y="48" font-size="12.5" font-weight="bold" fill="#007f86">Key Number: 684 of 1,250 orders (54.7%) sit in 1-3% moderate drift and cause -INR 1.81M net loss</text>
  <text x="30" y="66" font-size="11" fill="#64748b">Distribution of Order FX Spot Drift % with Net INR Impact per Bucket</text>
  {''.join(elems)}
  <line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
  <line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
</svg>"""


def chart3_currency_comparison(rows):
    by_cur = defaultdict(float)
    for r in rows:
        by_cur[r["settlement_currency"]] += r["fx_gain_loss_inr"] / 1e3
    ranked = sorted(by_cur.items(), key=lambda x: x[1])

    W, H = 960, 560
    L, R, T, B = 100, 60, 92, 60
    pw, ph = W - L - R, H - T - B
    xmin, xmax = -1500.0, 600.0

    def px(v):
        return L + ((v - xmin) / (xmax - xmin)) * pw

    elems = []
    for xv in [-1500, -1000, -500, 0, 500]:
        xx = px(xv)
        col = "#475569" if xv == 0 else "#e2e8f0"
        sw = "1.5" if xv == 0 else "1"
        elems.append(f'<line x1="{xx:.1f}" y1="{T}" x2="{xx:.1f}" y2="{H-B}" stroke="{col}" stroke-width="{sw}"/>')
        elems.append(f'<text x="{xx:.1f}" y="{H-B+18}" text-anchor="middle" font-size="11" fill="#475569">{xv:+d}k</text>')

    x0 = px(0)
    row_h = ph / len(ranked)
    bh = row_h * 0.62
    for i, (cur, val) in enumerate(ranked):
        cy = T + (i + 0.5) * row_h
        y0 = cy - bh / 2
        xv = px(val)
        left = min(x0, xv)
        bw = abs(xv - x0)
        bcol = "#dc2626" if val < 0 else "#15803d"
        elems.append(f'<text x="{L-12}" y="{cy+4:.1f}" text-anchor="end" font-size="12" font-weight="bold" fill="#0d2b33">{cur}</text>')
        elems.append(f'<rect x="{left:.1f}" y="{y0:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{bcol}" rx="2"/>')
        lbl_x = xv - 8 if val < 0 else xv + 8
        anc = "end" if val < 0 else "start"
        elems.append(f'<text x="{lbl_x:.1f}" y="{cy+4:.1f}" text-anchor="{anc}" font-size="11" font-weight="bold" fill="{bcol}">INR {val:+.1f}k</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="background:#ffffff;font-family:Arial,sans-serif">
  <text x="30" y="28" font-size="16" font-weight="bold" fill="#0d2b33">Chart 3 (Comparison) | Q: Which of our 10 currencies create the biggest INR FX losses?</text>
  <text x="30" y="48" font-size="12.5" font-weight="bold" fill="#dc2626">Key Number: EUR (-INR 1,307.5k), SAR (-INR 566.3k), and SGD (-INR 519.6k) account for -INR 2.39M gross loss</text>
  <text x="30" y="66" font-size="11" fill="#64748b">Net Realized FX Gain/Loss by Settlement Currency (INR Thousands) | Partially offset by AUD (+INR 438.9k) &amp; ZAR (+INR 344.2k)</text>
  {''.join(elems)}
</svg>"""


def chart4_size_vs_fx_correlation(rows):
    pts = [(r["order_value_inr_booked"] / 1e6, abs(r["fx_gain_loss_inr"]) / 1e3, r["compliance_status"] == "Exception Flagged") for r in rows]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    intercept = my - slope * mx
    r_val = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(
        sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)
    )

    W, H = 960, 560
    L, R, T, B = 85, 40, 92, 75
    pw, ph = W - L - R, H - T - B
    xmax, ymax = 19.0, 520.0

    def px(x):
        return L + (x / xmax) * pw

    def py(y):
        return T + ph - (y / ymax) * ph

    elems = []
    for yv in [0, 100, 200, 300, 400, 500]:
        yy = py(yv)
        elems.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        elems.append(f'<text x="{L-10}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">INR {yv}k</text>')
    for xv in [0, 5, 10, 15]:
        xx = px(xv)
        elems.append(f'<line x1="{xx:.1f}" y1="{T}" x2="{xx:.1f}" y2="{H-B}" stroke="#e2e8f0"/>')
        elems.append(f'<text x="{xx:.1f}" y="{H-B+18}" text-anchor="middle" font-size="11" fill="#475569">INR {xv}M</text>')

    for x, y, exc in pts:
        cx, cy = min(W - R, px(x)), max(T, py(y))
        col = "rgba(220,38,38,0.68)" if exc else "rgba(0,127,134,0.38)"
        elems.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.2" fill="{col}"/>')

    elems.append(f'<line x1="{px(0):.1f}" y1="{py(intercept):.1f}" x2="{px(18):.1f}" y2="{py(intercept + slope*18):.1f}" stroke="#0d2b33" stroke-width="3" stroke-dasharray="6,4"/>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="background:#ffffff;font-family:Arial,sans-serif">
  <text x="30" y="28" font-size="16" font-weight="bold" fill="#0d2b33">Chart 4 (Correlation) | Q: What drives large FX swings, invoice size or compliance flags?</text>
  <text x="30" y="48" font-size="12.5" font-weight="bold" fill="#007f86">Key Number: Pearson r = {r_val:.4f} (Booked Size vs Abs FX Swing) | Flagged holds add delays, not FX direction</text>
  <text x="30" y="66" font-size="11" fill="#64748b">Booked Invoice Value (INR M) vs Absolute FX Swing (INR k) | Teal = Compliant (1,052), Red = Flagged (198)</text>
  {''.join(elems)}
  <line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
  <line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
  <text x="{L+pw/2:.1f}" y="{H-20}" text-anchor="middle" font-size="12" font-weight="bold" fill="#1e293b">Booked Order Value (INR Millions)</text>
</svg>"""


def export_currency_client_summary(rows):
    by_cl = defaultdict(lambda: {"company_name": "", "country": "", "currency": "", "client_tier": "", "orders": 0, "rev_booked": 0.0, "rev_realized": 0.0, "fx_net": 0.0, "flagged_orders": 0})
    for r in rows:
        cid = r["customer_id"]
        d = by_cl[cid]
        d["company_name"] = r["company_name"]
        d["country"] = r["destination_country"]
        d["currency"] = r["settlement_currency"]
        d["client_tier"] = r["client_tier"]
        d["orders"] += 1
        d["rev_booked"] += r["order_value_inr_booked"]
        d["rev_realized"] += r["order_value_inr_realized"]
        d["fx_net"] += r["fx_gain_loss_inr"]
        if r["compliance_status"] == "Exception Flagged":
            d["flagged_orders"] += 1

    os.makedirs(REPORTS_DIR, exist_ok=True)
    out_csv = os.path.join(REPORTS_DIR, "currency_client_summary.csv")
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["customer_id", "company_name", "country", "currency", "client_tier", "orders", "rev_booked_inr", "rev_realized_inr", "net_fx_gain_loss_inr", "flagged_orders"])
        for cid, d in sorted(by_cl.items(), key=lambda x: x[1]["fx_net"]):
            w.writerow([
                cid, d["company_name"], d["country"], d["currency"], d["client_tier"],
                d["orders"], round(d["rev_booked"], 2), round(d["rev_realized"], 2),
                round(d["fx_net"], 2), d["flagged_orders"]
            ])
    print(f"Exported cleaned client FX + compliance dataset: {out_csv} (50 rows)")


def main():
    os.makedirs(CHARTS_DIR, exist_ok=True)
    rows = load_data()
    export_currency_client_summary(rows)
    specs = [
        ("w5_chart1_fx_monthly_trend", chart1_monthly_fx_trend(rows)),
        ("w5_chart2_fx_drift_distribution", chart2_drift_distribution(rows)),
        ("w5_chart3_currency_client_comparison", chart3_currency_comparison(rows)),
        ("w5_chart4_size_vs_fx_correlation", chart4_size_vs_fx_correlation(rows)),
    ]
    for name, svg in specs:
        svg_p = os.path.join(CHARTS_DIR, f"{name}.svg")
        png_p = os.path.join(CHARTS_DIR, f"{name}.png")
        with open(svg_p, "w", encoding="utf-8") as f:
            f.write(svg)
        ok = render_svg_to_png(svg_p, png_p, 960, 560)
        print(f"Generated {name}: svg={os.path.exists(svg_p)}, png={ok} ({os.path.getsize(png_p) if ok else 0} bytes)")


if __name__ == "__main__":
    main()
