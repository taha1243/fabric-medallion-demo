# %% [markdown]
# # Silver — Clean & Conform
#
# **Layer purpose:** Apply business rules to produce clean, conformed, analysis-ready tables.
# Every rejected row is accounted for — quality metrics are printed at the end.
#
# Rules applied:
# - Region codes normalised to canonical `MAR-*` form
# - Hotel names stripped and title-cased
# - Star ratings clipped to 1–5; missing defaults to 3
# - Hotels with missing/zero capacity dropped
# - Hotel duplicates resolved by keeping the first occurrence
# - Visit dates parsed from ISO and European (`DD/MM/YYYY`) formats
# - Visits with `checkout <= checkin` dropped
# - Revenue converted to USD at fixed exchange rates (MAD, EUR, USD, GBP)
# - Visits referencing unknown `hotel_id`s dropped
#
# **Run:** `py -3 notebooks/silver/02_clean_conform.py`

# %%
from pathlib import Path
import pandas as pd
from fabric_medallion.transforms.silver import clean_hotels, clean_visits

ROOT   = Path(__file__).parent.parent.parent
BRONZE = ROOT / "data" / "bronze"
SILVER = ROOT / "data" / "silver"
SILVER.mkdir(parents=True, exist_ok=True)

# %% [markdown]
# ## Hotels

# %%
hotels_bronze = pd.read_parquet(BRONZE / "hotels.parquet")
print(f"hotels bronze : {len(hotels_bronze)} rows")

hotels_silver = clean_hotels(hotels_bronze)
hotels_silver.to_parquet(SILVER / "hotels.parquet", index=False)

dropped_hotels = len(hotels_bronze) - len(hotels_silver)
print(f"hotels silver : {len(hotels_silver)} rows  (dropped {dropped_hotels}: duplicates + missing capacity)")
print(hotels_silver.groupby("region_code")["hotel_id"].count().rename("hotels_per_region").to_string())

# %% [markdown]
# ## Visits

# %%
visits_bronze = pd.read_parquet(BRONZE / "visits.parquet")
print(f"\nvisits bronze : {len(visits_bronze)} rows")

valid_hotel_ids = set(hotels_silver["hotel_id"])
visits_silver = clean_visits(visits_bronze, valid_hotel_ids=valid_hotel_ids)
visits_silver.to_parquet(SILVER / "visits.parquet", index=False)

dropped_visits = len(visits_bronze) - len(visits_silver)
print(f"visits silver : {len(visits_silver)} rows  (dropped {dropped_visits}: bad dates + orphan hotel_ids)")

# %% [markdown]
# ## Quality summary

# %%
print("\n=== Silver quality summary ===")
print(f"{'hotels':<12} {len(hotels_bronze):>5} -> {len(hotels_silver):>5}  ({dropped_hotels:>3} dropped)")
print(f"{'visits':<12} {len(visits_bronze):>5} -> {len(visits_silver):>5}  ({dropped_visits:>3} dropped)")
print(f"\nVisit revenue stats (USD):")
print(visits_silver["revenue_usd"].describe().to_string())

if __name__ == "__main__":
    pass
