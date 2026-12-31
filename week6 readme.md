TradeSight Export Analytics - Week 6 README (Client Profitability Ranked & Deep-Dive Evidence)
Prepared by: Vasanta Mathad
Project: TradeSight Export Analytics (Chennai, 45 employees, 50 clients across 12 countries)
Repository: https://github.com/Vasantamathad/CYNARIS-PROJECT
Live Dashboard: https://cynaris.vercel.app/

1. Delivering Client Profitability Ranked (Task 1)

For this task, I ranked all 50 B2B client accounts from da_customer_profiles.csv against all 1,250 order lines in da_b2b_orders.csv (mapped to p134_shipments.csv in the prompt) using Python in week6_client_profitability.py and SQLite view vw_client_profitability_ranked. Every account now has its realized revenue, COGS, shipping cost, customs handling cost, FX impact, net gross profit, margin percentage, on-time delivery rate, and compliance flag count saved in reports/client_profitability_ranked.csv.

Across the full portfolio, the 50 accounts generated INR 494,730,887.74 in gross profit on INR 1,724,140,493.69 of realized revenue (28.69% blended margin). What surprised me right away was the gap between our top account and our bottom account. Aussie Bulk Distributors in Japan (#1) earned INR 25.74M in gross profit across 41 orders (28.40% margin), while Great Lakes Machinery in the Netherlands (#50) earned just INR 2.67M across 12 orders (27.62% margin), nearly a ten-to-one difference.

2. Working Evidence: All Four Charts Labeled with Questions and Key Numbers (Task 2)

I generated four charts in the charts folder using Python. Every chart prints the question it answers and the key number right at the top.

Chart 1 (Comparison): charts/w6_chart1_top10_vs_bottom10_clients.png
Question it answers: Who are our Top 10 and Bottom 10 clients by Gross Profit?
Number that matters: #1 Aussie Bulk (INR 25.74M) generates 9.6x more profit than #50 Great Lakes (INR 2.67M).
Written insight: Three of our Top 5 profit makers, Aussie Bulk Distributors (#1, INR 25.74M), Lyon Precision Tools (#3, INR 22.77M), and Emirates Trade Network (#5, INR 16.57M), are still tagged as Tier 4 Growth accounts in CRM. Meanwhile, Kyoto Precision Ltd (#46, INR 4.29M) and Great Lakes Machinery (#50, INR 2.67M) sit in Tier 1 Strategic despite low volume.

Chart 2 (Trend / Pareto Concentration): charts/w6_chart2_pareto_profit_concentration.png
Question it answers: How concentrated is gross profit across our 50 B2B clients?
Number that matters: Top 10 clients (20%) generate 37.44% (INR 185.23M); Top 20 earn 59.96% (INR 296.66M).
Written insight: Profit is meaningfully concentrated at the top, while the Bottom 10 accounts combined bring in only INR 46.53M (9.40%). Protecting SLA quality and pre-clearing compliance paperwork for the top 20 clients guards nearly 60% of TradeSight's profit.

Chart 3 (Distribution across CRM Tiers): charts/w6_chart3_tier_profit_misalignment.png
Question it answers: Do CRM client tiers match actual client gross profitability?
Number that matters: Tier 4 Growth averages INR 12.02M profit per client compared to Tier 1 Strategic at INR 8.72M (+37.8% higher).
Written insight: When I plotted all 50 accounts under their CRM tiers, Tier 1 Strategic actually dragged behind both Tier 2 Enterprise (INR 11.52M avg) and Tier 4 Growth (INR 12.02M avg). Tier 1 Strategic accounts also carry a 17.96% compliance exception rate versus 13.59% in Tier 4 Growth, showing that account labels have drifted away from actual commercial value.

Chart 4 (Correlation across K-Means Segments): charts/w6_chart4_orders_vs_profit_clusters.png
Question it answers: How strongly does order frequency predict client Gross Profit?
Number that matters: Pearson r = 0.7623 (Orders vs Client Profit); 7 Core Champions drive 28.0% of total profit (INR 138.52M).
Written insight: Repeat ordering explains most of the profit gap across accounts. My K-Means clustering (k=4, Silhouette 0.263) separated 7 Core Champions averaging 35.3 orders and 4.9 days recency from 13 Compliance-Friction accounts averaging a 20.38% exception rate and 7 Cooling accounts that have not placed an order for an average of 56.0 days.

3. Check Against Acceptance Criterion and What Was Missing (Task 3)

Comparing my work against the client profitability ranked criterion showed two small gaps before today's cleanup:
1. Missing full 50-row standalone ranked CSV with Pareto cumulative share: Earlier tables in README.md and reports/baseline_metrics_summary.md only printed Top 5 or Top 10 rows. Fix completed: week6_client_profitability.py exports all 50 ranked accounts with COGS, freight, customs cost, FX impact, and cumulative Pareto share into reports/client_profitability_ranked.csv.
2. Missing dedicated chart visuals with question and key-number labels for client ranking (to match da_b2b_orders.csv / p134_shipments.csv): Fix completed: Generated all 4 charts (w6_chart1 through w6_chart4) and embedded them in WEEK6_CLIENT_PROFITABILITY_RANKED.pdf.
3. Deeper Model Validation Note (from Week 6 Review Feedback): In deep_dive_analysis.py, the L2 Logistic Regression compliance risk classifier was validated using an 80/20 stratified holdout split (251 test orders: Test ROC-AUC 0.7137, 74.5% accuracy, 65.0% recall, 34.2% precision; confusion matrix TP 26, TN 161, FP 50, FN 14) and 5-fold stratified cross-validation (mean CV AUC 0.6393, std 0.0562). Class balancing improves recall from below 30% to 65.0% so risky special-license shipments get caught before gate-in at the trade-off of 50 false-positive pre-checks, which are low cost compared to -3.47 pp margin erosion on an actual customs hold.

Still outside our dataset (noted transparently): Client-level sales servicing cost (account manager hours or credit financing interest on Net 60/Net 90 terms) is not inside the CSVs, so client profitability reflects gross margin after COGS, freight, and customs fees rather than net EBIT after financing cost.
