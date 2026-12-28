TradeSight Export Analytics - Week 2 README (Approach Note, Risks, and Open Questions)
Cynaris Solutions Learning Path | Data Analyst Intern Capstone
Candidate: Vasanta Mathad
Client: TradeSight Global Export Management Ltd. (Chennai, India | 45 Employees | Bootstrapped | 50 Clients across 12 Countries)
Repository: https://github.com/Vasantamathad/CYNARIS-PROJECT
Live Dashboard: https://cynaris.vercel.app/

PART 1: APPROACH NOTE BY DELIVERABLE (METHOD, TOOLS, EXPECTED OUTPUT, AND VERIFICATION)

1. Deliverable: 12-country analysis
Method: Join fct_export_orders with dim_customers and dim_countries to aggregate shipment counts, booked vs realized INR revenue, gross profit, margin %, on-time delivery %, and compliance hold rates across all 12 destination markets (United States, Singapore, United Kingdom, Australia, Netherlands, South Africa, Germany, Japan, France, Saudi Arabia, United Arab Emirates, and Canada).
Tools: Python (pipeline.py, analysis.py), SQLite 3 (tradesight.db, view vw_country_fx_summary in pipeline.sql), and Chart.js (12-Country Performance tab in index.html).
Expected Output: Ranked 12-country performance table and comparative bar chart spanning all 1,250 shipments (ranging from Japan at INR 189.23M revenue down to Canada at INR 84.60M).
How I Will Check It: Run the automated domain whitelist check in pipeline/validate.py confirming exactly 12 supported countries with zero unrecognized codes, and assert that the sum of per-country order counts equals 1,250 and summed revenue equals INR 1,724,140,493.69.

2. Deliverable: Currency impact computed
Method: Normalize all 10 settlement currencies (USD, EUR, GBP, AED, SGD, JPY, AUD, CAD, SAR, ZAR) to INR by comparing order_value_inr_booked (quantity x foreign unit price x booking_fx_rate) against order_value_inr_realized (quantity x foreign unit price x settlement_fx_rate), computing net fx_gain_loss_inr, fx_drift_pct, and Pearson correlation against gross margin %.
Tools: Python (pipeline.py, deep_dive_analysis.py), SQLite 3 (vw_country_fx_summary), and statistical correlation testing.
Expected Output: Currency corridor table showing net FX variance (-INR 1,230,050.67 portfolio erosion, led by EUR -INR 13.08L, SAR -INR 5.66L, and SGD -INR 5.20L) plus statistical proof of FX-to-margin correlation (r = 0.2431, p less than 0.0001).
How I Will Check It: Assert row-level reconciliation that order_value_inr_realized minus order_value_inr_booked equals fx_gain_loss_inr (within 0.01 INR rounding tolerance) across all 1,250 rows and verify zero non-positive exchange rates in pipeline/validate.py.

