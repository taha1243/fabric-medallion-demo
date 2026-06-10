# Semantic Model

The Gold Parquet tables are published to Microsoft Fabric as a **Direct Lake dataset**,
allowing Power BI to query the Delta tables without import overhead.

## Schema

```
fact_visits          (one row per visit)
  visit_id           string   unique identifier
  hotel_key          int      FK -> dim_hotel.hotel_key
  date_key           int      FK -> dim_date.date_key  (YYYYMMDD integer)
  nationality        string   ISO 3166-1 alpha-2 country code
  num_guests         int
  revenue_usd        float    converted at fixed exchange rates (Silver layer)
  nights             int      checkout - checkin

dim_hotel
  hotel_key          int      surrogate key
  hotel_id           string   source system identifier
  name               string   title-cased
  region_code        string   canonical MAR-* form
  city               string
  star_rating        int      1-5
  capacity           int      total rooms
  capacity_category  string   Small / Medium / Large / Very Large

dim_date             (full spine 2022-01-01 to 2024-12-31)
  date_key           int      YYYYMMDD
  full_date          date
  year, quarter, month, month_name, week_of_year, day_of_week, is_weekend
```

## Key DAX measures (see measures.dax)

| Measure | Description |
|---|---|
| `Total Revenue USD` | Sum of all visit revenue in USD |
| `Revenue YTD / PYTD` | Year-to-date revenue vs same period last year |
| `Revenue YoY %` | Year-over-year growth rate |
| `Total Guest Nights` | `num_guests × nights` — proxy for demand volume |
| `Avg Stay Length` | Mean nights per visit |
| `Occupancy Proxy %` | Guest-nights ÷ (capacity × days) — approximate only |
| `International Visit %` | Share of non-domestic visitors |

## Dashboard pages (production Fabric report)

1. **Executive Overview** — revenue YTD, YoY trend, visit count, top region
2. **Regional Performance** — revenue and occupancy by MAR-* region, map visual
3. **Seasonality** — monthly revenue heatmap, rolling 90-day visits
4. **Visitor Mix** — nationality breakdown, average stay by market
5. **Hotel Detail** — drillthrough per hotel: revenue, occupancy proxy, star rating
