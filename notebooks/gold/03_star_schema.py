# %% [markdown]
# # Gold — Star Schema
#
# **Layer purpose:** Build the final analytical tables consumed by Power BI and the
# semantic model. Star schema design:
#
# ```
# fact_visits
#   ├── hotel_key  →  dim_hotel  (region, star rating, capacity bucket)
#   └── date_key   →  dim_date   (year, quarter, month, week, weekend flag)
# ```
#
# Key metrics available from the fact table:
# - Total revenue (USD) by region / period / nationality
# - Occupancy proxy: total guest-nights by hotel and month
# - Average stay length (nights) by market segment
# - Visitor mix by nationality
#
# **Run:** `py -3 notebooks/gold/03_star_schema.py`

# %%
from datetime import date
from pathlib import Path

import pandas as pd

from fabric_medallion.transforms.gold import (
    build_dim_date,
    build_dim_hotel,
    build_fact_visits,
)

ROOT   = Path(__file__).parent.parent.parent
SILVER = ROOT / "data" / "silver"
GOLD   = ROOT / "data" / "gold"
GOLD.mkdir(parents=True, exist_ok=True)

# %% [markdown]
# ## Dimension: Hotel

# %%
hotels_silver = pd.read_parquet(SILVER / "hotels.parquet")
dim_hotel = build_dim_hotel(hotels_silver)
dim_hotel.to_parquet(GOLD / "dim_hotel.parquet", index=False)
print(f"dim_hotel: {len(dim_hotel)} rows")
print(dim_hotel[["hotel_key", "hotel_id", "name", "region_code", "star_rating", "capacity_category"]].head(8).to_string(index=False))

# %% [markdown]
# ## Dimension: Date

# %%
dim_date = build_dim_date(date(2022, 1, 1), date(2024, 12, 31))
dim_date.to_parquet(GOLD / "dim_date.parquet", index=False)
print(f"\ndim_date: {len(dim_date)} rows  ({dim_date['year'].min()}–{dim_date['year'].max()})")

# %% [markdown]
# ## Fact: Visits

# %%
visits_silver = pd.read_parquet(SILVER / "visits.parquet")
fact_visits = build_fact_visits(visits_silver, dim_hotel, dim_date)
fact_visits.to_parquet(GOLD / "fact_visits.parquet", index=False)
print(f"\nfact_visits: {len(fact_visits)} rows")

# %% [markdown]
# ## Business KPIs (preview)

# %%
merged = (
    fact_visits
    .merge(dim_hotel[["hotel_key", "region_code"]], on="hotel_key")
    .merge(dim_date[["date_key", "year", "month_name"]], on="date_key")
)

print("\n--- Revenue by region (USD) ---")
print(merged.groupby("region_code")["revenue_usd"].sum().sort_values(ascending=False).apply(lambda x: f"${x:,.0f}").to_string())

print("\n--- Top 5 nationalities by visit count ---")
print(fact_visits["nationality"].value_counts().head(5).to_string())

print("\n--- Average stay length by year ---")
print(merged.groupby("year")["nights"].mean().apply(lambda x: f"{x:.2f} nights").to_string())

print("\n--- Annual revenue (USD) ---")
print(merged.groupby("year")["revenue_usd"].sum().apply(lambda x: f"${x:,.0f}").to_string())

if __name__ == "__main__":
    pass