3. Deliverable: Client profitability ranked
Method: Aggregate realized revenue, COGS, shipping freight, customs handling cost, gross profit, margin %, and OTD% per customer across all 50 accounts; compute RFM quintiles and standardized K-Means++ clustering (k=4) to separate High-Value Champions from Compliance-Friction and Cooling accounts.
Tools: Python (analysis.py, deep_dive_analysis.py), SQLite 3 (vw_client_profitability_ranked, agg_client_segments), CSV export (reports/client_segments.csv), and interactive filterable Client Matrix in index.html.
Expected Output: Complete 50-client profitability ranking (top #1 Aussie Bulk Distributors at INR 25.74M gross profit) alongside 4 K-Means behavioral clusters (Silhouette = 0.263) and CRM tier misalignment findings (Tier 4 - Growth averaging INR 1.20 Cr profit/client vs Tier 1 - Strategic INR 0.87 Cr/client).
How I Will Check It: Verify 50 unique primary keys in dim_customers, 0 orphaned foreign keys in fct_export_orders, and confirm the sum of gross profit across all 50 ranked clients reconciles to INR 494,730,887.74.

4. Deliverable: Compliance flags working
Method: Standardize compliance_status (Compliant vs Exception Flagged), classify all 6 root-cause flag categories (Customs Inspection Hold, HS Code Discrepancy, Fumigation / Phytosanitary Certificate Delay, Documentation Incomplete, Tariff Rate Query, Country Sanctions Screening), quantify incremental customs costs and delay days, and train a zero-leakage L2 Logistic Regression classifier (80/20 stratified split and 5-fold CV) to score pre-dispatch hold risk.
Tools: Python (pipeline.py, deep_dive_analysis.py), SQLite 3 (vw_compliance_risk_register), and Chart.js Compliance Tracker in index.html.
Expected Output: Risk register quantifying 198 flagged consignments (15.84%, 1,509 delay days, INR 4,500,074.79 customs cost), Welch t-test impact (-3.47 pp margin erosion, +8.95 transit days, p less than 0.0001), and predictive classifier achieving 0.7137 Test ROC-AUC (special license odds ratio = 2.465x).
How I Will Check It: Validate that flagged + compliant order counts equal 1,250, inspect confusion matrix recall (65.0%) on held-out test records (n=251), and verify zero target-leakage variables enter model training.

5. Deliverable: C-suite BI dashboard with 8+ KPIs
Method: Consolidate executive KPIs, monthly revenue/profit trends, category margins, 12-country performance, 50-client profitability drill-downs, compliance root causes, repeatable ETL pipeline docs, and Week 6 deep-dive analytics into a single responsive web BI platform deployed to Vercel.
Tools: HTML5, CSS3, JavaScript, Chart.js (index.html), vercel.json static routing, and Vercel cloud hosting (https://cynaris.vercel.app/).
Expected Output: Interactive multi-tab BI dashboard displaying 8+ verified executive KPIs (Total Revenue INR 172.41 Cr, Gross Profit INR 49.47 Cr, Margin 28.69%, Net FX -INR 12.30L, OTD 33.28%, Avg Lead Time 22.5d, Compliance Rate 15.84%, 50 Active Clients, 12 Markets, plus ML Recovery +INR 49.35L) with client search and tier filtering.
How I Will Check It: Probe live production URLs via HTTPS (confirming HTTP 200 on https://cynaris.vercel.app/ and HTML report pages) and cross-check every embedded dashboard metric JSON figure against agg_baseline_metrics and reports/deep_dive_report.json.

6. Deliverable: Auto-report emailed weekly
Method: Query fct_export_orders, dim_customers, and dim_products in SQLite each week for flagged compliance exceptions, summarize counts/delays/customs costs by root cause, list top 15 urgent high-delay consignments, format plain-text and HTML email digests, and dispatch via TLS-encrypted SMTP on a weekly schedule.
Tools: Python standard library (weekly_compliance_report.py using sqlite3, smtplib, email.message.EmailMessage), output artifacts (reports/weekly_compliance_digest.txt and .html), and Windows Task Scheduler or GitHub Actions weekly cron.
Expected Output: Automated weekly executive compliance email delivered to TradeSight Risk and Operations leads highlighting the 198 flagged orders and actionable customs holds.
How I Will Check It: Execute python weekly_compliance_report.py in dry-run mode (verifying exit code 0 and accurate digest contents against vw_compliance_risk_register), then verify live --send delivery with test SMTP credentials before enabling the weekly cron schedule.

PART 2: RISKS AND OPEN QUESTIONS FOR THE TRADESIGHT ENGAGEMENT (BOOTSTRAPPED, 50 CLIENTS ACROSS 12 COUNTRIES)

1. Open-Order In-Transit Nulls Distorting OTD% KPI Reporting (Data Quality Risk)
Specifics: 66 of 1,250 shipments (5.28%) carry status In Transit as of 2026-02-28 with null actual_delivery_date and transit_days. Counting all 1,250 orders in the denominator yields 33.28% OTD (416/1,250), whereas filtering to completed deliveries yields 35.14% (416/1,184).
Risk Mitigation / Question Owner: Explicitly enforce WHERE actual_delivery_date IS NOT NULL in delivery SLA SQL views (already applied in pipeline.sql) and confirm official OTD KPI definition with the Head of Global Logistics and Supply Chain Operations.

2. Unhedged Foreign Exchange Margin Erosion for a Bootstrapped Firm (Financial Risk)
Specifics: With limited bootstrapped working capital, TradeSight absorbed -INR 1,230,050.67 in unhedged FX variance across 10 currencies, concentrated heavily in EUR (-INR 13.08 Lakh), SAR (-INR 5.66 Lakh), and SGD (-INR 5.20 Lakh). Statistical testing confirms negative FX drift directly depresses order margin (r = 0.2431, p less than 0.0001).
Risk Mitigation / Question Owner: Flag high-volatility EUR/SAR/SGD corridors in the dashboard and ask the Chief Financial Officer (CFO) whether TradeSight uses bank forward contracts or minimum order thresholds for FX hedging.

3. Leading-Zero HS Tariff Code Corruption in Spreadsheet Workflows (Technical / Compliance Risk)
Specifics: Agri and Spice SKUs in da_product_catalogue.csv use 8-digit HS codes starting with zero (e.g., 09041130, 09103020, 09083110). Opening raw CSVs in Excel strips leading zeros, which can trigger HS Code Discrepancy holds (37 of 198 compliance exceptions).
Risk Mitigation / Question Owner: Enforce strict VARCHAR text casting for hs_code across all Python ETL and SQL schemas, and verify customs broker EDI submission formats with the Chief Compliance Officer.

4. Misaligned CRM Tiering Across the 50 B2B Accounts (Commercial Risk)
Specifics: K-Means clustering and tier profitability analysis show Tier 4 - Growth accounts generate the highest average gross profit per client (INR 1.20 Cr) and lower compliance holds (13.59%), outperforming Tier 1 - Strategic accounts (INR 0.87 Cr profit/client, 17.96% holds), while 7 Cooling accounts have gone 56.0 days without ordering.
Risk Mitigation / Question Owner: Share Cluster A Champions and Cluster D Cooling account lists with the Head of Sales / Account Management to re-calibrate SLA tiers and trigger retention outreach.

5. High Exception Concentration on Special-License and 2024 Cohort Shipments (Operational Risk)
Specifics: Shipments requiring special export licenses experience 2.94x higher odds of compliance holds (27.05% vs 11.20%, p less than 0.0001), costing -3.47 pp in gross margin and +8.95 transit days, while newly onboarded 2024 clients suffer 18.33% exceptions.
Risk Mitigation / Question Owner: Deploy the L2 Logistic risk scoring pre-check before gate-in at Ennore/Kattupalli ports and ask the Chief Compliance Officer which pre-shipment KYC/license checklist steps are missing during new-client onboarding.

6. Open Question: Native Power BI (.pbix) vs. Web BI Deployment and Live SMTP Server Access (Delivery / Infra Question)
Specifics: The live web BI dashboard (https://cynaris.vercel.app/) and weekly_compliance_report.py satisfy interactive KPIs and digest generation, but bootstrapped firms with 45 employees may lack dedicated Microsoft Power BI Pro licenses or an approved corporate SMTP relay for automated weekly emails.
Risk Mitigation / Question Owner: Confirm with the CEO and IT/Operations Lead whether the Vercel web BI dashboard meets C-suite needs or if a local .pbix export is required for internal distribution, and obtain authorized SMTP credentials plus the final recipient distribution list to activate weekly automated sends.

7. Open Question: Reconciliation of Data Pack Filenames (p134_* vs. da_* CSVs) (Scope Clarification Question)
Specifics: Project tracking references p134_shipments.csv, p134_fx_rates.csv, and p134_clients.csv, whereas downloaded pack files are da_b2b_orders.csv, da_customer_profiles.csv, and da_product_catalogue.csv with FX rates embedded inside order records.
Risk Mitigation / Question Owner: Document schema lineage clearly in inventory reports and confirm with the Cynaris Project Mentor / Client Data Lead that no external standalone FX daily rate table was omitted.
