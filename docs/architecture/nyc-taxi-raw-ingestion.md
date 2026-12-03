# NYC Taxi Raw Ingestion

## Concept

Feature 3 implements the first real data movement in the platform: landing a source file into RAW storage without changing its contents.

That separation matters. RAW ingestion should optimize for:

- reproducibility
- auditability
- operational simplicity

It should not mix in business rules, schema cleanup, or enrichment. Those belong in Bronze and Silver.

## Source model

The ingestion code builds the official monthly NYC Taxi parquet URL deterministically from:

- dataset type (`yellow`, `green`, `fhv` or `fhvhv`, the TLC file prefixes)
- year
- month

Example:

- `yellow`
- `2024`
- `01`

becomes:

- `https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet`

## RAW storage model

Each ingested file is stored unchanged under a predictable key:

`nyc_taxi/<dataset_type>/year=<year>/month=<month>/<source_filename>`

That gives a clean partition-like layout for future Bronze jobs while keeping the RAW layer immutable in intent.

## Why emit a manifest

Operationally, just storing the parquet file is not enough. We also need a small audit record that captures:

- where the file came from
- when it was ingested
- checksum
- size
- target object URI

That manifest becomes the bridge to orchestration, observability, and replay.

## Local vs AWS execution

The ingestion service is written against a small object-store contract.

- `LocalObjectStore` supports cheap local testing.
- `S3ObjectStore` supports the real RAW bucket in AWS.

That keeps unit tests fast while preserving the production target.

For local runs from the repository root, expose `src/` on `PYTHONPATH` or install the package in editable mode first.
