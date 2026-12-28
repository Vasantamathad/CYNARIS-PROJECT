TradeSight Export Analytics - Week 1 README
Cynaris Solutions Learning Path | Data Analyst Intern Capstone
Candidate: Vasanta Mathad
Client: TradeSight Global Export Management Ltd. (Chennai, India)
Milestone: Week 1 - Stakeholder Brief, Brief Restatement, Data Pack Inventory, and Acceptance Criteria Mapping
Repository: https://github.com/Vasantamathad/CYNARIS-PROJECT
Live Dashboard: https://cynaris.vercel.app/
Live Week 1 Brief: https://cynaris.vercel.app/CHECKPOINT_1_STAKEHOLDER_BRIEF_AND_DATA_INVENTORY.html

1. Project Overview and Five-Sentence Brief Restatement (with Verbatim Quotes)

1. TradeSight Global Export Management Ltd., an export management firm based in Chennai with 45 employees managing 50 B2B clients across 12 countries, requires a centralized export business intelligence platform ("Industry: Export Management", "Size: 45 employees", "City: Chennai", "Stage: Bootstrapped, 50 clients across 12 countries", "Build an export business intelligence platform.").
2. The platform is built for C-suite leadership and operational decision-makers who need interactive drill-down visibility into shipment lead times, customs compliance holds, currency conversion gains or losses, and account profitability ("C-suite BI dashboard with drill-down.", "Track shipment performance, compliance flags, currency impact, and client profitability.").
3. To enable proactive governance over customs delays and regulatory holds, the client also requires automated weekly compliance exception reporting rather than manual spreadsheet checks ("Automate compliance exception reports.", "auto-report emailed weekly.").
4. Delivering the solution requires applying Python, SQL, Power BI, foreign exchange analytics, trade analytics, and compliance reporting to the provided orders, product catalogue, and customer profile datasets ("Skills You'll Apply: Python SQL Power BI FX Analytics Trade Analytics Compliance Reporting", "Provided Data Packs: da_b2b_orders.csv, da_product_catalogue.csv, da_customer_profiles.csv").
5. Success looks like delivering all six acceptance criteria in production: 12-market trade analysis, realized currency impact calculations, ranked client profitability, active compliance flagging, a C-suite BI dashboard featuring 8 or more KPIs, and an automated weekly emailed report ("12-country analysis; currency impact computed; client profitability ranked; compliance flags working; C-suite BI dashboard with 8+ KPIs; auto-report emailed weekly.").

2. Week 1 Stakeholders and Analytical Questions

Target Stakeholders:
1. Chief Executive Officer (CEO): Consolidated C-suite BI dashboard with 8+ KPIs and 12-country drill-down.
2. Head of Global Logistics and Supply Chain Operations: Shipment transit lead times, Air Cargo vs. Sea Freight trade-offs, origin port throughput, and delay drivers.
3. Chief Financial Officer (CFO): Realized vs. booked INR revenue, FX variance across 10 settlement currencies, landed cost breakdown, and client profitability rankings.
4. Chief Compliance and Risk Officer: Proactive tracking of regulatory bottlenecks (Customs Inspection Holds, Incomplete Documentation, HS Code Discrepancies, Phytosanitary Holds) and automated weekly exception reporting.

Core Analytical Questions Defined in Week 1:
1. What are overall export volumes, realized revenues, and gross margins across product categories and trade corridors?
2. How significantly do foreign exchange fluctuations impact realized revenue and gross profit across the 12 destination countries?
3. Which B2B clients generate the highest net profitability versus accounts with margin dilution or high compliance friction?
4. What is the baseline shipment transit performance across Air Cargo vs. Sea Freight and Chennai-area origin ports (INMAA, INKAT, INENR)?
5. Which compliance exception triggers occur most frequently, and what extra customs costs and clearance delays do they impose?

3. Complete Data Pack and Tool Inventory

Reconciliation Note on Data Pack Filenames:
The Week 1 task prompt references filenames p134_shipments.csv, p134_fx_rates.csv, and p134_clients.csv, whereas the downloadable data packs in the portal and workspace are named da_b2b_orders.csv, da_customer_profiles.csv, and da_product_catalogue.csv. Booking and settlement FX rates are embedded directly inside da_b2b_orders.csv rather than provided in a standalone FX CSV file.

