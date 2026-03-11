"""RAW-layer ingestion for the NYC Taxi dataset.

Feature 3 keeps the ingestion boundary narrow on purpose:

- derive the official source URL deterministically
- download the file without transforming it
- land it in RAW storage
- emit an ingestion manifest for auditability and replay

Bronze normalization and Iceberg table creation belong in Feature 4.
"""

from __future__ import annotations

import argparse
import json
import shutil
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from enum import StrEnum
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Mapping, Protocol
from urllib.request import urlopen

if TYPE_CHECKING:
    from mypy_boto3_s3.client import S3Client
else:
    S3Client = object


NYC_TAXI_SOURCE_BASE_URL = "https://d37ci6vzurychx.cloudfront.net/trip-data"


class NYCTaxiDatasetType(StrEnum):
    """Dataset domains published by the NYC TLC trip-record feed."""

    YELLOW = "yellow"
    GREEN = "green"
    FHV = "fhv"
    HVFHV = "hvfhv"


@dataclass(frozen=True, slots=True)
class NYCTaxiDataset:
    """Represents one monthly NYC Taxi source file."""

    dataset_type: NYCTaxiDatasetType
    year: int
    month: int

    def __post_init__(self) -> None:
        if self.year < 2009 or self.year > 2100:
            raise ValueError("year must be between 2009 and 2100")
        if self.month < 1 or self.month > 12:
            raise ValueError("month must be between 1 and 12")

    @property
    def source_filename(self) -> str:
        return f"{self.dataset_type.value}_tripdata_{self.year}-{self.month:02d}.parquet"

    @property
    def source_url(self) -> str:
        return f"{NYC_TAXI_SOURCE_BASE_URL}/{self.source_filename}"

    @property
    def raw_object_key(self) -> str:
        return (
            f"nyc_taxi/{self.dataset_type.value}/year={self.year}/month={self.month:02d}/"
            f"{self.source_filename}"
        )

    def manifest_object_key(self, run_id: str) -> str:
        return (
            f"nyc_taxi/{self.dataset_type.value}/year={self.year}/month={self.month:02d}/"
            f"manifests/{run_id}.json"
        )


@dataclass(frozen=True, slots=True)
class DownloadedArtifact:
    """Materialized download metadata for a source file."""

    local_path: Path
    size_bytes: int
    sha256_hex: str


@dataclass(frozen=True, slots=True)
class RawIngestionManifest:
    """Auditable metadata for a RAW ingestion run."""

    dataset_name: str
    dataset_type: str
    source_url: str
    source_filename: str
    file_format: str
    year: int
    month: int
    file_size_bytes: int
    sha256_hex: str
    raw_object_key: str
    raw_uri: str
    manifest_uri: str
    run_id: str
    ingested_at: str

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2, sort_keys=True)

    @classmethod
    def from_json(cls, payload: str) -> "RawIngestionManifest":
        return cls(**json.loads(payload))

    @classmethod
    def from_path(cls, path: Path) -> "RawIngestionManifest":
        return cls.from_json(path.read_text(encoding="utf-8"))


@dataclass(frozen=True, slots=True)
class RawIngestionResult:
    """Return value for a completed RAW ingestion run."""

    local_path: Path
    raw_uri: str
    manifest_uri: str
    manifest: RawIngestionManifest


class ObjectStore(Protocol):
    """Minimal object-store contract used by the ingestion service."""

    def upload_file(
        self,
        source_path: Path,
        object_key: str,
        *,
        content_type: str,
        metadata: Mapping[str, str],
    ) -> str:
        """Upload a file and return the resulting URI."""

    def write_text(self, text: str, object_key: str, *, content_type: str) -> str:
        """Write text content and return the resulting URI."""

    def uri_for_key(self, object_key: str) -> str:
        """Resolve the URI for an object key without writing it."""


class LocalObjectStore:
    """Filesystem-backed object store used for local testing."""

    def __init__(self, base_directory: Path) -> None:
        self.base_directory = base_directory.resolve()

    def upload_file(
        self,
        source_path: Path,
        object_key: str,
        *,
        content_type: str,
        metadata: Mapping[str, str],
    ) -> str:
        del content_type, metadata
        destination = self._resolve_path(object_key)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source_path, destination)
        return destination.as_uri()

    def write_text(self, text: str, object_key: str, *, content_type: str) -> str:
        del content_type
        destination = self._resolve_path(object_key)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(text, encoding="utf-8")
        return self.uri_for_key(object_key)

    def uri_for_key(self, object_key: str) -> str:
        return self._resolve_path(object_key).as_uri()

    def _resolve_path(self, object_key: str) -> Path:
        return self.base_directory.joinpath(*object_key.split("/"))


class S3ObjectStore:
    """S3-backed object store used for RAW landing in AWS."""

    def __init__(self, bucket_name: str, prefix: str = "", client: S3Client | None = None) -> None:
        self.bucket_name = bucket_name
        self.prefix = prefix.strip("/")
        self._client = client

    def upload_file(
        self,
        source_path: Path,
        object_key: str,
        *,
        content_type: str,
        metadata: Mapping[str, str],
    ) -> str:
        extra_args = {"ContentType": content_type, "Metadata": dict(metadata)}
        self.client.upload_file(str(source_path), self.bucket_name, self._full_key(object_key), ExtraArgs=extra_args)
        return self.uri_for_key(object_key)

    def write_text(self, text: str, object_key: str, *, content_type: str) -> str:
        self.client.put_object(
            Bucket=self.bucket_name,
            Key=self._full_key(object_key),
            Body=text.encode("utf-8"),
            ContentType=content_type,
        )
        return self.uri_for_key(object_key)

    def uri_for_key(self, object_key: str) -> str:
        return f"s3://{self.bucket_name}/{self._full_key(object_key)}"

    @property
    def client(self) -> S3Client:
        if self._client is None:
            try:
                import boto3
            except ImportError as error:
                raise RuntimeError(
                    "boto3 is required for S3 ingestion. Install it before using --s3-bucket."
                ) from error
            self._client = boto3.client("s3")
        return self._client

    def _full_key(self, object_key: str) -> str:
        return "/".join(part for part in (self.prefix, object_key) if part)


