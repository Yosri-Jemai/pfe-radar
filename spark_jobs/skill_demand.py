"""PFE Radar - Spark job: how many offers ask for each skill, per domain.
Reads analytics_marts.dim_offers, writes analytics_spark.skill_demand."""

import os

import psycopg2
from pyspark.sql import DataFrame, SparkSession, Window
from pyspark.sql import functions as F
from sqlalchemy.engine import make_url

SOURCE_TABLE = "analytics_marts.dim_offers"
TARGET_SCHEMA = "analytics_spark"
TARGET_TABLE = f"{TARGET_SCHEMA}.skill_demand"


def compute_skill_demand(offers: DataFrame) -> DataFrame:
    """Pure transformation: offers (offer_id, domain, tech_stack) -> demand per domain and skill."""
    skills = offers.select("offer_id", "domain", F.explode("tech_stack").alias("skill"))
    demand = skills.groupBy("domain", "skill").agg(
        F.countDistinct("offer_id").alias("offers_count")
    )
    domain_totals = offers.groupBy("domain").agg(F.count("*").alias("domain_offers"))
    ranking = Window.partitionBy("domain").orderBy(F.desc("offers_count"), "skill")
    return (
        demand.join(domain_totals, "domain")
        .withColumn(
            "share_of_domain_offers",
            F.round(F.col("offers_count") / F.col("domain_offers"), 2),
        )
        .withColumn("rank_in_domain", F.row_number().over(ranking))
        .orderBy("domain", "rank_in_domain")
    )


def main():
    url = make_url(os.environ["WAREHOUSE_URL"])
    jdbc_jar = os.environ.get("JDBC_JAR", "/usr/share/java/postgresql.jar")
    jdbc_url = f"jdbc:postgresql://{url.host}:{url.port or 5432}/{url.database}"
    props = {"user": url.username, "password": url.password, "driver": "org.postgresql.Driver"}

    # Spark writes into its own schema, so it never mixes with tables owned by dbt
    with psycopg2.connect(
        host=url.host,
        port=url.port or 5432,
        dbname=url.database,
        user=url.username,
        password=url.password,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(f"CREATE SCHEMA IF NOT EXISTS {TARGET_SCHEMA}")

    spark = (
        SparkSession.builder.master("local[2]")
        .appName("skill_demand")
        .config("spark.jars", jdbc_jar)
        .config("spark.driver.memory", "1g")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.ui.enabled", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    offers = spark.read.jdbc(jdbc_url, SOURCE_TABLE, properties=props)
    result = compute_skill_demand(offers).withColumn("computed_at", F.current_timestamp())
    result.write.jdbc(
        jdbc_url, TARGET_TABLE, mode="overwrite", properties={**props, "truncate": "true"}
    )

    print(f"skill_demand written: {result.count()} rows into {TARGET_TABLE}")
    result.show(50, truncate=False)
    spark.stop()


if __name__ == "__main__":
    main()
