# csv_to_sql.py — Loads the combined CSV into a PostgreSQL database.
# Requires: pip install psycopg2-binary

import io
import psycopg2
import pandas as pd
from config import INPUT_CSV, DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD, TABLE_NAME


def _ensure_database_exists() -> None:
    """Create the database if it doesn't already exist."""
    # Connect to the default 'postgres' database to check/create ours
    conn = psycopg2.connect(host=DB_HOST, port=DB_PORT, dbname="postgres", user=DB_USER, password=DB_PASSWORD)
    conn.autocommit = True  # CREATE DATABASE can't run inside a transaction
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
    if not cur.fetchone():
        cur.execute(f"CREATE DATABASE {DB_NAME}")
        print(f"Created database '{DB_NAME}'")
    cur.close()
    conn.close()


def load_csv_to_postgres() -> None:
    """Read the combined CSV and write it straight into a PostgreSQL table."""
    if not INPUT_CSV.exists():
        raise FileNotFoundError(f"CSV not found: {INPUT_CSV}")

    # Make sure the database exists before trying to connect to it
    _ensure_database_exists()

    # Connect to PostgreSQL
    conn = psycopg2.connect(host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD)
    cur = conn.cursor()

    # Drop the table if it already exists, then create it fresh
    cur.execute(f"DROP TABLE IF EXISTS {TABLE_NAME}")
    cur.execute(f"""
        CREATE TABLE {TABLE_NAME} (
            ticker TEXT,
            date DATE,
            metric_name TEXT,
            metric_value NUMERIC,
            sic NUMERIC,
            sic_description TEXT
        )
    """)

    # Read the CSV with pandas — it handles messy rows (line breaks, missing fields)
    df = pd.read_csv(INPUT_CSV, dtype=str, encoding="utf-8", on_bad_lines="skip")

    # Clean the data before loading into PostgreSQL
    before = len(df)
    # Remove rows where ticker is missing or contains numbers (malformed data)
    df = df.dropna(subset=["ticker"])
    df = df[~df["ticker"].str.contains(r"\d", na=False)]
    # Remove rows where date is missing or not a valid date
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    after = len(df)
    print(f"Cleaned {before - after:,} bad rows ({before:,} → {after:,})")

    # Write the cleaned data to a buffer, using \N for NULLs so PostgreSQL handles them
    buffer = io.StringIO()
    df.to_csv(buffer, index=False, header=False, na_rep="\\N")
    buffer.seek(0)
    cur.copy_expert(f"COPY {TABLE_NAME} FROM STDIN WITH (FORMAT csv, NULL '\\N')", buffer)

    conn.commit()

    # Print how many rows were inserted
    cur.execute(f"SELECT COUNT(*) FROM {TABLE_NAME}")
    count = cur.fetchone()[0]
    cur.close()
    conn.close()

    print(f"Wrote {count:,} rows to PostgreSQL table '{TABLE_NAME}' ({DB_HOST}:{DB_PORT}/{DB_NAME})")
