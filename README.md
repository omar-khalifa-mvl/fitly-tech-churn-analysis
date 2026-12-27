# Fit.ly Tech — Subscriber Churn Analysis

End-to-end subscriber churn analysis for **Fit.ly Tech**, a subscription-based fitness app facing rising cancellations and higher acquisition costs. This project unifies account, customer support, and in-app activity data in Python to validate messy multi-team exports, identify the strongest churn drivers, establish baseline KPIs, and deliver actionable recommendations for senior leadership.

---

## Executive Summary

Across **400 subscriber accounts** ($17,586 total monthly revenue), **114 customers churned (28.5%)**, representing **$4,409/month in lost recurring revenue (25.1%)**.

Three findings stand out:
1. **Early app inactivity is the strongest churn predictor.** Users with **0 logged events** churn at **53.9%** (83 of 154), compared with **21.4%** for 1 event and just **5.2%** for 2+ events (7 of 134).
2. **Support resolution speed separates retained from churned subscribers.** Both groups open roughly the same number of tickets (2.23 vs. 2.45), but churned users wait **18.7 hours** on average vs. **6.7 hours** for retained users (~2.8x slower). Billing tickets carry the highest user-level churn rate (**34.4%**).
3. **Enterprise drives the bulk of revenue loss.** Although Enterprise represents 23% of accounts (92 of 400), it accounts for **65.7% of all lost MRR ($2,898 of $4,409)**.

---

## Baseline KPIs to Monitor

| KPI | Current Baseline | Why It Matters |
| :--- | :---: | :--- |
| **Customer Churn Rate** | **28.5%** (114 / 400) | Overall subscriber retention health |
| **Monthly Revenue Churn (MRR Lost)** | **25.1%** ($4,409 / $17,586) | Financial impact weighted by plan tier |
| **2+ Activity Activation Rate** | **33.5%** (134 / 400) | Leading indicator — churn drops to 5.2% above this threshold |
| **8-Hour Support SLA Compliance** | **42.8%** (avg 10.4 hrs) | Operational driver tied to nearly 3x faster retention |
| **Open GDPR Deletion Requests** | **42 tickets / 39 users** (23 active) | Compliance backlog flagged from free-text support comments |

---

## Plan Tier Breakdown

| Plan Tier | Customers | Churned | Churn Rate | Total MRR | Lost MRR | % of Lost MRR |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Free | 105 | 43 | 41.0% | $0 | $0 | 0.0% |
| Basic | 118 | 28 | 23.7% | $2,345 | $559 | 12.7% |
| Pro | 85 | 19 | 22.4% | $4,568 | $952 | 21.6% |
| Enterprise | 92 | 24 | 26.1% | $10,673 | $2,898 | **65.7%** |
| **Total** | **400** | **114** | **28.5%** | **$17,586** | **$4,409** | **100.0%** |

---

## Key Visualizations

### 1. Customer Distribution by Plan Tier
![Customer Distribution by Plan Tier](charts/01_plan_tier_distribution.png)

### 2. Support Ticket Resolution Time Distribution
![Support Ticket Resolution Time Distribution](charts/02_resolution_time_distribution.png)

### 3. Churn Rate by Plan Tier & App Activity Status
![Churn Rate by Plan Tier and App Activity Status](charts/03_churn_by_plan_and_activity.png)

### 4. Average Support Resolution Time: Retained vs. Churned
![Average Support Resolution Time: Retained vs. Churned](charts/04_resolution_time_vs_churn.png)

---

## Data Validation & Cleaning Approach

All **16 columns** across the three source tables were validated and cleaned **without dropping any customer records**, verified with post-cleaning `assert` checks:

- **`da_fitly_account_info.csv` (400 rows, 6 cols):** Standardized `customer_id` (`C10000` -> integer `user_id` join key), lowercased/trimmed `email`, normalized `plan` casing, verified non-negative `plan_list_price`, and mapped missing `churn_status` values (286 rows) to `"N"` (retained).
- **`da_fitly_customer_support.csv` (918 rows, 7 cols):** Parsed `ticket_time` timestamps, preserved 39 tickets with `"-"` in `channel` as `"unknown"` rather than dropping real support interactions, verified non-negative `resolution_time_hours` and binary `state`, and flagged GDPR / right-to-be-forgotten deletion requests in `comments`.
- **`da_fitly_user_activity.csv` (445 rows, 3 cols):** Parsed `event_time` timestamps, verified allowed `event_type` values (`read_article`, `watch_video`, `track_workout`, `share_workout`), and confirmed full referential integrity (`user_id` joins cleanly to `account_info`).

---

## Recommendations for Next Quarter

1. **Drive Early Activation ("First-Two-Workouts" Onboarding):** Guide new signups toward logging 2+ actions in their first week—prioritizing `track_workout` and `share_workout` prompts where retained users concentrate.
2. **Prioritize Billing & Enterprise Support SLAs:** Route billing and Enterprise tickets into a fast-track queue targeting an **8-hour resolution SLA** (down from 18.7 hrs for churned accounts) to protect the 65.7% of lost MRR tied to Enterprise.
3. **Clear the GDPR Deletion Backlog:** Audit and automate workflows for the 42 deletion-request tickets across 39 users (23 still marked active) to reduce compliance risk and keep churn reporting clean.

---

## Repository Structure

```text
fitly-tech-churn-analysis/
├── README.md
├── requirements.txt
├── .gitignore
├── fitly_churn_analysis.py
├── data/
│   ├── da_fitly_account_info.csv
│   ├── da_fitly_customer_support.csv
│   └── da_fitly_user_activity.csv
├── charts/
│   ├── 01_plan_tier_distribution.png
│   ├── 02_resolution_time_distribution.png
│   ├── 03_churn_by_plan_and_activity.png
│   └── 04_resolution_time_vs_churn.png
└── reports/
    ├── Fitly_Churn_Analysis_Report.pdf
    └── Fitly_Churn_Executive_Deck.pptx
```

---

## How to Run Locally

```bash
git clone https://github.com/<your-username>/fitly-tech-churn-analysis.git
cd fitly-tech-churn-analysis
pip install -r requirements.txt
python fitly_churn_analysis.py
```

The script validates all three CSVs, prints the KPI and breakdown tables to the terminal, and regenerates all four charts in `charts/`.

---

## Tools & Libraries

- **Python 3** — `pandas`, `numpy`, `matplotlib`, `seaborn`
- **Deliverables** — Written analytical report (`PDF`) & senior leadership executive deck (`PPTX`)
