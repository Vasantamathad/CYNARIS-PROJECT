"""
TradeSight Export Analytics - Automated Weekly Compliance Exception Report
Cynaris Solutions Learning Path | Capstone Project (Data Analyst Intern)

Generates a weekly compliance exception digest from tradesight.db covering all
flagged shipments, root-cause breakdown, customs handling cost exposure, and
high-risk trade lanes, and dispatches it via SMTP when credentials are set.

Usage:
  Dry-run (generate digest files without sending):
    python weekly_compliance_report.py

  Live SMTP Email Dispatch (requires environment variables):
    set SMTP_HOST=smtp.gmail.com
    set SMTP_PORT=587
    set SMTP_USER=your_email@example.com
    set SMTP_PASSWORD=your_app_password
    set REPORT_RECIPIENTS=cro@tradesight.example,ops@tradesight.example
    python weekly_compliance_report.py --send
"""

import argparse
import os
import smtplib
import sqlite3
from datetime import datetime
from email.message import EmailMessage

DB_PATH = "tradesight.db"
REPORTS_DIR = "reports"


def fetch_compliance_summary(db_path=DB_PATH):
    """Query flagged shipments and summary metrics from the Star Schema warehouse."""
    if not os.path.exists(db_path):
        raise FileNotFoundError(f"{db_path} not found. Run `python pipeline.py` first.")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    overall = dict(cur.execute("""
        SELECT
            COUNT(*) AS total_orders,
            SUM(CASE WHEN compliance_status = 'Exception Flagged' THEN 1 ELSE 0 END) AS flagged_orders,
            ROUND(SUM(CASE WHEN compliance_status = 'Exception Flagged' THEN 1.0 ELSE 0.0 END) * 100.0 / COUNT(*), 2) AS exception_rate_pct,
            ROUND(SUM(CASE WHEN compliance_status = 'Exception Flagged' THEN customs_handling_inr ELSE 0 END), 2) AS flagged_customs_cost_inr,
            ROUND(AVG(CASE WHEN compliance_status = 'Exception Flagged' THEN compliance_delay_days END), 2) AS avg_delay_days,
            SUM(CASE WHEN compliance_status = 'Exception Flagged' THEN compliance_delay_days ELSE 0 END) AS total_delay_days
        FROM fct_export_orders;
    """).fetchone())

    by_flag_type = [dict(r) for r in cur.execute("""
        SELECT
            compliance_flag_type,
            compliance_risk_level,
            COUNT(*) AS shipment_count,
            ROUND(AVG(compliance_delay_days), 1) AS avg_delay_days,
            ROUND(SUM(customs_handling_inr), 2) AS customs_cost_inr,
            ROUND(SUM(order_value_inr_realized), 2) AS revenue_at_risk_inr
        FROM fct_export_orders
        WHERE compliance_status = 'Exception Flagged'
        GROUP BY compliance_flag_type, compliance_risk_level
        ORDER BY shipment_count DESC;
    """).fetchall()]

    top_delayed_orders = [dict(r) for r in cur.execute("""
        SELECT
            o.order_id,
            o.order_date,
            c.company_name,
            o.destination_country,
            p.category,
            o.compliance_flag_type,
            o.compliance_risk_level,
            o.compliance_delay_days,
            ROUND(o.customs_handling_inr, 2) AS customs_handling_inr
        FROM fct_export_orders o
        JOIN dim_customers c ON o.customer_id = c.customer_id
        JOIN dim_products p ON o.product_id = p.product_id
        WHERE o.compliance_status = 'Exception Flagged'
        ORDER BY o.compliance_delay_days DESC, o.customs_handling_inr DESC
        LIMIT 15;
    """).fetchall()]

    conn.close()
    return overall, by_flag_type, top_delayed_orders


def format_plain_text_digest(overall, by_flag_type, top_delayed_orders):
    """Build a clean, symbol-free plain-text weekly compliance digest."""
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "TradeSight Export Analytics - Weekly Compliance Exception Report",
        f"Generated At: {generated_at}",
        "",
        "1. Portfolio Compliance Summary",
        f"Total Orders Monitored: {overall['total_orders']}",
        f"Total Flagged Consignments: {overall['flagged_orders']} ({overall['exception_rate_pct']}%)",
        f"Average Delay per Flagged Shipment: {overall['avg_delay_days']} days",
        f"Total Cumulative Compliance Delay: {overall['total_delay_days']} days",
        f"Total Customs Handling Cost on Flagged Orders: INR {overall['flagged_customs_cost_inr']:,.2f}",
        "",
        "2. Exception Breakdown by Root Cause",
        "Flag Type | Risk Level | Count | Avg Delay | Customs Cost (INR) | Revenue at Risk (INR)",
    ]
    for row in by_flag_type:
        lines.append(
            f"{row['compliance_flag_type']} | {row['compliance_risk_level']} | "
            f"{row['shipment_count']} | {row['avg_delay_days']}d | "
            f"INR {row['customs_cost_inr']:,.2f} | INR {row['revenue_at_risk_inr']:,.2f}"
        )

    lines += [
        "",
        "3. Top 15 High-Delay Flagged Consignments Requiring Action",
        "Order ID | Date | Client | Country | Category | Flag Type | Delay | Customs Cost",
    ]
    for o in top_delayed_orders:
        lines.append(
            f"{o['order_id']} | {o['order_date']} | {o['company_name']} | "
            f"{o['destination_country']} | {o['category']} | {o['compliance_flag_type']} | "
            f"{o['compliance_delay_days']}d | INR {o['customs_handling_inr']:,.2f}"
        )
    return "\n".join(lines) + "\n"


