<div align="center">

# Amsterdam Airbnb Analytics Pipeline

**A learning project for cleaning Airbnb listing data, loading PostgreSQL, and exploring clustering and price prediction with Spark.**

![Python](https://img.shields.io/badge/Python-ETL-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Polars](https://img.shields.io/badge/Polars-Data%20Preparation-CD792C?style=for-the-badge)
![Apache Spark](https://img.shields.io/badge/Apache%20Spark-PySpark-E25A1C?style=for-the-badge&logo=apachespark&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Storage-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Local%20Environment-2496ED?style=for-the-badge&logo=docker&logoColor=white)

</div>

---

## Project overview

This repository explores Airbnb listing data for Amsterdam through a small data-engineering and machine-learning workflow. Polars prepares listing, calendar, and review exports; Docker Compose provides a local Spark and PostgreSQL environment; PySpark loads the cleaned listings and trains exploratory clustering and regression models.

The repository contains pipeline components and learning material. It does not currently contain a committed Power BI report, a production deployment, or verified model-performance results.

## Pipeline

    Raw listing / calendar / review exports
                    ↓
          Polars cleaning and joins
                    ↓
             data/processed/
                    ↓
        Spark → PostgreSQL listings table
                    ↓
           K-Means / regression
                    ↓
         Models and prediction outputs

## Repository structure

| Path | Purpose |
| --- | --- |
| data/raw/ | Local source exports; ignored by Git |
| data/processed/ | Cleaned CSVs and generated model outputs |
| etl/polars_cleaning.py | Portable Polars cleaning and enrichment |
| etl/pyspark_load_to_postgres.py | Load cleaned listings into PostgreSQL |
| etl/pyspark_modeling.py | Earlier dimensional-modeling experiment |
| ml/train_kmeans.py | K-Means clustering workflow |
| ml/train_regression.py | Baseline listing-price regression |
| docker/docker-compose.yml | Local Spark and PostgreSQL services |
| jar/postgresql-42.7.7.jar | PostgreSQL JDBC driver used by Spark |
| notebooks/ | Exploratory notebook |
| docs/ | Usage and project notes |
| presentation/ | Presentation material |
| requirements.txt | Python dependencies |

## Data required

The cleaning script expects these compressed source files in data/raw/:

- calendar.csv.gz
- listings.csv.gz
- reviews.csv.gz

The raw directory is excluded from Git. Obtain the source files from a dataset provider whose terms permit your intended use, and keep the original source and license information with your local copy.

## Configure the database

Copy .env.example to .env in the repository root and replace the placeholder user/password values with local development credentials. Do not commit .env.

Start the services from the repository root:

    docker compose --env-file .env -f docker/docker-compose.yml up -d

The Spark container receives the PostgreSQL service hostname automatically. The host-side database connection uses localhost on port 5432.

## Run the pipeline

### 1. Clean the raw exports

Install the Python requirements in a suitable environment, then run:

    python etl/polars_cleaning.py

The script writes cleaned_calendar.csv, cleaned_listings.csv, and cleaned_reviews.csv into data/processed/.

### 2. Load listings into PostgreSQL

    docker exec -it airbnb-spark bash
    python /home/jovyan/work/etl/pyspark_load_to_postgres.py

The loader reads data/processed/cleaned_listings.csv and replaces the airbnb_cleaned_listings table with the latest cleaned listing records.

### 3. Train exploratory models

From the Spark container:

    python /home/jovyan/work/ml/train_kmeans.py
    python /home/jovyan/work/ml/train_regression.py

K-Means writes its model and clustered records under the mounted ml/ and data/processed/ directories. The regression script reports test RMSE and R² and writes its predictions to data/processed/.

## Modeling notes

- The K-Means workflow standardizes availability, review-count, and minimum-night features before clustering.
- The regression workflow predicts listing price from those same features. Its RMSE and R² should be evaluated on the actual dataset and are not pre-filled in this README.
- These are exploratory models, not causal explanations or pricing recommendations.
- The dimensional-modeling script is an earlier work-in-progress and should be reviewed before treating it as a complete warehouse load.

## Security and reproducibility

- Database credentials are read from environment variables; never commit a real .env file.
- The Docker Compose file mounts the repository's actual jar/ directory and project folders into the Spark container.
- The JDBC driver path is checked before Spark jobs run.
- The scripts use repository-relative paths rather than machine-specific absolute paths.

## License

See the repository license, if present, and the upstream dataset terms before redistributing any source data.
