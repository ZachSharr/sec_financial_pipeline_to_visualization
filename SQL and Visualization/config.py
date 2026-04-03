# config.py — Settings for the SQL and Visualization phase.

from pathlib import Path

# Path to the CSV produced by the Data Ingestion phase
INGESTION_FOLDER = Path(__file__).parent.parent / "Data Ingestion and Transform"
INPUT_CSV = INGESTION_FOLDER / "processed_data" / "combined_financial_metrics.csv"

# PostgreSQL connection settings — update these to match your local setup.
DB_HOST = "localhost"
DB_PORT = 5432
DB_NAME = "sec_financial_data"
DB_USER = "postgres"
DB_PASSWORD = "ChangeThisPassword"

# Table name in the database
TABLE_NAME = "sec_financials"
