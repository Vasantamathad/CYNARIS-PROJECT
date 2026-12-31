"""
TradeSight Export Analytics - Week 6 Client Profitability Ranked Analysis & 4 Labeled Charts
Builds cleaned 50-client profitability ranking CSV from tradesight.db / da_b2b_orders.csv
and generates 4 charts labeled with the question answered and key number.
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


def load_ranked_clients():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = [dict(r) for r in conn.execute("""
        SELECT
            c.customer_id,
            c.company_name,
            c.country,
            c.client_tier,
            c.payment_terms,
            c.credit_limit_usd,
            COUNT(o.order_id) AS orders,
            ROUND(SUM(o.order_value_inr_realized), 2) AS realized_revenue_inr,
            ROUND(SUM(o.cogs_inr), 2) AS cogs_inr,
            ROUND(SUM(o.shipping_cost_inr), 2) AS shipping_cost_inr,
            ROUND(SUM(o.customs_handling_inr), 2) AS customs_cost_inr,
            ROUND(SUM(o.fx_gain_loss_inr), 2) AS net_fx_inr,
            ROUND(SUM(o.gross_profit_inr), 2) AS gross_profit_inr,
            ROUND(SUM(o.gross_profit_inr) / SUM(o.order_value_inr_realized) * 100.0, 2) AS margin_pct,
            SUM(CASE WHEN o.compliance_status = 'Exception Flagged' THEN 1 ELSE 0 END) AS flagged_orders,
            ROUND(
                SUM(CASE WHEN o.shipment_status = 'Delivered On-Time' THEN 1.0 ELSE 0.0 END) * 100.0 /
                NULLIF(SUM(CASE WHEN o.actual_delivery_date IS NOT NULL THEN 1.0 ELSE 0.0 END), 0),
                2
            ) AS otd_pct,
            COALESCE(s.segment_name, 'Unassigned') AS segment_name
        FROM fct_export_orders o
        JOIN dim_customers c ON o.customer_id = c.customer_id
        LEFT JOIN agg_client_segments s ON c.customer_id = s.customer_id
        GROUP BY c.customer_id
        ORDER BY gross_profit_inr DESC;
    """).fetchall()]
    conn.close()

    total_profit = sum(r["gross_profit_inr"] for r in rows)
    cum = 0.0
    for idx, r in enumerate(rows, 1):
        cum += r["gross_profit_inr"]
        r["profit_rank"] = idx
        r["profit_share_pct"] = round(r["gross_profit_inr"] / total_profit * 100.0, 2)
        r["cumulative_profit_pct"] = round(cum / total_profit * 100.0, 2)
    return rows


def export_ranked_csv(rows):
    os.makedirs(REPORTS_DIR, exist_ok=True)
    out_path = os.path.join(REPORTS_DIR, "client_profitability_ranked.csv")
    fields = [
        "profit_rank", "customer_id", "company_name", "country", "client_tier",
        "payment_terms", "credit_limit_usd", "orders", "realized_revenue_inr",
        "cogs_inr", "shipping_cost_inr", "customs_cost_inr", "net_fx_inr",
        "gross_profit_inr", "margin_pct", "profit_share_pct", "cumulative_profit_pct",
        "otd_pct", "flagged_orders", "segment_name",
    ]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print(f"Exported {out_path} ({len(rows)} ranked clients)")


def render_svg_to_png(svg_path, png_path, width=960, height=580):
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


def chart1_top_vs_bottom(rows):
    top10 = rows[:10]
    bot10 = rows[-10:]
    combined = top10 + bot10

    W, H = 960, 620
    L, R, T, B = 240, 85, 92, 50
    pw, ph = W - L - R, H - T - B
    max_p = 28.0

    elems = []
    for xv in [0, 5, 10, 15, 20, 25]:
        xx = L + (xv / max_p) * pw
        elems.append(f'<line x1="{xx:.1f}" y1="{T}" x2="{xx:.1f}" y2="{H-B}" stroke="#e2e8f0"/>')
        elems.append(f'<text x="{xx:.1f}" y="{H-B+18}" text-anchor="middle" font-size="11" fill="#475569">INR {xv}M</text>')

    row_h = ph / len(combined)
    bh = row_h * 0.68
    for i, c in enumerate(combined):
        cy = T + (i + 0.5) * row_h
        y0 = cy - bh / 2
        val = c["gross_profit_inr"] / 1e6
        bw = (val / max_p) * pw
        col = "#007f86" if i < 10 else "#dc2626"
        if i == 0:
            col = "#0d2b33"
        tier_s = c["client_tier"].split(" - ")[1] if " - " in c["client_tier"] else c["client_tier"]
        lbl = f"#{c['profit_rank']} {c['company_name']} ({tier_s})".replace("&", "&amp;")
        elems.append(f'<text x="{L-10}" y="{cy+4:.1f}" text-anchor="end" font-size="10.5" fill="#1e293b">{lbl}</text>')
        elems.append(f'<rect x="{L}" y="{y0:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}" rx="2"/>')
        elems.append(f'<text x="{L+bw+6:.1f}" y="{cy+4:.1f}" font-size="10" font-weight="bold" fill="{col}">INR {val:.2f}M ({c["margin_pct"]:.1f}%)</text>')

    sep_y = T + 10 * row_h
    elems.append(f'<line x1="25" y1="{sep_y:.1f}" x2="{W-25}" y2="{sep_y:.1f}" stroke="#94a3b8" stroke-dasharray="4,4"/>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="background:#ffffff;font-family:Arial,sans-serif">
  <text x="25" y="28" font-size="16" font-weight="bold" fill="#0d2b33">Chart 1 (Comparison) | Q: Who are our Top 10 and Bottom 10 clients by Gross Profit?</text>
  <text x="25" y="48" font-size="12.5" font-weight="bold" fill="#007f86">Key Number: #1 Aussie Bulk (INR 25.74M) generates 9.6x more profit than #50 Great Lakes (INR 2.67M)</text>
  <text x="25" y="66" font-size="11" fill="#64748b">Ranked by Total Gross Profit (INR Millions) | Note: 3 of the Top 5 clients sit in Tier 4 Growth</text>
  {''.join(elems)}
  <line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
</svg>"""


