# Repository Layout

## Concept

A production data platform usually mixes several execution models:

- infrastructure provisioning
- distributed data processing
- workflow orchestration
- data quality validation
- serving interfaces

Keeping those concerns in a single folder quickly creates coupling and makes ownership unclear. The foundation for this repository separates each concern into a dedicated top-level area while centralizing shared contracts in `src/mobility_data_platform`.

## Why `src/` exists in a data platform repo

Even when most of the heavy work lives in Spark or Airflow, teams still need shared Python code for:

- canonical layer names
- dataset metadata
- configuration contracts
- common validation utilities

Starting that package now avoids hard-coded strings spreading through later features.

## Guiding rule

When a new feature is added, place code in the directory that matches its runtime boundary. If code is reused across boundaries, move the reusable contract or helper into `src/`.
