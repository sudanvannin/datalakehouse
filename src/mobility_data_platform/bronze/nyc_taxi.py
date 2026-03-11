"""Bronze-layer planning for NYC Taxi Spark pipelines.

This module isolates the contract and planning logic from the Spark runtime so
we can validate the pipeline behavior locally without requiring pyspark.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from mobility_data_platform.ingestion.nyc_taxi import NYCTaxiDatasetType, RawIngestionManifest


ICEBERG_SPARK_CATALOG_CLASS = "org.apache.iceberg.spark.SparkCatalog"
ICEBERG_SPARK_EXTENSIONS = "org.apache.iceberg.spark.extensions.IcebergSparkSessionExtensions"
ICEBERG_S3_IO_IMPL = "org.apache.iceberg.aws.s3.S3FileIO"


@dataclass(frozen=True, slots=True)
class IcebergCatalogConfig:
    """Spark catalog configuration for an Iceberg-backed Bronze table."""

    catalog_name: str
    warehouse_uri: str
    catalog_type: str = "glue"
    io_impl: str = ICEBERG_S3_IO_IMPL

    def spark_conf(self) -> dict[str, str]:
        return {
            "spark.sql.extensions": ICEBERG_SPARK_EXTENSIONS,
            "spark.sql.defaultCatalog": self.catalog_name,
            f"spark.sql.catalog.{self.catalog_name}": ICEBERG_SPARK_CATALOG_CLASS,
            f"spark.sql.catalog.{self.catalog_name}.type": self.catalog_type,
            f"spark.sql.catalog.{self.catalog_name}.warehouse": self.warehouse_uri,
            f"spark.sql.catalog.{self.catalog_name}.io-impl": self.io_impl,
        }


@dataclass(frozen=True, slots=True)
class BronzeField:
    """Canonical Bronze field definition for a supported source dataset."""

    target_name: str
    spark_type: str
    source_aliases: tuple[str, ...]
    required: bool = False


@dataclass(frozen=True, slots=True)
class BronzeProjection:
    """Resolved source-to-target projection for one Bronze field."""

    target_name: str
    spark_type: str
    source_column: str | None
    required: bool


@dataclass(frozen=True, slots=True)
class BronzeTableSpec:
    """Iceberg table contract for the Bronze NYC Taxi dataset."""

    catalog: IcebergCatalogConfig
    namespace: str = "bronze"
    table_name: str = "nyc_taxi_trips"
    partition_columns: tuple[str, ...] = ("dataset_type", "source_year", "source_month")
    table_properties: dict[str, str] = field(
        default_factory=lambda: {
            "format-version": "2",
            "write.spark.accept-any-schema": "true",
        }
    )

    @property
    def qualified_table_name(self) -> str:
        return f"{self.catalog.catalog_name}.{self.namespace}.{self.table_name}"

    @property
    def table_location(self) -> str:
        warehouse = self.catalog.warehouse_uri.rstrip("/")
        return f"{warehouse}/{self.namespace}/{self.table_name}"


@dataclass(frozen=True, slots=True)
class BronzeLoadPlan:
    """Manifest-driven plan for a Bronze load."""

    manifest: RawIngestionManifest
    dataset_type: NYCTaxiDatasetType
    table_spec: BronzeTableSpec
    projections: tuple[BronzeProjection, ...]

    def to_json(self) -> str:
        payload = {
            "dataset_type": self.dataset_type.value,
            "source_url": self.manifest.source_url,
            "raw_uri": self.manifest.raw_uri,
            "qualified_table_name": self.table_spec.qualified_table_name,
            "table_location": self.table_spec.table_location,
            "partition_columns": list(self.table_spec.partition_columns),
            "projection_columns": [
                {
                    "target_name": projection.target_name,
                    "spark_type": projection.spark_type,
                    "source_column": projection.source_column,
                    "required": projection.required,
                }
                for projection in self.projections
            ],
        }
        return json.dumps(payload, indent=2, sort_keys=True)


YELLOW_AND_GREEN_BRONZE_FIELDS = (
    BronzeField("vendor_id", "int", ("VendorID",), required=True),
    BronzeField(
        "pickup_datetime",
        "timestamp",
        ("tpep_pickup_datetime", "lpep_pickup_datetime"),
        required=True,
    ),
    BronzeField(
        "dropoff_datetime",
        "timestamp",
        ("tpep_dropoff_datetime", "lpep_dropoff_datetime"),
        required=True,
    ),
    BronzeField("store_and_fwd_flag", "string", ("store_and_fwd_flag",)),
    BronzeField("rate_code_id", "int", ("RatecodeID",)),
    BronzeField("pickup_location_id", "int", ("PULocationID",), required=True),
    BronzeField("dropoff_location_id", "int", ("DOLocationID",), required=True),
    BronzeField("passenger_count", "double", ("passenger_count",)),
    BronzeField("trip_distance", "double", ("trip_distance",)),
    BronzeField("payment_type", "int", ("payment_type",)),
    BronzeField("fare_amount", "double", ("fare_amount",)),
    BronzeField("extra_amount", "double", ("extra",)),
    BronzeField("mta_tax_amount", "double", ("mta_tax",)),
    BronzeField("tip_amount", "double", ("tip_amount",)),
    BronzeField("tolls_amount", "double", ("tolls_amount",)),
    BronzeField("improvement_surcharge_amount", "double", ("improvement_surcharge",)),
    BronzeField("total_amount", "double", ("total_amount",)),
    BronzeField("congestion_surcharge_amount", "double", ("congestion_surcharge",)),
    BronzeField("airport_fee_amount", "double", ("airport_fee",)),
)


SUPPORTED_BRONZE_DATASETS: dict[NYCTaxiDatasetType, tuple[BronzeField, ...]] = {
    NYCTaxiDatasetType.YELLOW: YELLOW_AND_GREEN_BRONZE_FIELDS,
    NYCTaxiDatasetType.GREEN: YELLOW_AND_GREEN_BRONZE_FIELDS,
}


def load_raw_manifest(manifest_path: Path) -> RawIngestionManifest:
    """Read a RAW ingestion manifest from disk."""

    return RawIngestionManifest.from_path(manifest_path)


def resolve_source_column(source_aliases: tuple[str, ...], available_columns: set[str]) -> str | None:
    """Pick the first alias that exists in the input dataframe schema."""

    for alias in source_aliases:
        if alias in available_columns:
            return alias
    return None


def build_bronze_projections(
    dataset_type: NYCTaxiDatasetType,
    available_columns: set[str],
) -> tuple[BronzeProjection, ...]:
    """Resolve the canonical Bronze projection for a supported dataset type."""

    try:
        field_specs = SUPPORTED_BRONZE_DATASETS[dataset_type]
    except KeyError as error:
        raise NotImplementedError(
            f"Bronze normalization is not implemented yet for dataset type {dataset_type.value!r}"
        ) from error

    projections: list[BronzeProjection] = []
    for field_spec in field_specs:
        source_column = resolve_source_column(field_spec.source_aliases, available_columns)
        if field_spec.required and source_column is None:
            raise KeyError(
                f"Required source column missing for {field_spec.target_name}: "
                f"expected one of {field_spec.source_aliases}"
            )
        projections.append(
            BronzeProjection(
                target_name=field_spec.target_name,
                spark_type=field_spec.spark_type,
                source_column=source_column,
                required=field_spec.required,
            )
        )

    return tuple(projections)


def build_bronze_load_plan(
    manifest: RawIngestionManifest,
    *,
    available_columns: set[str],
    catalog_name: str,
    warehouse_uri: str,
    namespace: str = "bronze",
    table_name: str = "nyc_taxi_trips",
) -> BronzeLoadPlan:
    """Create a manifest-driven Bronze load plan."""

    dataset_type = NYCTaxiDatasetType(manifest.dataset_type)
    table_spec = BronzeTableSpec(
        catalog=IcebergCatalogConfig(catalog_name=catalog_name, warehouse_uri=warehouse_uri),
        namespace=namespace,
        table_name=table_name,
    )
    return BronzeLoadPlan(
        manifest=manifest,
        dataset_type=dataset_type,
        table_spec=table_spec,
        projections=build_bronze_projections(dataset_type, available_columns),
    )
