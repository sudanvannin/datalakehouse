from mobility_data_platform.architecture import DEFAULT_ARCHITECTURE, DataLayer


def test_default_architecture_matches_platform_blueprint() -> None:
    assert tuple(source.name for source in DEFAULT_ARCHITECTURE.data_sources) == (
        "NYC Taxi Dataset",
        "Weather Dataset",
        "Traffic Dataset",
    )
    assert DEFAULT_ARCHITECTURE.lakehouse_layers == (
        DataLayer.RAW,
        DataLayer.BRONZE,
        DataLayer.SILVER,
        DataLayer.GOLD,
    )
    assert {
        service.capability: service.technology for service in DEFAULT_ARCHITECTURE.services
    } == {
        "storage": "Amazon S3",
        "table_format": "Apache Iceberg",
        "compute": "Apache Spark on EMR",
        "orchestration": "Apache Airflow",
        "query": "Amazon Athena",
    }
