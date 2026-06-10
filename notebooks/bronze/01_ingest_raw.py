# %% [markdown]
# # Bronze — Raw Ingestion
#
# **Layer purpose:** Ingest raw source files into the lakehouse Bronze zone with zero
# transformation. Every row is preserved exactly as received. Tracking columns
# (`_source_file`, `_ingested_at`, `_row_hash`) are appended for lineage.
#
# In Microsoft Fabric this notebook runs in a Spark session writing to a Lakehouse
# Delta table. Locally it writes Parquet files to `data/bronze/`.
#
# **Run:** `py -3 notebooks/bronze/01_ingest_raw.py`

# %%
from pathlib import Path
import pandas as pd
from fabric_medallion.transforms.bronze import (
    HOTELS_REQUIRED,
    VISITS_REQUIRED,
    stamp_metadata,
    validate_schema,
)

ROOT   = Path(__file__).parent.parent.parent
RAW    = ROOT / "data" / "raw"
BRONZE = ROOT / "data" / "bronze"
BRONZE.mkdir(parents=True, exist_ok=True)

# %% [markdown]
# ## Hotels

# %%
hotels_raw = pd.read_csv(RAW / "hotels_raw.csv", dtype=str)
print(f"hotels_raw: {len(hotels_raw)} rows, columns: {list(hotels_raw.columns)}")

missing = validate_schema(hotels_raw, HOTELS_REQUIRED)
if missing:
    raise ValueError(f"hotels_raw.csv missing required columns: {missing}")

hotels_bronze = stamp_metadata(hotels_raw, "hotels_raw.csv")
hotels_bronze.to_parquet(BRONZE / "hotels.parquet", index=False)
print(f"-> bronze/hotels.parquet: {len(hotels_bronze)} rows")

# %% [markdown]
# ## Visits

# %%
visits_raw = pd.read_csv(RAW / "visits_raw.csv", dtype=str)
print(f"visits_raw: {len(visits_raw)} rows, columns: {list(visits_raw.columns)}")

missing = validate_schema(visits_raw, VISITS_REQUIRED)
if missing:
    raise ValueError(f"visits_raw.csv missing required columns: {missing}")

visits_bronze = stamp_metadata(visits_raw, "visits_raw.csv")
visits_bronze.to_parquet(BRONZE / "visits.parquet", index=False)
print(f"-> bronze/visits.parquet: {len(visits_bronze)} rows")

# %% [markdown]
# ## Summary

# %%
print("\n=== Bronze summary ===")
print(f"hotels : {len(hotels_bronze):>6} rows ingested")
print(f"visits : {len(visits_bronze):>6} rows ingested")
print("No rows dropped — Bronze preserves source data exactly.")

if __name__ == "__main__":
    pass