def format_html_digest(overall, by_flag_type, top_delayed_orders):
    """Build an executive HTML email body for SMTP dispatch."""
    flag_rows = "".join(
        f"<tr><td>{r['compliance_flag_type']}</td><td>{r['compliance_risk_level']}</td>"
        f"<td>{r['shipment_count']}</td><td>{r['avg_delay_days']}d</td>"
        f"<td>INR {r['customs_cost_inr']:,.2f}</td><td>INR {r['revenue_at_risk_inr']:,.2f}</td></tr>"
        for r in by_flag_type
    )
    order_rows = "".join(
        f"<tr><td>{o['order_id']}</td><td>{o['order_date']}</td><td>{o['company_name']}</td>"
        f"<td>{o['destination_country']}</td><td>{o['compliance_flag_type']}</td>"
        f"<td>{o['compliance_delay_days']}d</td><td>INR {o['customs_handling_inr']:,.2f}</td></tr>"
        for o in top_delayed_orders
    )
    return f"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8"><style>
  body {{ font-family: Arial, sans-serif; color: #1e293b; line-height: 1.5; }}
  h2 {{ color: #0d2b33; border-bottom: 2px solid #007f86; padding-bottom: 4px; }}
  table {{ border-collapse: collapse; width: 100%; margin: 12px 0; font-size: 13px; }}
  th {{ background: #0d2b33; color: #ffffff; text-align: left; padding: 8px; }}
  td {{ border-bottom: 1px solid #e2e8f0; padding: 6px 8px; }}
</style></head>
<body>
  <h2>TradeSight Export Analytics - Weekly Compliance Exception Report</h2>
  <p><strong>Flagged Shipments:</strong> {overall['flagged_orders']} of {overall['total_orders']} ({overall['exception_rate_pct']}%) |
     <strong>Avg Delay:</strong> {overall['avg_delay_days']} days |
     <strong>Customs Handling Cost:</strong> INR {overall['flagged_customs_cost_inr']:,.2f}</p>
  <h3>Exception Breakdown by Root Cause</h3>
  <table><thead><tr><th>Flag Type</th><th>Risk</th><th>Count</th><th>Avg Delay</th><th>Customs Cost</th><th>Revenue at Risk</th></tr></thead>
  <tbody>{flag_rows}</tbody></table>
  <h3>Top 15 High-Delay Flagged Consignments</h3>
  <table><thead><tr><th>Order ID</th><th>Date</th><th>Client</th><th>Country</th><th>Flag Type</th><th>Delay</th><th>Customs Cost</th></tr></thead>
  <tbody>{order_rows}</tbody></table>
</body>
</html>"""


def send_email_report(subject, text_body, html_body):
    """Send weekly compliance digest via SMTP using environment configuration."""
    smtp_host = os.environ.get("SMTP_HOST", "")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_user = os.environ.get("SMTP_USER", "")
    smtp_pass = os.environ.get("SMTP_PASSWORD", "")
    recipients = [r.strip() for r in os.environ.get("REPORT_RECIPIENTS", "").split(",") if r.strip()]

    if not all([smtp_host, smtp_user, smtp_pass, recipients]):
        raise RuntimeError(
            "Missing SMTP configuration. Set SMTP_HOST, SMTP_USER, SMTP_PASSWORD, and REPORT_RECIPIENTS."
        )

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = ", ".join(recipients)
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
        server.starttls()
        server.login(smtp_user, smtp_pass)
        server.send_message(msg)


def main():
    parser = argparse.ArgumentParser(description="Generate and optionally email the weekly compliance report.")
    parser.add_argument("--send", action="store_true", help="Dispatch the generated report via SMTP.")
    args = parser.parse_args()

    overall, by_flag_type, top_delayed_orders = fetch_compliance_summary()
    text_body = format_plain_text_digest(overall, by_flag_type, top_delayed_orders)
    html_body = format_html_digest(overall, by_flag_type, top_delayed_orders)

    os.makedirs(REPORTS_DIR, exist_ok=True)
    txt_path = os.path.join(REPORTS_DIR, "weekly_compliance_digest.txt")
    html_path = os.path.join(REPORTS_DIR, "weekly_compliance_digest.html")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(text_body)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_body)

    print(f"Weekly compliance digest written to {txt_path} and {html_path}")
    print(f"Summary: {overall['flagged_orders']}/{overall['total_orders']} flagged ({overall['exception_rate_pct']}%), total delay={overall['total_delay_days']}d")

    if args.send:
        subject = f"TradeSight Weekly Compliance Exception Report ({overall['flagged_orders']} Flagged Orders)"
        send_email_report(subject, text_body, html_body)
        print("Weekly email dispatched successfully.")
    else:
        print("Dry-run mode complete (pass --send with SMTP_* env vars to email).")


if __name__ == "__main__":
    main()
