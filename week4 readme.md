TradeSight Export Analytics - Week 4 README (Core Analysis, Visualizations, and Validation)
Prepared by: Vasanta Mathad
Project: TradeSight Export Analytics (Chennai, 45 employees, 50 clients across 12 countries)
Repository: https://github.com/Vasantamathad/CYNARIS-PROJECT
Live Dashboard: https://cynaris.vercel.app/

1. Primary Analysis and Four Python Charts (with Interpretation Notes)

I generated all four required charts in Python directly from da_b2b_orders.csv using week4_charts.py and saved them in the charts folder. Each chart tests one of the core questions from Week 1 and Week 2.

Chart 1 (Trend): Monthly Realized Revenue vs. Gross Profit (charts/chart1_monthly_trend.png)
What it shows: I plotted monthly realized revenue and gross profit across all 14 operating months from January 2025 to February 2026. Monthly revenue stays mostly between INR 96M and INR 129M, with three clear spikes in April 2025 (INR 148.53M), September 2025 (INR 158.40M), and December 2025 (INR 184.42M). Gross profit moves right in step with revenue, holding close to 28% to 30% every month.
So what: TradeSight's seasonal demand peaks at quarter-ends and year-end (April, September, and December). Staffing extra customs clearance help and booking container slots ahead of those three months will stop backlogs from spilling into January, where we saw the worst monthly FX loss (-INR 1,058.27k in 2026-01).

Chart 2 (Distribution): Order Gross Margin % by Compliance Status (charts/chart2_margin_distribution.png)
What it shows: Most orders cluster nicely between 25% and 35% gross margin (848 out of 1,250 orders sit inside that middle band). However, the red bars stacked on top show a clear left shift when an order gets flagged at customs. In the lowest bucket under 20% margin, 21 out of 28 orders are compliance-flagged shipments. Overall, compliant orders average 30.94% margin while flagged orders drop to 27.47%, and a Welch t-test confirms this 3.47 percentage point drop is real (t = 6.50, p under 0.0001).
So what: A bad margin on an export order is rarely just a pricing problem. Most low-margin tail orders are triggered by preventable customs holds and extra handling fees, especially on special-license items (27.05% hold rate vs 11.20% without special licenses).

Chart 3 (Comparison): 12-Country Realized Revenue and Net FX Impact (charts/chart3_country_comparison.png)
What it shows: Japan leads all 12 markets at INR 189.23M across 109 orders, followed by Singapore (INR 169.84M), the United States (INR 166.83M), Australia (INR 162.34M), the UK (INR 160.10M), South Africa (INR 158.49M), and the Netherlands (INR 156.07M). Canada is the smallest market at INR 84.60M. Looking at the FX numbers on the right side tells a different story than raw volume. France (-INR 799.3k), Germany (-INR 682.2k), Saudi Arabia (-INR 566.3k), and Singapore (-INR 519.6k) lost the most money to currency drift, while Australia (+INR 438.9k), South Africa (+INR 344.2k), and UAE (+INR 336.4k) actually gained from rate movement.
So what: Revenue rank alone hides currency risk. Even though Netherlands sits seventh in revenue, it has the highest gross margin at 30.34% and a positive FX balance (+INR 174.0k), whereas Germany sits at the lowest margin (27.32%) partly because of heavy negative Euro drift.

Chart 4 (Correlation): FX Spot Drift % vs. Gross Profit Margin % (charts/chart4_fx_margin_correlation.png)
What it shows: Plotting FX rate drift from booking to settlement against gross margin across all 1,250 shipments shows a real upward slope (Pearson r = 0.2431, p under 0.0001). For every 1% favorable swing in exchange rate before settlement, order margin rises by roughly 0.67 percentage points. You can also see the red compliance-flagged dots pulling down the bottom half of the scatter plot regardless of FX direction.
So what: Currency risk and customs risk hit margins separately and add up when both go wrong together. Hedging Euro, Saudi Riyal, and Singapore Dollar invoices alone protects more than INR 1.88 million in annual FX downside, while pre-shipment compliance checks recover another INR 4.94 million if we cut holds in half.

2. Task 1: Refine and Validate 12-Country Analysis (Testing Assumptions and "So What")

When I checked my earlier assumptions against the actual numbers in da_b2b_orders.csv, three things stood out:
First, I assumed the US was our biggest country market and that OTD% was around 33% to 38%. Checking raw rows showed Japan is actually #1 in realized revenue (INR 189.23M across 109 orders), while the US is #3 (INR 166.83M across 119 orders, smaller average ticket size). And once I fixed empty delivery dates on the 66 In Transit shipments to proper SQL NULL in pipeline.py, true delivered On-Time Delivery settled at exactly 35.14% (416 on time out of 1,184 delivered orders).
Second, I assumed Tier 1 Strategic clients brought in the highest average profit. Checking per-client averages showed Tier 4 Growth clients actually average INR 1.20 Crore profit each compared to INR 0.87 Crore for Tier 1 Strategic clients.
Third, I checked whether Air Cargo improved On-Time Delivery compared to Sea Freight. Surprisingly, OTD% is basically the same for both (33.33% Air vs 33.27% Sea) because promised delivery windows already adjust for transit mode, yet Air Cargo still costs 3.10 percentage points in gross margin.

