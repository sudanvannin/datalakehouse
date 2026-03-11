from pathlib import Path

from mobility_data_platform.bronze.nyc_taxi import (
    ICEBERG_S3_IO_IMPL,
    ICEBERG_SPARK_CATALOG_CLASS,
    ICEBERG_SPARK_EXTENSIONS,
    IcebergCatalogConfig,
    build_bronze_load_plan,
    build_bronze_projections,
    load_raw_manifest,
)
from mobility_data_platform.ingestion.nyc_taxi import NYCTaxiDatasetType, RawIngestionManifest

BRONZE_RUNTIME_ROOT = Path("tests/runtime/bronze")


def sample_manifest() -> RawIngestionManifest:
    return RawIngestionManifest(
        dataset_name="nyc_taxi",
        dataset_type="yellow",
        source_url="https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet",
        source_filename="yellow_tripdata_2024-01.parquet",
        file_format="parquet",
        year=2024,
        month=1,
        file_size_bytes=1024,
        sha256_hex="abc123",
        raw_object_key="nyc_taxi/yellow/year=2024/month=01/yellow_tripdata_2024-01.parquet",
        raw_uri="s3://mobility-dev-raw/nyc_taxi/yellow/year=2024/month=01/yellow_tripdata_2024-01.parquet",
        manifest_uri="s3://mobility-dev-raw/nyc_taxi/yellow/year=2024/month=01/manifests/20260311T221500Z.json",
        run_id="20260311T221500Z",
        ingested_at="2026-03-11T22:15:00+00:00",
    )


def test_iceberg_catalog_config_matches_glue_catalog_convention() -> None:
    config = IcebergCatalogConfig(catalog_name="lakehouse", warehouse_uri="s3://mobility-dev-bronze/warehouse")

    assert config.spark_conf() == {
        "spark.sql.extensions": ICEBERG_SPARK_EXTENSIONS,
        "spark.sql.defaultCatalog": "lakehouse",
        "spark.sql.catalog.lakehouse": ICEBERG_SPARK_CATALOG_CLASS,
        "spark.sql.catalog.lakehouse.type": "glue",
        "spark.sql.catalog.lakehouse.warehouse": "s3://mobility-dev-bronze/warehouse",
        "spark.sql.catalog.lakehouse.io-impl": ICEBERG_S3_IO_IMPL,
    }


def test_bronze_projections_map_yellow_columns_to_canonical_fields() -> None:
    projections = build_bronze_projections(
        NYCTaxiDatasetType.YELLOW,
        available_columns={
            "VendorID",
            "tpep_pickup_datetime",
            "tpep_dropoff_datetime",
            "PULocationID",
            "DOLocationID",
            "fare_amount",
        },
    )

    projection_by_name = {projection.target_name: projection for projection in projections}
    assert projection_by_name["pickup_datetime"].source_column == "tpep_pickup_datetime"
    assert projection_by_name["dropoff_datetime"].source_column == "tpep_dropoff_datetime"
    assert projection_by_name["fare_amount"].source_column == "fare_amount"
    assert projection_by_name["airport_fee_amount"].source_column is None


def test_bronze_projections_map_green_columns_using_green_aliases() -> None:
    projections = build_bronze_projections(
        NYCTaxiDatasetType.GREEN,
        available_columns={
            "VendorID",
            "lpep_pickup_datetime",
            "lpep_dropoff_datetime",
            "PULocationID",
            "DOLocationID",
        },
    )

    projection_by_name = {projection.target_name: projection for projection in projections}
    assert projection_by_name["pickup_datetime"].source_column == "lpep_pickup_datetime"
    assert projection_by_name["dropoff_datetime"].source_column == "lpep_dropoff_datetime"


def test_bronze_projections_fail_when_required_columns_are_missing() -> None:
    try:
        build_bronze_projections(
            NYCTaxiDatasetType.YELLOW,
            available_columns={"VendorID", "tpep_pickup_datetime"},
        )
    except KeyError as error:
        assert "Required source column missing" in str(error)
    else:
        raise AssertionError("Expected missing required columns to raise KeyError")


def test_build_bronze_load_plan_uses_manifest_and_iceberg_defaults() -> None:
    plan = build_bronze_load_plan(
        sample_manifest(),
        available_columns={
            "VendorID",
            "tpep_pickup_datetime",
            "tpep_dropoff_datetime",
            "PULocationID",
            "DOLocationID",
        },
        catalog_name="lakehouse",
        warehouse_uri="s3://mobility-dev-bronze/warehouse/",
    )

    assert plan.table_spec.qualified_table_name == "lakehouse.bronze.nyc_taxi_trips"
    assert plan.table_spec.table_location == "s3://mobility-dev-bronze/warehouse/bronze/nyc_taxi_trips"
    assert plan.table_spec.partition_columns == ("dataset_type", "source_year", "source_month")
    assert plan.dataset_type is NYCTaxiDatasetType.YELLOW


def test_raw_manifest_can_round_trip_from_file() -> None:
    manifest_path = BRONZE_RUNTIME_ROOT / "manifest.json"
    payload = sample_manifest().to_json()
    manifest_path.write_text(payload, encoding="utf-8")

    loaded_manifest = load_raw_manifest(manifest_path)

    assert loaded_manifest == sample_manifest()
