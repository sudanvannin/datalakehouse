# Mobility Data Platform

This repository starts with the platform foundation and now includes:

- Feature 2: the Terraform baseline for an S3-backed lakehouse.
- Feature 3: a raw ingestion component for NYC Taxi source files.
- Feature 4: a Spark Bronze pipeline contract for Iceberg-backed NYC Taxi trips.

## Why this structure exists

The platform separates concerns by execution domain:

- `terraform/` provisions cloud infrastructure.
- `spark/` owns batch transformations across RAW, BRONZE, SILVER, and GOLD.
- `airflow/` orchestrates ingestion and transformation workflows.
- `contracts/` stores dataset and schema expectations.
- `quality/` contains data quality rules and Great Expectations assets.
- `api/` is reserved for analytics-facing services.
- `src/` holds shared Python code that multiple platform components can reuse.
- `tests/` validates repository contracts and future implementations.
- `docs/` explains architecture, decisions, and runbooks.

This keeps infrastructure, pipelines, orchestration, and product code decoupled while still sharing a single repository.

## Platform summary

- Data sources: NYC Taxi, weather, and traffic datasets.
- Storage pattern: S3-backed lakehouse with RAW, BRONZE, SILVER, and GOLD layers.
- Compute: Apache Spark on EMR.
- Orchestration: Apache Airflow.
- Query engine: Amazon Athena.

## Repository layout

```text
.
|-- api/
|-- airflow/
|-- contracts/
|-- docs/
|-- quality/
|-- spark/
|-- src/
|-- terraform/
`-- tests/
```

## Local validation

```bash
terraform fmt -check -recursive terraform
python -m pytest
```

## NYC Taxi Raw Ingestion

The first ingestion feature lands official NYC Taxi parquet files into the RAW layer without transforming them.

Local test run:

```bash
$env:PYTHONPATH="src"
python -m mobility_data_platform.ingestion.nyc_taxi --dataset-type yellow --year 2024 --month 1 --local-raw-root .local/raw
```

## NYC Taxi Bronze Pipeline

The Bronze pipeline reads a RAW ingestion manifest, standardizes the supported taxi datasets into a canonical trip schema, and writes an Iceberg table.

Local contract checks:

```bash
$env:PYTHONPATH="src"
python -m pytest tests/unit/test_nyc_taxi_bronze.py
```
