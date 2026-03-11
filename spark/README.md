# Spark

Spark code is organized by transformation responsibility.

- `jobs/bronze/` for normalized ingestion.
- `jobs/silver/` for cleaned and enriched datasets.
- `jobs/gold/` for business-ready tables.
- `common/` for shared Spark helpers.
