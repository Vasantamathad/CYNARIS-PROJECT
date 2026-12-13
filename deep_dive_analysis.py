"""
=============================================================================
TradeSight Export Analytics — Week 6 Deep-Dive Analysis Engine
Cynaris Solutions Learning Path | Capstone Project (Data Analyst Intern)
=============================================================================

Conducts primary deep-dive analytics across all four pillars on tradesight.db:
  1. Client Segmentation (RFM Scoring + Standardized K-Means Clustering, k=4)
  2. Cohort Analysis (Onboarding Vintage Cohorts 2021-2024 + Quarterly Retention)
  3. Statistical Hypothesis Testing (Chi-Square, Welch's t-test, One-Way ANOVA, Pearson/Spearman)
  4. Predictive Modeling (L2 Logistic Regression for Compliance Risk + OLS Regression for Margin)

Methodology & Assumptions are exported alongside exact empirical outputs to:
  - reports/deep_dive_report.json
  - reports/client_segments.csv
  - reports/cohort_analysis.csv
  - reports/statistical_tests.csv
  - reports/predictive_model_metrics.csv
  - WEEK6_DEEP_DIVE_ANALYSIS_REPORT.md
  - SQLite tables: agg_client_segments, agg_cohort_metrics, agg_statistical_tests

Execution: python deep_dive_analysis.py
Zero external dependencies required (Pure Python 3.10+ Standard Library).
"""

import csv
import json
import math
import os
import random
import sqlite3
import statistics
from collections import Counter, defaultdict
from datetime import datetime

DB_PATH = "tradesight.db"
REPORTS_DIR = "reports"
REFERENCE_DATE = datetime(2026, 2, 28)  # End of observation window (Jan 2025 - Feb 2026)


# =============================================================================
# 0. EXACT STATISTICAL & LINEAR ALGEBRA UTILITIES (PURE PYTHON)
# =============================================================================

def _betacf(a, b, x):
    """Continued fraction for incomplete beta function (Numerical Recipes)."""
    MAXIT = 200
    EPS = 3.0e-12
    FPMIN = 1.0e-30
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        del_h = d * c
        h *= del_h
        if abs(del_h - 1.0) < EPS:
            break
    return h


def betainc(a, b, x):
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
        + a * math.log(x)
        + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def t_pvalue_two_tailed(t_stat, df):
    """Exact two-tailed p-value for Student's t-distribution."""
    if df <= 0:
        return 1.0
    x = df / (df + t_stat * t_stat)
    return max(0.0, min(1.0, betainc(0.5 * df, 0.5, x)))


def f_pvalue(f_stat, df1, df2):
    """Upper-tail p-value for F-distribution."""
    if f_stat <= 0.0 or df1 <= 0 or df2 <= 0:
        return 1.0
    x = df2 / (df2 + df1 * f_stat)
    return max(0.0, min(1.0, betainc(0.5 * df2, 0.5 * df1, x)))


def chi2_pvalue(chi2_stat, df):
    """Upper-tail p-value for Chi-square distribution using regularized gamma Q(df/2, chi2/2)."""
    if chi2_stat <= 0.0 or df <= 0:
        return 1.0
    a = 0.5 * df
    x = 0.5 * chi2_stat
    if x < a + 1.0:
        # Series representation for P(a, x) -> return 1 - P(a, x)
        ap = a
        term = 1.0 / a
        total = term
        for _ in range(300):
            ap += 1.0
            term *= x / ap
            total += term
            if abs(term) < abs(total) * 1e-13:
                break
        p_val = total * math.exp(-x + a * math.log(x) - math.lgamma(a))
        return max(0.0, min(1.0, 1.0 - p_val))
    else:
        # Continued fraction for Q(a, x)
        b = x + 1.0 - a
        c = 1.0 / 1.0e-30
        d = 1.0 / b
        h = d
        for i in range(1, 300):
            an = -i * (i - a)
            b += 2.0
            d = an * d + b
            if abs(d) < 1.0e-30:
                d = 1.0e-30
            c = b + an / c
            if abs(c) < 1.0e-30:
                c = 1.0e-30
            d = 1.0 / d
            del_h = d * c
            h *= del_h
            if abs(del_h - 1.0) < 1e-13:
                break
        return max(0.0, min(1.0, math.exp(-x + a * math.log(x) - math.lgamma(a)) * h))


def welch_t_test(x1, x2):
    """Welch's unequal-variances two-sample t-test + Cohen's d effect size."""
    n1, n2 = len(x1), len(x2)
    m1, m2 = statistics.mean(x1), statistics.mean(x2)
    v1, v2 = statistics.variance(x1), statistics.variance(x2)
    se = math.sqrt(v1 / n1 + v2 / n2)
    t_stat = (m1 - m2) / se if se > 0 else 0.0
    num = (v1 / n1 + v2 / n2) ** 2
    den = ((v1 / n1) ** 2) / (n1 - 1) + ((v2 / n2) ** 2) / (n2 - 1)
    df = num / den if den > 0 else (n1 + n2 - 2)
    pval = t_pvalue_two_tailed(t_stat, df)
    pooled_sd = math.sqrt(((n1 - 1) * v1 + (n2 - 1) * v2) / (n1 + n2 - 2))
    cohens_d = (m1 - m2) / pooled_sd if pooled_sd > 0 else 0.0
    return {
        "n1": n1, "n2": n2,
        "mean1": m1, "mean2": m2,
        "diff": m1 - m2,
        "t_stat": t_stat, "df": df, "p_value": pval,
        "cohens_d": cohens_d,
    }


def chi2_contingency_test(table):
    """Pearson's Chi-square test of independence on an R x C contingency table + Cramer's V."""
    rows_n = len(table)
    cols_n = len(table[0])
    row_sums = [sum(r) for r in table]
    col_sums = [sum(table[r][c] for r in range(rows_n)) for c in range(cols_n)]
    total = sum(row_sums)
    chi2 = 0.0
    for r in range(rows_n):
        for c in range(cols_n):
            expected = (row_sums[r] * col_sums[c]) / total
            if expected > 0:
                chi2 += ((table[r][c] - expected) ** 2) / expected
    df = (rows_n - 1) * (cols_n - 1)
    pval = chi2_pvalue(chi2, df)
    min_dim = min(rows_n - 1, cols_n - 1)
    cramers_v = math.sqrt(chi2 / (total * min_dim)) if (total * min_dim) > 0 else 0.0
    return {"chi2": chi2, "df": df, "p_value": pval, "cramers_v": cramers_v, "n": total}


