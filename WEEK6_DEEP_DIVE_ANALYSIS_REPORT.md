# TradeSight Export Analytics — Week 6 Deep-Dive Analysis Report
**Cynaris Solutions Learning Path | Data Analyst Intern Capstone**  
**Client:** TradeSight Global Export Management Ltd. (Chennai, India)  
**Scope:** 1,250 B2B Export Orders · 50 Enterprise Clients · 12 Destination Markets · Jan 2025 – Feb 2026  
**Execution Script:** [`deep_dive_analysis.py`](./deep_dive_analysis.py) *(Zero-dependency pure Python execution on `tradesight.db`)*

---

## Executive Summary & Core Findings

Building upon the Milestone 1 Data Inventory (Approved) and Week 3 Repeatable ETL Pipeline (Approved), this deep-dive investigation executes **all four analytical pillars**—Client Segmentation, Cohort Retention Analysis, Statistical Hypothesis Testing, and Predictive Modeling—on the curated Star Schema warehouse (`tradesight.db`).

### Top 5 Actionable Discoveries
1. **Special-License Compliance Bottleneck (`p < 0.0001`):** Shipments requiring special export licenses exhibit a **27.05% compliance exception rate** vs. **11.20%** for non-licensed goods (**2.94x higher odds**, $\chi^2 = 48.78$). Flagged shipments suffer a **-3.47 percentage point gross margin erosion** ($t = 6.50, p < 0.0001$) and **+8.95 additional transit days** ($t = 11.19, p < 0.0001$).
2. **CRM Tier Misalignment (`Tier 4 - Growth` outperforming `Tier 1 - Strategic`):** Behavioral K-Means clustering ($k=4$, Silhouette $= 0.263$) reveals that `Tier 4 - Growth` accounts average **₹1.20 Cr profit/client** (highest among all tiers) vs. `Tier 1 - Strategic` at **₹0.87 Cr/client**. Meanwhile, **7 Champions** (14% of clients) drive **₹13.85 Cr** (28.0% of total profit), and **7 Cooling/High-Recency accounts** have gone **56.0 days** without an order.
3. **2024 Onboarding Cohort Friction:** While mature **2022-vintage clients** generate **₹4.09 Cr revenue/client** with **182.3% Q4-vs-Q1 Net Revenue Retention** and **14.08%** compliance exceptions, **2024-vintage clients** generate **₹2.39 Cr/client** (-41.6%) and suffer the highest compliance exception rate (**18.33%**).
4. **Air vs. Sea Margin–Velocity Frontier (`p < 0.0001`):** Air Cargo reduces mean transit lead time by **18.78 days** (7.02d vs. 25.80d) at a statistically significant **-3.10 pp gross margin cost** (27.83% vs. 30.94%, $t = 7.90, p < 0.0001$), with virtually identical OTD% (33.33% vs. 33.27%) because promised SLAs already account for mode.
5. **Predictive Recovery Quantified (`+₹49.35 Lakh Profit`):** An L2-regularized Logistic Regression classifier predicts compliance holds out-of-sample with **0.7137 Test ROC-AUC** (65.0% recall). Coupled with OLS Margin Regression ($R^2 = 0.3109$), reducing compliance exceptions by **50%** via pre-shipment automated license/HS-code checks recovers **₹4,935,493.73 in gross profit** and saves **754 transit days**.

---

## Methodology & Key Assumptions

| Analytical Dimension | Methodology Applied | Explicit Modeling Assumptions |
|---|---|---|
| **Pillar 1: Segmentation** | RFM Quintile Scoring (1–5) + Standardized K-Means++ Clustering ($z$-score normalized across Recency, Frequency, Monetary Profit, Margin %, Exception Rate %) | Reference snapshot date fixed at **2026-02-28** (end of observation window). $k=4$ selected via Elbow + Silhouette analysis across $k \in [2,6]$. |
| **Pillar 2: Cohort Analysis** | Client onboarding vintage cohorts (2021–2024) tracked across 2025-Q1 through 2026-Q1 active retention & quarterly revenue expansion (NRR). | `2026-Q1` covers Jan–Feb 2026 (2 months vs. 3-month full quarters); therefore NRR compares full quarters `2025-Q4` vs `2025-Q1`. |
| **Pillar 3: Hypothesis Testing** | Welch's Two-Sample $t$-test (unequal variances), Pearson $\chi^2$ Test of Independence, One-Way ANOVA ($F$-test), Pearson $r$ correlation, Cohen's $d$, Cramér's $V$. | $\alpha = 0.05$ significance threshold. Welch's $t$-test chosen over Student's $t$ due to imbalanced group sizes (e.g., 198 flagged vs. 1,052 compliant). |
| **Pillar 4: Predictive Modeling** | Class-balanced L2 Logistic Regression (Compliance Risk) + OLS Multiple Linear Regression (Gross Margin %), evaluated via stratified 80/20 split & 5-fold CV. | No future leakage: Compliance classifier excludes post-dispatch outcomes (`actual_delivery_date`, `transit_delay_days`, `customs_handling_inr`). What-if simulation assumes linear margin impact. |

