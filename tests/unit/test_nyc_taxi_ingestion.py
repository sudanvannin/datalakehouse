import json
from datetime import UTC, datetime
from pathlib import Path

from mobility_data_platform.ingestion.nyc_taxi import (
    DownloadedArtifact,
    LocalObjectStore,
    NYCTaxiDataset,
    NYCTaxiDatasetType,
    NYCTaxiRawIngestionService,
    S3ObjectStore,
)

RUNTIME_ROOT = Path("tests/runtime")
LOCAL_RAW_ROOT = RUNTIME_ROOT / "local_raw"
LOCAL_STAGING_ROOT = RUNTIME_ROOT / "local_staging"
S3_STAGING_ROOT = RUNTIME_ROOT / "s3_staging"


class FakeS3Client:
    def __init__(self) -> None:
        self.uploads: list[dict[str, object]] = []
        self.puts: list[dict[str, object]] = []

    def upload_file(
        self, filename: str, bucket: str, key: str, ExtraArgs: dict[str, object]
    ) -> None:
        self.uploads.append(
            {
                "filename": filename,
                "bucket": bucket,
                "key": key,
                "extra_args": ExtraArgs,
            }
        )

    def put_object(self, **kwargs: object) -> None:
        self.puts.append(kwargs)


def fake_download_factory(file_bytes: bytes):
    def fake_download(url: str, destination_path: Path) -> DownloadedArtifact:
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        destination_path.write_bytes(file_bytes)
        return DownloadedArtifact(
            local_path=destination_path,
            size_bytes=len(file_bytes),
            sha256_hex="abc123sha256",
        )

    return fake_download


def fixed_clock() -> datetime:
    return datetime(2026, 3, 11, 22, 15, 0, tzinfo=UTC)


def test_dataset_builds_official_source_url_and_raw_key() -> None:
    dataset = NYCTaxiDataset(NYCTaxiDatasetType.YELLOW, 2024, 1)

    assert (
        dataset.source_url
        == "https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2024-01.parquet"
    )
    assert dataset.raw_object_key == (
        "nyc_taxi/yellow/year=2024/month=01/yellow_tripdata_2024-01.parquet"
    )
    assert dataset.manifest_object_key("20260311T221500Z") == (
        "nyc_taxi/yellow/year=2024/month=01/manifests/20260311T221500Z.json"
    )


def test_local_object_store_ingestion_writes_raw_file_and_manifest() -> None:
    dataset = NYCTaxiDataset(NYCTaxiDatasetType.GREEN, 2024, 2)
    service = NYCTaxiRawIngestionService(
        LocalObjectStore(LOCAL_RAW_ROOT),
        download_file=fake_download_factory(b"sample parquet bytes"),
        clock=fixed_clock,
    )

    result = service.ingest(dataset, LOCAL_STAGING_ROOT)

    expected_raw_path = (
        LOCAL_RAW_ROOT
        / "nyc_taxi"
        / "green"
        / "year=2024"
        / "month=02"
        / ("green_tripdata_2024-02.parquet")
    )
    expected_manifest_path = (
        LOCAL_RAW_ROOT
        / "nyc_taxi"
        / "green"
        / "year=2024"
        / "month=02"
        / "manifests"
        / "20260311T221500Z.json"
    )

    assert expected_raw_path.read_bytes() == b"sample parquet bytes"
    manifest_payload = json.loads(expected_manifest_path.read_text(encoding="utf-8"))
    assert manifest_payload["dataset_name"] == "nyc_taxi"
    assert manifest_payload["dataset_type"] == "green"
    assert manifest_payload["file_size_bytes"] == len(b"sample parquet bytes")
    assert manifest_payload["sha256_hex"] == "abc123sha256"
    assert manifest_payload["raw_object_key"] == dataset.raw_object_key
    assert manifest_payload["manifest_uri"] == expected_manifest_path.resolve().as_uri()
    assert result.raw_uri == expected_raw_path.resolve().as_uri()
    assert result.manifest_uri == expected_manifest_path.resolve().as_uri()


def test_s3_object_store_ingestion_uses_expected_bucket_keys_and_metadata() -> None:
    dataset = NYCTaxiDataset(NYCTaxiDatasetType.FHVHV, 2024, 3)
    fake_client = FakeS3Client()
    object_store = S3ObjectStore(
        bucket_name="mobility-dev-raw",
        prefix="landing",
        client=fake_client,
    )
    service = NYCTaxiRawIngestionService(
        object_store,
        download_file=fake_download_factory(b"raw content"),
        clock=fixed_clock,
    )

    result = service.ingest(dataset, S3_STAGING_ROOT)

    assert result.raw_uri == (
        "s3://mobility-dev-raw/landing/nyc_taxi/fhvhv/year=2024/month=03/"
        "fhvhv_tripdata_2024-03.parquet"
    )
    assert fake_client.uploads[0]["bucket"] == "mobility-dev-raw"
    assert fake_client.uploads[0]["key"] == (
        "landing/nyc_taxi/fhvhv/year=2024/month=03/fhvhv_tripdata_2024-03.parquet"
    )
    assert fake_client.uploads[0]["extra_args"] == {
        "ContentType": "application/octet-stream",
        "Metadata": {
            "dataset": "nyc_taxi",
            "dataset_type": "fhvhv",
            "year": "2024",
            "month": "03",
            "source_url": dataset.source_url,
            "sha256": "abc123sha256",
        },
    }
    assert fake_client.puts[-1]["Key"] == (
        "landing/nyc_taxi/fhvhv/year=2024/month=03/manifests/20260311T221500Z.json"
    )


def test_dataset_rejects_invalid_calendar_values() -> None:
    try:
        NYCTaxiDataset(NYCTaxiDatasetType.FHV, 2024, 13)
    except ValueError as error:
        assert "month must be between 1 and 12" in str(error)
    else:
        raise AssertionError("Expected an invalid month to raise ValueError")