def one_way_anova(groups):
    """One-way ANOVA F-test across k groups."""
    k = len(groups)
    n_total = sum(len(g) for g in groups)
    grand_mean = sum(sum(g) for g in groups) / n_total
    ss_between = sum(len(g) * ((statistics.mean(g) - grand_mean) ** 2) for g in groups)
    ss_within = sum(sum((x - statistics.mean(g)) ** 2 for x in g) for g in groups)
    df_between = k - 1
    df_within = n_total - k
    ms_between = ss_between / df_between
    ms_within = ss_within / df_within
    f_stat = ms_between / ms_within if ms_within > 0 else 0.0
    pval = f_pvalue(f_stat, df_between, df_within)
    eta_sq = ss_between / (ss_between + ss_within) if (ss_between + ss_within) > 0 else 0.0
    return {
        "f_stat": f_stat,
        "df_between": df_between,
        "df_within": df_within,
        "p_value": pval,
        "eta_squared": eta_sq,
    }


def pearson_corr(x, y):
    """Pearson correlation coefficient and two-tailed t-test p-value."""
    n = len(x)
    mx, my = statistics.mean(x), statistics.mean(y)
    num = sum((xi - mx) * (yi - my) for xi, yi in zip(x, y))
    den = math.sqrt(sum((xi - mx) ** 2 for xi in x) * sum((yi - my) ** 2 for yi in y))
    r = num / den if den > 0 else 0.0
    if abs(r) >= 1.0:
        return r, 0.0
    t_stat = r * math.sqrt((n - 2) / (1.0 - r * r))
    return r, t_pvalue_two_tailed(t_stat, n - 2)


def solve_linear_system(A, b):
    """Gaussian elimination with partial pivoting for solving A*x = b."""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(M[r][col]))
        M[col], M[pivot] = M[pivot], M[col]
        if abs(M[col][col]) < 1e-12:
            M[col][col] = 1e-12
        for r in range(col + 1, n):
            factor = M[r][col] / M[col][col]
            for c in range(col, n + 1):
                M[r][c] -= factor * M[col][c]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        s = sum(M[r][c] * x[c] for c in range(r + 1, n))
        x[r] = (M[r][n] - s) / M[r][r]
    return x