3. Task 2: Self-Review Reconciliation of Two Headline Numbers Back to Raw Data

Note on reference file: The task mentions p134_fx_rates.csv, which is not provided as a separate CSV in this pack. Instead, booking_fx_rate, settlement_fx_rate, and fx_gain_loss_inr are stored directly inside da_b2b_orders.csv across 1,250 rows. Here are two headline numbers I traced straight back to the raw CSV and what differences I found:

Reconciliation 1: Portfolio Realized Revenue (INR 1,724,140,493.69) and Country Breakdown
How I checked it: I summed order_value_inr_realized across all 1,250 rows directly in Python from da_b2b_orders.csv and compared it against SQL view vw_country_fx_summary, CHECKPOINT_1_STAKEHOLDER_BRIEF_AND_DATA_INVENTORY.md, and README.md.
What matched and what differed: The grand total matched to the exact paise (INR 1,724,140,493.69). However, when I looked at the older per-country table in CHECKPOINT_1 and README.md, I caught two real discrepancies: CHECKPOINT_1 had an early placeholder table putting United States at 114 orders / INR 172.40M and Japan at 103 orders / INR 128.94M, and README.md had rounded country figures that were off by roughly INR 4,000 to INR 7,000 per country compared to the raw CSV (for instance, README showed Japan at INR 189,230,550.84 while raw CSV sums to INR 189,225,440.12). I fixed both files right away so every country row in the repository now matches da_b2b_orders.csv exactly.

Reconciliation 2: Net Realized FX Impact (-INR 1,230,050.67) and On-Time Delivery Rate (35.14%)
How I checked it: I summed fx_gain_loss_inr across all 1,250 raw rows (-INR 1,230,050.67) and verified it equals SUM(order_value_inr_realized) minus SUM(order_value_inr_booked) (1,724,140,493.69 - 1,725,370,544.36 = -1,230,050.67 INR, zero difference). For OTD%, I checked shipment_status = Delivered On-Time (416 rows) divided by delivered rows where actual_delivery_date is non-empty (1,184 rows), giving 35.14%.
What differed: Earlier runs of pipeline.py showed 33.28% OTD (416/1,250) because empty delivery dates were loaded into SQLite as blank text strings instead of NULL, and data_profiling_report.json still held an older 38.88% figure. Fixing NULL handling in pipeline.py resolved the SQL mismatch to 35.14% and made all tables match the raw CSV.

4. Task 3: Check-by-Check Proof That 12-Country Analysis Meets the Criterion

CHK-01 (Exactly 12 destination countries present): MET. Evidence: SELECT COUNT(DISTINCT destination_country) FROM fct_export_orders returns 12, matching pipeline/validate.py whitelist check and charts/chart3_country_comparison.png.
CHK-02 (All 1,250 orders accounted for across countries): MET. Evidence: Summing order counts across the 12 countries in vw_country_fx_summary equals 1,250 (Japan 109, Singapore 116, US 119, Australia 100, UK 103, South Africa 110, Netherlands 106, Germany 85, France 98, Saudi Arabia 100, UAE 99, Canada 105).
CHK-03 (Zero blank or unmapped country names): MET. Evidence: check_12_country_analysis.py confirmed null_or_blank = 0 and 0 orphaned customer keys.
CHK-04 (FX impact computed accurately per country and currency): MET. Evidence: Realized minus booked INR equals fx_gain_loss_inr within 0.05 INR on all 1,250 rows (mismatches = 0); all 10 currencies show positive exchange rates.
CHK-05 (No stale or inconsistent country numbers across project docs): PREVIOUSLY PARTLY MET -> FIXED BEFORE SUBMISSION. README.md and CHECKPOINT_1_STAKEHOLDER_BRIEF_AND_DATA_INVENTORY.md previously held older rounded or draft country numbers and OTD 38.88%. I reconciled and updated both files directly against tradesight.db and da_b2b_orders.csv, and re-verified 8/8 checks passing in check_12_country_analysis.py.
CHK-06 (Visualizations and interpretation notes complete): MET. Evidence: week4_charts.py generates all 4 required chart types (trend, distribution, comparison, correlation) saved in charts/ with written interpretation notes above and embedded in the live dashboard at https://cynaris.vercel.app/.
