"""PFE Radar - Spark job: how many offers ask for each skill, per domain.
Reads analytics_marts.dim_offers, writes analytics_spark.skill_demand."""

import os

import psycopg2
from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F
from sqlalchemy.engine import make_url

JDBC_JAR = os.environ.get("JDBC_JAR", "/usr/share/java/postgresql.jar")
url = make_url(os.environ["WAREHOUSE_URL"])
JDBC_URL = f"jdbc:postgresql://{url.host}:{url.port or 5432}/{url.database}"
PROPS = {"user": url.username, "password": url.password, "driver": "org.postgresql.Driver"}

SOURCE_TABLE = "analytics_marts.dim_offers"
TARGET_SCHEMA = "analytics_spark"
TARGET_TABLE = f"{TARGET_SCHEMA}.skill_demand"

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
    .config("spark.jars", JDBC_JAR)
    .config("spark.driver.memory", "1g")
    .config("spark.sql.shuffle.partitions", "4")
    .config("spark.ui.enabled", "false")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("ERROR")

offers = spark.read.jdbc(JDBC_URL, SOURCE_TABLE, properties=PROPS)

skills = offers.select("offer_id", "domain", F.explode("tech_stack").alias("skill"))

demand = skills.groupBy("domain", "skill").agg(F.countDistinct("offer_id").alias("offers_count"))

per_domain = Window.partitionBy("domain")
demand = (
    demand.join(offers.groupBy("domain").agg(F.count("*").alias("domain_offers")), "domain")
    .withColumn(
        "share_of_domain_offers", F.round(F.col("offers_count") / F.col("domain_offers"), 2)
    )
    .withColumn(
        "rank_in_domain", F.row_number().over(per_domain.orderBy(F.desc("offers_count"), "skill"))
    )
    .withColumn("computed_at", F.current_timestamp())
    .orderBy("domain", "rank_in_domain")
)

demand.write.jdbc(
    JDBC_URL, TARGET_TABLE, mode="overwrite", properties={**PROPS, "truncate": "true"}
)

print(f"skill_demand written: {demand.count()} rows into {TARGET_TABLE}")
demand.show(50, truncate=False)
spark.stop()
