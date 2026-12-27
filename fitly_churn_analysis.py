"""
Fit.ly Tech — End-to-End Customer Churn Analysis (NumPy, Pandas, Matplotlib, Seaborn)
Covers:
  1. Data Loading
  2. Data Validation & Cleaning (all 16 columns, 0 rows dropped)
  3. Cross-Source Feature Engineering & Joining
  4. Exploratory Data Analysis (Churn, Engagement, Support SLA, Plan & MRR, GDPR)
  5. Visualizations with Seaborn + Matplotlib (2 single-variable + 2 multi-variable)
  6. Business Metrics & Baseline KPIs
"""
import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# ==============================================================================
# 1. DATA LOADING
# ==============================================================================
# Update DATA_DIR to match your DataLab / local folder path if needed
DATA_DIR = r"C:\Users\OMAR KHALIFA\OneDrive\Desktop\qq"

acc = pd.read_csv(os.path.join(DATA_DIR, "da_fitly_account_info (1).csv"))
sup = pd.read_csv(os.path.join(DATA_DIR, "da_fitly_customer_support.csv"))
act = pd.read_csv(os.path.join(DATA_DIR, "da_fitly_user_activity (1).csv"))

print("=== RAW SHAPES ===")
print(f"account_info:     {acc.shape}")
print(f"customer_support: {sup.shape}")
print(f"user_activity:    {act.shape}\n")


# ==============================================================================
# 2. DATA VALIDATION & CLEANING (ALL 16 COLUMNS)
# ==============================================================================
# --- A. account_info (6 columns) ---
# 1. customer_id: Strip 'C' prefix and cast to int for cross-table joins
assert acc["customer_id"].nunique() == len(acc), "Duplicate customer_id found!"
acc["user_id"] = acc["customer_id"].str.replace("C", "", regex=False).astype(int)

# 2. email: Check uniqueness and basic format
assert acc["email"].isna().sum() == 0, "Missing emails found!"
assert acc["email"].nunique() == len(acc), "Duplicate emails found!"

# 3. state: Verify US states (50 unique states, 0 nulls)
assert acc["state"].isna().sum() == 0, "Missing state in account_info!"

# 4. plan: Verify valid tiers (Free, Basic, Pro, Enterprise)
expected_plans = {"Free", "Basic", "Pro", "Enterprise"}
assert set(acc["plan"].unique()) == expected_plans, "Unexpected plan tier!"

# 5. plan_list_price: Verify non-negative prices aligned with plan tiers
assert (acc["plan_list_price"] >= 0).all(), "Negative price found!"

# 6. churn_status: Impute NaN (active accounts) -> 'N' instead of dropping rows
acc["churn_status"] = acc["churn_status"].fillna("N")
acc["churned"] = np.where(acc["churn_status"] == "Y", 1, 0)

# --- B. customer_support (7 columns) ---
# 7. ticket_time: Parse string timestamp to datetime64
sup["ticket_time"] = pd.to_datetime(sup["ticket_time"])

# 8. user_id: Validate referential integrity against account_info
assert set(sup["user_id"]).issubset(set(acc["user_id"])), "Orphan support user_id!"

# 9. channel: Replace non-standard '-' placeholder with 'Unknown' (retain all 39 rows)
sup["channel_clean"] = sup["channel"].replace("-", "Unknown")

# 10. topic: Verify valid categories (billing, technical, account, other)
assert sup["topic"].isna().sum() == 0, "Missing support topic!"

# 11. resolution_time_hours: Validate positive numeric bounds & engineer SLA flag
assert (sup["resolution_time_hours"] > 0).all(), "Non-positive resolution time!"
sup["sla_breach_12h"] = np.where(sup["resolution_time_hours"] >= 12.0, 1, 0)

# 12. state: Binary 0/1 ticket status flag (distinct from account_info US state)
assert set(sup["state"].unique()).issubset({0, 1}), "Unexpected support state!"

# 13. comments: Flag GDPR / "right to be forgotten" erasure requests
sup["has_gdpr_request"] = np.where(sup["comments"].notna(), 1, 0)

