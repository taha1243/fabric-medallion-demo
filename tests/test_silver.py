from __future__ import annotations

import pandas as pd
import pytest

from fabric_medallion.transforms.silver import (
    clean_hotels,
    clean_visits,
    convert_to_usd,
    normalise_region,
)


# ── Region normalisation ───────────────────────────────────────────────────────

@pytest.mark.parametrize("raw,expected", [
    ("mar-n",     "MAR-NORTH"),
    ("MAR_N",     "MAR-NORTH"),
    ("North",     "MAR-NORTH"),
    ("NORTH",     "MAR-NORTH"),
    ("mar-s",     "MAR-SOUTH"),
    ("South",     "MAR-SOUTH"),
    ("mar-c",     "MAR-CENTRE"),
    ("CENTER",    "MAR-CENTRE"),
    ("mar-e",     "MAR-EAST"),
    ("EAST",      "MAR-EAST"),
    ("mar-w",     "MAR-WEST"),
    ("West",      "MAR-WEST"),
    ("MAR-NORTH", "MAR-NORTH"),  # already canonical
])
def test_normalise_region(raw, expected):
    assert normalise_region(raw) == expected


def test_normalise_region_none_returns_none():
    assert normalise_region(None) is None


# ── Currency conversion ────────────────────────────────────────────────────────

def test_convert_mad_to_usd():
    result = convert_to_usd(1000.0, "MAD")
    assert result == pytest.approx(99.0, abs=0.1)


def test_convert_eur_to_usd():
    result = convert_to_usd(100.0, "EUR")
    assert result == pytest.approx(108.0, abs=0.1)


def test_convert_usd_unchanged():
    assert convert_to_usd(250.0, "USD") == pytest.approx(250.0)


def test_convert_unknown_currency_returns_none():
    assert convert_to_usd(100.0, "XYZ") is None


# ── Hotel cleaning ─────────────────────────────────────────────────────────────

def _hotels_df(**kwargs) -> pd.DataFrame:
    defaults = {
        "hotel_id":    ["H1", "H2", "H3"],
        "name":        ["  riad atlas  ", "HOTEL ROYAL", "villa oasis"],
        "region_code": ["mar-n", "SOUTH", "mar-c"],
        "city":        ["Tangier", "Agadir", "Marrakech"],
        "star_rating": [3, 5, 2],
        "capacity":    [60, 120, 80],
    }
    defaults.update(kwargs)
    return pd.DataFrame(defaults)


def test_clean_hotels_normalises_region():
    df = _hotels_df()
    result = clean_hotels(df)
    assert set(result["region_code"]) == {"MAR-NORTH", "MAR-SOUTH", "MAR-CENTRE"}


def test_clean_hotels_title_cases_names():
    df = _hotels_df()
    result = clean_hotels(df)
    assert result["name"].iloc[0] == "Riad Atlas"


def test_clean_hotels_drops_zero_capacity():
    df = _hotels_df(
        hotel_id=["H1", "H2"],
        name=["A", "B"],
        region_code=["mar-n", "mar-s"],
        city=["X", "Y"],
        star_rating=[3, 3],
        capacity=[0, 60],
    )
    result = clean_hotels(df)
    assert len(result) == 1
    assert result["hotel_id"].iloc[0] == "H2"


def test_clean_hotels_drops_missing_capacity():
    df = _hotels_df(
        hotel_id=["H1", "H2"],
        name=["A", "B"],
        region_code=["mar-n", "mar-s"],
        city=["X", "Y"],
        star_rating=[3, 3],
        capacity=[None, 60],
    )
    result = clean_hotels(df)
    assert len(result) == 1


def test_clean_hotels_deduplicates_hotel_id():
    df = _hotels_df(
        hotel_id=["H1", "H1", "H2"],
        name=["alpha", "ALPHA DUPLICATE", "beta"],
        region_code=["mar-n", "mar-n", "mar-s"],
        city=["X", "X", "Y"],
        star_rating=[3, 4, 3],
        capacity=[60, 60, 80],
    )
    result = clean_hotels(df)
    assert len(result) == 2
    # first occurrence kept
    assert result[result["hotel_id"] == "H1"]["name"].iloc[0] == "Alpha"


def test_clean_hotels_clips_star_rating():
    df = _hotels_df(star_rating=[0, 6, 3])
    result = clean_hotels(df)
    assert list(result["star_rating"]) == [1, 5, 3]


def test_clean_hotels_strips_metadata_cols():
    df = _hotels_df()
    df["_source_file"] = "test.csv"
    result = clean_hotels(df)
    assert "_source_file" not in result.columns


# ── Visit cleaning ─────────────────────────────────────────────────────────────

def _visits_df(**kwargs) -> pd.DataFrame:
    defaults = {
        "record_id":     ["V1", "V2", "V3"],
        "hotel_id":      ["H1", "H1", "H2"],
        "checkin_date":  ["2023-06-01", "2023-07-10", "2023-08-01"],
        "checkout_date": ["2023-06-05", "2023-07-15", "2023-08-04"],
        "num_guests":    [2, 1, 3],
        "nationality":   ["FR", "GB", "DE"],
        "revenue_local": [1000.0, 500.0, 2000.0],
        "currency":      ["MAD", "USD", "EUR"],
    }
    defaults.update(kwargs)
    return pd.DataFrame(defaults)


def test_clean_visits_computes_nights():
    df = _visits_df()
    result = clean_visits(df, valid_hotel_ids={"H1", "H2"})
    assert list(result["nights"]) == [4, 5, 3]


def test_clean_visits_converts_currency():
    df = _visits_df()
    result = clean_visits(df, valid_hotel_ids={"H1", "H2"})
    assert result["revenue_usd"].iloc[0] == pytest.approx(99.0, abs=0.1)
    assert result["revenue_usd"].iloc[1] == pytest.approx(500.0)


def test_clean_visits_drops_bad_dates():
    df = _visits_df(
        record_id=["V1", "VBAD"],
        hotel_id=["H1", "H1"],
        checkin_date=["2023-06-01", "2023-07-10"],
        checkout_date=["2023-06-05", "2023-07-10"],  # checkout == checkin
        num_guests=[2, 2],
        nationality=["FR", "FR"],
        revenue_local=[1000.0, 1000.0],
        currency=["MAD", "MAD"],
    )
    result = clean_visits(df, valid_hotel_ids={"H1"})
    assert len(result) == 1
    assert result["record_id"].iloc[0] == "V1"


def test_clean_visits_drops_orphan_hotel_ids():
    df = _visits_df(hotel_id=["H1", "H1", "UNKNOWN"])
    result = clean_visits(df, valid_hotel_ids={"H1"})
    assert len(result) == 2


def test_clean_visits_parses_euro_date_format():
    df = _visits_df(
        record_id=["V1"],
        hotel_id=["H1"],
        checkin_date=["01/06/2023"],
        checkout_date=["05/06/2023"],
        num_guests=[2],
        nationality=["FR"],
        revenue_local=[500.0],
        currency=["USD"],
    )
    result = clean_visits(df, valid_hotel_ids={"H1"})
    assert len(result) == 1
    assert result["nights"].iloc[0] == 4
