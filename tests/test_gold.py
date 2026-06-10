from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from fabric_medallion.transforms.gold import build_dim_date, build_dim_hotel, build_fact_visits


# ── dim_hotel ──────────────────────────────────────────────────────────────────

@pytest.fixture()
def hotels_df() -> pd.DataFrame:
    return pd.DataFrame({
        "hotel_id":    ["H1", "H2", "H3"],
        "name":        ["Riad Atlas", "Hotel Royal", "Villa Oasis"],
        "region_code": ["MAR-NORTH", "MAR-SOUTH", "MAR-CENTRE"],
        "city":        ["Tangier", "Agadir", "Marrakech"],
        "star_rating": [3, 5, 4],
        "capacity":    [40, 200, 120],
    })


def test_dim_hotel_has_surrogate_key(hotels_df):
    result = build_dim_hotel(hotels_df)
    assert "hotel_key" in result.columns
    assert list(result["hotel_key"]) == [1, 2, 3]


def test_dim_hotel_capacity_category_small(hotels_df):
    result = build_dim_hotel(hotels_df)
    assert result[result["hotel_id"] == "H1"]["capacity_category"].iloc[0] == "Small"


def test_dim_hotel_capacity_category_very_large():
    df = pd.DataFrame({
        "hotel_id": ["H1"], "name": ["X"], "region_code": ["MAR-NORTH"],
        "city": ["Y"], "star_rating": [3], "capacity": [400],
    })
    result = build_dim_hotel(df)
    assert result["capacity_category"].iloc[0] == "Very Large"


def test_dim_hotel_row_count(hotels_df):
    result = build_dim_hotel(hotels_df)
    assert len(result) == 3


# ── dim_date ───────────────────────────────────────────────────────────────────

@pytest.fixture()
def dim_date_jan() -> pd.DataFrame:
    return build_dim_date(date(2023, 1, 1), date(2023, 1, 31))


def test_dim_date_row_count(dim_date_jan):
    assert len(dim_date_jan) == 31


def test_dim_date_key_format(dim_date_jan):
    assert dim_date_jan["date_key"].iloc[0] == 20230101
    assert dim_date_jan["date_key"].iloc[-1] == 20230131


def test_dim_date_year_column(dim_date_jan):
    assert (dim_date_jan["year"] == 2023).all()


def test_dim_date_weekend_flag(dim_date_jan):
    # 2023-01-07 is a Saturday
    row = dim_date_jan[dim_date_jan["full_date"] == date(2023, 1, 7)]
    assert row["is_weekend"].iloc[0] == True


def test_dim_date_weekday_flag(dim_date_jan):
    # 2023-01-02 is a Monday
    row = dim_date_jan[dim_date_jan["full_date"] == date(2023, 1, 2)]
    assert row["is_weekend"].iloc[0] == False


def test_dim_date_month_name(dim_date_jan):
    assert (dim_date_jan["month_name"] == "January").all()


def test_dim_date_unique_keys(dim_date_jan):
    assert dim_date_jan["date_key"].nunique() == len(dim_date_jan)


# ── fact_visits ────────────────────────────────────────────────────────────────

@pytest.fixture()
def dim_hotel(hotels_df) -> pd.DataFrame:
    return build_dim_hotel(hotels_df)


@pytest.fixture()
def dim_date() -> pd.DataFrame:
    return build_dim_date(date(2023, 1, 1), date(2023, 12, 31))


@pytest.fixture()
def visits_df() -> pd.DataFrame:
    return pd.DataFrame({
        "record_id":    ["V1", "V2"],
        "hotel_id":     ["H1", "H2"],
        "checkin_date": [date(2023, 6, 1), date(2023, 7, 10)],
        "num_guests":   [2, 1],
        "revenue_usd":  [99.0, 500.0],
        "nights":       [4, 5],
        "nationality":  ["FR", "GB"],
    })


def test_fact_visits_row_count(visits_df, dim_hotel, dim_date):
    result = build_fact_visits(visits_df, dim_hotel, dim_date)
    assert len(result) == 2


def test_fact_visits_hotel_key_resolved(visits_df, dim_hotel, dim_date):
    result = build_fact_visits(visits_df, dim_hotel, dim_date)
    h1_key = dim_hotel[dim_hotel["hotel_id"] == "H1"]["hotel_key"].iloc[0]
    assert result["hotel_key"].iloc[0] == h1_key


def test_fact_visits_date_key_resolved(visits_df, dim_hotel, dim_date):
    result = build_fact_visits(visits_df, dim_hotel, dim_date)
    assert result["date_key"].iloc[0] == 20230601


def test_fact_visits_drops_unresolvable_hotel(dim_hotel, dim_date):
    visits = pd.DataFrame({
        "record_id":    ["V1", "V_ORPHAN"],
        "hotel_id":     ["H1", "H_UNKNOWN"],
        "checkin_date": [date(2023, 6, 1), date(2023, 6, 1)],
        "num_guests":   [2, 2],
        "revenue_usd":  [99.0, 99.0],
        "nights":       [4, 4],
        "nationality":  ["FR", "FR"],
    })
    result = build_fact_visits(visits, dim_hotel, dim_date)
    assert len(result) == 1


def test_fact_visits_columns(visits_df, dim_hotel, dim_date):
    result = build_fact_visits(visits_df, dim_hotel, dim_date)
    expected = {"visit_id", "hotel_key", "date_key", "nationality", "num_guests", "revenue_usd", "nights"}
    assert set(result.columns) == expected
