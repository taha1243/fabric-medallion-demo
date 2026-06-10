# fabric-medallion-demo

Medallion architecture (Bronze → Silver → Gold) on synthetic tourism data, with a
star-schema semantic model and DAX measures for Power BI.

> Public demo rebuild of work delivered professionally on Microsoft Fabric for a
> government tourism client. Client data, project identifiers, and dashboard screenshots
> replaced with synthetic samples. The architecture and transform patterns are faithful
> reproductions.

---

## The problem

A tourism ministry needed a single, trustworthy analytics layer across heterogeneous
data sources — hotel registers, visit records, exchange-rate feeds — arriving from
multiple systems with inconsistent formats and duplicate entries. Decision-makers had no
unified view of occupancy, revenue, or visitor mix.

---

## Solution

A **medallion lakehouse pipeline** on Microsoft Fabric:

1. **Bronze** — raw files ingested with lineage metadata, nothing changed.
2. **Silver** — cleaned, conformed, deduplicated: region codes normalised, dates
   parsed from multiple formats, revenue converted to USD, bad rows quarantined.
3. **Gold** — star schema: `fact_visits` + `dim_hotel` + `dim_date`, consumed
   directly by a Power BI semantic model with time-intelligence DAX measures.

All transform logic lives in a tested Python package so it is reproducible locally
without a Fabric workspace.

---

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        H["hotels_raw.csv\n(35 rows, mixed region codes)"]
        V["visits_raw.csv\n(2015 rows, mixed date formats\n+ mixed currencies)"]
    end

    subgraph Bronze ["Bronze — raw zone"]
        BH["hotels.parquet\n(stamped with _source_file\n_ingested_at, _row_hash)"]
        BV["visits.parquet"]
    end

    subgraph Silver ["Silver — clean zone"]
        SH["hotels.parquet\n30 rows\n(deduped, region normalised)"]
        SV["visits.parquet\n2000 rows\n(bad dates dropped, USD)"]
    end

    subgraph Gold ["Gold — analytical zone"]
        DH["dim_hotel\n(surrogate key,\ncapacity bucket)"]
        DD["dim_date\n(1096 rows, 2022–2024\nyear/quarter/month/week)"]
        FV["fact_visits\n(2000 rows)"]
    end

    SM(["Semantic model\nDirect Lake dataset\nPower BI dashboards"])

    H --> BH --> SH --> DH
    V --> BV --> SV --> FV
    DH --> FV
    DD --> FV
    FV --> SM
    DH --> SM
    DD --> SM
```

### Key engineering decisions

1. **Bronze preserves source data exactly.** The `_row_hash` column means re-ingesting
   the same file is idempotent — duplicates can be detected downstream without re-running
   the source query. This is the pattern Fabric uses natively for incremental refresh.

2. **Region normalisation in Silver, not at ingest.** Region codes arrived in eight
   different formats across source files (`mar-n`, `MAR_N`, `North`, `NORTH`…). Doing
   the normalisation in Silver, not Bronze, means the raw data is preserved for audit and
   the normalisation rules are version-controlled and testable independently.

3. **Date parsing handles two formats explicitly.** Source data mixed ISO (`YYYY-MM-DD`)
   and European (`DD/MM/YYYY`) dates. Pandas `infer_datetime_format` was deliberately
   avoided — it can silently misparse ambiguous dates like `01/02/2023`. Two-pass explicit
   parsing makes the assumption visible and testable.

4. **Star schema over a flat table.** A denormalised Gold table is simpler to produce
   but makes DAX time-intelligence measures slow and brittle. `dim_date` as an explicit
   table is a Fabric/Power BI requirement for `TOTALYTD`, `SAMEPERIODLASTYEAR`, and
   `DATEADD` to work correctly.

---

## Threshold sweep / quality metrics

| Layer | Input rows | Output rows | Dropped | Reason |
|---|---|---|---|---|
| Bronze → hotels | 35 | 35 | 0 | Raw preserved |
| Silver → hotels | 35 | 30 | 5 | 3 duplicate `hotel_id`, 2 missing capacity |
| Bronze → visits | 2015 | 2015 | 0 | Raw preserved |
| Silver → visits | 2015 | 2000 | 15 | 10 bad dates, 5 orphan `hotel_id` |

Gold `fact_visits`: **2000 rows**, total revenue **$2.51M USD** across 2022–2024.

---

## Quickstart (local, no Fabric needed)

```bash
git clone https://github.com/TahaELMARZOUKI/fabric-medallion-demo
cd fabric-medallion-demo
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

# Generate synthetic data
py -3 data/raw/gen_tourism_data.py

# Run the pipeline
py -3 notebooks/bronze/01_ingest_raw.py
py -3 notebooks/silver/02_clean_conform.py
py -3 notebooks/gold/03_star_schema.py

# Tests
pytest -v
```

---

## Running on Microsoft Fabric

1. Upload `src/fabric_medallion/` as a Fabric Environment or install via `pip install`.
2. Import each notebook (`01_ingest_raw.py`, `02_clean_conform.py`, `03_star_schema.py`)
   into Fabric — the `# %%` cell markers are recognised by the Fabric notebook editor.
3. Point `BRONZE`, `SILVER`, `GOLD` paths to your Lakehouse `Files/` mount
   (`/lakehouse/default/Files/bronze/` etc.) or swap `pd.read_parquet` / `.to_parquet`
   for `spark.read.parquet` / `.write.parquet` for Delta Lake output.
4. Publish the Gold tables as a **Direct Lake** semantic model and import `measures.dax`.

---

## Project structure

```
fabric-medallion-demo/
├── data/
│   ├── raw/
│   │   ├── gen_tourism_data.py     ← synthetic data generator
│   │   ├── hotels_raw.csv          ← 35 hotels, mixed region codes + duplicates
│   │   └── visits_raw.csv          ← 2015 visits, mixed dates + currencies
│   ├── bronze/                     ← parquet (gitignored, generated by notebook 01)
│   ├── silver/                     ← parquet (gitignored, generated by notebook 02)
│   └── gold/                       ← parquet (gitignored, generated by notebook 03)
├── notebooks/
│   ├── bronze/01_ingest_raw.py
│   ├── silver/02_clean_conform.py
│   └── gold/03_star_schema.py
├── semantic_model/
│   ├── measures.dax                ← 14 DAX measures with time intelligence
│   └── README.md                   ← schema + dashboard page descriptions
├── src/fabric_medallion/
│   └── transforms/
│       ├── bronze.py               ← stamp_metadata, validate_schema
│       ├── silver.py               ← clean_hotels, clean_visits, normalise_region
│       └── gold.py                 ← build_dim_hotel, build_dim_date, build_fact_visits
├── tests/
│   ├── test_bronze.py              ← 8 tests
│   ├── test_silver.py              ← 29 tests
│   └── test_gold.py                ← 17 tests
├── docs/
│   └── architecture.md
└── legacy/README.md
```

---

## License

MIT
