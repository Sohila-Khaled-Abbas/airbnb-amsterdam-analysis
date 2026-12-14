"""Train a four-cluster K-Means model from the PostgreSQL listings table."""

from __future__ import annotations

import os
from pathlib import Path

from pyspark.ml.clustering import KMeans
from pyspark.ml.feature import StandardScaler, VectorAssembler
from pyspark.sql import SparkSession

WORK_DIR = Path("/home/jovyan/work")
JDBC_JAR = WORK_DIR / "jar" / "postgresql-42.7.7.jar"
MODEL_PATH = WORK_DIR / "ml" / "kmeans_model"
OUTPUT_PATH = WORK_DIR / "data" / "processed" / "clustered_listings"


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def main() -> None:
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
        .appName("TrainKMeans")
        .config("spark.jars", str(JDBC_JAR))
        .getOrCreate()
    )

    try:
        listings = spark.read.jdbc(
            url=jdbc_url,
            table="airbnb_cleaned_listings",
            properties={
                "user": user,
                "password": password,
                "driver": "org.postgresql.Driver",
            },
        )

        features = listings.select(
            "availability_365",
            "number_of_reviews",
            "minimum_nights",
        ).dropna()

        assembler = VectorAssembler(
            inputCols=[
                "availability_365",
                "number_of_reviews",
                "minimum_nights",
            ],
            outputCol="unscaled_features",
        )
        assembled = assembler.transform(features)
        scaler = StandardScaler(
            inputCol="unscaled_features",
            outputCol="features",
        )
        scaled = scaler.fit(assembled).transform(assembled)

        model = KMeans(
            k=4,
            featuresCol="features",
            predictionCol="cluster",
            seed=42,
        ).fit(scaled)

        model.write().overwrite().save(str(MODEL_PATH))
        model.transform(scaled).write.csv(
            str(OUTPUT_PATH),
            header=True,
            mode="overwrite",
        )
        print(f"Saved K-Means model and clustered records to {OUTPUT_PATH}")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
