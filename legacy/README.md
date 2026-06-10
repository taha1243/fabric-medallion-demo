# Legacy

The production system ran on Microsoft Fabric with real data from a government tourism
ministry. This directory is intentionally empty.

The production pipeline used:
- Fabric Lakehouses (Delta tables) for Bronze/Silver/Gold zones
- Fabric Notebooks with PySpark for the transform layers
- Direct Lake semantic model in Power BI service
- Automated refresh triggered by Data Factory pipelines

The `src/` package in this repo is a clean reconstruction of the same transform logic,
ported from PySpark to pandas for local reproducibility. The medallion layer boundaries,
data quality rules, and star schema design are faithful to the production system.

Client data, project identifiers, and dashboard screenshots are not published.