File or Tool | Contents | Observed Quality Problems | Deliverables Supported
da_b2b_orders.csv (maps to p134_shipments.csv + p134_fx_rates.csv) | 1,250 order rows, 31 columns: order/dispatch/delivery dates, customer and product FKs, quantities, 10 settlement currencies, booking_fx_rate, settlement_fx_rate, booked and realized INR revenue, fx_gain_loss_inr, shipping mode/ports, destination country, transit days, shipment status, compliance flags and delays, COGS, freight, customs fees, gross profit, and margin %. | 66 rows contain null actual_delivery_date and transit_days (66 In Transit orders as of 2026-02-28), shifting OTD% if unfiltered (33.28% overall vs 35.14% delivered); 198 orders (15.84%) carry compliance exception flags adding 1,509 delay days; unhedged FX drift causes -INR 1,230,050.67 net erosion. | 12-country analysis; currency impact computed; client profitability ranked; compliance flags working; C-suite BI dashboard with 8+ KPIs; auto-report emailed weekly.
da_customer_profiles.csv (maps to p134_clients.csv) | 50 client rows, 12 columns: unique customer_id, company_name, country, country_code, region, settlement_currency, preferred_port, client_tier, payment_terms, credit_limit_usd, reliability_score_pct, and onboarding_date. | 0 null fields and 0 duplicate keys; CRM client_tier labels misalign with true gross profitability (Tier 4 - Growth averages INR 1.20 Cr profit/client vs Tier 1 - Strategic at INR 0.87 Cr/client); 2024 onboarding cohort exhibits highest exception friction (18.33%). | 12-country analysis; client profitability ranked; C-suite BI dashboard with 8+ KPIs; auto-report emailed weekly.
da_product_catalogue.csv (additional SKU master pack) | 25 product SKU rows, 9 columns: unique product_id, product_name, category, hs_code, unit_cost_inr, base_price_usd, export_incentive_rate, requires_special_license, and unit_weight_kg. | 0 null fields and 0 duplicate keys; leading-zero HS tariff codes (09041130, 09103020, 09083110) risk truncation if read as integers instead of VARCHAR strings; special-license SKUs carry 2.94x odds of compliance holds (27.05% vs 11.20%). | client profitability ranked; compliance flags working; C-suite BI dashboard with 8+ KPIs; auto-report emailed weekly.
Python Scripts (profile_checkpoint1.py, pipeline.py, analysis.py, deep_dive_analysis.py, weekly_compliance_report.py) | Profiling, 5-stage repeatable ETL, 9 automated validation checks, deep-dive segmentation/cohorts/hypothesis tests/ML, and automated weekly compliance digest generation. | Pipeline execution must populate tradesight.db before running analysis, deep-dive, or email scripts; live SMTP dispatch requires mail server credentials. | All 6 acceptance criteria.
SQLite Star Schema (tradesight.db, pipeline.sql) | Normalized dimensions (dim_customers, dim_products, dim_countries), fct_export_orders fact table, aggregate tables, and 5 analytical views. | Local SQLite database requires re-running pipeline.py after raw CSV changes. | All 6 acceptance criteria.
Live Web BI Platform (index.html on https://cynaris.vercel.app/) | Self-contained interactive Chart.js dashboard with 8+ C-suite KPIs, Pipeline view, Week 6 Deep-Dive Analytics, 12-Country performance, 50-Client matrix, Compliance tracker, and SQL queries. | Power BI Desktop (.pbix) is not included as a separate file; web BI app fulfills interactive C-suite visualization. | 12-country analysis; currency impact computed; client profitability ranked; compliance flags working; C-suite BI dashboard with 8+ KPIs.

4. Baseline Data Profiling Summary (Week 1 Findings)

Total Orders: 1,250 shipments (Jan 2025 to Feb 2026)
Active B2B Clients: 50 clients across 12 destination countries and 10 settlement currencies
Product Catalogue: 25 SKUs across 5 categories
Total Booked Revenue: INR 1,725,370,544.36
Total Realized Revenue: INR 1,724,140,493.69 (INR 172.41 Crore)
Net Realized FX Impact: -INR 1,230,050.67
Total Gross Profit: INR 494,730,887.74 (INR 49.47 Crore)
Blended Gross Profit Margin: 28.69%
Average Transit Lead Time: 22.5 days (Air Cargo 7.0 days vs Sea Freight 25.8 days)
Compliance Exception Rate: 15.84% (198 flagged shipments causing 1,509 delay days and INR 4,500,074.79 customs handling cost on flagged orders)

5. Six Acceptance Criteria Mapped to Weeks and Flagged Risks

Criterion | Target Week(s) | Completed and Planned Evidence | Status / Flag
12-country analysis | Weeks 1, 3, 6, 9 | CHECKPOINT_1_STAKEHOLDER_BRIEF_AND_DATA_INVENTORY.md, vw_country_fx_summary in pipeline.sql, analysis.py, and live 12-Country tab on https://cynaris.vercel.app/. | Met.
Currency impact computed | Weeks 1, 3, 6 | Realized vs booked FX variance across 10 currencies in pipeline.py (-INR 1,230,050.67 net) and Pearson r=0.2431 (p < 0.0001) in deep_dive_analysis.py. | Met.
Client profitability ranked | Weeks 3, 6, 9 | All 50 clients ranked in vw_client_profitability_ranked, reports/client_segments.csv (k=4 K-Means clustering), and Client Matrix in index.html. | Met.
Compliance flags working | Weeks 3, 6, 12 | 198 flagged orders categorized across 6 root causes in vw_compliance_risk_register and predicted via L2 Logistic Regression (Test ROC-AUC 0.7137). | Met.
C-suite BI dashboard with 8+ KPIs | Weeks 9, 12 | Deployed live at https://cynaris.vercel.app/ with 8+ C-suite KPIs and interactive Chart.js drill-downs. | Flagged (Week 9 Note): Live web dashboard is complete; if Week 9 requires a native Power BI Desktop (.pbix) binary, package manually via Power BI Desktop GUI.
Auto-report emailed weekly | Week 12 | weekly_compliance_report.py built and dry-run tested (generates reports/weekly_compliance_digest.txt and .html for 198 flagged orders). | Flagged (Week 12 Action): Unattended live emailing requires supplying SMTP_HOST, SMTP_USER, SMTP_PASSWORD, and REPORT_RECIPIENTS credentials and configuring a weekly scheduler.

6. Week 1 Deliverable Files

Week 1 Formal Stakeholder Brief (Markdown): CHECKPOINT_1_STAKEHOLDER_BRIEF_AND_DATA_INVENTORY.md
Week 1 Formal Stakeholder Brief (HTML): CHECKPOINT_1_STAKEHOLDER_BRIEF_AND_DATA_INVENTORY.html
Weekly Alignment Tasks Completion (Text): WEEKLY_TASKS_COMPLETION.md
Weekly Alignment Tasks Completion (PDF): WEEKLY_TASKS_COMPLETION.pdf
Data Profiling Script and Report: profile_checkpoint1.py and data_profiling_report.json
Automated Weekly Compliance Script: weekly_compliance_report.py
