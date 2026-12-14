"""Load the cleaned listings CSV into PostgreSQL from the Spark container."""

from __future__ import annotations

import os
from pathlib import Path

from pyspark.sql import SparkSession

WORK_DIR = Path("/home/jovyan/work")
DATA_PATH = WORK_DIR / "data" / "processed" / "cleaned_listings.csv"
JDBC_JAR = WORK_DIR / "jar" / "postgresql-42.7.7.jar"


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def main() -> None:
    if not DATA_PATH.is_file():
        raise FileNotFoundError(
            f"Cleaned listings file not found at {DATA_PATH}. "
            "Run etl/polars_cleaning.py first."
        )
    if not JDBC_JAR.is_file():
        raise FileNotFoundError(f"PostgreSQL JDBC driver not found at {JDBC_JAR}")

    host = os.getenv("POSTGRES_HOST", "postgres")
    port = os.getenv("POSTGRES_PORT", "5432")
    database = required_env("POSTGRES_DB")
    user = required_env("POSTGRES_USER")
    password = required_env("POSTGRES_PASSWORD")
    jdbc_url = f"jdbc:postgresql://{host}:{port}/{database}"

    spark = (
        SparkSession.builder
        .appName("LoadCleanedAirbnbData")
        .config("spark.jars", str(JDBC_JAR))
        .getOrCreate()
    )

    try:
        listings = spark.read.csv(
            str(DATA_PATH),
            header=True,
            inferSchema=True,
        )
        (
            listings.write
            .format("jdbc")
            .option("url", jdbc_url)
            .option("dbtable", "airbnb_cleaned_listings")
            .option("user", user)
            .option("password", password)
            .option("driver", "org.postgresql.Driver")
            .mode("overwrite")
            .save()
        )
        print(f"Loaded {listings.count():,} cleaned listing rows into PostgreSQL.")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
