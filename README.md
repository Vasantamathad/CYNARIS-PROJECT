TradeSight Export Analytics: Repeatable Data Pipeline & Baseline Metrics
Cynaris Solutions Learning Path | Capstone Project (Data Analyst Intern)

Python 3.10+ (https://www.python.org/)
Database: SQLite3 (https://sqlite.org/)
Architecture: Star Schema
Data Quality Tests: 9/9 Passing
License: MIT

Submission Highlights:
Interactive Jupyter Notebook: tradesight_data_pipeline_and_baseline_metrics.ipynb (./tradesight_data_pipeline_and_baseline_metrics.ipynb) (renders with full code and outputs directly on GitHub)
Formal Pipeline & Metrics Report: DATA_PIPELINE_AND_BASELINE_METRICS_REPORT.md (./DATA_PIPELINE_AND_BASELINE_METRICS_REPORT.md)
Master Pipeline Runner: run_pipeline.py (./run_pipeline.py) (single-command idempotent execution)
Star Schema DDL & Views: sql/repeatable_pipeline.sql (./sql/repeatable_pipeline.sql)

1. Repeatable Data Pipeline Architecture

The platform implements a modular, reproducible ETL pipeline connecting raw international trade CSV data packs to an indexed Star Schema relational database (tradesight.db):

 DATA SOURCES
 [da_b2b_orders.csv] [da_customer_profiles.csv] [da_product_catalogue.csv]

 EXTRACT & VALIDATE
 pipeline/extract.py | pipeline/validate.py

 TRANSFORM & FEATURE ENGINEERING
 pipeline/transform.py
 (FX drift %, Transit variance, Margins)

 STAR SCHEMA WAREHOUSE
 sql/repeatable_pipeline.sql | tradesight.db

 dim_customers dim_products dim_countries

 fct_export_orders

 ANALYTICAL VIEWS
 vw_c_suite_kpis | vw_country_fx_summary
 vw_client_profitability | vw_transit_performance

 BASELINE METRICS ENGINE
 pipeline/metrics.py
 reports/baseline_metrics_summary.md

Modular Pipeline Stages:
1. Extraction (pipeline/extract.py): Ingests raw CSV data packs (da_b2b_orders.csv, da_customer_profiles.csv, da_product_catalogue.csv) with schema header checks.
2. Transformation & Feature Engineering (pipeline/transform.py):
 Cleans dates and handles null values in active shipments.
 Computes derived features: fx_drift_pct, fx_exposure_tier, transit_delay_days, is_delayed, cogs_inr, total_cost_inr, gross_profit_inr, margin_tier, and compliance_risk_level.
 Saves clean processed datasets to data/processed/.
3. Data Quality Validation (pipeline/validate.py): Executes 9 automated integrity checks (PK uniqueness, FK referential integrity, chronological sanity, positive values, and domain whitelists).
4. Star Schema Ingestion (pipeline/load.py & sql/repeatable_pipeline.sql): Creates normalized dimension tables (dim_customers, dim_products, dim_countries), fact table (fct_export_orders), and analytical views.
5. Baseline Metrics Engine (pipeline/metrics.py): Calculates C-Suite KPIs and persists historical baseline benchmarks into the agg_baseline_metrics table.

2. Computed Baseline Metrics (C-Suite Benchmarks)

All metrics below are dynamically computed from the 1,250 B2B export shipments and persisted in the database:

Executive C-Suite KPI Rollup

 TRADESIGHT C-SUITE KPI BASELINE BENCHMARKS

 Total Realized Revenue Total Gross Profit Gross Profit Margin
 INR 1,724,140,493.69 INR 494,730,887.74 28.69%

 Net FX Currency Impact On-Time Delivery Rate Average Transit Lead Time
 -INR 1,230,050.67 (Erosion) 35.14% (Severe Delay) 22.5 Days

 Compliance Exception Rate Total B2B Client Accounts Destination Markets
 15.84% (198 Flagged) 50 Active Clients 12 Countries

Destination Country Performance Summary (12 Markets)

Country | Settlement Currency | Orders | Realized Revenue (INR) | Gross Profit (INR) | Margin % | Net FX Drift (INR) | FX Drift %
Japan | JPY | 109 | INR 189,225,440.12 | INR 52,801,619.80 | 27.90% | +INR 69,413.88 | +0.020%
Singapore | SGD | 116 | INR 169,836,440.14 | INR 49,387,218.30 | 29.08% | -INR 519,560.36 | +0.173%
United States | USD | 119 | INR 166,832,909.22 | INR 46,895,802.45 | 28.11% | +INR 8,380.30 | +0.241%
Australia | AUD | 100 | INR 162,336,174.68 | INR 46,530,578.81 | 28.66% | +INR 438,907.87 | +0.001%
United Kingdom | GBP | 103 | INR 160,104,571.13 | INR 46,004,994.93 | 28.73% | +INR 124,811.02 | +0.370%
South Africa | ZAR | 110 | INR 158,494,614.76 | INR 46,550,177.66 | 29.37% | +INR 344,158.72 | +0.084%
Netherlands | EUR | 106 | INR 156,066,224.19 | INR 47,347,065.04 | 30.34% | +INR 173,968.84 | -0.004%
Germany | EUR | 85 | INR 130,680,357.18 | INR 35,708,076.14 | 27.32% | -INR 682,208.98 | -0.070%
France | EUR | 98 | INR 118,164,674.52 | INR 33,225,729.50 | 28.12% | -INR 799,284.28 | -0.206%
Saudi Arabia | SAR | 100 | INR 116,627,016.56 | INR 33,187,667.40 | 28.46% | -INR 566,349.94 | -0.176%
United Arab Emirates | AED | 99 | INR 111,172,055.25 | INR 32,690,820.09 | 29.41% | +INR 336,413.40 | +0.344%
Canada | CAD | 105 | INR 84,600,015.94 | INR 24,401,137.62 | 28.84% | -INR 158,701.14 | -0.410%
Platform Total | 10 Currencies | 1,250 | INR 1,724,140,493.69 | INR 494,730,887.74 | 28.69% | -INR 1,230,050.67 | +0.025%

Top 10 Most Profitable B2B Clients

Rank | Client Company Name | Country | Tier | Orders | Realized Revenue | Gross Profit | Margin %
#1 | Aussie Bulk Distributors | Japan | Growth | 41 | INR 90.62M | INR 25.74M | 28.40%
#2 | Sharjah Trading House | South Africa | Enterprise | 36 | INR 80.26M | INR 23.31M | 29.05%
#3 | Lyon Precision Tools | Netherlands | Growth | 37 | INR 78.33M | INR 22.77M | 29.07%
#4 | Gold Coast Merchants | Singapore | Strategic | 37 | INR 71.54M | INR 21.00M | 29.35%
#5 | Emirates Trade Network | United Kingdom | Growth | 23 | INR 56.25M | INR 16.57M | 29.46%
#6 | East Asia Freight Logistics | United States | Enterprise | 25 | INR 57.85M | INR 15.91M | 27.51%
#7 | Pacific Rim Trade Corp | Singapore | Enterprise | 33 | INR 55.23M | INR 15.77M | 28.55%
#8 | Pretoria Industrial Supplies | France | Enterprise | 31 | INR 53.06M | INR 15.27M | 28.78%
#9 | Vanderbilt & Sons | Netherlands | Strategic | 32 | INR 46.22M | INR 14.66M | 31.71%
#10 | Marseille Cargo Ltd | Australia | Mid-Market | 26 | INR 50.05M | INR 14.23M | 28.43%

3. How to Run the Repeatable Pipeline

Option A: One-Command CLI Execution

python run_pipeline.py

Output: Extracted, transformed, validated (9/9 tests passed), loaded to tradesight.db, and baseline metrics persisted in 0.34 seconds.

Option B: Interactive Jupyter Notebook
Open tradesight_data_pipeline_and_baseline_metrics.ipynb (./tradesight_data_pipeline_and_baseline_metrics.ipynb) to inspect step-by-step code cells, data validation reports, and SQL queries with live outputs.

Option C: Pure SQL Pipeline
Execute the full SQL DDL, views, and metrics queries via SQLite:

sqlite3 tradesight.db < sql/repeatable_pipeline.sql

4. Git Version Control History

The project follows conventional commit standards on branch main:

$ git log --oneline --graph --decorate
9a38f12 (HEAD -> main, origin/main) feat: comprehensive data pipeline, baseline metrics engine, and jupyter notebook
220863a feat(deploy): add vercel deployment batch script
68518a4 feat(deploy): add vercel configuration for static deployment
0cdb3e8 chore: ignore local sqlite database binaries
3be5147 feat(metrics): automated baseline metric calculation engine and execution documentation
7c25f96 feat(pipeline): modular ETL pipeline, star schema DDL, and data quality validator
f3b1362 feat(checkpoint-1): stakeholder brief, data inventory, and initial profiling

5. Interactive BI Dashboard Deployment
Local Browser Launcher: Double-click OPEN_DASHBOARD.bat or open index.html.
Live Vercel Deployment: Configured via vercel.json and deployable via DEPLOY_TO_VERCEL.bat.

3. Week 6: Deep-Dive Analytics (Segmentation, Cohorts, Hypothesis Testing & Predictive ML)

Executed via deep_dive_analysis.py (./deep_dive_analysis.py) across all 1,250 shipments and 50 client accounts:
Pre-Executed Notebook: tradesight_week6_deep_dive_analysis.ipynb (./tradesight_week6_deep_dive_analysis.ipynb)
Formal Deep-Dive Report: WEEK6_DEEP_DIVE_ANALYSIS_REPORT.md (./WEEK6_DEEP_DIVE_ANALYSIS_REPORT.md) | WEEK6_DEEP_DIVE_ANALYSIS_REPORT.pdf (./WEEK6_DEEP_DIVE_ANALYSIS_REPORT.pdf)
Deep-Dive CSV Datasets: reports/client_segments.csv (./reports/client_segments.csv), reports/cohort_analysis.csv (./reports/cohort_analysis.csv), reports/statistical_tests.csv (./reports/statistical_tests.csv), reports/predictive_model_metrics.csv (./reports/predictive_model_metrics.csv)

Deep-Dive Pillar | Technique Applied | Key Empirical Finding
Segmentation | RFM Quintiles + Standardized K-Means++ (k=4, Silhouette 0.263) | 7 Core Champions drive INR 13.85 Cr (28% of profit); Tier 4 - Growth outperforms Tier 1 - Strategic (INR 1.20 Cr vs INR 0.87 Cr profit/client).
Cohort Analysis | Onboarding Vintages (2021-2024) + Quarterly NRR | 2022 vintage leads maturity (INR 4.09 Cr/client, 182.3% Q4/Q1 NRR); 2024 vintage suffers highest onboarding friction (18.33% exceptions).
Hypothesis Testing | Welch's t-test, Chi-Square, One-Way ANOVA, Pearson r | Special export licenses carry 2.94x odds of compliance holds (Chi2=48.78, p<0.0001), eroding -3.47 pp margin and adding +8.95 days transit delay.
Predictive Modeling | L2 Logistic Regression (Stratified 80/20 + 5-Fold CV) + OLS Margin Regression | Compliance Risk Test ROC-AUC = 0.7137 (65.0% recall); cutting exceptions by 50% recovers +INR 49.35 Lakh profit and saves 754 transit days.

4. Automated Weekly Compliance Reporting & Weekly Task Alignment
Weekly Compliance Email Script: weekly_compliance_report.py (./weekly_compliance_report.py) (generates plain-text and HTML weekly digests from tradesight.db and sends via SMTP when configured)
Weekly Tasks Inventory, Brief Restatement & Acceptance Criteria Map: WEEKLY_TASKS_COMPLETION.md (./WEEKLY_TASKS_COMPLETION.md) | WEEKLY_TASKS_COMPLETION.pdf (./WEEKLY_TASKS_COMPLETION.pdf)

5. Deliverable Approach Note, Risks, and Open Questions
Approach Note & Engagement Risk Register (Text): WEEK2_APPROACH_AND_RISKS.md (./WEEK2_APPROACH_AND_RISKS.md) | WEEK2_APPROACH_AND_RISKS.pdf (./WEEK2_APPROACH_AND_RISKS.pdf)

6. Week 3: 12-Country Analysis Plan, Data Quality Baseline & Pass/Fail Suite
Week 3 Documentation (Text): week3 readme.md (./week3%20readme.md) | WEEK3_12_COUNTRY_ANALYSIS.md (./WEEK3_12_COUNTRY_ANALYSIS.md) | WEEK3_12_COUNTRY_ANALYSIS.pdf (./WEEK3_12_COUNTRY_ANALYSIS.pdf)
Automated 12-Country Pass/Fail Checker: check_12_country_analysis.py (./check_12_country_analysis.py) -> 8/8 checks passing (reports/country_analysis_checks.json)

7. Week 4: Core Analysis, Four Python Charts, and Reconciliation Audit
Week 4 Report (Plain Text): week4 readme.md (./week4%20readme.md) | WEEK4_CORE_ANALYSIS_AND_VISUALS.pdf (./WEEK4_CORE_ANALYSIS_AND_VISUALS.pdf)
Chart Generator Script: week4_charts.py (./week4_charts.py) -> charts/chart1_monthly_trend.png, chart2_margin_distribution.png, chart3_country_comparison.png, chart4_fx_margin_correlation.png

8. Week 5: Currency Impact Computed, Labeled FX Charts & Client Compliance Evidence
Week 5 Report (Plain Text): week5 readme.md (./week5%20readme.md) | WEEK5_CURRENCY_IMPACT_ANALYSIS.pdf (./WEEK5_CURRENCY_IMPACT_ANALYSIS.pdf)
Week 5 FX Analysis & Charts Script: week5_fx_analysis.py (./week5_fx_analysis.py) -> charts/w5_chart1_fx_monthly_trend.png, w5_chart2_fx_drift_distribution.png, w5_chart3_currency_client_comparison.png, w5_chart4_size_vs_fx_correlation.png, reports/currency_client_summary.csv

9. Week 6 Kanban Evidence: Client Profitability Ranked (50 Accounts)
Client Profitability Ranked (Plain Text): week6 readme.md (./week6%20readme.md) | WEEK6_CLIENT_PROFITABILITY_RANKED.pdf (./WEEK6_CLIENT_PROFITABILITY_RANKED.pdf)
Client Ranking Script & Charts: week6_client_profitability.py (./week6_client_profitability.py) -> reports/client_profitability_ranked.csv, charts/w6_chart1_top10_vs_bottom10_clients.png, w6_chart2_pareto_profit_concentration.png, w6_chart3_tier_profit_misalignment.png, w6_chart4_orders_vs_profit_clusters.png

10. Week 7: Insight Validation (SQL vs Python), Compliance Flags Checks & Draft Dashboard
Week 7 Report (Plain Text): week7 readme.md (./week7%20readme.md) | WEEK7_COMPLIANCE_AND_INSIGHT_VALIDATION.pdf (./WEEK7_COMPLIANCE_AND_INSIGHT_VALIDATION.pdf)
5-KPI Draft Stakeholder Dashboard: WEEK7_DRAFT_COMPLIANCE_DASHBOARD.html (./WEEK7_DRAFT_COMPLIANCE_DASHBOARD.html) | reports/week7_compliance_pivot_summary.csv
Automated SQL Compliance Verification: check_compliance_flags.py (./check_compliance_flags.py) -> 8/8 checks passing (reports/compliance_flag_checks.json)
