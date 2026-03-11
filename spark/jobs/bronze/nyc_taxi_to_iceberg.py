"""Spark job for NYC Taxi RAW to Bronze Iceberg loading."""

from __future__ import annotations

import argparse
from pathlib import Path

from mobility_data_platform.bronze.nyc_taxi import (
    BronzeLoadPlan,
    BronzeTableSpec,
    IcebergCatalogConfig,
    build_bronze_load_plan,
)
from mobility_data_platform.ingestion.nyc_taxi import RawIngestionManifest


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Normalize a RAW NYC Taxi parquet file into a Bronze Iceberg table.",
    )
    parser.add_argument(
        "--manifest-path",
        required=True,
        help="Local path or S3 URI for the RAW ingestion manifest JSON.",
    )
    parser.add_argument(
        "--catalog-name",
        default="lakehouse",
        help="Spark catalog name used for Iceberg.",
    )
    parser.add_argument(
        "--warehouse-uri",
        required=True,
        help="Iceberg warehouse URI, for example s3://mobility-dev-bronze/warehouse.",
    )
    parser.add_argument(
        "--namespace",
        default="bronze",
        help="Iceberg namespace that stores the Bronze table.",
    )
    parser.add_argument(
        "--table-name",
        default="nyc_taxi_trips",
        help="Target Bronze table name.",
    )
    return parser


def build_spark_session(catalog_config: IcebergCatalogConfig):
    """Build a Spark session with Iceberg extensions configured."""

    try:
        from pyspark.sql import SparkSession
    except ImportError as error:
        raise RuntimeError(
            "pyspark is required to run the Bronze Spark job. Install it or run on EMR."
        ) from error

    builder = SparkSession.builder.appName("nyc-taxi-bronze-iceberg")
    for key, value in catalog_config.spark_conf().items():
        builder = builder.config(key, value)
    return builder.getOrCreate()


def load_manifest(spark, manifest_path: str) -> RawIngestionManifest:
    """Load a RAW ingestion manifest from local disk or S3."""

    if manifest_path.startswith("s3://"):
        manifest_text = "".join(row.value for row in spark.read.text(manifest_path).collect())
        return RawIngestionManifest.from_json(manifest_text)
    return RawIngestionManifest.from_path(Path(manifest_path))


def normalize_to_bronze(source_df, load_plan: BronzeLoadPlan):
    """Project the source dataframe into the canonical Bronze schema."""

    from pyspark.sql import functions as F

    projection_columns = []
    for projection in load_plan.projections:
        if projection.source_column is None:
            column_expr = F.lit(None).cast(projection.spark_type)
        else:
            column_expr = F.col(projection.source_column).cast(projection.spark_type)
        projection_columns.append(column_expr.alias(projection.target_name))

    return source_df.select(
        *projection_columns,
        F.lit(load_plan.dataset_type.value).alias("dataset_type"),
        F.lit(load_plan.manifest.year).cast("int").alias("source_year"),
        F.lit(load_plan.manifest.month).cast("int").alias("source_month"),
        F.to_timestamp(F.lit(load_plan.manifest.ingested_at)).alias("raw_ingested_at"),
        F.lit(load_plan.manifest.source_url).alias("raw_source_url"),
        F.lit(load_plan.manifest.raw_object_key).alias("raw_object_key"),
        F.lit(load_plan.manifest.run_id).alias("raw_run_id"),
        F.current_timestamp().alias("bronze_loaded_at"),
    )


def write_to_iceberg(spark, normalized_df, table_spec: BronzeTableSpec) -> None:
    """Create or append the Bronze Iceberg table."""

    spark.sql(
        f"CREATE NAMESPACE IF NOT EXISTS "
        f"{table_spec.catalog.catalog_name}.{table_spec.namespace}"
    )

    if spark.catalog.tableExists(table_spec.qualified_table_name):
        normalized_df.writeTo(table_spec.qualified_table_name).option(
            "mergeSchema",
            "true",
        ).append()
        return

    writer = normalized_df.writeTo(table_spec.qualified_table_name)
    for partition_column in table_spec.partition_columns:
        writer = writer.partitionedBy(partition_column)
    for property_key, property_value in table_spec.table_properties.items():
        writer = writer.tableProperty(property_key, property_value)
    writer.tableProperty("location", table_spec.table_location).create()


def main(argv: list[str] | None = None) -> int:
    parser = build_argument_parser()
    args = parser.parse_args(argv)
    catalog_config = IcebergCatalogConfig(
        catalog_name=args.catalog_name,
        warehouse_uri=args.warehouse_uri,
    )
    spark = build_spark_session(catalog_config)
    manifest = load_manifest(spark, args.manifest_path)
    source_df = spark.read.parquet(manifest.raw_uri)
    load_plan = build_bronze_load_plan(
        manifest,
        available_columns=set(source_df.columns),
        catalog_name=args.catalog_name,
        warehouse_uri=args.warehouse_uri,
        namespace=args.namespace,
        table_name=args.table_name,
    )
    normalized_df = normalize_to_bronze(source_df, load_plan)
    write_to_iceberg(spark, normalized_df, load_plan.table_spec)
    print(load_plan.to_json())
    spark.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
