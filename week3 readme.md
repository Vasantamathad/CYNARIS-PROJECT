TradeSight Export Analytics - Week 3 README (12-Country Analysis Plan, Data Quality Baseline, and Pass/Fail Checks)
Cynaris Solutions Learning Path | Data Analyst Intern Capstone
Candidate: Vasanta Mathad
Client: TradeSight Global Export Management Ltd. (Chennai, India | 45 Employees | Bootstrapped | 50 Clients across 12 Countries)
Repository: https://github.com/Vasantamathad/CYNARIS-PROJECT
Live Dashboard: https://cynaris.vercel.app/

TASK 1: Plan and Draft - 12-Country Analysis (Profiling, Quality Fixes, Business Question, and Metrics)

1. Business Question Defined:
How do export shipment volumes, booked versus realized INR revenue, gross profit margins, foreign exchange (FX) drift variance, transit lead times, and compliance exception rates differ across TradeSight's 12 destination markets (United States, Singapore, United Kingdom, Australia, Netherlands, South Africa, Germany, Japan, France, Saudi Arabia, United Arab Emirates, and Canada)?

2. Data Exploration and Quality Fixes Implemented:
- Source Data Pack Profiling: Profiled 1,250 order records (da_b2b_orders.csv, mapping to p134_shipments.csv and embedded FX rates), 50 customer records (da_customer_profiles.csv), and 25 SKU records (da_product_catalogue.csv) across 14 operating months (2025-01-02 to 2026-02-28).
- Fix 1 (SQL NULL Normalization Bug Fixed in pipeline.py): Identified 66 In Transit orders with empty string actual_delivery_date values stored inside SQLite instead of SQL NULL, which previously caused denominator distortion in OTD% (33.28% vs true delivered OTD% of 35.14%). Updated pipeline.py to normalize blank delivery dates to None (SQL NULL), verified via check_12_country_analysis.py (CHK-06 PASS).
- Fix 2 (HS Code String Preservation): Enforced string typing (VARCHAR) on leading-zero tariff codes (e.g., 09041130, 09103020, 09083110) so integer parsing does not strip leading zeros.
- Fix 3 (Repeatable Star Schema & Derived Metrics): Engineered 38 attributes in pipeline.py and loaded normalized tables (dim_countries, dim_customers, dim_products, fct_export_orders) and analytical view vw_country_fx_summary into tradesight.db.

3. Metrics Reported for 12-Country Analysis:
- Order Volume and Market Share by Country (total 1,250 shipments)
- Realized Revenue in INR (total INR 1,724,140,493.69) vs. Booked Revenue in INR (total INR 1,725,370,544.36)
- Gross Profit in INR (total INR 494,730,887.74) and Blended Gross Profit Margin % (28.69%)
- Net Realized FX Gain/Loss in INR (-INR 1,230,050.67 total) and Average FX Drift %
- Top Performer Baseline: Japan leads realized revenue (INR 189.23M across 109 orders, 27.90% margin, +INR 69.41k FX gain); Netherlands leads gross margin (30.34%, INR 156.07M revenue); France (-INR 799.28k), Germany (-INR 682.21k), Saudi Arabia (-INR 566.35k), and Singapore (-INR 519.56k) account for the largest FX erosion.

TASK 2: Starting Point - Data Quality Note (Missing Values, Outliers, and How Handled)
Reference Data: da_b2b_orders.csv (corresponding to p134_shipments.csv with embedded FX Analytics columns across 10 currencies)

1. Missing Values Audit and Handling:
- Columns with Missing Values: Only 2 of 31 columns in da_b2b_orders.csv contain missing values: actual_delivery_date (66 missing rows, 5.28%) and transit_days (66 missing rows, 5.28%). Zero missing values exist across all 12 columns of da_customer_profiles.csv and all 9 columns of da_product_catalogue.csv.
- Root Cause: All 66 missing rows correspond deterministically to active shipments with shipment_status = In Transit at the 2026-02-28 cutoff date.
- Handling Rule: Preserved those 66 rows in financial and country revenue totals (revenue and FX rates are already locked at booking/invoice), converted empty strings to SQL NULL in pipeline.py, set derived transit_delay_days and is_delayed to None, and excluded actual_delivery_date IS NULL rows from transit lead time and On-Time Delivery denominators (producing verified OTD% of 35.14% across 1,184 delivered orders and 22.5 days average transit).