DownloadFile = Callable[[str, Path], DownloadedArtifact]
Clock = Callable[[], datetime]


def download_http_file(url: str, destination_path: Path) -> DownloadedArtifact:
    """Stream a remote file to disk while computing size and checksum."""

    destination_path.parent.mkdir(parents=True, exist_ok=True)
    hasher = sha256()
    size_bytes = 0

    with urlopen(url, timeout=120) as response, destination_path.open("wb") as target:
        while chunk := response.read(1024 * 1024):
            target.write(chunk)
            hasher.update(chunk)
            size_bytes += len(chunk)

    if size_bytes == 0:
        raise ValueError(f"Downloaded empty file from {url}")

    return DownloadedArtifact(
        local_path=destination_path,
        size_bytes=size_bytes,
        sha256_hex=hasher.hexdigest(),
    )


class NYCTaxiRawIngestionService:
    """Coordinates RAW landing for one NYC Taxi dataset file."""

    def __init__(
        self,
        object_store: ObjectStore,
        *,
        download_file: DownloadFile = download_http_file,
        clock: Clock | None = None,
    ) -> None:
        self.object_store = object_store
        self.download_file = download_file
        self.clock = clock or _utc_now

    def ingest(self, dataset: NYCTaxiDataset, staging_directory: Path) -> RawIngestionResult:
        staged_file_path = staging_directory / dataset.source_filename
        download = self.download_file(dataset.source_url, staged_file_path)

        ingested_at = self.clock().astimezone(UTC)
        run_id = ingested_at.strftime("%Y%m%dT%H%M%SZ")
        raw_uri = self.object_store.upload_file(
            download.local_path,
            dataset.raw_object_key,
            content_type="application/octet-stream",
            metadata={
                "dataset": "nyc_taxi",
                "dataset_type": dataset.dataset_type.value,
                "year": str(dataset.year),
                "month": f"{dataset.month:02d}",
                "source_url": dataset.source_url,
                "sha256": download.sha256_hex,
            },
        )

        manifest_key = dataset.manifest_object_key(run_id)
        manifest_uri = self.object_store.uri_for_key(manifest_key)
        manifest_stub = RawIngestionManifest(
            dataset_name="nyc_taxi",
            dataset_type=dataset.dataset_type.value,
            source_url=dataset.source_url,
            source_filename=dataset.source_filename,
            file_format="parquet",
            year=dataset.year,
            month=dataset.month,
            file_size_bytes=download.size_bytes,
            sha256_hex=download.sha256_hex,
            raw_object_key=dataset.raw_object_key,
            raw_uri=raw_uri,
            manifest_uri=manifest_uri,
            run_id=run_id,
            ingested_at=ingested_at.isoformat(),
        )
        self.object_store.write_text(
            manifest_stub.to_json(),
            manifest_key,
            content_type="application/json",
        )

        return RawIngestionResult(
            local_path=download.local_path,
            raw_uri=raw_uri,
            manifest_uri=manifest_uri,
            manifest=manifest_stub,
        )


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Download an official NYC Taxi file and land it in the RAW layer.",
    )
    parser.add_argument(
        "--dataset-type",
        type=NYCTaxiDatasetType,
        choices=tuple(NYCTaxiDatasetType),
        default=NYCTaxiDatasetType.YELLOW,
        help="NYC Taxi dataset domain to ingest.",
    )
    parser.add_argument("--year", type=int, required=True, help="Dataset year, for example 2024.")
    parser.add_argument("--month", type=int, required=True, help="Dataset month from 1 to 12.")
    parser.add_argument(
        "--staging-dir",
        type=Path,
        default=Path(".artifacts/nyc_taxi"),
        help="Local directory used to stage the downloaded source file.",
    )

    destination_group = parser.add_mutually_exclusive_group(required=True)
    destination_group.add_argument(
        "--local-raw-root",
        type=Path,
        help="Filesystem directory used as a local RAW bucket emulator.",
    )
    destination_group.add_argument(
        "--s3-bucket",
        type=str,
        help="S3 bucket name backing the RAW layer in AWS.",
    )
    parser.add_argument(
        "--s3-prefix",
        type=str,
        default="",
        help="Optional prefix inside the RAW S3 bucket.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_argument_parser()
    args = parser.parse_args(argv)
    dataset = NYCTaxiDataset(args.dataset_type, args.year, args.month)

    if args.local_raw_root is not None:
        object_store: ObjectStore = LocalObjectStore(args.local_raw_root)
    else:
        object_store = S3ObjectStore(bucket_name=args.s3_bucket, prefix=args.s3_prefix)

    result = NYCTaxiRawIngestionService(object_store).ingest(dataset, args.staging_dir)
    print(result.manifest.to_json())
    return 0


def _utc_now() -> datetime:
    return datetime.now(tz=UTC)


if __name__ == "__main__":
    raise SystemExit(main())
