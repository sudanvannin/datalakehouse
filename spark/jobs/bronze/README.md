# Bronze Jobs

Bronze jobs convert raw source files into normalized Iceberg-backed ingestion tables.

Current scope:

- `nyc_taxi_to_iceberg.py` reads a RAW NYC Taxi ingestion manifest.
- the job standardizes supported source schemas into a canonical Bronze trip model.
- the target table is an Iceberg table intended for a Glue catalog on AWS.
