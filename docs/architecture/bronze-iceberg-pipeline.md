# NYC Taxi Bronze Iceberg Pipeline

## Concept

The Bronze layer is where the platform stops treating source files as opaque blobs and starts turning them into queryable tables.

That does not mean the data is fully business-ready yet. Bronze should still stay close to the source, but it should remove the operational pain of dealing with raw files directly:

- canonical column names
- stable types
- consistent table layout
- auditable load metadata

## Input contract

Feature 4 consumes the RAW ingestion manifest produced by Feature 3.

That is important because the Bronze job should not guess:

- which dataset type it is processing
- where the raw object lives
- which load run produced it

The manifest gives the job a reliable input boundary.

## Iceberg contract

The Bronze table is modeled as an Iceberg table in a Spark catalog intended for AWS Glue.

The key catalog settings follow the Iceberg documentation:

- `spark.sql.catalog.<catalog>` = `org.apache.iceberg.spark.SparkCatalog`
- catalog `type` = `glue`
- `io-impl` = `org.apache.iceberg.aws.s3.S3FileIO`

The table is created with:

- Iceberg format version 2
- schema evolution enabled for Spark appends
- deterministic table location under the warehouse URI

## Schema scope

The first implementation supports:

- `yellow`
- `green`

Those two sources share a sufficiently similar trip model to establish the Bronze pattern without overcomplicating the first Spark feature. `fhv` and `hvfhv` remain future work.

## Partitioning choice

The table is partitioned by:

- `dataset_type`
- `source_year`
- `source_month`

That uses the ingestion contract instead of row-level timestamps, which keeps the first Bronze version simple and operationally predictable.
