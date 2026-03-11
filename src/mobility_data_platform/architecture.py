"""Canonical architecture metadata for the platform foundation.

Feature 1 is intentionally small: it gives the repository an explicit contract
for data layers, source systems, core services, and expected repository areas.
Later Terraform, Spark, Airflow, and API code can import these definitions
instead of duplicating platform vocabulary in several places.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class DataLayer(StrEnum):
    """Logical zones in the lakehouse."""

    RAW = "raw"
    BRONZE = "bronze"
    SILVER = "silver"
    GOLD = "gold"


@dataclass(frozen=True, slots=True)
class DataSource:
    """External system or dataset that feeds the platform."""

    name: str
    purpose: str


@dataclass(frozen=True, slots=True)
class PlatformService:
    """Technology choice for a platform capability."""

    capability: str
    technology: str


@dataclass(frozen=True, slots=True)
class RepositoryArea:
    """Repository directory reserved for a platform concern."""

    path: str
    purpose: str


@dataclass(frozen=True, slots=True)
class PlatformArchitecture:
    """Typed representation of the current platform design."""

    data_sources: tuple[DataSource, ...]
    lakehouse_layers: tuple[DataLayer, ...]
    services: tuple[PlatformService, ...]
    repository_areas: tuple[RepositoryArea, ...]


DEFAULT_ARCHITECTURE = PlatformArchitecture(
    data_sources=(
        DataSource(
            name="NYC Taxi Dataset",
            purpose="Primary mobility demand and trip behavior source.",
        ),
        DataSource(
            name="Weather Dataset",
            purpose="Context for weather-driven demand and route behavior.",
        ),
        DataSource(
            name="Traffic Dataset",
            purpose="Network conditions used for route and congestion analysis.",
        ),
    ),
    lakehouse_layers=(
        DataLayer.RAW,
        DataLayer.BRONZE,
        DataLayer.SILVER,
        DataLayer.GOLD,
    ),
    services=(
        PlatformService(capability="storage", technology="Amazon S3"),
        PlatformService(capability="table_format", technology="Apache Iceberg"),
        PlatformService(capability="compute", technology="Apache Spark on EMR"),
        PlatformService(capability="orchestration", technology="Apache Airflow"),
        PlatformService(capability="query", technology="Amazon Athena"),
    ),
    repository_areas=(
        RepositoryArea(
            path="terraform",
            purpose="Infrastructure as code for cloud resources and security.",
        ),
        RepositoryArea(
            path="terraform/modules",
            purpose="Reusable Terraform modules shared across environments.",
        ),
        RepositoryArea(
            path="terraform/modules/lakehouse_storage",
            purpose="Reusable S3 lakehouse storage module.",
        ),
        RepositoryArea(
            path="terraform/environments",
            purpose="Environment-specific Terraform entrypoints.",
        ),
        RepositoryArea(
            path="terraform/environments/dev",
            purpose="Development environment Terraform entrypoint.",
        ),
        RepositoryArea(
            path="spark",
            purpose="Spark jobs, shared transformations, and batch utilities.",
        ),
        RepositoryArea(
            path="spark/jobs/bronze",
            purpose="Bronze ingestion and normalization jobs.",
        ),
        RepositoryArea(
            path="spark/jobs/silver",
            purpose="Silver cleaning and enrichment jobs.",
        ),
        RepositoryArea(
            path="spark/jobs/gold",
            purpose="Gold analytics and product-serving jobs.",
        ),
        RepositoryArea(
            path="spark/common",
            purpose="Shared Spark helpers and domain abstractions.",
        ),
        RepositoryArea(
            path="airflow",
            purpose="Workflow orchestration code and Airflow deployment assets.",
        ),
        RepositoryArea(
            path="airflow/dags",
            purpose="Pipeline DAG definitions.",
        ),
        RepositoryArea(
            path="airflow/plugins",
            purpose="Custom Airflow operators, hooks, and sensors.",
        ),
        RepositoryArea(
            path="contracts",
            purpose="Dataset contracts, schemas, and data interface definitions.",
        ),
        RepositoryArea(
            path="contracts/schemas",
            purpose="Structured schema specifications for platform datasets.",
        ),
        RepositoryArea(
            path="quality",
            purpose="Data quality checks and validation assets.",
        ),
        RepositoryArea(
            path="quality/great_expectations",
            purpose="Great Expectations suites and supporting assets.",
        ),
        RepositoryArea(
            path="api",
            purpose="Analytics-facing application code and service entrypoints.",
        ),
        RepositoryArea(
            path="api/app",
            purpose="Application package reserved for the future API surface.",
        ),
        RepositoryArea(
            path="docs",
            purpose="Architecture explanations, ADRs, and operational runbooks.",
        ),
        RepositoryArea(
            path="docs/architecture",
            purpose="Deeper documentation for platform design decisions.",
        ),
        RepositoryArea(
            path="docs/runbooks",
            purpose="Operational procedures for maintaining the platform.",
        ),
        RepositoryArea(
            path="src/mobility_data_platform",
            purpose="Shared Python contracts and reusable platform metadata.",
        ),
        RepositoryArea(
            path="src/mobility_data_platform/ingestion",
            purpose="Reusable raw ingestion code for external datasets.",
        ),
        RepositoryArea(
            path="src/mobility_data_platform/bronze",
            purpose="Reusable Bronze-layer planning code for Spark pipelines.",
        ),
        RepositoryArea(
            path="tests",
            purpose="Automated validation across unit and integration boundaries.",
        ),
        RepositoryArea(
            path="tests/unit",
            purpose="Fast unit tests for shared code and repository contracts.",
        ),
        RepositoryArea(
            path="tests/integration",
            purpose="Longer-running integration tests across platform components.",
        ),
    ),
)


def repository_paths(root: Path) -> tuple[Path, ...]:
    """Resolve all expected repository areas from a repository root."""

    return tuple(root / area.path for area in DEFAULT_ARCHITECTURE.repository_areas)
