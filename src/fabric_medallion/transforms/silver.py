"""
Silver layer: clean, conform, and deduplicate.

Rules applied here:
- Region codes normalised to canonical MAR-* form
- Hotel names stripped and title-cased
- Star ratings clipped to 1-5; missing defaults to 3
- Hotels with missing/zero capacity dropped
- Hotel duplicates (same hotel_id) resolved by keeping first occurrence
- Dates parsed from multiple formats (ISO and DD/MM/YYYY)
- Checkout <= checkin rows dropped
- Nights computed
- Revenue converted to USD using fixed exchange rates
- Visits referencing unknown hotel_ids dropped
"""
from __future__ import annotations

from typing import Optional

import pandas as pd


EXCHANGE_RATES_TO_USD: dict[str, float] = {
    "USD": 1.0,
    "EUR": 1.08,
    "MAD": 0.099,
    "GBP": 1.26,
}

_REGION_NORM: dict[str, str] = {
    "mar-n": "MAR-NORTH", "mar_n": "MAR-NORTH", "north": "MAR-NORTH", "mar-north": "MAR-NORTH",
    "mar-s": "MAR-SOUTH", "mar_s": "MAR-SOUTH", "south": "MAR-SOUTH", "mar-south": "MAR-SOUTH",
    "mar-c": "MAR-CENTRE", "mar_c": "MAR-CENTRE", "centre": "MAR-CENTRE", "center": "MAR-CENTRE", "mar-centre": "MAR-CENTRE",
    "mar-e": "MAR-EAST",  "mar_e": "MAR-EAST",  "east":  "MAR-EAST",  "mar-east":  "MAR-EAST",
    "mar-w": "MAR-WEST",  "mar_w": "MAR-WEST",  "west":  "MAR-WEST",  "mar-west":  "MAR-WEST",
}


def normalise_region(value: Optional[str]) -> Optional[str]:
    if value is None or (isinstance(value, float)):
        return None
    key = str(value).strip().lower()
    return _REGION_NORM.get(key, str(value).strip().upper())


def _parse_dates(series: pd.Series) -> pd.Series:
    """Parse dates tolerating ISO (YYYY-MM-DD) and European (DD/MM/YYYY) formats."""
    iso = pd.to_datetime(series, format="%Y-%m-%d", errors="coerce")
    euro = pd.to_datetime(series, format="%d/%m/%Y", errors="coerce")
    return iso.combine_first(euro)


def clean_hotels(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.drop(columns=[c for c in raw.columns if c.startswith("_")], errors="ignore").copy()

    df["region_code"] = df["region_code"].apply(normalise_region)
    df["name"] = df["name"].str.strip().str.title()
    df["star_rating"] = pd.to_numeric(df["star_rating"], errors="coerce").clip(1, 5).fillna(3).astype(int)

    df["capacity"] = pd.to_numeric(df["capacity"], errors="coerce")
    df = df[df["capacity"].fillna(0) > 0].copy()
    df["capacity"] = df["capacity"].astype(int)

    df = df.drop_duplicates(subset=["hotel_id"], keep="first").reset_index(drop=True)
    return df


def convert_to_usd(amount: float, currency: str) -> Optional[float]:
    rate = EXCHANGE_RATES_TO_USD.get(str(currency).strip().upper())
    if rate is None or pd.isna(amount):
        return None
    return round(float(amount) * rate, 2)


def clean_visits(raw: pd.DataFrame, valid_hotel_ids: set[str]) -> pd.DataFrame:
    df = raw.drop(columns=[c for c in raw.columns if c.startswith("_")], errors="ignore").copy()

    df["checkin_date"]  = _parse_dates(df["checkin_date"]).dt.date
    df["checkout_date"] = _parse_dates(df["checkout_date"]).dt.date

    df = df.dropna(subset=["checkin_date", "checkout_date"])
    df = df[df["checkout_date"] > df["checkin_date"]].copy()

    df["nights"] = (
        pd.to_datetime(df["checkout_date"]) - pd.to_datetime(df["checkin_date"])
    ).dt.days

    df["revenue_usd"] = df.apply(
        lambda r: convert_to_usd(r["revenue_local"], r.get("currency", "USD")), axis=1
    )
    df = df.dropna(subset=["revenue_usd"])

    df["num_guests"] = pd.to_numeric(df["num_guests"], errors="coerce")
    df = df[df["num_guests"].fillna(0) >= 1].copy()
    df["num_guests"] = df["num_guests"].astype(int)

    df = df[df["hotel_id"].isin(valid_hotel_ids)].copy()
    df = df.drop_duplicates(subset=["record_id"], keep="first").reset_index(drop=True)
    return df
