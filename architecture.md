# Data Platform Architecture

Data Sources
NYC Taxi Dataset
Weather Dataset
Traffic Dataset

Pipeline Layers

RAW
Raw data in S3.

BRONZE
Normalized ingestion tables in Iceberg.

SILVER
Cleaned and enriched data.

GOLD
Business datasets for analytics and APIs.

Compute
Spark on EMR.

Orchestration
Airflow.

Query
Athena.