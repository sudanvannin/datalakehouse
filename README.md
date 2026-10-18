# Mobility Data Platform

An AWS lakehouse for urban mobility data (NYC Taxi, weather, traffic), built incrementally with production practices: infrastructure as code, layered storage, tests from day one.

```mermaid
flowchart LR
    src[NYC TLC parquet files] --> ing[Python ingestion]
    ing --> raw[(S3 RAW)]
    raw --> bronze[(BRONZE<br/>Spark + Iceberg)]
    bronze --> silver[(SILVER)]
    silver --> gold[(GOLD)]
    gold --> athena[Athena / Analytics API]
    af[Airflow] -.orchestrates.-> ing
    af -.-> bronze
    tf[Terraform] -.provisions.-> raw
```

## Status

| Stage | Status |
|---|---|
| Repository architecture and layout contracts | Done |
| Terraform baseline for the S3 lakehouse (`terraform/`) | Done |
| NYC Taxi RAW ingestion (`src/mobility_data_platform/ingestion`) | Done |
| Spark Bronze/Silver/Gold, Airflow, data contracts, quality, API | Planned, see [roadmap.md](roadmap.md) |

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
# Linux/macOS
PYTHONPATH=src python -m mobility_data_platform.ingestion.nyc_taxi --dataset-type yellow --year 2024 --month 1 --local-raw-root .local/raw
```

```powershell
# Windows PowerShell
$env:PYTHONPATH="src"
python -m mobility_data_platform.ingestion.nyc_taxi --dataset-type yellow --year 2024 --month 1 --local-raw-root .local/raw
```