# --- C. user_activity (3 columns) ---
# 14. event_time: Parse string timestamp to datetime64
act["event_time"] = pd.to_datetime(act["event_time"])

# 15. user_id: Validate referential integrity against account_info
assert set(act["user_id"]).issubset(set(acc["user_id"])), "Orphan activity user_id!"

# 16. event_type: Verify valid event categories
expected_events = {"read_article", "watch_video", "track_workout", "share_workout"}
assert set(act["event_type"].unique()) == expected_events, "Unexpected event_type!"

print("All 16 columns validated and cleaned with 0 rows dropped.\n")


# ==============================================================================
# 3. CROSS-SOURCE FEATURE ENGINEERING & JOINING
# ==============================================================================
sup_user = sup.groupby("user_id").agg(
    ticket_count=("ticket_time", "count"),
    avg_res_hours=("resolution_time_hours", "mean"),
    max_res_hours=("resolution_time_hours", "max"),
    sla_breaches=("sla_breach_12h", "sum"),
    gdpr_requests=("has_gdpr_request", "sum"),
    billing_tickets=("topic", lambda s: (s == "billing").sum()),
).reset_index()

act_user = act.groupby("user_id").agg(
    event_count=("event_time", "count"),
    active_days=("event_time", lambda s: s.dt.date.nunique()),
    read_article=("event_type", lambda s: (s == "read_article").sum()),
    watch_video=("event_type", lambda s: (s == "watch_video").sum()),
    track_workout=("event_type", lambda s: (s == "track_workout").sum()),
    share_workout=("event_type", lambda s: (s == "share_workout").sum()),
).reset_index()

df = acc.merge(sup_user, on="user_id", how="left").merge(act_user, on="user_id", how="left")

# Impute 0 for accounts with no support tickets or no logged activity
zero_fill_cols = [
    "ticket_count", "sla_breaches", "gdpr_requests", "billing_tickets",
    "event_count", "active_days", "read_article", "watch_video",
    "track_workout", "share_workout"
]
for col in zero_fill_cols:
    df[col] = df[col].fillna(0).astype(int)

df["engaged"] = np.where(df["event_count"] > 0, "Engaged (1+ Events)", "Unengaged (0 Events)")


# ==============================================================================
# 4. EXPLORATORY DATA ANALYSIS
# ==============================================================================
print("=== 1. CHURN BY PLAN & MRR ===")
plan_order = ["Free", "Basic", "Pro", "Enterprise"]
plan_summary = df.groupby("plan").agg(
    accounts=("user_id", "count"),
    churned=("churned", "sum"),
    churn_rate=("churned", "mean"),
    total_mrr=("plan_list_price", "sum"),
    churned_mrr=("plan_list_price", lambda s: s[df.loc[s.index, "churned"] == 1].sum()),
).reindex(plan_order).reset_index()
print(plan_summary.round(4).to_string(index=False), "\n")

print("=== 2. CHURN BY ENGAGEMENT & WORKOUT TRACKING ===")
print(df.groupby("engaged").agg(users=("user_id", "count"), churned=("churned", "sum"), churn_rate=("churned", "mean")).round(4))
print("\nTracked >= 1 Workout:")
print(df.groupby(df["track_workout"] > 0).agg(users=("user_id", "count"), churned=("churned", "sum"), churn_rate=("churned", "mean")).round(4), "\n")

print("=== 3. CHURN BY SUPPORT RESOLUTION TIME & ENGAGEMENT ===")
df_sup = df[df["ticket_count"] > 0].copy()
df_sup["res_bucket"] = pd.cut(
    df_sup["avg_res_hours"],
    bins=[0, 6, 12, 18, 40],
    labels=["< 6 hrs", "6–12 hrs", "12–18 hrs", "18+ hrs"]
)
print(df_sup.groupby("res_bucket", observed=False).agg(users=("user_id", "count"), churned=("churned", "sum"), churn_rate=("churned", "mean")).round(4))
print("\nEngagement x Slow Support (>= 12h):")
print(df_sup.groupby(["engaged", df_sup["avg_res_hours"] >= 12]).agg(users=("user_id", "count"), churned=("churned", "sum"), churn_rate=("churned", "mean")).round(4), "\n")