---

## 1. Pillar 1: Client Segmentation (RFM + K-Means Clustering)

Evaluating $k=2..6$ yielded Silhouette scores of: $k=2$ (`0.226`), $k=3$ (`0.238`), **$k=4$ (`0.263`)**, $k=5$ (`0.259`), $k=6$ (`0.267`). **$k=4$** provides the cleanest local peak in cluster cohesion alongside distinct executive actionability.

### Behavioral Cluster Profiles (`agg_client_segments`)

| Segment Persona | Clients | Avg Recency | Avg Orders | Total Profit (INR) | Avg Margin % | Avg Compliance Exc % | Avg OTD % |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Cluster B: Core Volume Steady Anchors** | 23 | 12.2d | 24.4 | ₹205,494,396.37 | 27.49% | 14.51% | 34.1% |
| **Cluster A: Core High-Value Champions** | 7 | 4.9d | 35.3 | ₹138,515,714.75 | 29.27% | 15.76% | 36.1% |
| **Cluster C: High-Margin Compliance-Friction** | 13 | 9.0d | 22.5 | ₹106,341,033.14 | 30.79% | 20.38% | 29.9% |
| **Cluster D: Cooling / High-Recency Accounts** | 7 | 56.0d | 21.1 | ₹44,379,743.48 | 29.47% | 10.99% | 31.2% |

### CRM Tier vs. Actual Profitability Misalignment

| CRM Client Tier | Clients | Avg Profit / Client (INR) | Total Profit (INR) | Avg Exception Rate % | Strategic Finding |
|---|---:|---:|---:|---:|---|
| **Tier 1 - Strategic** | 16 | ₹8,715,334.49 | ₹139,445,351.87 | 17.96% | Over-indexed on complex compliance orders (17.96% exc rate); lower avg profit than Tier 2 & 4 |
| **Tier 2 - Enterprise** | 14 | ₹11,520,062.27 | ₹161,280,871.72 | 12.88% | Highest total tier profit (₹16.13 Cr) & lowest exception rate (12.88%) |
| **Tier 3 - Mid-Market** | 10 | ₹7,385,061.87 | ₹73,850,618.74 | 18.24% | Highest compliance exception rate (18.24%) & lowest profit/client |
| **Tier 4 - Growth** | 10 | ₹12,015,404.54 | ₹120,154,045.41 | 13.59% | **Highest profit/client (₹1.20 Cr)** despite 'Growth' label — prime upgrade candidates |

---

## 2. Pillar 2: Cohort Analysis (Onboarding Vintages & Quarterly Retention)

| Onboarding Vintage | Clients | Orders | Orders / Client | Rev / Client (INR Cr) | Profit / Client (INR Cr) | Blended Margin % | Exception Rate % | 2025-Q1 Active | 2025-Q4 Active | Q4 vs Q1 NRR % |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **2021** | 16 | 421 | 26.31 | ₹3.43 Cr | ₹0.99 Cr | 28.91% | 14.73% | 100.0% | 100.0% | **144.8%** |
| **2022** | 11 | 284 | 25.82 | ₹4.09 Cr | ₹1.17 Cr | 28.55% | 14.08% | 100.0% | 100.0% | **182.3%** |
| **2023** | 11 | 294 | 26.73 | ₹3.97 Cr | ₹1.13 Cr | 28.40% | 17.01% | 100.0% | 100.0% | **107.3%** |
| **2024** | 12 | 251 | 20.92 | ₹2.39 Cr | ₹0.69 Cr | 28.96% | 18.33% | 91.7% | 100.0% | **106.4%** |

**Cohort Insights:**
- **Account Maturity Effect:** 2022-vintage partners expand aggressively across 2025 (**182.3% Q4-vs-Q1 NRR**), reaching **₹4.09 Cr/client** with the lowest friction (**14.08%** compliance exceptions).
- **Onboarding Friction in 2024 Cohort:** Newly onboarded 2024 clients order less frequently (**20.9 orders/client** vs. 26.3+ for older cohorts) and experience **18.33%** compliance exceptions—signaling a gap in pre-shipment KYC/documentation onboarding.
- **Platform Retention Stability:** Across the 49 clients active in `2025-Q1`, quarterly repeat retention held at **100.0%** through `2025-Q4` and **95.9%** in partial `2026-Q1`.

---

## 3. Pillar 3: Statistical Hypothesis Testing

