"""Generate synthetic e-commerce data with planted quality issues.

Creates:
  data/customers.csv   - clean parent table
  data/orders.csv      - child table with planted issues
  data/orders_v2.csv   - same orders after a 'schema change' (for drift testing)
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_CUSTOMERS = 500
N_ORDERS = 5_000

rng = np.random.default_rng(SEED)
Path("data").mkdir(exist_ok=True)

# ---------- Parent table: customers (clean) ----------
customers = pd.DataFrame({
    "customer_id": np.arange(1, N_CUSTOMERS + 1),
    "country": rng.choice(["PH", "SG", "US", "MY", "ID"], N_CUSTOMERS,
                          p=[0.4, 0.2, 0.2, 0.1, 0.1]),
    "signup_date": pd.to_datetime("2024-01-01")
                   + pd.to_timedelta(rng.integers(0, 700, N_CUSTOMERS), unit="D"),
})
customers.to_csv("data/customers.csv", index=False)

# ---------- Child table: orders ----------
orders = pd.DataFrame({
    "order_id": np.arange(1, N_ORDERS + 1),
    "customer_id": rng.integers(1, N_CUSTOMERS + 1, N_ORDERS),
    "order_date": pd.to_datetime("2025-01-01")
                  + pd.to_timedelta(rng.integers(0, 365, N_ORDERS), unit="D"),
    "product_category": rng.choice(["Electronics", "Apparel", "Home", "Beauty", "Grocery"], N_ORDERS),
    "quantity": rng.integers(1, 6, N_ORDERS),
    "unit_price": np.round(rng.lognormal(mean=3.5, sigma=0.6, size=N_ORDERS), 2),
    "discount_pct": np.round(rng.uniform(0, 0.3, N_ORDERS), 2),
})
orders["order_total"] = np.round(
    orders["quantity"] * orders["unit_price"] * (1 - orders["discount_pct"]), 2
)

# ---------- Plant issues ----------
# 1. Nulls: ~8% missing discount, ~60% missing product_category (critical level)
orders.loc[rng.choice(N_ORDERS, int(0.08 * N_ORDERS), replace=False), "discount_pct"] = np.nan
orders.loc[rng.choice(N_ORDERS, int(0.60 * N_ORDERS), replace=False), "product_category"] = None

# 2. Duplicate primary keys: 40 order_ids repeated (fan-out join symptom)
dup_idx = rng.choice(N_ORDERS, 40, replace=False)
orders = pd.concat([orders, orders.iloc[dup_idx]], ignore_index=True)

# 3. Fully duplicate rows: 25 exact copies
exact_idx = rng.choice(len(orders), 25, replace=False)
orders = pd.concat([orders, orders.iloc[exact_idx]], ignore_index=True)

# 4. Outliers: 15 unit prices off by 1000x (unit error)
bad_price = rng.choice(len(orders), 15, replace=False)
orders.loc[orders.index[bad_price], "unit_price"] *= 1000

# 5. Orphan foreign keys: 30 orders reference customers that don't exist
orphan_idx = rng.choice(len(orders), 30, replace=False)
orders.loc[orders.index[orphan_idx], "customer_id"] = rng.integers(10_000, 20_000, 30)

orders = orders.sample(frac=1, random_state=SEED).reset_index(drop=True)
orders.to_csv("data/orders.csv", index=False)

# ---------- Schema drift version ----------
# Rename a column, drop another, and add a new one
drifted = orders.rename(columns={"unit_price": "price_usd"}).drop(columns=["discount_pct"])
drifted["channel"] = rng.choice(["web", "app", "store"], len(drifted))
drifted.to_csv("data/orders_v2.csv", index=False)

print(f"customers.csv : {len(customers):,} rows")
print(f"orders.csv    : {len(orders):,} rows (includes planted issues)")
print(f"orders_v2.csv : {len(drifted):,} rows (schema drift: renamed, dropped, added columns)")