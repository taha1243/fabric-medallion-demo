# Architecture

## Layer responsibilities

| Layer | Zone | Purpose | Rows dropped? |
|---|---|---|---|
| Bronze | Raw | Ingest with lineage metadata, preserve source data | Never |
| Silver | Clean | Validate, normalise, deduplicate, conform types | Yes — quarantined |
| Gold | Analytical | Star schema for Power BI consumption | Rarely |

## Transform details

### Bronze (`transforms/bronze.py`)

`stamp_metadata(df, source_file)` appends three columns:
- `_source_file` — basename of the ingested file
- `_ingested_at` — UTC ISO timestamp
- `_row_hash` — MD5 of the source row (for idempotency detection on re-ingest)

No business logic. `validate_schema()` raises if required columns are absent.

### Silver (`transforms/silver.py`)

**Hotels:**
- Region codes mapped from 8+ aliases to `MAR-{NORTH,SOUTH,CENTRE,EAST,WEST}`
- Names stripped and title-cased
- `star_rating` coerced to int, clipped [1, 5]; missing → 3
- Rows with `capacity <= 0` or `NULL` dropped
- Duplicates on `hotel_id` resolved by first-occurrence

**Visits:**
- Dates parsed with explicit `%Y-%m-%d` then `%d/%m/%Y` fallback (no ambiguous inference)
- Rows where `checkout_date <= checkin_date` dropped
- `nights` = `checkout_date - checkin_date` in days
- `revenue_usd` = `revenue_local * exchange_rate` (fixed rates: MAD=0.099, EUR=1.08, USD=1.0)
- Rows with unknown `hotel_id` dropped (referential integrity against Silver hotels)

### Gold (`transforms/gold.py`)

**`dim_hotel`** — adds `hotel_key` surrogate (sequential int) and `capacity_category`
bucket: `Small (≤50)`, `Medium (≤150)`, `Large (≤300)`, `Very Large (300+)`.

**`dim_date`** — full date spine from `start` to `end` with year, quarter, month,
`month_name`, `week_of_year`, `day_of_week`, `is_weekend` boolean.

**`fact_visits`** — joins Silver visits to hotel and date dims via natural keys,
resolves to integer surrogate keys. Unresolvable joins are dropped (should not occur
with clean Silver data — logged as a data quality signal in production).

## Fabric deployment

```
Fabric Lakehouse
  Files/raw/          ← source CSVs uploaded by Data Factory
  Tables/bronze/      ← Delta tables written by notebook 01
  Tables/silver/      ← Delta tables written by notebook 02
  Tables/gold/        ← Delta tables written by notebook 03

Semantic model (Direct Lake)
  ← reads Gold Delta tables without import
  ← DAX measures in semantic_model/measures.dax

Power BI report
  ← published to Fabric workspace
  ← 5 dashboard pages (see semantic_model/README.md)
```

In production the notebooks used PySpark `spark.read.delta` / `.write.delta`.
The pandas implementation in this repo is API-equivalent for local reproducibility.
