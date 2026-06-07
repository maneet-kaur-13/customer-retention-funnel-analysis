"""
synthetic_data_gen.py
Generates realistic synthetic e-commerce order data and saves to:
  - orders.db  (SQLite)
  - orders.csv (for Excel analysis)
"""

import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

# ── Reproducibility ──────────────────────────────────────────────────────────
SEED = 42
np.random.seed(SEED)
random.seed(SEED)

# ── Config ───────────────────────────────────────────────────────────────────
N_CUSTOMERS   = 12_000
START_DATE    = datetime(2023, 1, 1)
END_DATE      = datetime(2024, 12, 31)
CATEGORIES    = ["Grocery", "Electronics", "Fashion", "Home & Kitchen", "Beauty"]
CAT_WEIGHTS   = [0.35, 0.20, 0.20, 0.15, 0.10]

# Churn profile: probability of placing an Nth order given they placed N-1
# Designed so 65%+ churn within first 2 orders
REORDER_PROBS = {1: 0.34, 2: 0.52, 3: 0.60, 4: 0.65, 5: 0.68}
DEFAULT_REORDER_PROB = 0.70

# ── Helpers ──────────────────────────────────────────────────────────────────
def random_date(start, end):
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, delta))

def days_to_next_order(order_number):
    """Gap between orders shrinks slightly as customers get habituated."""
    scale = max(5, 30 - order_number * 2)
    base = max(5, int(np.random.exponential(scale=scale)))
    return base

# ── Generate orders ──────────────────────────────────────────────────────────
records = []
order_id = 1

for cust_id in range(1, N_CUSTOMERS + 1):
    first_order_date = random_date(START_DATE, END_DATE - timedelta(days=90))
    category = np.random.choice(CATEGORIES, p=CAT_WEIGHTS)

    # First order value by category
    cat_price = {"Grocery": (150, 600), "Electronics": (800, 8000),
                 "Fashion": (300, 2500), "Home & Kitchen": (400, 3000), "Beauty": (200, 1500)}
    lo, hi = cat_price[category]
    order_value = round(np.random.uniform(lo, hi), 2)

    current_date = first_order_date
    order_number = 1

    while True:
        records.append({
            "order_id":     order_id,
            "customer_id":  cust_id,
            "order_number": order_number,       # nth order for this customer
            "order_date":   current_date.strftime("%Y-%m-%d"),
            "category":     category,
            "order_value":  order_value,
        })
        order_id += 1

        # Decide whether customer places another order
        prob = REORDER_PROBS.get(order_number, DEFAULT_REORDER_PROB)
        if random.random() > prob:
            break                               # customer churns here

        # Next order
        gap = days_to_next_order(order_number)
        current_date = current_date + timedelta(days=gap)
        if current_date > END_DATE:
            break

        order_number += 1
        # Slight value drift ±20%
        order_value = round(order_value * np.random.uniform(0.8, 1.2), 2)

df = pd.DataFrame(records)

# ── Save ─────────────────────────────────────────────────────────────────────
conn = sqlite3.connect("orders.db")
df.to_sql("orders", conn, if_exists="replace", index=False)
conn.close()

df.to_csv("orders.csv", index=False)

# ── Quick sanity checks ───────────────────────────────────────────────────────
total_orders    = len(df)
total_customers = df["customer_id"].nunique()
one_and_done    = (df.groupby("customer_id")["order_number"].max() == 1).sum()
churn_rate_1    = round(one_and_done / total_customers * 100, 1)

two_or_less     = (df.groupby("customer_id")["order_number"].max() <= 2).sum()
churn_rate_2    = round(two_or_less / total_customers * 100, 1)

print(f"✅ Data generated successfully")
print(f"   Total orders    : {total_orders:,}")
print(f"   Total customers : {total_customers:,}")
print(f"   Churned after 1 order  : {churn_rate_1}%")
print(f"   Churned within 2 orders: {churn_rate_2}%")
print(f"   Saved → orders.db, orders.csv")