2. Outlier Audit (Tukey 1.5 x IQR Method) and Handling:
- order_value_inr_realized (n=1,250): Min INR 15,495.02 | Q1 INR 129,243.00 | Median INR 468,514.01 | Q3 INR 1,593,910.80 | Max INR 18,293,356.04 | Upper Fence INR 3,790,912.50 -> 107 upper-tail outliers, 0 lower outliers. Handling: Verified against da_product_catalogue.csv; high values represent legitimate bulk enterprise orders of high-ticket Engineering Goods (e.g., High-Torque Electric Motor Assemblies at USD 195/unit and Subsea Hydraulic Control Valves at USD 440/unit). Retained in full and used log transformation (log1p) during predictive modeling to prevent scale skew.
- gross_profit_inr (n=1,250): Min -INR 1,841.58 | Q1 INR 41,135.26 | Median INR 142,469.55 | Q3 INR 461,498.29 | Max INR 6,126,250.60 -> 114 high outliers matching high-ticket Engineering shipments; 1 small negative-profit order driven by severe FX + air-freight + customs charges. Retained accurately without trimming.
- profit_margin_pct (n=1,250): Min -11.85% | Q1 27.32% | Median 30.66% | Q3 33.96% | Max 46.12% | Fences [17.36%, 43.92%] -> 18 low-margin outliers and 1 high-margin outlier. Handling: Low-margin outliers trace directly to Air Cargo rush shipments stacked with Compliance Exception penalties (-3.47 pp average penalty); retained as critical operational diagnostic signals.
- fx_gain_loss_inr (n=1,250): Min -INR 492,311.00 | Q1 -INR 4,677.07 | Median INR 0.00 | Q3 INR 4,984.74 | Max INR 395,506.85 | Fences [-INR 19,169.78, +INR 19,477.46] -> 161 negative and 159 positive FX outliers (reflecting multi-crore order size multiplied by +/- 2% to 4% currency drift). Handling: Categorized into volatility tiers (Stable under 1%, Moderate 1-3%, High over 3%) rather than winsorizing, preserving exact realized FX variance for CFO reporting.
- transit_days (n=1,184 delivered): Min 2.0d | Q1 15.0d | Median 22.0d | Q3 31.0d | Max 52.0d | Upper Fence 55.0d -> 0 statistical outliers (cleanly bounded bimodal Air vs Sea distribution).
- compliance_delay_days (n=1,250): Median 0.0d, Q3 0.0d, Max 12.0d -> 198 non-zero flagged events (15.84%) stand out as operational exceptions and are tracked explicitly in vw_compliance_risk_register.

TASK 3: Concrete Pass/Fail Checklist for 12-Country Analysis (Verified via check_12_country_analysis.py)

Check ID | Concrete Pass/Fail Rule | Required Data / Inputs | Observed Result (Tested)
CHK-01 | Destination country count in fact table must equal exactly 12 target markets. | fct_export_orders.destination_country, dim_countries.country_name | PASS (observed_countries=12)
CHK-02 | Sum of shipment counts grouped across all 12 countries must equal 1,250 total orders. | fct_export_orders.order_id, fct_export_orders.destination_country | PASS (sum_orders=1250)
CHK-03 | Zero null or blank destination_country keys allowed in fct_export_orders. | fct_export_orders.destination_country | PASS (null_or_blank=0)
CHK-04 | Realized revenue minus booked revenue must equal fx_gain_loss_inr within 0.05 INR on every row. | order_value_inr_realized, order_value_inr_booked, fx_gain_loss_inr | PASS (mismatches=0)
CHK-05 | Both booking_fx_rate and settlement_fx_rate must be strictly greater than zero on all 1,250 rows. | booking_fx_rate, settlement_fx_rate | PASS (non_positive_rows=0)
CHK-06 | Delivered shipments must have non-null transit_days, and In Transit shipments must store SQL NULL for actual_delivery_date. | shipment_status, actual_delivery_date, transit_days | PASS (bad_delivered=0, bad_intransit=0)
CHK-07 | Row-level profit_margin_pct must match (gross_profit_inr / order_value_inr_realized) x 100 within 0.1 pp. | gross_profit_inr, order_value_inr_realized, profit_margin_pct | PASS (mismatches=0)
CHK-08 | Sum of 12-country realized revenue in vw_country_fx_summary must equal portfolio total INR 1,724,140,493.69. | vw_country_fx_summary, fct_export_orders.order_value_inr_realized | PASS (country_sum=1724140493.69, portfolio_total=1724140493.69)

Execution Commands to Reproduce Week 3 Pipeline & Checks:
python pipeline.py
python check_12_country_analysis.py
python analysis.py
