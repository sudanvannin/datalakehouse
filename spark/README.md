# Spark

Spark code is organized by transformation responsibility.

- `jobs/bronze/` for normalized ingestion.
- `jobs/silver/` for cleaned and enriched datasets.
- `jobs/gold/` for business-ready tables.
- `common/` for shared Spark helpers.

Feature 4 adds the first Spark job contract: NYC Taxi RAW to Bronze with Iceberg table planning.
