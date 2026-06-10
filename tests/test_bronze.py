from __future__ import annotations

import pandas as pd
import pytest

from fabric_medallion.transforms.bronze import stamp_metadata, validate_schema, BRONZE_META_COLS


@pytest.fixture()
def simple_df() -> pd.DataFrame:
    return pd.DataFrame({"hotel_id": ["H1", "H2"], "name": ["Alpha", "Beta"]})


def test_stamp_metadata_adds_cols(simple_df):
    result = stamp_metadata(simple_df, "hotels_raw.csv")
    for col in BRONZE_META_COLS:
        assert col in result.columns


def test_stamp_metadata_source_file_is_basename(simple_df):
    result = stamp_metadata(simple_df, "/some/path/to/hotels_raw.csv")
    assert (result["_source_file"] == "hotels_raw.csv").all()


def test_stamp_metadata_does_not_mutate_input(simple_df):
    _ = stamp_metadata(simple_df, "x.csv")
    assert "_source_file" not in simple_df.columns


def test_stamp_metadata_row_hash_is_stable(simple_df):
    r1 = stamp_metadata(simple_df, "f.csv")
    r2 = stamp_metadata(simple_df, "f.csv")
    assert list(r1["_row_hash"]) == list(r2["_row_hash"])


def test_stamp_metadata_hash_differs_for_different_rows(simple_df):
    result = stamp_metadata(simple_df, "f.csv")
    assert result["_row_hash"].iloc[0] != result["_row_hash"].iloc[1]


def test_validate_schema_all_present():
    df = pd.DataFrame({"a": [1], "b": [2], "c": [3]})
    assert validate_schema(df, ["a", "b"]) == []


def test_validate_schema_missing_cols():
    df = pd.DataFrame({"a": [1]})
    missing = validate_schema(df, ["a", "b", "c"])
    assert set(missing) == {"b", "c"}


def test_validate_schema_empty_required():
    df = pd.DataFrame({"a": [1]})
    assert validate_schema(df, []) == []