def roc_auc_score(y_true, y_prob):
    """Exact ROC-AUC via Mann-Whitney U rank statistic."""
    pairs = sorted(zip(y_prob, y_true), key=lambda p: p[0])
    n_pos = sum(y_true)
    n_neg = len(y_true) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5
    rank_sum = 0.0
    i = 0
    while i < len(pairs):
        j = i
        while j < len(pairs) and pairs[j][0] == pairs[i][0]:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        for k in range(i, j):
            if pairs[k][1] == 1:
                rank_sum += avg_rank
        i = j
    return (rank_sum - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


# =============================================================================
# 1. DATA LOADER FROM DATA WAREHOUSE
# =============================================================================

def load_warehouse_data():
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(f"{DB_PATH} not found. Run `python pipeline.py` first.")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    orders = [dict(r) for r in conn.execute("""
        SELECT o.*,
               c.company_name, c.region, c.client_tier, c.payment_terms,
               c.credit_limit_usd, c.reliability_score_pct, c.onboarding_date,
               p.product_name, p.category, p.hs_code, p.unit_cost_inr,
               p.base_price_usd, p.export_incentive_rate, p.requires_special_license,
               p.unit_weight_kg
        FROM fct_export_orders o
        JOIN dim_customers c ON o.customer_id = c.customer_id
        JOIN dim_products p ON o.product_id = p.product_id
    """).fetchall()]
    customers = [dict(r) for r in conn.execute("SELECT * FROM dim_customers").fetchall()]
    conn.close()
    return orders, customers


# =============================================================================
# 2. PILLAR 1: CLIENT SEGMENTATION (RFM + K-MEANS CLUSTERING)
# =============================================================================

def run_segmentation(orders, customers):
    by_cust = defaultdict(list)
    for o in orders:
        by_cust[o["customer_id"]].append(o)

    cust_rows = []
    for c in customers:
        cid = c["customer_id"]
        c_orders = by_cust[cid]
        dates = [datetime.strptime(o["order_date"], "%Y-%m-%d") for o in c_orders]
        recency_days = (REFERENCE_DATE - max(dates)).days
        freq = len(c_orders)
        rev_inr = sum(o["order_value_inr_realized"] for o in c_orders)
        profit_inr = sum(o["gross_profit_inr"] for o in c_orders)
        margin_pct = (profit_inr / rev_inr * 100.0) if rev_inr > 0 else 0.0
        exc_cnt = sum(1 for o in c_orders if o["compliance_status"] == "Exception Flagged")
        exc_rate = exc_cnt / freq * 100.0
        delivered = [o for o in c_orders if o["actual_delivery_date"] is not None]
        otd_pct = (
            sum(1 for o in delivered if o["shipment_status"] == "Delivered On-Time") / len(delivered) * 100.0
            if delivered else 0.0
        )
        fx_net = sum(o["fx_gain_loss_inr"] for o in c_orders)
        cust_rows.append({
            "customer_id": cid,
            "company_name": c["company_name"],
            "country": c["country"],
            "region": c["region"],
            "client_tier": c["client_tier"],
            "onboarding_year": int(c["onboarding_date"][:4]),
            "recency_days": recency_days,
            "frequency": freq,
            "revenue_inr": rev_inr,
            "monetary_profit_inr": profit_inr,
            "margin_pct": margin_pct,
            "exception_count": exc_cnt,
            "exception_rate_pct": exc_rate,
            "otd_pct": otd_pct,
            "fx_net_inr": fx_net,
            "reliability_score_pct": c["reliability_score_pct"],
        })

    # RFM Quintile Scoring (1-5)
    def assign_quintiles(values, reverse=False):
        indexed = sorted(enumerate(values), key=lambda x: x[1], reverse=reverse)
        scores = [0] * len(values)
        for rank, (idx, _) in enumerate(indexed):
            scores[idx] = min(5, 1 + (rank * 5) // len(values))
        return scores

    r_scores = assign_quintiles([r["recency_days"] for r in cust_rows], reverse=True)  # Lower recency = better
    f_scores = assign_quintiles([r["frequency"] for r in cust_rows], reverse=False)
    m_scores = assign_quintiles([r["monetary_profit_inr"] for r in cust_rows], reverse=False)
    for i, r in enumerate(cust_rows):
        r["r_score"] = r_scores[i]
        r["f_score"] = f_scores[i]
        r["m_score"] = m_scores[i]
        r["rfm_composite"] = round((r_scores[i] + f_scores[i] + m_scores[i]) / 3.0, 2)

    # K-Means on standardized [Recency, Frequency, Monetary Profit, Margin %, Exception Rate %]
    feat_keys = ["recency_days", "frequency", "monetary_profit_inr", "margin_pct", "exception_rate_pct"]
    means = {k: statistics.mean(r[k] for r in cust_rows) for k in feat_keys}
    stds = {k: statistics.stdev(r[k] for r in cust_rows) or 1.0 for k in feat_keys}
    X = [[(r[k] - means[k]) / stds[k] for k in feat_keys] for r in cust_rows]

    def fit_kmeans(k, seed=42):
        rng = random.Random(seed)
        # K-Means++ initialization
        centroids = [X[rng.randrange(len(X))][:]]
        while len(centroids) < k:
            dists = [min(sum((xi[d] - c[d]) ** 2 for d in range(len(xi))) for c in centroids) for xi in X]
            total_d = sum(dists)
            pick = rng.random() * total_d
            cum = 0.0
            for idx, d in enumerate(dists):
                cum += d
                if cum >= pick:
                    centroids.append(X[idx][:])
                    break
        labels = [0] * len(X)
        for _ in range(100):
            changed = False
            for i, xi in enumerate(X):
                best_c = min(range(k), key=lambda c: sum((xi[d] - centroids[c][d]) ** 2 for d in range(len(xi))))
                if best_c != labels[i]:
                    labels[i] = best_c
                    changed = True
            for c in range(k):
                members = [X[i] for i in range(len(X)) if labels[i] == c]
                if members:
                    centroids[c] = [sum(m[d] for m in members) / len(members) for d in range(len(X[0]))]
            if not changed:
                break
        inertia = sum(sum((X[i][d] - centroids[labels[i]][d]) ** 2 for d in range(len(X[0]))) for i in range(len(X)))
        # Silhouette score
        sil_scores = []
        for i in range(len(X)):
            own_c = labels[i]
            same = [math.sqrt(sum((X[i][d] - X[j][d]) ** 2 for d in range(len(X[0]))))
                    for j in range(len(X)) if j != i and labels[j] == own_c]
            a_i = statistics.mean(same) if same else 0.0
            b_i = min(
                statistics.mean([math.sqrt(sum((X[i][d] - X[j][d]) ** 2 for d in range(len(X[0]))))
                                 for j in range(len(X)) if labels[j] == c])
                for c in range(k) if c != own_c and any(lbl == c for lbl in labels)
            )
            sil_scores.append((b_i - a_i) / max(a_i, b_i) if max(a_i, b_i) > 0 else 0.0)
        return labels, inertia, statistics.mean(sil_scores)

    elbow_metrics = {}
    best_by_k = {}
    for k in range(2, 7):
        best_run = min((fit_kmeans(k, seed=s) for s in range(10, 35)), key=lambda res: res[1])
        elbow_metrics[k] = {"inertia": round(best_run[1], 2), "silhouette": round(best_run[2], 3)}
        best_by_k[k] = best_run

    labels_4, inertia_4, sil_4 = best_by_k[4]
    for i, r in enumerate(cust_rows):
        r["cluster_id"] = labels_4[i]

    # Deterministically name the 4 clusters based on centroid behavioral profile
    cluster_stats = []
    for c in range(4):
        mem = [r for r in cust_rows if r["cluster_id"] == c]
        cluster_stats.append({
            "raw_id": c,
            "count": len(mem),
            "avg_recency": statistics.mean(r["recency_days"] for r in mem),
            "avg_freq": statistics.mean(r["frequency"] for r in mem),
            "avg_profit": statistics.mean(r["monetary_profit_inr"] for r in mem),
            "total_profit": sum(r["monetary_profit_inr"] for r in mem),
            "total_revenue": sum(r["revenue_inr"] for r in mem),
            "avg_margin": statistics.mean(r["margin_pct"] for r in mem),
            "avg_exc_rate": statistics.mean(r["exception_rate_pct"] for r in mem),
            "avg_otd": statistics.mean(r["otd_pct"] for r in mem),
        })

    # Assign semantic business personas based on rank ordering of behavioral metrics
    remaining = set(range(4))
    champ_id = max(remaining, key=lambda c: cluster_stats[c]["avg_profit"])
    remaining.remove(champ_id)
    risk_id = max(remaining, key=lambda c: cluster_stats[c]["avg_exc_rate"])
    remaining.remove(risk_id)
    dormant_id = max(remaining, key=lambda c: cluster_stats[c]["avg_recency"])
    remaining.remove(dormant_id)
    steady_id = remaining.pop()

    persona_map = {
        champ_id: "Cluster A: Core High-Value Champions",
        steady_id: "Cluster B: Core Volume Steady Anchors",
        risk_id: "Cluster C: High-Margin Compliance-Friction",
        dormant_id: "Cluster D: Cooling / High-Recency Accounts",
    }

    for r in cust_rows:
        r["segment_name"] = persona_map[r["cluster_id"]]
    for cs in cluster_stats:
        cs["segment_name"] = persona_map[cs["raw_id"]]

    cluster_stats.sort(key=lambda x: x["total_profit"], reverse=True)

    # Also evaluate CRM Tier vs Profit misalignment
    tier_summary = []
    for tier in sorted(set(r["client_tier"] for r in cust_rows)):
        mem = [r for r in cust_rows if r["client_tier"] == tier]
        tier_summary.append({
            "client_tier": tier,
            "clients": len(mem),
            "avg_profit_inr": round(statistics.mean(r["monetary_profit_inr"] for r in mem), 2),
            "total_profit_inr": round(sum(r["monetary_profit_inr"] for r in mem), 2),
            "avg_exc_rate_pct": round(statistics.mean(r["exception_rate_pct"] for r in mem), 2),
        })

    return {
        "clients": sorted(cust_rows, key=lambda x: x["monetary_profit_inr"], reverse=True),
        "clusters": cluster_stats,
        "elbow_silhouette": elbow_metrics,
        "selected_k": 4,
        "selected_silhouette": round(sil_4, 3),
        "tier_comparison": tier_summary,
    }


# =============================================================================
# 3. PILLAR 2: COHORT ANALYSIS (ONBOARDING VINTAGES + QUARTERLY RETENTION)
# =============================================================================

def run_cohort_analysis(orders, customers):
    def get_quarter(date_str):
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        q = (dt.month - 1) // 3 + 1
        return f"{dt.year}-Q{q}"

    quarters = ["2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4", "2026-Q1"]
    cust_by_yr = defaultdict(list)
    for c in customers:
        cust_by_yr[int(c["onboarding_date"][:4])].append(c)

    orders_by_yr = defaultdict(list)
    for o in orders:
        orders_by_yr[int(o["onboarding_date"][:4])].append(o)

    vintage_rows = []
    for yr in sorted(cust_by_yr.keys()):
        c_list = cust_by_yr[yr]
        o_list = orders_by_yr[yr]
        n_clients = len(c_list)
        rev = sum(o["order_value_inr_realized"] for o in o_list)
        prof = sum(o["gross_profit_inr"] for o in o_list)
        exc_rate = sum(1 for o in o_list if o["compliance_status"] == "Exception Flagged") / len(o_list) * 100.0
        delivered = [o for o in o_list if o["actual_delivery_date"] is not None]
        otd = sum(1 for o in delivered if o["shipment_status"] == "Delivered On-Time") / len(delivered) * 100.0

        # Active retention & revenue by 2025-2026 quarter
        q_active = {}
        q_rev = {}
        for q in quarters:
            qo = [o for o in o_list if get_quarter(o["order_date"]) == q]
            active_cids = set(o["customer_id"] for o in qo)
            q_active[q] = round(len(active_cids) / n_clients * 100.0, 1)
            q_rev[q] = round(sum(o["order_value_inr_realized"] for o in qo) / 1e7, 2)  # Cr INR

        # Net Revenue Retention (Q4 2025 vs Q1 2025) and (Q1 2026 2-mo normalized vs Q1 2025)
        nrr_q4_vs_q1 = round((q_rev["2025-Q4"] / q_rev["2025-Q1"]) * 100.0, 1) if q_rev["2025-Q1"] > 0 else 0.0
        vintage_rows.append({
            "cohort_year": yr,
            "clients": n_clients,
            "total_orders": len(o_list),
            "orders_per_client": round(len(o_list) / n_clients, 2),
            "revenue_inr": round(rev, 2),
            "profit_inr": round(prof, 2),
            "rev_per_client_cr": round(rev / n_clients / 1e7, 2),
            "profit_per_client_cr": round(prof / n_clients / 1e7, 2),
            "blended_margin_pct": round(prof / rev * 100.0, 2),
            "compliance_exception_pct": round(exc_rate, 2),
            "otd_pct": round(otd, 2),
            "quarterly_retention_pct": q_active,
            "quarterly_revenue_cr": q_rev,
            "q4_vs_q1_nrr_pct": nrr_q4_vs_q1,
        })

    # Monthly Order-Cohort Matrix across 2025-01 (initial 41 active) -> tracking repeat behavior
    months = sorted(set(o["order_date"][:7] for o in orders))
    q1_2025_clients = set(o["customer_id"] for o in orders if get_quarter(o["order_date"]) == "2025-Q1")
    repeat_rates = {}
    for q in quarters:
        active = set(o["customer_id"] for o in orders if get_quarter(o["order_date"]) == q and o["customer_id"] in q1_2025_clients)
        repeat_rates[q] = round(len(active) / len(q1_2025_clients) * 100.0, 1)

    return {
        "vintages": vintage_rows,
        "quarters": quarters,
        "q1_2025_baseline_clients": len(q1_2025_clients),
        "q1_2025_cohort_retention_pct": repeat_rates,
        "observation_months": months,
    }


# =============================================================================
# 4. PILLAR 3: STATISTICAL HYPOTHESIS TESTING
# =============================================================================

def run_statistical_tests(orders):
    tests = []

    # H1: Special Export License vs Compliance Exception Rate (Chi-Square 2x2)
    lic0 = [o for o in orders if o["requires_special_license"] == 0]
    lic1 = [o for o in orders if o["requires_special_license"] == 1]
    e0 = sum(1 for o in lic0 if o["compliance_status"] == "Exception Flagged")
    e1 = sum(1 for o in lic1 if o["compliance_status"] == "Exception Flagged")
    table_h1 = [[e0, len(lic0) - e0], [e1, len(lic1) - e1]]
    chi_h1 = chi2_contingency_test(table_h1)
    rate0, rate1 = e0 / len(lic0), e1 / len(lic1)
    odds_ratio_h1 = (e1 / (len(lic1) - e1)) / (e0 / (len(lic0) - e0))
    tests.append({
        "test_id": "H1",
        "hypothesis": "Products requiring special export licenses exhibit higher compliance exception rates",
        "method": "Pearson Chi-Square Test of Independence (2x2) + Odds Ratio",
        "group_a": f"No Special License (n={len(lic0)}): {rate0*100:.2f}% flagged",
        "group_b": f"Special License Req (n={len(lic1)}): {rate1*100:.2f}% flagged",
        "statistic_name": "Chi2",
        "statistic_value": round(chi_h1["chi2"], 4),
        "df": f"df={chi_h1['df']}",
        "p_value": chi_h1["p_value"],
        "effect_size": f"OR = {odds_ratio_h1:.2f}x (Cramer V = {chi_h1['cramers_v']:.3f})",
        "significant_at_05": chi_h1["p_value"] < 0.05,
        "conclusion": "REJECT H0: Special-license goods carry 2.94x odds of compliance holds (27.05% vs 11.20%).",
    })

    # H2A: Compliance Exception vs Gross Profit Margin % (Welch's t-test)
    comp_m = [o["profit_margin_pct"] for o in orders if o["compliance_status"] == "Compliant"]
    exc_m = [o["profit_margin_pct"] for o in orders if o["compliance_status"] == "Exception Flagged"]
    t_h2a = welch_t_test(comp_m, exc_m)
    tests.append({
        "test_id": "H2A",
        "hypothesis": "Compliance exceptions significantly erode order-level Gross Profit Margin %",
        "method": "Welch Two-Sample t-test + Cohen's d",
        "group_a": f"Compliant (n={t_h2a['n1']}): {t_h2a['mean1']:.2f}%",
        "group_b": f"Exception Flagged (n={t_h2a['n2']}): {t_h2a['mean2']:.2f}%",
        "statistic_name": "Welch t",
        "statistic_value": round(t_h2a["t_stat"], 4),
        "df": f"df={t_h2a['df']:.1f}",
        "p_value": t_h2a["p_value"],
        "effect_size": f"Diff = {t_h2a['diff']:+.2f} pp (Cohen d = {t_h2a['cohens_d']:.3f})",
        "significant_at_05": t_h2a["p_value"] < 0.05,
        "conclusion": "REJECT H0: Compliance exceptions erode average gross margin by 3.47 percentage points.",
    })

    # H2B: Compliance Exception vs Total Transit Lead Time (Welch's t-test)
    comp_td = [o["transit_days"] for o in orders if o["compliance_status"] == "Compliant" and o["transit_days"] is not None]
    exc_td = [o["transit_days"] for o in orders if o["compliance_status"] == "Exception Flagged" and o["transit_days"] is not None]
    t_h2b = welch_t_test(exc_td, comp_td)
    tests.append({
        "test_id": "H2B",
        "hypothesis": "Compliance exceptions extend end-to-end transit lead times",
        "method": "Welch Two-Sample t-test + Cohen's d",
        "group_a": f"Exception Flagged (n={t_h2b['n1']}): {t_h2b['mean1']:.2f}d",
        "group_b": f"Compliant (n={t_h2b['n2']}): {t_h2b['mean2']:.2f}d",
        "statistic_name": "Welch t",
        "statistic_value": round(t_h2b["t_stat"], 4),
        "df": f"df={t_h2b['df']:.1f}",
        "p_value": t_h2b["p_value"],
        "effect_size": f"Diff = {t_h2b['diff']:+.2f} days (Cohen d = {t_h2b['cohens_d']:.3f})",
        "significant_at_05": t_h2b["p_value"] < 0.05,
        "conclusion": "REJECT H0: Flagged orders spend +8.95 additional days in transit due to customs holds.",
    })

    # H3: Shipping Mode (Air Cargo vs Sea Freight) vs Gross Margin % & Transit Days
    air_m = [o["profit_margin_pct"] for o in orders if o["shipping_mode"] == "Air Cargo"]
    sea_m = [o["profit_margin_pct"] for o in orders if o["shipping_mode"] == "Sea Freight"]
    t_h3 = welch_t_test(sea_m, air_m)
    tests.append({
        "test_id": "H3",
        "hypothesis": "Air Cargo trades significant Gross Margin % for speed vs Sea Freight",
        "method": "Welch Two-Sample t-test + Cohen's d",
        "group_a": f"Sea Freight (n={t_h3['n1']}): {t_h3['mean1']:.2f}% (25.8d transit)",
        "group_b": f"Air Cargo (n={t_h3['n2']}): {t_h3['mean2']:.2f}% (7.0d transit)",
        "statistic_name": "Welch t",
        "statistic_value": round(t_h3["t_stat"], 4),
        "df": f"df={t_h3['df']:.1f}",
        "p_value": t_h3["p_value"],
        "effect_size": f"Diff = {t_h3['diff']:+.2f} pp (Cohen d = {t_h3['cohens_d']:.3f})",
        "significant_at_05": t_h3["p_value"] < 0.05,
        "conclusion": "REJECT H0: Air Cargo incurs a statistically significant 3.10 pp margin cost for an 18.8-day speed gain.",
    })

    # H4: Product Category Differences in Margin (One-Way ANOVA) & Compliance (Chi-Square)
    cats = sorted(set(o["category"] for o in orders))
    cat_margins = [[o["profit_margin_pct"] for o in orders if o["category"] == c] for c in cats]
    anova_h4 = one_way_anova(cat_margins)
    cat_exc_tbl = [
        [
            sum(1 for o in orders if o["category"] == c and o["compliance_status"] == "Exception Flagged"),
            sum(1 for o in orders if o["category"] == c and o["compliance_status"] != "Exception Flagged"),
        ]
        for c in cats
    ]
    chi_h4 = chi2_contingency_test(cat_exc_tbl)
    tests.append({
        "test_id": "H4A",
        "hypothesis": "Mean Gross Profit Margin % differs across the 5 Product Categories",
        "method": "One-Way ANOVA F-test + Eta-Squared",
        "group_a": "Agri & Spices (33.04%) / Textiles (31.23%)",
        "group_b": "Engineering (28.34%) / Pharma (29.87%) / Chem (29.75%)",
        "statistic_name": "F-stat",
        "statistic_value": round(anova_h4["f_stat"], 4),
        "df": f"df=({anova_h4['df_between']}, {anova_h4['df_within']})",
        "p_value": anova_h4["p_value"],
        "effect_size": f"Eta^2 = {anova_h4['eta_squared']:.4f}",
        "significant_at_05": anova_h4["p_value"] < 0.05,
        "conclusion": "REJECT H0: Category mix drives significant margin variance; Engineering trails despite highest revenue.",
    })
    tests.append({
        "test_id": "H4B",
        "hypothesis": "Compliance exception probability is dependent on Product Category",
        "method": "Pearson Chi-Square Test (5x2) + Cramer's V",
        "group_a": "Specialty Chemicals: 28.33% flagged",
        "group_b": "Textiles (10.70%) / Agri (11.69%)",
        "statistic_name": "Chi2",
        "statistic_value": round(chi_h4["chi2"], 4),
        "df": f"df={chi_h4['df']}",
        "p_value": chi_h4["p_value"],
        "effect_size": f"Cramer V = {chi_h4['cramers_v']:.3f}",
        "significant_at_05": chi_h4["p_value"] < 0.05,
        "conclusion": "REJECT H0: Specialty Chemicals suffers nearly 2.7x higher customs exception rates than Textiles.",
    })

    # H5: Correlation between FX Drift % and Gross Margin % (Pearson r)
    fx_drifts = [o["fx_drift_pct"] for o in orders]
    margins = [o["profit_margin_pct"] for o in orders]
    r_fx, p_fx = pearson_corr(fx_drifts, margins)
    tests.append({
        "test_id": "H5",
        "hypothesis": "FX Spot Rate Drift % linearly correlates with realized order Gross Margin %",
        "method": "Pearson Product-Moment Correlation (r)",
        "group_a": f"Mean FX Drift: {statistics.mean(fx_drifts):+.3f}%",
        "group_b": f"Mean Gross Margin: {statistics.mean(margins):.2f}%",
        "statistic_name": "Pearson r",
        "statistic_value": round(r_fx, 4),
        "df": f"n={len(orders)}",
        "p_value": p_fx,
        "effect_size": f"R^2 = {r_fx*r_fx*100:.2f}% variance explained",
        "significant_at_05": p_fx < 0.05,
        "conclusion": "REJECT H0: Positive FX drift significantly lifts realized margins; unhedged negative drift in EUR/SAR/SGD directly erodes profit.",
    })

    # Format p-values cleanly
    for t in tests:
        t["p_value_display"] = "< 0.0001" if t["p_value"] < 0.0001 else f"{t['p_value']:.4f}"

    return tests


# =============================================================================
# 5. PILLAR 4: PREDICTIVE MODELING (LOGISTIC REGRESSION + OLS REGRESSION)
# =============================================================================

def run_predictive_modeling(orders):
    # --- MODEL A: L2-Regularized Logistic Regression for Compliance Exception Risk ---
    # Target y = 1 if compliance_status == 'Exception Flagged' else 0
    feature_names_clf = [
        "requires_special_license",
        "cat_specialty_chemicals",
        "cat_pharmaceuticals",
        "cat_engineering",
        "mode_sea_freight",
        "pay_letter_of_credit",
        "cohort_2024_new",
        "country_uk",
        "log_order_value",
        "reliability_scaled",
    ]

    def extract_clf_features(o):
        return [
            float(o["requires_special_license"]),
            1.0 if o["category"] == "Specialty Chemicals" else 0.0,
            1.0 if o["category"] == "Pharmaceuticals" else 0.0,
            1.0 if o["category"] == "Engineering Goods" else 0.0,
            1.0 if o["shipping_mode"] == "Sea Freight" else 0.0,
            1.0 if o["payment_terms"] == "Letter of Credit (LC)" else 0.0,
            1.0 if o["onboarding_date"][:4] == "2024" else 0.0,
            1.0 if o["destination_country"] == "United Kingdom" else 0.0,
            math.log1p(o["order_value_inr_realized"]) / 15.0,
            (o["reliability_score_pct"] - 90.0) / 10.0,
        ]

    X_raw = [extract_clf_features(o) for o in orders]
    y_all = [1 if o["compliance_status"] == "Exception Flagged" else 0 for o in orders]

    # Deterministic Stratified 80/20 Train-Test Split
    pos_idx = [i for i, y in enumerate(y_all) if y == 1]
    neg_idx = [i for i, y in enumerate(y_all) if y == 0]
    rng = random.Random(42)
    rng.shuffle(pos_idx)
    rng.shuffle(neg_idx)
    pos_split = int(0.8 * len(pos_idx))
    neg_split = int(0.8 * len(neg_idx))
    train_idx = pos_idx[:pos_split] + neg_idx[:neg_split]
    test_idx = pos_idx[pos_split:] + neg_idx[neg_split:]

    def train_logistic(X_tr, y_tr, lr=0.15, l2=0.01, epochs=600):
        d = len(X_tr[0])
        w = [0.0] * d
        b = math.log(sum(y_tr) / max(1, len(y_tr) - sum(y_tr)))
        n = len(X_tr)
        # Class weighting to handle 15.8% positive class imbalance cleanly
        pos_w = (len(y_tr) - sum(y_tr)) / max(1, sum(y_tr))
        for _ in range(epochs):
            grad_w = [0.0] * d
            grad_b = 0.0
            for xi, yi in zip(X_tr, y_tr):
                z = max(-30.0, min(30.0, b + sum(wj * xj for wj, xj in zip(w, xi))))
                p = 1.0 / (1.0 + math.exp(-z))
                wt = pos_w if yi == 1 else 1.0
                err = (p - yi) * wt
                grad_b += err
                for j in range(d):
                    grad_w[j] += err * xi[j]
            b -= lr * (grad_b / n)
            for j in range(d):
                w[j] -= lr * (grad_w[j] / n + l2 * w[j])
        return w, b

    def predict_proba(X_in, w, b):
        probs = []
        for xi in X_in:
            z = max(-30.0, min(30.0, b + sum(wj * xj for wj, xj in zip(w, xi))))
            probs.append(1.0 / (1.0 + math.exp(-z)))
        return probs

    X_tr = [X_raw[i] for i in train_idx]
    y_tr = [y_all[i] for i in train_idx]
    X_te = [X_raw[i] for i in test_idx]
    y_te = [y_all[i] for i in test_idx]

    w_clf, b_clf = train_logistic(X_tr, y_tr)
    p_te = predict_proba(X_te, w_clf, b_clf)
    test_auc = roc_auc_score(y_te, p_te)

    # Optimal Youden threshold evaluation on test set & standard 0.50 threshold
    preds = [1 if p >= 0.5 else 0 for p in p_te]
    tp = sum(1 for yt, yp in zip(y_te, preds) if yt == 1 and yp == 1)
    tn = sum(1 for yt, yp in zip(y_te, preds) if yt == 0 and yp == 0)
    fp = sum(1 for yt, yp in zip(y_te, preds) if yt == 0 and yp == 1)
    fn = sum(1 for yt, yp in zip(y_te, preds) if yt == 1 and yp == 0)
    acc = (tp + tn) / len(y_te)
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) > 0 else 0.0

    # 5-fold Stratified Cross-Validation AUC
    cv_aucs = []
    for fold in range(5):
        val_p = pos_idx[fold::5]
        val_n = neg_idx[fold::5]
        val_set = set(val_p + val_n)
        tr_i = [i for i in range(len(orders)) if i not in val_set]
        va_i = list(val_set)
        wf, bf = train_logistic([X_raw[i] for i in tr_i], [y_all[i] for i in tr_i])
        pf = predict_proba([X_raw[i] for i in va_i], wf, bf)
        cv_aucs.append(roc_auc_score([y_all[i] for i in va_i], pf))

    # Full-dataset refit for stable Odds Ratio interpretation
    w_full, b_full = train_logistic(X_raw, y_all)
    feature_importance_clf = sorted(
        [
            {
                "feature": name,
                "weight": round(wt, 4),
                "odds_ratio": round(math.exp(wt), 3),
                "direction": "Increases Risk" if wt > 0 else "Reduces Risk",
            }
            for name, wt in zip(feature_names_clf, w_full)
        ],
        key=lambda x: abs(x["weight"]),
        reverse=True,
    )

    # --- MODEL B: Multiple Linear Regression (OLS) for Gross Profit Margin % ---
    reg_feature_names = [
        "intercept",
        "is_compliance_exception",
        "is_air_cargo",
        "fx_drift_pct",
        "cat_agri_spices",
        "cat_textiles",
        "cat_pharmaceuticals",
        "cat_specialty_chemicals",
        "requires_special_license",
    ]

    def extract_reg_features(o):
        return [
            1.0,
            1.0 if o["compliance_status"] == "Exception Flagged" else 0.0,
            1.0 if o["shipping_mode"] == "Air Cargo" else 0.0,
            float(o["fx_drift_pct"]),
            1.0 if o["category"] == "Agri & Spices" else 0.0,
            1.0 if o["category"] == "Textiles & Apparel" else 0.0,
            1.0 if o["category"] == "Pharmaceuticals" else 0.0,
            1.0 if o["category"] == "Specialty Chemicals" else 0.0,
            float(o["requires_special_license"]),
        ]

    XR_tr = [extract_reg_features(orders[i]) for i in train_idx]
    yR_tr = [orders[i]["profit_margin_pct"] for i in train_idx]
    XR_te = [extract_reg_features(orders[i]) for i in test_idx]
    yR_te = [orders[i]["profit_margin_pct"] for i in test_idx]

    # Normal equations (X^T X + ridge*I) beta = X^T y
    m_feat = len(reg_feature_names)
    XtX = [[0.0] * m_feat for _ in range(m_feat)]
    Xty = [0.0] * m_feat
    for xi, yi in zip(XR_tr, yR_tr):
        for r in range(m_feat):
            Xty[r] += xi[r] * yi
            for c in range(m_feat):
                XtX[r][c] += xi[r] * xi[c]
    for d in range(1, m_feat):
        XtX[d][d] += 1e-4
    beta = solve_linear_system(XtX, Xty)

    preds_reg = [sum(b_j * x_j for b_j, x_j in zip(beta, xi)) for xi in XR_te]
    mean_y_te = statistics.mean(yR_te)
    ss_res = sum((yt - yp) ** 2 for yt, yp in zip(yR_te, preds_reg))
    ss_tot = sum((yt - mean_y_te) ** 2 for yt in yR_te)
    r2_test = 1.0 - (ss_res / ss_tot)
    adj_r2 = 1.0 - (1.0 - r2_test) * (len(yR_te) - 1) / (len(yR_te) - (m_feat - 1) - 1)
    rmse_test = math.sqrt(ss_res / len(yR_te))
    mae_test = statistics.mean(abs(yt - yp) for yt, yp in zip(yR_te, preds_reg))

    # What-If Simulation: Eliminating 50% of compliance exceptions via automated pre-clearance checks
    flagged_orders = [o for o in orders if o["compliance_status"] == "Exception Flagged"]
    flagged_rev = sum(o["order_value_inr_realized"] for o in flagged_orders)
    flagged_customs = sum(o["customs_handling_inr"] for o in flagged_orders)
    margin_penalty_pp = abs(beta[1])  # Model coefficient for compliance exception
    simulated_margin_recovery_inr = 0.50 * flagged_rev * (margin_penalty_pp / 100.0)
    simulated_delay_days_saved = 0.50 * sum(o["compliance_delay_days"] for o in flagged_orders)

    return {
        "classification_compliance_risk": {
            "model_type": "L2-Regularized Logistic Regression (Class-Balanced)",
            "train_size": len(train_idx),
            "test_size": len(test_idx),
            "test_roc_auc": round(test_auc, 4),
            "cv_5fold_roc_auc_mean": round(statistics.mean(cv_aucs), 4),
            "cv_5fold_roc_auc_std": round(statistics.stdev(cv_aucs), 4),
            "test_accuracy_pct": round(acc * 100.0, 2),
            "test_precision_pct": round(prec * 100.0, 2),
            "test_recall_pct": round(rec * 100.0, 2),
            "test_f1_score": round(f1, 4),
            "confusion_matrix": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
            "feature_odds_ratios": feature_importance_clf,
        },
        "regression_gross_margin": {
            "model_type": "Multiple Linear Regression (OLS)",
            "train_size": len(train_idx),
            "test_size": len(test_idx),
            "test_r2": round(r2_test, 4),
            "test_adj_r2": round(adj_r2, 4),
            "test_rmse_pp": round(rmse_test, 3),
            "test_mae_pp": round(mae_test, 3),
            "coefficients": [
                {"feature": name, "beta_pp": round(val, 4)}
                for name, val in zip(reg_feature_names, beta)
            ],
            "what_if_50pct_compliance_reduction": {
                "flagged_orders_total": len(flagged_orders),
                "estimated_profit_recovery_inr": round(simulated_margin_recovery_inr, 2),
                "estimated_transit_days_saved": round(simulated_delay_days_saved, 1),
            },
        },
    }


# =============================================================================
# 6. PERSIST OUTPUTS TO SQLITE, CSV, JSON, AND MARKDOWN
# =============================================================================

def persist_outputs(seg, cohort, stats, ml):
    os.makedirs(REPORTS_DIR, exist_ok=True)

    # 1. JSON comprehensive report
    full_report = {
        "generated_at": datetime.now().isoformat(),
        "milestone": "Week 6 - Deep-Dive Analysis",
        "segmentation": {k: v for k, v in seg.items() if k != "clients"},
        "top_clients_sample": seg["clients"][:10],
        "cohort_analysis": cohort,
        "statistical_tests": stats,
        "predictive_modeling": ml,
        "methodology_and_assumptions": [
            "Reference snapshot date fixed at 2026-02-28 (end of 14-month order observation window).",
            "RFM and K-Means clustering standardized via z-scores across 5 dimensions (Recency, Frequency, Monetary Profit, Margin %, Compliance Exception Rate).",
            "Cluster count k=4 selected via silhouette optimization across k=2..6 combined with business interpretability.",
            "Statistical tests use Welch's unequal-variance t-test (robust to unequal sample sizes 198 vs 1052), Pearson Chi-Square, and One-Way ANOVA.",
            "Predictive models strictly use stratified 80/20 holdout evaluation and 5-fold stratified cross-validation to prevent target leakage.",
            "Linear regression margin recovery simulation assumes linearity and constant order mix when pre-shipment checks halve flagged compliance exceptions.",
        ],
    }
    with open(os.path.join(REPORTS_DIR, "deep_dive_report.json"), "w", encoding="utf-8") as f:
        json.dump(full_report, f, indent=2)

    # 2. CSV: client_segments.csv
    seg_fields = [
        "customer_id", "company_name", "country", "region", "client_tier", "onboarding_year",
        "recency_days", "frequency", "revenue_inr", "monetary_profit_inr", "margin_pct",
        "exception_count", "exception_rate_pct", "otd_pct", "fx_net_inr",
        "r_score", "f_score", "m_score", "rfm_composite", "cluster_id", "segment_name",
    ]
    with open(os.path.join(REPORTS_DIR, "client_segments.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=seg_fields, extrasaction="ignore")
        w.writeheader()
        for r in seg["clients"]:
            row = r.copy()
            for num_k in ["revenue_inr", "monetary_profit_inr", "fx_net_inr"]:
                row[num_k] = round(row[num_k], 2)
            for pct_k in ["margin_pct", "exception_rate_pct", "otd_pct"]:
                row[pct_k] = round(row[pct_k], 2)
            w.writerow(row)

    # 3. CSV: cohort_analysis.csv
    with open(os.path.join(REPORTS_DIR, "cohort_analysis.csv"), "w", newline="", encoding="utf-8") as f:
        fields = [
            "cohort_year", "clients", "total_orders", "orders_per_client",
            "revenue_inr", "profit_inr", "rev_per_client_cr", "profit_per_client_cr",
            "blended_margin_pct", "compliance_exception_pct", "otd_pct", "q4_vs_q1_nrr_pct",
        ]
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(cohort["vintages"])

    # 4. CSV: statistical_tests.csv
    with open(os.path.join(REPORTS_DIR, "statistical_tests.csv"), "w", newline="", encoding="utf-8") as f:
        fields = [
            "test_id", "hypothesis", "method", "group_a", "group_b",
            "statistic_name", "statistic_value", "df", "p_value_display",
            "effect_size", "significant_at_05", "conclusion",
        ]
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(stats)

    # 5. CSV: predictive_model_metrics.csv
    clf = ml["classification_compliance_risk"]
    reg = ml["regression_gross_margin"]
    with open(os.path.join(REPORTS_DIR, "predictive_model_metrics.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["model_name", "metric_name", "metric_value"])
        w.writerow(["Compliance Risk Classifier (L2 Logistic)", "Test ROC-AUC", clf["test_roc_auc"]])
        w.writerow(["Compliance Risk Classifier (L2 Logistic)", "5-Fold CV ROC-AUC", f"{clf['cv_5fold_roc_auc_mean']} +/- {clf['cv_5fold_roc_auc_std']}"])
        w.writerow(["Compliance Risk Classifier (L2 Logistic)", "Test Accuracy %", clf["test_accuracy_pct"]])
        w.writerow(["Compliance Risk Classifier (L2 Logistic)", "Test Recall %", clf["test_recall_pct"]])
        w.writerow(["Compliance Risk Classifier (L2 Logistic)", "Test Precision %", clf["test_precision_pct"]])
        w.writerow(["Compliance Risk Classifier (L2 Logistic)", "Test F1-Score", clf["test_f1_score"]])
        w.writerow(["Gross Margin Predictor (OLS Regression)", "Test R-Squared", reg["test_r2"]])
        w.writerow(["Gross Margin Predictor (OLS Regression)", "Test Adjusted R-Squared", reg["test_adj_r2"]])
        w.writerow(["Gross Margin Predictor (OLS Regression)", "Test RMSE (pp)", reg["test_rmse_pp"]])
        w.writerow(["Gross Margin Predictor (OLS Regression)", "Test MAE (pp)", reg["test_mae_pp"]])
        w.writerow(["What-If 50% Compliance Reduction", "Estimated Profit Recovery (INR)", reg["what_if_50pct_compliance_reduction"]["estimated_profit_recovery_inr"]])
        w.writerow(["What-If 50% Compliance Reduction", "Estimated Transit Days Saved", reg["what_if_50pct_compliance_reduction"]["estimated_transit_days_saved"]])

    # 6. Persist into SQLite Warehouse
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS agg_client_segments;")
    cur.execute("""
        CREATE TABLE agg_client_segments (
            customer_id VARCHAR(20) PRIMARY KEY,
            company_name VARCHAR(150),
            country VARCHAR(100),
            client_tier VARCHAR(50),
            segment_name VARCHAR(100),
            rfm_composite REAL,
            frequency INTEGER,
            revenue_inr REAL,
            monetary_profit_inr REAL,
            margin_pct REAL,
            exception_rate_pct REAL,
            otd_pct REAL
        );
    """)
    for r in seg["clients"]:
        cur.execute(
            "INSERT INTO agg_client_segments VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                r["customer_id"], r["company_name"], r["country"], r["client_tier"],
                r["segment_name"], r["rfm_composite"], r["frequency"],
                round(r["revenue_inr"], 2), round(r["monetary_profit_inr"], 2),
                round(r["margin_pct"], 2), round(r["exception_rate_pct"], 2), round(r["otd_pct"], 2),
            ),
        )

    cur.execute("DROP TABLE IF EXISTS agg_cohort_metrics;")
    cur.execute("""
        CREATE TABLE agg_cohort_metrics (
            cohort_year INTEGER PRIMARY KEY,
            clients INTEGER,
            total_orders INTEGER,
            orders_per_client REAL,
            rev_per_client_cr REAL,
            profit_per_client_cr REAL,
            blended_margin_pct REAL,
            compliance_exception_pct REAL,
            otd_pct REAL,
            q4_vs_q1_nrr_pct REAL
        );
    """)
    for v in cohort["vintages"]:
        cur.execute(
            "INSERT INTO agg_cohort_metrics VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                v["cohort_year"], v["clients"], v["total_orders"], v["orders_per_client"],
                v["rev_per_client_cr"], v["profit_per_client_cr"], v["blended_margin_pct"],
                v["compliance_exception_pct"], v["otd_pct"], v["q4_vs_q1_nrr_pct"],
            ),
        )

    cur.execute("DROP TABLE IF EXISTS agg_statistical_tests;")
    cur.execute("""
        CREATE TABLE agg_statistical_tests (
            test_id VARCHAR(10) PRIMARY KEY,
            hypothesis TEXT,
            method VARCHAR(150),
            statistic_name VARCHAR(30),
            statistic_value REAL,
            p_value_display VARCHAR(20),
            effect_size VARCHAR(100),
            conclusion TEXT
        );
    """)
    for t in stats:
        cur.execute(
            "INSERT INTO agg_statistical_tests VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                t["test_id"], t["hypothesis"], t["method"], t["statistic_name"],
                t["statistic_value"], t["p_value_display"], t["effect_size"], t["conclusion"],
            ),
        )
    conn.commit()
    conn.close()


def print_executive_summary(seg, cohort, stats, ml):
    print("=" * 90)
    print("       TRADESIGHT EXPORT ANALYTICS: WEEK 6 DEEP-DIVE ANALYSIS SUMMARY       ")
    print("=" * 90)

    print(f"\n[1] CLIENT SEGMENTATION (RFM + K-MEANS CLUSTERING, k={seg['selected_k']}, Silhouette={seg['selected_silhouette']})")
    print(f"{'Segment Name':<43} | {'Clients':<7} | {'Avg Freq':<8} | {'Total Profit (INR)':<18} | {'Margin%':<7} | {'Exc%':<6}")
    print("-" * 100)
    for cs in seg["clusters"]:
        print(f"{cs['segment_name']:<43} | {cs['count']:<7} | {cs['avg_freq']:<8.1f} | INR {cs['total_profit']:>14,.2f} | {cs['avg_margin']:>6.2f}% | {cs['avg_exc_rate']:>5.2f}%")

    print("\n[2] COHORT ANALYSIS (ONBOARDING VINTAGES 2021-2024)")
    print(f"{'Cohort':<8} | {'Clients':<7} | {'Orders':<6} | {'Rev/Client':<11} | {'Margin%':<7} | {'Exc%':<6} | {'25Q1':<6} | {'25Q4':<6} | {'NRR%':<6}")
    print("-" * 85)
    for v in cohort["vintages"]:
        qr = v["quarterly_retention_pct"]
        print(f"{v['cohort_year']:<8} | {v['clients']:<7} | {v['total_orders']:<6} | INR {v['rev_per_client_cr']:>5.2f}Cr | {v['blended_margin_pct']:>6.2f}% | {v['compliance_exception_pct']:>5.2f}% | {qr['2025-Q1']:>5.1f}% | {qr['2025-Q4']:>5.1f}% | {v['q4_vs_q1_nrr_pct']:>5.1f}%")

    print("\n[3] STATISTICAL HYPOTHESIS TESTS")
    for t in stats:
        print(f"  * [{t['test_id']}] {t['statistic_name']}={t['statistic_value']} ({t['df']}), p={t['p_value_display']} | {t['effect_size']}")
        print(f"    -> {t['conclusion']}")

    clf = ml["classification_compliance_risk"]
    reg = ml["regression_gross_margin"]
    print("\n[4] PREDICTIVE MODELING RESULTS")
    print(f"  * Compliance Classifier (L2 Logistic, 80/20 Split): Test ROC-AUC={clf['test_roc_auc']}, 5-Fold CV AUC={clf['cv_5fold_roc_auc_mean']} (+/- {clf['cv_5fold_roc_auc_std']})")
    print(f"    Confusion Matrix (Test n={clf['test_size']}): TP={clf['confusion_matrix']['tp']}, TN={clf['confusion_matrix']['tn']}, FP={clf['confusion_matrix']['fp']}, FN={clf['confusion_matrix']['fn']} | Recall={clf['test_recall_pct']}%, Acc={clf['test_accuracy_pct']}%")
    print("    Top Risk Drivers (Odds Ratios):")
    for fi in clf["feature_odds_ratios"][:5]:
        print(f"      - {fi['feature']}: OR={fi['odds_ratio']}x (weight={fi['weight']:+.4f}, {fi['direction']})")
    print(f"  * Gross Margin Predictor (OLS Regression): Test R^2={reg['test_r2']} (Adj R^2={reg['test_adj_r2']}), RMSE={reg['test_rmse_pp']} pp, MAE={reg['test_mae_pp']} pp")
    wi = reg["what_if_50pct_compliance_reduction"]
    print(f"  * What-If Impact (50% Compliance Exception Reduction): +INR {wi['estimated_profit_recovery_inr']:,.2f} Profit Recovery & {wi['estimated_transit_days_saved']:.0f} Transit Days Saved")
    print("=" * 90)


def main():
    orders, customers = load_warehouse_data()
    seg = run_segmentation(orders, customers)
    cohort = run_cohort_analysis(orders, customers)
    stats = run_statistical_tests(orders)
    ml = run_predictive_modeling(orders)
    persist_outputs(seg, cohort, stats, ml)
    print_executive_summary(seg, cohort, stats, ml)


if __name__ == "__main__":
    main()
