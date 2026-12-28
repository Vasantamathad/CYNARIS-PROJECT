"""
TradeSight Export Analytics - Week 3 Concrete Pass/Fail Checks (12-Country Analysis)
Tests data completeness, FX variance identities, and metric consistency in tradesight.db.
"""

import json
import os
import sqlite3

DB_PATH = "tradesight.db"
REPORT_PATH = os.path.join("reports", "country_analysis_checks.json")


def run_checks():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(f"{DB_PATH} not found. Run `python pipeline.py` first.")

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    countries = cur.execute("""
        SELECT destination_country, COUNT(*), ROUND(SUM(order_value_inr_realized), 2),
               ROUND(SUM(fx_gain_loss_inr), 2), ROUND(SUM(gross_profit_inr), 2)
        FROM fct_export_orders
        GROUP BY destination_country
        ORDER BY 3 DESC;
    """).fetchall()

    checks = []

    def add_check(cid, name, passed, details, inputs):
        checks.append({
            "check_id": cid,
            "name": name,
            "status": "PASS" if passed else "FAIL",
            "details": details,
            "inputs_needed": inputs,
        })

    # CHK-01: Exactly 12 countries
    add_check(
        "CHK-01",
        "Exactly 12 destination countries present",
        len(countries) == 12,
        f"observed_countries={len(countries)}",
        "fct_export_orders.destination_country, dim_countries.country_name",
    )

    # CHK-02: Sum of country order counts equals 1,250
    total_orders = sum(c[1] for c in countries)
    add_check(
        "CHK-02",
        "Sum of country shipment counts reconciles to 1,250 total orders",
        total_orders == 1250,
        f"sum_orders={total_orders}",
        "fct_export_orders.order_id, fct_export_orders.destination_country",
    )

    # CHK-03: Zero null or empty destination countries
    null_countries = cur.execute(
        "SELECT COUNT(*) FROM fct_export_orders WHERE destination_country IS NULL OR TRIM(destination_country) = ''"
    ).fetchone()[0]
    add_check(
        "CHK-03",
        "Zero null or blank destination country keys",
        null_countries == 0,
        f"null_or_blank={null_countries}",
        "fct_export_orders.destination_country",
    )

    # CHK-04: FX identity (Realized INR - Booked INR = FX Gain/Loss INR)
    fx_mismatch = cur.execute(
        "SELECT COUNT(*) FROM fct_export_orders WHERE ABS((order_value_inr_realized - order_value_inr_booked) - fx_gain_loss_inr) > 0.05"
    ).fetchone()[0]
    add_check(
        "CHK-04",
        "FX gain/loss identity holds (realized - booked = fx_gain_loss_inr)",
        fx_mismatch == 0,
        f"mismatches={fx_mismatch}",
        "order_value_inr_realized, order_value_inr_booked, fx_gain_loss_inr",
    )

    # CHK-05: Positive FX rates on all shipments
    bad_fx = cur.execute(
        "SELECT COUNT(*) FROM fct_export_orders WHERE booking_fx_rate <= 0 OR settlement_fx_rate <= 0"
    ).fetchone()[0]
    add_check(
        "CHK-05",
        "All booking and settlement FX rates strictly positive",
        bad_fx == 0,
        f"non_positive_rows={bad_fx}",
        "booking_fx_rate, settlement_fx_rate",
    )

    # CHK-06: Delivered rows have non-null transit_days; In Transit rows have SQL NULL actual_delivery_date
    bad_delivered = cur.execute(
        "SELECT COUNT(*) FROM fct_export_orders WHERE actual_delivery_date IS NOT NULL AND transit_days IS NULL"
    ).fetchone()[0]
    bad_intransit = cur.execute(
        "SELECT COUNT(*) FROM fct_export_orders WHERE shipment_status = 'In Transit' AND actual_delivery_date IS NOT NULL"
    ).fetchone()[0]
    add_check(
        "CHK-06",
        "Delivered orders have transit_days and In Transit orders store SQL NULL delivery dates",
        bad_delivered == 0 and bad_intransit == 0,
        f"bad_delivered={bad_delivered}, bad_intransit={bad_intransit}",
        "shipment_status, actual_delivery_date, transit_days",
    )

    # CHK-07: Gross Margin % matches (gross_profit_inr / order_value_inr_realized) * 100
    bad_margin = cur.execute(
        "SELECT COUNT(*) FROM fct_export_orders WHERE ABS((gross_profit_inr / order_value_inr_realized * 100.0) - profit_margin_pct) > 0.1"
    ).fetchone()[0]
    add_check(
        "CHK-07",
        "Order gross margin % matches gross_profit_inr / order_value_inr_realized",
        bad_margin == 0,
        f"mismatches={bad_margin}",
        "gross_profit_inr, order_value_inr_realized, profit_margin_pct",
    )

    # CHK-08: Sum of 12-country realized revenue reconciles to portfolio total
    sum_rev = round(sum(c[2] for c in countries), 2)
    port_rev = round(cur.execute("SELECT SUM(order_value_inr_realized) FROM fct_export_orders").fetchone()[0], 2)
    add_check(
        "CHK-08",
        "12-country realized revenue reconciles exactly to total portfolio revenue",
        abs(sum_rev - port_rev) < 0.5,
        f"country_sum={sum_rev:.2f}, portfolio_total={port_rev:.2f}",
        "vw_country_fx_summary, fct_export_orders.order_value_inr_realized",
    )

    conn.close()

    os.makedirs("reports", exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump({"checks": checks, "passed": sum(1 for c in checks if c["status"] == "PASS"), "total": len(checks)}, f, indent=2)

    print("12-Country Analysis Concrete Pass/Fail Checklist Results:")
    for c in checks:
        print(f"  [{c['status']}] {c['check_id']} - {c['name']} ({c['details']})")
    passed_cnt = sum(1 for c in checks if c["status"] == "PASS")
    print(f"Total Passed: {passed_cnt}/{len(checks)}")
    if passed_cnt != len(checks):
        raise SystemExit(1)


if __name__ == "__main__":
    run_checks()
