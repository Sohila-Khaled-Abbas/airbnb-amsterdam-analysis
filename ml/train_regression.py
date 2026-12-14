"""Train and evaluate a baseline listing-price regression model."""

from __future__ import annotations

import os
from pathlib import Path

from pyspark.ml.evaluation import RegressionEvaluator
from pyspark.ml.feature import StandardScaler, VectorAssembler
from pyspark.ml.regression import LinearRegression
from pyspark.sql import SparkSession

WORK_DIR = Path("/home/jovyan/work")
JDBC_JAR = WORK_DIR / "jar" / "postgresql-42.7.7.jar"
MODEL_PATH = WORK_DIR / "ml" / "linear_regression_model"
OUTPUT_PATH = WORK_DIR / "data" / "processed" / "ml_predictions"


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
        .appName("TrainRegression")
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

        model_data = listings.select(
            "availability_365",
            "number_of_reviews",
            "minimum_nights",
            "price",
        ).dropna()

        assembler = VectorAssembler(
            inputCols=[
                "availability_365",
                "number_of_reviews",
                "minimum_nights",
            ],
            outputCol="unscaled_features",
        )
        assembled = assembler.transform(model_data)
        scaler = StandardScaler(
            inputCol="unscaled_features",
            outputCol="features",
        )
        scaled = scaler.fit(assembled).transform(assembled)

        train_data, test_data = scaled.randomSplit([0.8, 0.2], seed=42)
        model = LinearRegression(
            featuresCol="features",
            labelCol="price",
        ).fit(train_data)

        predictions = model.transform(test_data)
        rmse = RegressionEvaluator(
            labelCol="price",
            predictionCol="prediction",
            metricName="rmse",
        ).evaluate(predictions)
        r2 = RegressionEvaluator(
            labelCol="price",
            predictionCol="prediction",
            metricName="r2",
        ).evaluate(predictions)

        model.write().overwrite().save(str(MODEL_PATH))
        predictions.select(
            "price",
            "prediction",
            "availability_365",
            "number_of_reviews",
            "minimum_nights",
        ).write.csv(
            str(OUTPUT_PATH),
            header=True,
            mode="overwrite",
        )
        print(f"Test RMSE: {rmse:.3f}")
        print(f"Test R²: {r2:.3f}")
        print(f"Saved predictions to {OUTPUT_PATH}")
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
