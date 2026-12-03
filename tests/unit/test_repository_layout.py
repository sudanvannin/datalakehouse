from pathlib import Path

from mobility_data_platform.architecture import DEFAULT_ARCHITECTURE, repository_paths

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_expected_repository_areas_exist() -> None:
    missing_paths = [path for path in repository_paths(REPO_ROOT) if not path.is_dir()]
    assert not missing_paths, f"Missing repository areas: {missing_paths}"


def test_top_level_platform_domains_are_documented() -> None:
    documented_paths = (
        "terraform/README.md",
        "spark/README.md",
        "airflow/README.md",
        "contracts/README.md",
        "quality/README.md",
        "api/README.md",
        "docs/README.md",
    )
    for relative_path in documented_paths:
        assert (REPO_ROOT / relative_path).is_file(), (
            f"Missing documentation anchor: {relative_path}"
        )


def test_repository_contract_tracks_documented_areas() -> None:
    declared_paths = {area.path for area in DEFAULT_ARCHITECTURE.repository_areas}
    assert "src/mobility_data_platform" in declared_paths
    assert "tests/unit" in declared_paths
    assert "tests/integration" in declared_paths
