"""Clean Inside Airbnb listing, calendar, and review exports with Polars."""

from __future__ import annotations

import argparse
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RAW_DIR = ROOT / "data" / "raw"
DEFAULT_OUTPUT_DIR = ROOT / "data" / "processed"


def clean_data(raw_dir: Path, output_dir: Path) -> None:
    calendar_path = raw_dir / "calendar.csv.gz"
    listings_path = raw_dir / "listings.csv.gz"
    reviews_path = raw_dir / "reviews.csv.gz"

    missing = [
        path.name
        for path in (calendar_path, listings_path, reviews_path)
        if not path.is_file()
    ]
    if missing:
        raise FileNotFoundError(
            f"Missing raw Airbnb exports in {raw_dir}: {', '.join(missing)}"
        )

    calendar = pl.read_csv(calendar_path, infer_schema_length=1000)
    listings = pl.read_csv(listings_path, infer_schema_length=1000)
    reviews = pl.read_csv(reviews_path, infer_schema_length=1000)

    calendar = calendar.with_columns(
        pl.col("listing_id").cast(pl.Int64, strict=False)
    )
    listings = listings.with_columns(
        pl.col("id").alias("listing_id").cast(pl.Int64, strict=False)
    )

    listings_clean = listings.select(
        [
            pl.col("listing_id"),
            pl.col("host_id").cast(pl.Int64, strict=False),
            pl.col("neighbourhood_cleansed"),
            pl.col("room_type"),
            pl.col("price")
            .cast(pl.Utf8)
            .str.replace_all(r"[$,]", "")
            .cast(pl.Float64, strict=False)
            .alias("price"),
            pl.col("minimum_nights").cast(pl.Int64, strict=False),
            pl.col("number_of_reviews").cast(pl.Int64, strict=False),
            pl.col("reviews_per_month").cast(pl.Float64, strict=False),
            pl.col("availability_365").cast(pl.Int64, strict=False),
        ]
    )

    calendar_clean = calendar.select(
        [
            pl.col("listing_id"),
            pl.col("date").str.strptime(pl.Date, fmt="%Y-%m-%d", strict=False),
            pl.col("available"),
            pl.col("price")
            .cast(pl.Utf8)
            .str.replace_all(r"[$,]", "")
            .cast(pl.Float64, strict=False)
            .alias("price"),
        ]
    )

    reviews_clean = reviews.select(
        [
            pl.col("listing_id").cast(pl.Int64, strict=False),
            pl.col("date").str.strptime(pl.Date, fmt="%Y-%m-%d", strict=False),
        ]
    )

    calendar_enriched = calendar_clean.join(
        listings_clean,
        on="listing_id",
        how="left",
    )
    reviews_enriched = reviews_clean.join(
        listings_clean,
        on="listing_id",
        how="left",
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    calendar_enriched.write_csv(output_dir / "cleaned_calendar.csv")
    listings_clean.write_csv(output_dir / "cleaned_listings.csv")
    reviews_enriched.write_csv(output_dir / "cleaned_reviews.csv")

    print(
        "ETL complete: "
        f"{listings_clean.height:,} listings, "
        f"{calendar_enriched.height:,} calendar rows, "
        f"{reviews_enriched.height:,} review rows."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()
    clean_data(args.raw_dir, args.output_dir)


if __name__ == "__main__":
    main()
