TradeSight Export Analytics - Week 7 README (Insight Validation, Compliance Flags Working, and Draft Dashboard)
Prepared by: Vasanta Mathad
Project: TradeSight Export Analytics (Chennai, 45 employees, 50 clients across 12 countries)
Repository: https://github.com/Vasantamathad/CYNARIS-PROJECT
Draft Stakeholder Dashboard: https://cynaris.vercel.app/WEEK7_DRAFT_COMPLIANCE_DASHBOARD.html
Live Full BI Platform: https://cynaris.vercel.app/

1. SQL vs Python Cross-Validation and Draft Dashboard (Milestone Goal)

For Week 7, I cross-checked our compliance findings two ways: running SQL queries directly against SQLite (tradesight.db, view vw_compliance_risk_register) and running independent Python aggregations over the raw da_b2b_orders.csv file in check_compliance_flags.py. Both methods matched with zero differences across all six exception categories (reports/week7_compliance_pivot_summary.csv):

- Customs Inspection Hold: 40 orders in SQL and 40 in Python (avg 8.3 days delay, INR 1,238,891.18 customs fees)
- HS Code Discrepancy: 37 orders in SQL and 37 in Python (avg 7.4 days delay, INR 658,109.11 fees)
- Fumigation / Phytosanitary Certificate Delay: 34 orders in SQL and 34 in Python (avg 7.3 days delay, INR 610,006.24 fees)
- Documentation Incomplete: 32 orders in SQL and 32 in Python (avg 8.1 days delay, INR 890,039.21 fees)
- Tariff Rate Query: 30 orders in SQL and 30 in Python (avg 6.8 days delay, INR 782,296.77 fees)
- Country Sanctions Screening: 25 orders in SQL and 25 in Python (avg 7.8 days delay, INR 320,732.28 fees)

Together, those 198 flagged orders (15.84% of our 1,250 shipments) cost INR 4,500,074.79 in customs handling charges and added 1,509 days of clearance delay (7.62 days per flagged shipment).

I also built a focused 5-KPI draft dashboard for stakeholders at WEEK7_DRAFT_COMPLIANCE_DASHBOARD.html (alongside pivot CSV reports/week7_compliance_pivot_summary.csv for Google Sheets or Excel). It tracks five clear headline KPIs: Exception Rate (15.84%), Cumulative Customs Delay (1,509 days), Flagged Customs Handling Cost (INR 4.50M), Margin Erosion (-3.47 percentage points vs clean orders), and On-Time Delivery on Flagged Shipments (0.0%).

2. Plan and Draft: Compliance Flags Working (Task 1)

Business question defined: What triggers customs compliance exceptions across our 1,250 shipments, how many flagged orders hide under other shipment statuses, and how much margin and delivery time do those holds cost?

Data profiling and quality fix uncovered in SQL: While cross-checking compliance_status against shipment_status in SQL, I noticed something important. Earlier queries using shipment_status = Customs Hold / Delayed only returned 114 orders. Running a GROUP BY across both columns showed that the remaining 84 flagged shipments sit under Delivered Late (71 orders with 3 to 6 days delay) and In Transit (13 orders with 3 to 11 days delay). Filtering by shipment_status alone drops 42.4% of all compliance incidents, so every SQL view and alert script (pipeline.sql and weekly_compliance_report.py) filters strictly on compliance_status = Exception Flagged to capture all 198 cases. None of those 198 flagged shipments arrived on time (0% OTD).

Metrics reported: Exception rate % (15.84%), root-cause counts across 6 categories, average and cumulative delay days (7.62d avg, 1,509d total), flagged customs handling cost (INR 4,500,074.79), special-license hold rate (27.05% vs 11.20% without special licenses), and order gross margin drop (27.47% flagged vs 30.94% clean).

3. Data Quality Note Using SQL: Missing Values, Outliers, and FX Context (Task 2)

Reference note on p134_fx_rates.csv: As noted in earlier weeks, booking_fx_rate, settlement_fx_rate, and fx_gain_loss_inr live inside da_b2b_orders.csv (table fct_export_orders in SQL) rather than a standalone p134_fx_rates.csv file.

Missing values checked in SQL:
Running NULL and blank string checks in SQLite showed 0 missing values in compliance_status, 0 missing values in compliance_flag_type, 0 missing values in compliance_delay_days, 0 missing values in booking_fx_rate or settlement_fx_rate, and 0 flagged orders missing delay days. The only missing values in the order table sit in actual_delivery_date and transit_days for 66 In Transit rows, and 13 of those 66 active In Transit orders already carry compliance exception flags. I left those 13 rows out of completed delivery averages using WHERE actual_delivery_date IS NOT NULL, while keeping them inside our live compliance exception register so operations teams can still act on them.

Outliers checked in SQL:
1. Customs handling fees (customs_handling_inr): Across all 1,250 orders, customs fees range from INR 182.35 to INR 217,316.56 (median INR 7,284.76, upper IQR fence INR 48,423.71, with 100 upper-tail outliers). Flagged shipments have a built-in inspection surcharge floor of INR 6,189.14 and average INR 22,727.65. I kept all 100 high values because they come from multi-crore engineering shipments plus real demurrage fees rather than entry mistakes.
2. Compliance delay days (compliance_delay_days): Compliant rows are uniformly 0 days, while the 198 flagged orders span 3 to 12 days (Customs Hold 7 to 12 days, smaller documentation queries 3 to 6 days). Instead of trimming them as outliers, I isolated them in vw_compliance_risk_register.
3. FX drift paired with compliance flags: Checking FX variance across flagged vs compliant orders in SQL confirmed that 0 FX outliers were caused by data errors, and flagged orders averaged +INR 723.43 FX variance vs -INR 1,305.41 for compliant orders, confirming FX exposure tracks order size and currency corridor rather than customs delays.

4. Concrete SQL Pass/Fail Checklist for Compliance Flags Working (Task 3)

I turned compliance flags working into 8 automated SQL checks in check_compliance_flags.py (8/8 PASS, saved to reports/compliance_flag_checks.json):

CHK-01 (Zero null/blank compliance status or flag_type): PASS (nulls=0). Needs: fct_export_orders.compliance_status, compliance_flag_type.
CHK-02 (Flagged + Compliant counts equal 1,250): PASS (flagged=198, compliant=1052). Needs: fct_export_orders.compliance_status.
CHK-03 (All flagged orders carry positive delay days and a valid root cause): PASS (bad_flagged=0). Needs: compliance_status, compliance_delay_days, compliance_flag_type.
CHK-04 (All compliant orders have 0 delay days and flag_type = None): PASS (bad_comp=0). Needs: compliance_status, compliance_delay_days, compliance_flag_type.
CHK-05 (SQL views match Python raw CSV sums on all 6 categories): PASS (categories=6, mismatches=0). Needs: vw_compliance_risk_register, da_b2b_orders.csv.
CHK-06 (No flagged shipment falsely marked Delivered On-Time): PASS (otd_flagged=0). Needs: compliance_status, shipment_status.
CHK-07 (Flagged customs fees enforce inspection surcharge floor over INR 5,000): PASS (min_customs=INR 6189.14). Needs: compliance_status, customs_handling_inr.
CHK-08 (All 198 flagged rows trace cleanly across Customs Hold 114, Delivered Late 71, and In Transit 13): PASS. Needs: compliance_status, shipment_status, actual_delivery_date.