def chart2_pareto_curve(rows):
    W, H = 960, 560
    L, R, T, B = 80, 65, 92, 75
    pw, ph = W - L - R, H - T - B
    max_p = 28.0

    def px(rank):
        return L + ((rank - 1) / (len(rows) - 1)) * pw

    def py_bar(val):
        return T + ph - (val / max_p) * ph

    def py_cum(pct):
        return T + ph - (pct / 100.0) * ph

    elems = []
    for pct in [0, 20, 40, 60, 80, 100]:
        yy = py_cum(pct)
        elems.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        elems.append(f'<text x="{W-R+8}" y="{yy+4:.1f}" font-size="11" fill="#475569">{pct}%</text>')
    for pv in [0, 7, 14, 21, 28]:
        yy = py_bar(pv)
        elems.append(f'<text x="{L-10}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">INR {pv}M</text>')

    bw = pw / len(rows) * 0.72
    cum_pts = []
    for r in rows:
        rk = r["profit_rank"]
        cx = px(rk)
        bh = (r["gross_profit_inr"] / 1e6 / max_p) * ph
        yy = T + ph - bh
        col = "#0d2b33" if rk <= 10 else ("#007f86" if rk <= 20 else "#94a3b8")
        elems.append(f'<rect x="{cx-bw/2:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{col}"/>')
        cum_pts.append(f"{cx:.1f},{py_cum(r['cumulative_profit_pct']):.1f}")
        if rk in [1, 10, 20, 30, 40, 50]:
            elems.append(f'<text x="{cx:.1f}" y="{H-B+18}" text-anchor="middle" font-size="11" fill="#334155">#{rk}</text>')

    elems.append(f'<polyline fill="none" stroke="#9abf00" stroke-width="3" points="{" ".join(cum_pts)}"/>')
    # Highlight #10 and #20 markers
    for target in [10, 20]:
        r = rows[target - 1]
        cx, cy = px(target), py_cum(r["cumulative_profit_pct"])
        elems.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="5.5" fill="#dc2626"/>')
        lbl_y_off = -14 if target == 10 else -10
        elems.append(f'<rect x="{cx+6:.1f}" y="{cy+lbl_y_off-12:.1f}" width="92" height="16" rx="3" fill="#ffffff" opacity="0.9"/>')
        elems.append(f'<text x="{cx+10:.1f}" y="{cy+lbl_y_off:.1f}" font-size="11" font-weight="bold" fill="#dc2626">Top {target}: {r["cumulative_profit_pct"]:.2f}%</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="background:#ffffff;font-family:Arial,sans-serif">
  <text x="30" y="28" font-size="16" font-weight="bold" fill="#0d2b33">Chart 2 (Trend / Pareto) | Q: How concentrated is gross profit across our 50 B2B clients?</text>
  <text x="30" y="48" font-size="12.5" font-weight="bold" fill="#dc2626">Key Number: Top 10 clients (20%) generate 37.44% (INR 185.23M); Top 20 earn 59.96% (INR 296.66M)</text>
  <text x="30" y="66" font-size="11" fill="#64748b">Client Profit Rank (#1 to #50) vs Cumulative Profit Share % | Bottom 10 accounts generate 9.40%</text>
  {''.join(elems)}
  <line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
  <line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
  <text x="{L+pw/2:.1f}" y="{H-25}" text-anchor="middle" font-size="12" font-weight="bold" fill="#1e293b">Client Rank by Total Gross Profit (#1 Highest to #50 Lowest)</text>
</svg>"""


def chart3_tier_misalignment(rows):
    by_tier = defaultdict(list)
    for r in rows:
        by_tier[r["client_tier"]].append(r["gross_profit_inr"] / 1e6)

    order = ["Tier 1 - Strategic", "Tier 2 - Enterprise", "Tier 3 - Mid-Market", "Tier 4 - Growth"]
    W, H = 960, 560
    L, R, T, B = 95, 40, 92, 85
    pw, ph = W - L - R, H - T - B
    max_y = 28.0

    def py(v):
        return T + ph - (v / max_y) * ph

    elems = []
    for yv in [0, 5, 10, 15, 20, 25]:
        yy = py(yv)
        elems.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        elems.append(f'<text x="{L-10}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">INR {yv}M</text>')

    slot = pw / len(order)
    bw = slot * 0.45
    for i, tier in enumerate(order):
        vals = by_tier[tier]
        mean_v = statistics.mean(vals)
        min_v, max_v = min(vals), max(vals)
        cx = L + (i + 0.5) * slot
        col = "#9abf00" if "Tier 4" in tier else ("#007f86" if "Tier 2" in tier else "#64748b")
        y_m = py(mean_v)
        elems.append(f'<rect x="{cx-bw/2:.1f}" y="{y_m:.1f}" width="{bw:.1f}" height="{T+ph-y_m:.1f}" fill="{col}" opacity="0.85" rx="3"/>')
        # Individual client dots overlaid to show full distribution
        for j, v in enumerate(sorted(vals)):
            ox = cx + ((j % 5) - 2) * 8
            elems.append(f'<circle cx="{ox:.1f}" cy="{py(v):.1f}" r="4.2" fill="#0d2b33" opacity="0.72"/>')
        elems.append(f'<text x="{cx:.1f}" y="{py(max_v)-12:.1f}" text-anchor="middle" font-size="11.5" font-weight="bold" fill="#0d2b33">Avg: INR {mean_v:.2f}M (n={len(vals)})</text>')
        elems.append(f'<text x="{cx:.1f}" y="{H-B+22}" text-anchor="middle" font-size="12" font-weight="bold" fill="#1e293b">{tier}</text>')
        elems.append(f'<text x="{cx:.1f}" y="{H-B+38}" text-anchor="middle" font-size="10.5" fill="#64748b">Range: {min_v:.1f}M - {max_v:.1f}M</text>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="background:#ffffff;font-family:Arial,sans-serif">
  <text x="30" y="28" font-size="16" font-weight="bold" fill="#0d2b33">Chart 3 (Distribution) | Q: Do CRM client tiers match actual client gross profitability?</text>
  <text x="30" y="48" font-size="12.5" font-weight="bold" fill="#007f86">Key Number: Tier 4 Growth averages INR 12.02M profit/client vs Tier 1 Strategic at INR 8.72M (+37.8% higher)</text>
  <text x="30" y="66" font-size="11" fill="#64748b">Mean Client Profit (Bars) &amp; All 50 Individual Client Distributions (Dots) by Assigned CRM Tier</text>
  {''.join(elems)}
  <line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
  <line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
</svg>"""


def chart4_orders_vs_profit(rows):
    xs = [r["orders"] for r in rows]
    ys = [r["gross_profit_inr"] / 1e6 for r in rows]
    mx, my = statistics.mean(xs), statistics.mean(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    intercept = my - slope * mx
    r_val = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / math.sqrt(
        sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)
    )

    W, H = 960, 560
    L, R, T, B = 85, 40, 92, 75
    pw, ph = W - L - R, H - T - B
    xmin, xmax = 10.0, 44.0
    ymax = 28.0

    def px(x):
        return L + ((x - xmin) / (xmax - xmin)) * pw

    def py(y):
        return T + ph - (y / ymax) * ph

    elems = []
    for yv in [0, 5, 10, 15, 20, 25]:
        yy = py(yv)
        elems.append(f'<line x1="{L}" y1="{yy:.1f}" x2="{W-R}" y2="{yy:.1f}" stroke="#e2e8f0"/>')
        elems.append(f'<text x="{L-10}" y="{yy+4:.1f}" text-anchor="end" font-size="11" fill="#475569">INR {yv}M</text>')
    for xv in [10, 15, 20, 25, 30, 35, 40]:
        xx = px(xv)
        elems.append(f'<line x1="{xx:.1f}" y1="{T}" x2="{xx:.1f}" y2="{H-B}" stroke="#e2e8f0"/>')
        elems.append(f'<text x="{xx:.1f}" y="{H-B+18}" text-anchor="middle" font-size="11" fill="#475569">{xv} orders</text>')

    seg_colors = {
        "Cluster A: Core High-Value Champions": "#0d2b33",
        "Cluster B: Core Volume Steady Anchors": "#007f86",
        "Cluster C: High-Margin Compliance-Friction": "#dc2626",
        "Cluster D: Cooling / High-Recency Accounts": "#f59e0b",
    }
    for r in rows:
        cx, cy = px(r["orders"]), py(r["gross_profit_inr"] / 1e6)
        col = seg_colors.get(r["segment_name"], "#64748b")
        elems.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6" fill="{col}" opacity="0.82"/>')
        if r["profit_rank"] in [1, 2, 3, 50]:
            dy = 14 if r["profit_rank"] == 3 else -6
            dx = -4 if r["profit_rank"] == 2 else 8
            elems.append(f'<text x="{cx+dx:.1f}" y="{cy+dy:.1f}" font-size="10" font-weight="bold" fill="#0d2b33">#{r["profit_rank"]} {r["company_name"].split()[0]}</text>')

    elems.append(f'<line x1="{px(12):.1f}" y1="{py(intercept+slope*12):.1f}" x2="{px(41):.1f}" y2="{py(intercept+slope*41):.1f}" stroke="#0d2b33" stroke-width="2.5" stroke-dasharray="6,4"/>')

    # Legend
    ly = 98
    for lbl, col in [("Champions (7)", "#0d2b33"), ("Steady Anchors (23)", "#007f86"), ("Compliance-Friction (13)", "#dc2626"), ("Cooling Accounts (7)", "#f59e0b")]:
        elems.append(f'<circle cx="{L+16}" cy="{ly}" r="5" fill="{col}"/>')
        elems.append(f'<text x="{L+26}" y="{ly+4}" font-size="11" fill="#1e293b">{lbl}</text>')
        ly += 18

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" style="background:#ffffff;font-family:Arial,sans-serif">
  <text x="30" y="28" font-size="16" font-weight="bold" fill="#0d2b33">Chart 4 (Correlation) | Q: How strongly does order frequency predict client Gross Profit?</text>
  <text x="30" y="48" font-size="12.5" font-weight="bold" fill="#007f86">Key Number: Pearson r = {r_val:.4f} (Orders vs Client Profit) | 7 Champions drive 28.0% of portfolio profit</text>
  <text x="30" y="66" font-size="11" fill="#64748b">Total Orders vs Total Gross Profit (INR Millions) across all 50 B2B Accounts colored by K-Means Cluster</text>
  {''.join(elems)}
  <line x1="{L}" y1="{T}" x2="{L}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
  <line x1="{L}" y1="{H-B}" x2="{W-R}" y2="{H-B}" stroke="#94a3b8" stroke-width="1.5"/>
  <text x="{L+pw/2:.1f}" y="{H-20}" text-anchor="middle" font-size="12" font-weight="bold" fill="#1e293b">Total Shipments per Client (da_b2b_orders.csv / p134_shipments.csv)</text>
</svg>"""


def main():
    os.makedirs(CHARTS_DIR, exist_ok=True)
    rows = load_ranked_clients()
    export_ranked_csv(rows)
    specs = [
        ("w6_chart1_top10_vs_bottom10_clients", chart1_top_vs_bottom(rows), 960, 620),
        ("w6_chart2_pareto_profit_concentration", chart2_pareto_curve(rows), 960, 560),
        ("w6_chart3_tier_profit_misalignment", chart3_tier_misalignment(rows), 960, 560),
        ("w6_chart4_orders_vs_profit_clusters", chart4_orders_vs_profit(rows), 960, 560),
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