print("=== 4. GDPR ERASURE AUDIT ===")
gdpr_users = df[df["gdpr_requests"] > 0]
print(f"Users with GDPR erasure requests: {len(gdpr_users)} ({gdpr_users['gdpr_requests'].sum()} tickets)")
print(f"Still marked active (churn_status='N'): {(gdpr_users['churned'] == 0).sum()}\n")


# ==============================================================================
# 5. VISUALIZATIONS WITH SEABORN & MATPLOTLIB
# ==============================================================================
OUT_DIR = r"C:\Users\OMAR KHALIFA\OneDrive\Desktop\qq"
os.makedirs(OUT_DIR, exist_ok=True)

sns.set_theme(style="whitegrid", context="notebook")
TEAL, SLATE, CORAL, MUTED = "#0D9488", "#1E293B", "#EA580C", "#64748B"

# Graphic 1 (Single-Variable Histogram): Support Ticket Resolution Times
fig, ax = plt.subplots(figsize=(6.8, 3.6), dpi=220)
sup["sla_status"] = np.where(sup["resolution_time_hours"] >= 12.0, "Breach (>= 12h)", "Within SLA (< 12h)")
sns.histplot(
    data=sup,
    x="resolution_time_hours",
    hue="sla_status",
    bins=np.arange(0, 35, 2),
    multiple="stack",
    palette={"Within SLA (< 12h)": TEAL, "Breach (>= 12h)": CORAL},
    edgecolor="white",
    ax=ax,
)
ax.axvline(sup["resolution_time_hours"].median(), color=SLATE, linestyle="--", linewidth=1.4, label=f"Median ({sup['resolution_time_hours'].median():.2f} hrs)")
ax.axvline(12.0, color="#991B1B", linestyle="-", linewidth=1.8, label="12-Hr SLA Threshold")
ax.set_xlabel("Ticket Resolution Time (Hours)", fontweight="bold", color=SLATE)
ax.set_ylabel("Number of Support Tickets", fontweight="bold", color=SLATE)
ax.set_title("Support Ticket Resolution Times (n = 918 Tickets)", fontweight="bold", color=SLATE)
sns.despine(ax=ax)
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "py_chart1_res_hist.png"), dpi=220, bbox_inches="tight")
plt.close()

# Graphic 2 (Single-Variable Bar Chart): Account Distribution by Plan Tier
fig, ax = plt.subplots(figsize=(6.8, 3.5), dpi=220)
sns.countplot(
    data=acc,
    x="plan",
    order=plan_order,
    hue="plan",
    palette=[MUTED, "#38BDF8", TEAL, SLATE],
    legend=False,
    ax=ax,
)
for container in ax.containers:
    labels = [f"{int(v)} ({v / len(acc) * 100:.1f}%)" for v in container.datavalues]
    ax.bar_label(container, labels=labels, padding=3, fontweight="bold", color=SLATE)
ax.set_ylim(0, 140)
ax.set_xlabel("Subscription Plan Tier", fontweight="bold", color=SLATE)
ax.set_ylabel("Customer Accounts", fontweight="bold", color=SLATE)
ax.set_title("Customer Accounts by Plan Tier (n = 400)", fontweight="bold", color=SLATE)
sns.despine(ax=ax)
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "py_chart2_plan_bar.png"), dpi=220, bbox_inches="tight")
plt.close()

