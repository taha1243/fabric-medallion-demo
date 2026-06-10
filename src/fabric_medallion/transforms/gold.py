"""
Gold layer: build star schema (fact + dimensions).

Schema:
  dim_hotel   — surrogate key, region_name, capacity_category bucket
  dim_date    — full date spine, year/quarter/month/week attributes
  fact_visits — one row per visit, foreign keys to hotel + date dims
"""
from __future__ import annotations

from datetime import date

import pandas as pd


def build_dim_hotel(hotels: pd.DataFrame) -> pd.DataFrame:
    df = hotels[["hotel_id", "name", "region_code", "city", "star_rating", "capacity"]].copy()

    df["capacity_category"] = pd.cut(
        df["capacity"],
        bins=[0, 50, 150, 300, float("inf")],
        labels=["Small", "Medium", "Large", "Very Large"],
    ).astype(str)

    df = df.reset_index(drop=True)
    df.insert(0, "hotel_key", range(1, len(df) + 1))
    return df


def build_dim_date(start: date, end: date) -> pd.DataFrame:
    dates = pd.date_range(start=start, end=end, freq="D")
    df = pd.DataFrame({"full_date": dates})
    df["date_key"]    = df["full_date"].dt.strftime("%Y%m%d").astype(int)
    df["year"]        = df["full_date"].dt.year
    df["quarter"]     = df["full_date"].dt.quarter
    df["month"]       = df["full_date"].dt.month
    df["month_name"]  = df["full_date"].dt.strftime("%B")
    df["week_of_year"] = df["full_date"].dt.isocalendar().week.astype(int)
    df["day_of_week"] = df["full_date"].dt.day_name()
    df["is_weekend"]  = df["full_date"].dt.dayofweek >= 5
    df["full_date"]   = df["full_date"].dt.date
    return df[["date_key", "full_date", "year", "quarter", "month", "month_name",
               "week_of_year", "day_of_week", "is_weekend"]]


def build_fact_visits(
    visits: pd.DataFrame,
    dim_hotel: pd.DataFrame,
    dim_date: pd.DataFrame,
) -> pd.DataFrame:
    hotel_key_map = dim_hotel.set_index("hotel_id")["hotel_key"]
    date_key_map  = dim_date.set_index("full_date")["date_key"]

    fact = visits[["record_id", "hotel_id", "checkin_date", "num_guests", "revenue_usd", "nights", "nationality"]].copy()
    fact["hotel_key"] = fact["hotel_id"].map(hotel_key_map)
    fact["date_key"]  = fact["checkin_date"].map(date_key_map)

    fact = fact.dropna(subset=["hotel_key", "date_key"])
    fact["hotel_key"] = fact["hotel_key"].astype(int)
    fact["date_key"]  = fact["date_key"].astype(int)

    fact = fact.rename(columns={"record_id": "visit_id"})
    return fact[["visit_id", "hotel_key", "date_key", "nationality",
                 "num_guests", "revenue_usd", "nights"]].reset_index(drop=True)
