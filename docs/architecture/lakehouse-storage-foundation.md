# Lakehouse Storage Foundation

## Concept

Feature 2 focuses on the first infrastructure boundary that almost every data platform needs: durable object storage for raw and transformed datasets.

In a lakehouse architecture, storage layout is not a cosmetic choice. It affects:

- how access is granted
- how retention policies evolve
- how teams reason about the maturity of a dataset
- how Spark and query engines discover data

## Why use one bucket per layer

This project starts with separate S3 buckets for:

- `raw`
- `bronze`
- `silver`
- `gold`

That is slightly more explicit than a single bucket with prefixes, but it gives cleaner security and lifecycle boundaries for a production-style project:

- RAW often has stricter retention and restricted write access.
- BRONZE is append-heavy and ingestion-oriented.
- SILVER and GOLD are curated and more likely to be shared with analytics consumers.

The tradeoff is a few more resources to manage, which Terraform handles cleanly through a reusable module.

## What the module enforces

The `lakehouse_storage` module bakes in baseline controls that should not depend on an engineer remembering them in each environment:

- server-side encryption
- versioning
- public access block
- bucket ownership enforcement
- TLS-only bucket policy
- lifecycle rules for incomplete uploads and noncurrent object versions

## Environment pattern

The environment entrypoint under `terraform/environments/dev/` keeps only deployment-specific inputs:

- AWS region
- globally unique bucket naming prefix
- tags
- optional KMS key

That split keeps reusable logic in the module while leaving room for `staging/` and `prod/` to reuse the same storage design later.
