"""Unit test of the Spark transformation, using a tiny local Spark session (no database needed)."""

import pytest

# Skipped on machines without PySpark (for example your laptop); CI installs it and runs the test.
pytest.importorskip("pyspark")

from pyspark.sql import SparkSession  # noqa: E402
from skill_demand import compute_skill_demand  # noqa: E402


@pytest.fixture(scope="session")
def spark():
    session = (
        SparkSession.builder.master("local[1]")
        .appName("tests")
        .config("spark.sql.shuffle.partitions", "1")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    yield session
    session.stop()


def test_skill_demand_counts_ranks_and_shares(spark):
    offers = spark.createDataFrame(
        [
            (1, "Data", ["python", "sql"]),
            (2, "Data", ["python", "python"]),  # duplicate skill inside one offer
            (3, "Data", ["python", "docker"]),
            (4, "GenAI", ["spark"]),
        ],
        ["offer_id", "domain", "tech_stack"],
    )

    rows = compute_skill_demand(offers).collect()
    result = {
        (r.domain, r.skill): (r.offers_count, r.share_of_domain_offers, r.rank_in_domain)
        for r in rows
    }

    assert result == {
        ("Data", "python"): (3, 1.0, 1),
        ("Data", "docker"): (1, 0.33, 2),
        ("Data", "sql"): (1, 0.33, 3),
        ("GenAI", "spark"): (1, 1.0, 1),
    }