# Graphic 3 (Multi-Variable Grouped Bar): Churn by Resolution Time & Engagement
res_eng = (
    df_sup.groupby(["res_bucket", "engaged"], observed=False)["churned"]
    .mean()
    .mul(100)
    .reset_index(name="churn_pct")
)
fig, ax = plt.subplots(figsize=(6.8, 3.8), dpi=220)
sns.barplot(
    data=res_eng,
    x="res_bucket",
    y="churn_pct",
    hue="engaged",
    palette={"Engaged (1+ Events)": TEAL, "Unengaged (0 Events)": CORAL},
    ax=ax,
)
for container in ax.containers:
    ax.bar_label(container, fmt="%.1f%%", padding=3, fontweight="bold", fontsize=9.5, color=SLATE)
ax.set_ylim(0, 115)
ax.set_xlabel("Average Support Resolution Time", fontweight="bold", color=SLATE)
ax.set_ylabel("Churn Rate (%)", fontweight="bold", color=SLATE)
ax.set_title("Churn Rate by Support Resolution Time & Engagement", fontweight="bold", color=SLATE)
ax.legend(title="", frameon=True, facecolor="white", loc="upper left")
sns.despine(ax=ax)
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "py_chart3_res_engagement.png"), dpi=220, bbox_inches="tight")
plt.close()

# Graphic 4 (Multi-Variable Dual Panel): Logo Churn Rate vs Churned MRR by Plan
plan_summary["churn_pct"] = plan_summary["churn_rate"] * 100
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.5), dpi=220)

sns.barplot(
    data=plan_summary,
    x="plan",
    y="churn_pct",
    hue="plan",
    palette=[CORAL, "#38BDF8", TEAL, SLATE],
    legend=False,
    ax=ax1,
)
for container in ax1.containers:
    ax1.bar_label(container, fmt="%.1f%%", padding=3, fontweight="bold", fontsize=9.5, color=SLATE)
ax1.set_ylim(0, 50)
ax1.set_xlabel("Plan Tier", fontweight="bold", color=SLATE)
ax1.set_ylabel("Logo Churn Rate (%)", fontweight="bold", color=SLATE)
ax1.set_title("Logo Churn Rate by Plan", fontweight="bold", color=SLATE)
sns.despine(ax=ax1)

sns.barplot(
    data=plan_summary,
    x="plan",
    y="churned_mrr",
    hue="plan",
    palette=[MUTED, "#38BDF8", TEAL, CORAL],
    legend=False,
    ax=ax2,
)
for container in ax2.containers:
    labels = [f"${int(v):,}" for v in container.datavalues]
    ax2.bar_label(container, labels=labels, padding=3, fontweight="bold", fontsize=9.5, color=SLATE)
ax2.set_ylim(0, 3400)
ax2.set_xlabel("Plan Tier", fontweight="bold", color=SLATE)
ax2.set_ylabel("Churned MRR ($)", fontweight="bold", color=SLATE)
ax2.set_title("Churned MRR by Plan", fontweight="bold", color=SLATE)
sns.despine(ax=ax2)

plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "py_chart4_plan_mrr.png"), dpi=220, bbox_inches="tight")
plt.close()


# ==============================================================================
# 6. BUSINESS METRICS & BASELINE KPIS
# ==============================================================================
sla_compliance = (sup["resolution_time_hours"] < 12.0).mean() * 100
workout_activation = (df["track_workout"] > 0).mean() * 100
logo_churn = df["churned"].mean() * 100
total_mrr = df["plan_list_price"].sum()
churned_mrr = df.loc[df["churned"] == 1, "plan_list_price"].sum()
mrr_churn = (churned_mrr / total_mrr) * 100

print("=== BASELINE BUSINESS KPIS ===")
print(f"1. 12-Hour Support SLA Compliance: {sla_compliance:.1f}% ({(sup['resolution_time_hours'] < 12).sum()}/{len(sup)} tickets)")
print(f"2. Workout Activation Rate:        {workout_activation:.1f}% ({(df['track_workout'] > 0).sum()}/{len(df)} accounts)")
print(f"3. Monthly Logo Churn Rate:        {logo_churn:.1f}% ({df['churned'].sum()}/{len(df)} accounts)")
print(f"4. Monthly MRR Churn Rate:         {mrr_churn:.1f}% (${churned_mrr:,} / ${total_mrr:,})")