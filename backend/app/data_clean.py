"""
Cleans the Kaggle "Books Dataset" (saurabhbagchi/books-dataset) and loads it
into the library's SQL database as the initial book inventory.

Usage:
    1. Download the dataset from:
       https://www.kaggle.com/datasets/saurabhbagchi/books-dataset
    2. Place the file (commonly named "Books.csv" or "BX-Books.csv") inside
       backend/sample_data/ or pass its path with --input.
    3. Run:
       python -m app.data_clean --input sample_data/Books.csv

If no real dataset is supplied, the script falls back to the small bundled
sample_data/books_sample.csv so the system can be demoed end-to-end.
"""
import argparse
import sys
import pandas as pd

from .database import SessionLocal, engine, Base
from . import models

EXPECTED_COLUMNS = {
    "isbn": ["ISBN", "isbn"],
    "title": ["Book-Title", "title", "Title"],
    "author": ["Book-Author", "author", "Author"],
    "publisher": ["Publisher", "publisher"],
    "year": ["Year-Of-Publication", "year", "Year"],
}


def _find_column(df: pd.DataFrame, candidates: list[str]):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def clean_dataset(input_path: str) -> pd.DataFrame:
    df = pd.read_csv(input_path, sep=None, engine="python", on_bad_lines="skip", encoding="latin-1")

    col_map = {}
    for key, candidates in EXPECTED_COLUMNS.items():
        found = _find_column(df, candidates)
        if found:
            col_map[found] = key

    df = df.rename(columns=col_map)
    required = ["isbn", "title"]
    for r in required:
        if r not in df.columns:
            raise ValueError(f"Required column '{r}' not found in dataset. Found columns: {list(df.columns)}")

    for optional in ["author", "publisher", "year"]:
        if optional not in df.columns:
            df[optional] = None

    df = df[["isbn", "title", "author", "publisher", "year"]]

    # Cleaning steps
    df = df.dropna(subset=["isbn", "title"])
    df["isbn"] = df["isbn"].astype(str).str.strip()
    df["title"] = df["title"].astype(str).str.strip()
    df["author"] = df["author"].astype(str).str.strip().replace("nan", None)
    df["publisher"] = df["publisher"].astype(str).str.strip().replace("nan", None)
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df = df[(df["year"].isna()) | ((df["year"] > 1400) & (df["year"] <= 2026))]
    df["year"] = df["year"].astype("Int64").astype(str).replace("<NA>", None)

    df = df.drop_duplicates(subset=["isbn"])
    df = df[df["isbn"].str.len() > 0]

    return df.reset_index(drop=True)


def load_into_db(df: pd.DataFrame):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    inserted, skipped = 0, 0
    try:
        for _, row in df.iterrows():
            existing = db.query(models.Book).filter(models.Book.isbn == row["isbn"]).first()
            if existing:
                skipped += 1
                continue
            book = models.Book(
                isbn=row["isbn"],
                title=row["title"],
                author=row["author"] if row["author"] not in (None, "None") else None,
                publisher=row["publisher"] if row["publisher"] not in (None, "None") else None,
                year_of_publication=row["year"] if row["year"] not in (None, "None") else None,
                total_copies=1,
                available_copies=1,
            )
            db.add(book)
            inserted += 1
        db.commit()
    finally:
        db.close()
    print(f"Done. Inserted {inserted} new books, skipped {skipped} duplicates.")


def main():
    parser = argparse.ArgumentParser(description="Clean and load the Kaggle Books dataset.")
    parser.add_argument(
        "--input",
        default="sample_data/books_sample.csv",
        help="Path to the raw Kaggle dataset CSV file.",
    )
    args = parser.parse_args()

    try:
        df = clean_dataset(args.input)
    except FileNotFoundError:
        print(f"Input file not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    print(f"Cleaned dataset contains {len(df)} unique books.")
    load_into_db(df)


if __name__ == "__main__":
    main()
