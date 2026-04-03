# main.py — Phase 2 entry point. Takes the CSV from Phase 1 and loads it into PostgreSQL.

from csv_to_sql import load_csv_to_postgres


if __name__ == "__main__":
    load_csv_to_postgres()
