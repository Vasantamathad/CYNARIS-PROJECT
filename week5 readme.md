TradeSight Export Analytics - Week 5 README (Currency Impact Computed)
Prepared by: Vasanta Mathad
Project: TradeSight Export Analytics (Chennai, 45 employees, 50 clients across 12 countries)
Repository: https://github.com/Vasantamathad/CYNARIS-PROJECT
Live Dashboard: https://cynaris.vercel.app/

1. What I Analyzed and Built for Currency Impact Computed (Task 1)

For Week 5, I focused on the currency impact computed deliverable using Python and SQLite in week5_fx_analysis.py. Every order in da_b2b_orders.csv has both a booking FX rate and a settlement FX rate across 10 foreign currencies. I cleaned those fields in pipeline.py, checked that every exchange rate was positive, and created reports/currency_client_summary.csv so every customer in da_customer_profiles.csv (referred to as p134_clients.csv in the task card) has their own FX gain/loss and compliance exception count.

Overall, TradeSight booked INR 1,725,370,544.36 at order creation and collected INR 1,724,140,493.69 when payments settled. That leaves a net currency loss of -INR 1,230,050.67 across all 1,250 shipments. At first, that looked small next to total revenue, until I broke it down by month, currency, and client.

2. Working Evidence: All Four Charts Labeled with Questions and Key Numbers (Task 2)

I built four charts in charts/ using week5_fx_analysis.py. Every chart prints the question it answers and the key number right in its header.

Chart 1 (Trend): charts/w5_chart1_fx_monthly_trend.png
Question it answers: Are currency losses getting worse over time?
Number that matters: 6 straight losing months from Sep 2025 to Feb 2026 (-INR 2.78M total), with the worst loss in Jan 2026 (-INR 1,058.3k).
Written insight: From January to August 2025, monthly gains and losses balanced each other out and actually left us +INR 1.55M ahead. Then from September 2025 onward, every single month closed negative, wiping out all earlier gains and dragging the 14-month total to -INR 1.23M.

Chart 2 (Distribution): charts/w5_chart2_fx_drift_distribution.png
Question it answers: How far do FX rates drift between booking and settlement?
Number that matters: 684 of 1,250 orders (54.7%) fall in 1% to 3% moderate drift and account for -INR 1.81M net loss.
Written insight: Extreme currency swings above 3% happened on 149 orders and actually netted +INR 486.4k positive. The steady bleed sits right in the normal 1% to 3% band, where 332 negative-drift orders lost -INR 10.94M while 352 positive-drift orders only gained +INR 9.13M because larger invoices landed on the losing side.

Chart 3 (Comparison): charts/w5_chart3_currency_client_comparison.png
Question it answers: Which of our 10 currencies create the biggest INR FX losses?
Number that matters: EUR (-INR 1,307.5k), SAR (-INR 566.3k), and SGD (-INR 519.6k) drive -INR 2.39M in combined losses.
Written insight: Euro invoices alone lost more than the entire company net FX figure (-INR 1.31M across 289 orders). Australia (+INR 438.9k), South Africa (+INR 344.2k), and UAE (+INR 336.4k) helped cushion the hit, otherwise total losses would have been almost double. When I joined the 50 clients from da_customer_profiles.csv, Cape Cross Importers in Saudi Arabia (-INR 738,322.64 across 27 orders, 5 flagged for compliance) and Crescent Star Imports in Germany (-INR 680,041.99 across 19 orders, 0 flagged) topped the loss list.

Chart 4 (Correlation with Client and Compliance Reporting): charts/w5_chart4_size_vs_fx_correlation.png
Question it answers: What drives large FX swings, invoice size or compliance flags?
Number that matters: Pearson r = 0.8138 between booked order value and absolute FX swing.
Written insight: Honestly, I expected compliance holds to cause bigger currency losses by delaying settlement. Checking the numbers proved that wrong. The 198 compliance-flagged orders actually netted +INR 143,238.86 in FX (44.9% negative FX orders), while clean compliant orders netted -INR 1,373,289.53 (46.1% negative FX orders). Customs delays hurt order margin directly through extra handling fees and transit days, whereas huge FX swings come almost entirely from big invoice sizes hitting unhedged Euro, Riyal, or Singapore Dollar corridors.

3. Checking Work Against Acceptance Criterion and What Was Missing (Task 3)

When I checked my earlier work against "currency impact computed" before finalizing Week 5, I noticed three gaps that needed attention:
1. Client-level FX reporting paired with compliance flags was missing as its own export file. Fix completed: I added reports/currency_client_summary.csv via week5_fx_analysis.py so every single one of the 50 clients shows booked INR, realized INR, net FX impact, and flagged compliance order count in one clean table.
2. Separate FX charts with explicit question and key-number labels were missing (Week 4 only had one scatter plot for FX drift vs margin). Fix completed: Built all 4 dedicated FX charts (w5_chart1 to w5_chart4) covering trend, distribution, comparison, and size correlation.
3. Still missing outside our CSV pack: A separate daily market rate feed (p134_fx_rates.csv is referenced in project notes, while our pack only includes booking and settlement rates per order inside da_b2b_orders.csv), plus actual payment settlement dates and corporate forward-contract rates from the CFO. Until Finance supplies forward-hedging spreads or daily FX series, forward-contract ROI stays an estimate rather than an audited ledger figure.
