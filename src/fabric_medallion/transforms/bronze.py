"""
Bronze layer: raw ingestion with metadata stamping.

No business logic — data is preserved exactly as received.
Every row gets tracking columns so downstream layers can audit lineage.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


BRONZE_META_COLS = ["_source_file", "_ingested_at", "_row_hash"]

HOTELS_REQUIRED = ["hotel_id", "name", "region_code", "city", "star_rating", "capacity"]
VISITS_REQUIRED = ["record_id", "hotel_id", "checkin_date", "checkout_date", "num_guests", "nationality", "revenue_local", "currency"]


def stamp_metadata(df: pd.DataFrame, source_file: str) -> pd.DataFrame:
    """Attach ingestion tracking columns. Does not modify source columns."""
    df = df.copy()
    df["_source_file"] = Path(source_file).name
    df["_ingested_at"] = datetime.now(timezone.utc).isoformat()
    # Hash excludes the metadata cols themselves to be stable across re-ingestion
    hashable = df.drop(columns=BRONZE_META_COLS, errors="ignore")
    df["_row_hash"] = pd.util.hash_pandas_object(hashable, index=False).astype(str)
    return df


def validate_schema(df: pd.DataFrame, required_cols: list[str]) -> list[str]:
    """Return list of missing required columns. Empty list means valid."""
    return [c for c in required_cols if c not in df.columns]