| ID | Hypothesis Tested | Method | Test Statistic & df | p-Value | Effect Size | Decision ($\alpha=0.05$) |
|---|---|---|---|---|---|---|
| **H1** | Products requiring special export licenses exhibit higher compliance exception rates | Pearson Chi-Square Test of Independence (2x2) + Odds Ratio | `Chi2 = 48.7782` (df=1) | **< 0.0001** | OR = 2.94x (Cramer V = 0.198) | **REJECT H0** |
| **H2A** | Compliance exceptions significantly erode order-level Gross Profit Margin % | Welch Two-Sample t-test + Cohen's d | `Welch t = 6.5026` (df=228.9) | **< 0.0001** | Diff = +3.47 pp (Cohen d = 0.672) | **REJECT H0** |
| **H2B** | Compliance exceptions extend end-to-end transit lead times | Welch Two-Sample t-test + Cohen's d | `Welch t = 11.185` (df=260.6) | **< 0.0001** | Diff = +8.95 days (Cohen d = 0.881) | **REJECT H0** |
| **H3** | Air Cargo trades significant Gross Margin % for speed vs Sea Freight | Welch Two-Sample t-test + Cohen's d | `Welch t = 7.9031` (df=312.1) | **< 0.0001** | Diff = +3.10 pp (Cohen d = 0.598) | **REJECT H0** |
| **H4A** | Mean Gross Profit Margin % differs across the 5 Product Categories | One-Way ANOVA F-test + Eta-Squared | `F-stat = 24.5869` (df=(4, 1245)) | **< 0.0001** | Eta^2 = 0.0732 | **REJECT H0** |
| **H4B** | Compliance exception probability is dependent on Product Category | Pearson Chi-Square Test (5x2) + Cramer's V | `Chi2 = 37.1409` (df=4) | **< 0.0001** | Cramer V = 0.172 | **REJECT H0** |
| **H5** | FX Spot Rate Drift % linearly correlates with realized order Gross Margin % | Pearson Product-Moment Correlation (r) | `Pearson r = 0.2431` (n=1250) | **< 0.0001** | R^2 = 5.91% variance explained | **REJECT H0** |

---

## 4. Pillar 4: Predictive Modeling & Profit Recovery Simulation

### Model A: Compliance Exception Risk Classifier (`L2-Regularized Logistic Regression`)
- **Validation Split:** Stratified 80/20 (`n_train = 999`, `n_test = 251`) + 5-Fold Stratified Cross-Validation
- **Holdout Performance:** **Test ROC-AUC = `0.7137`** | 5-Fold CV ROC-AUC = `0.6393 ± 0.0562`
- **Confusion Matrix (Holdout n=251):** `TP = 26`, `TN = 161`, `FP = 50`, `FN = 14` → **Recall = `65.0%`**, **Accuracy = `74.5%`**

| Feature Predictor | Logistic Weight ($\beta$) | Odds Ratio | Risk Impact |
|---|---:|---:|---|
| `requires_special_license` | `+0.9023` | **2.465x** | Increases Risk |
| `cat_specialty_chemicals` | `+0.4560` | **1.578x** | Increases Risk |
| `mode_sea_freight` | `+0.3971` | **1.487x** | Increases Risk |
| `country_uk` | `+0.2944` | **1.342x** | Increases Risk |
| `pay_letter_of_credit` | `+0.2334` | **1.263x** | Increases Risk |
| `log_order_value` | `+0.2166` | **1.242x** | Increases Risk |
| `reliability_scaled` | `+0.0759` | **1.079x** | Increases Risk |

### Model B: Gross Profit Margin Predictor (`Multiple Linear Regression - OLS`)
- **Holdout Performance:** **Test $R^2$ = `0.3109`** (Adjusted $R^2$ = `0.2881`), **RMSE = `4.253 pp`**, **MAE = `3.058 pp`**
- **Compliance Penalty Coefficient:** `is_compliance_exception` carries $\beta =$ **`-3.5745 pp`** holding shipping mode, FX drift, and product category constant.
- **FX Sensitivity Coefficient:** Every `+1.0%` favorable FX spot drift lifts gross margin by **`+0.6238 pp`**.

### What-If Prescriptive Simulation: 50% Pre-Clearance Compliance Automation
- Reducing compliance exceptions across the `198` flagged consignments by **50%** yields:
  - **Estimated Gross Profit Recovery:** **`+₹4,935,493.73`** (`+₹49.35 Lakh`)
  - **Estimated Logistics Time Saved:** **`754 cumulative transit days`**

---

## 5. Strategic Recommendations for TradeSight Leadership
1. **Automated Pre-Dispatch License & HS-Code Gatekeeper:** Deploy automated document validation on `requires_special_license = 1` and `Specialty Chemicals` orders prior to gate-in at Ennore/Kattupalli ports (targets 50%+ of exceptions, unlocking ~₹49.35L profit recovery).
2. **Re-Tier `Tier 4 - Growth` Top Accounts & Win-Back the 7 Cooling Accounts:** Promote high-profit `Tier 4 - Growth` clients (e.g., *Aussie Bulk Distributors*, *Lyon Precision Tools*) to Strategic SLA status, and trigger account-manager outreach for the **7 Cooling Accounts** averaging **56.0 days** recency.
3. **Forward FX Hedging on EUR, SAR, and SGD Lanes:** Prioritize 60–70% forward-cover hedging on `EUR` (-₹13.08L drift), `SAR` (-₹5.66L drift), and `SGD` (-₹5.20L drift) corridors.
4. **Structured 90-Day Compliance Onboarding Playbook:** Target 2024-vintage clients (18.33% exception rate) with standardized LC & Phytosanitary checklist templates.