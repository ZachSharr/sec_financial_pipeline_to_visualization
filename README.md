# SEC Financial Data Pipeline

## What This Project Does
I built this project to get hands-on with a real data pipeline, not toy data.

It pulls company financial data from the SEC API, cleans and standardizes the metrics, then loads the final dataset into PostgreSQL so I can query it or use it in BI tools. In a full run it processes 2,000 companies and produces a CSV with over 460,000 rows of financial data.

I ended up splitting it into two phases after a few messy debugging sessions. Keeping collection/cleaning separate from database loading made reruns way easier.

## How It Works (Big Picture)
At a high level:
1. Build or reuse the ticker -> CIK map.
2. Download raw company facts and SIC metadata from SEC.
3. Normalize metric names and write one combined CSV.
4. Load that CSV into PostgreSQL.
5. Query KPI views in Power BI for analysis and visualization.

## Tech Stack
- Python
- pandas
- requests
- PostgreSQL
- psycopg2-binary
- Power BI

## Project Structure

```text
SEC Pipeline and KPI Project/
  main.py                                      <- menu to run Phase 1, Phase 2, or both
  README.md
  requirements.txt
  Data Ingestion and Transform/
    config.py                                  <- SEC API settings, metric list, limits, threading
    main.py                                    <- runs ingestion + transform workflow
    get_CIK.py                                 <- builds ticker -> CIK map from SEC endpoint
    get_CompanyData.py                         <- downloads raw company facts + SIC metadata
    data_Transform.py                          <- extracts metrics, cleans data, appends to CSV
    progress_Bar.py                            <- terminal progress display
    print_Logs.py                              <- thread-safe error logging
    ticker_to_cik.json                         <- cached ticker map
    processed_data/
      combined_financial_metrics.csv           <- transformed output dataset
      pipeline_errors.log                      <- ingestion/transform error log
    raw_data/                                  <- temporary raw SEC JSON files
  SQL and Visualization/
    config.py                                  <- PostgreSQL connection + input CSV path
    main.py                                    <- runs CSV -> PostgreSQL load
    csv_to_sql.py                              <- creates DB/table, cleans CSV rows, bulk loads data
    SQL Queries/
      01_create_tables.sql                     <- creates companies and financials tables
      02_insert_rows.sql                       <- populates tables from sec_financials
      03_create_views.sql                      <- creates KPI views used in Power BI
    PowerBI Visuals/
      Profit Margin and Debt to Equity.png     <- profit margin % and D/E ratio by ticker and date
      ROA and Revenue Growth.png               <- return on assets and revenue growth by ticker and date
      Industry Averages.png                    <- KPI averages by SIC industry and date
```

### Phase 1 - Data Ingestion and Transform

| File | What It Does |
|------|--------------|
| config.py | Central settings for SEC endpoints, metric aliases, rate limits, and worker count. |
| main.py | Orchestrates processing tasks, runs in parallel, and tracks status counts. |
| get_CIK.py | Downloads SEC ticker data and saves a local ticker-to-CIK JSON file. |
| get_CompanyData.py | Fetches raw company facts and SIC details with throttling/retries. |
| data_Transform.py | Maps metric aliases, filters valid filings, reshapes data, and writes CSV rows. |
| progress_Bar.py | Shows live progress and success/error counters in one line. |
| print_Logs.py | Writes pipeline exceptions to processed_data/pipeline_errors.log. |

### Phase 2 - SQL and Visualization

| File | What It Does |
|------|--------------|
| config.py | Defines PostgreSQL host, port, database, user, password, and table name. |
| main.py | Entry script that triggers loading from CSV to PostgreSQL. |
| csv_to_sql.py | Creates database/table, cleans data, and bulk copies rows into PostgreSQL. |
| SQL Queries/ | SQL scripts to create tables, populate them, and build KPI views. |
| PowerBI Visuals/ | Screenshots of the three Power BI report pages. |

## A Few Choices I Made (And Why)

### Why Multithreading?
I started with one-at-a-time requests and it was painfully slow for thousands of tickers. Since most of the wait is network time, threads helped a lot.

### Rate Limiting
I still had to stay under SEC limits, so the fetch layer tracks request timestamps and throttles automatically. If SEC returns 429, it retries with backoff.

### Tag Aliases
SEC filers use different XBRL tags for similar concepts. A canonical alias map converts related tag names into one standard metric (for example, multiple revenue tags -> Revenues).

### Error Handling
One broken ticker should not kill a long run. Each ticker is handled independently, failures are logged, and the pipeline keeps going.

### Why PostgreSQL?
I chose PostgreSQL for this version because it handles larger tables better than a file-based database and works smoothly with SQL tools and BI connectors.

### Why Two Phases?
This was probably the best decision in the project. I can rerun just ingestion or just SQL loading without repeating everything.

## Prerequisites
1. Python 3.10+ installed.
2. PostgreSQL installed and running locally.
3. A PostgreSQL user/password that can create databases.

## Setup
Open a terminal in the project root.

Install dependencies:

```powershell
pip install -r requirements.txt
```

Then update the SEC user agent in Data Ingestion and Transform/config.py:

```python
USER_AGENT = "Your Name <youremail@example.com>"
```

You can also change how many companies the pipeline processes in the same file (default is 2,000):

```python
TICKER_PROCESS_LIMIT = 2000
```

Then update PostgreSQL settings in SQL and Visualization/config.py:

```python
DB_HOST = "localhost"
DB_PORT = 5432
DB_NAME = "sec_financial_data"
DB_USER = "postgres"
DB_PASSWORD = "YourRealPassword"
```

## How to Run

If you just want to run everything, do this from the project root:

```powershell
python main.py
```

You will get a menu:
- 1 = Phase 1 only
- 2 = Phase 2 only
- 3 = Both phases

You can also run phases directly:

```powershell
# Phase 1 only
cd "Data Ingestion and Transform"
python main.py

# Phase 2 only
cd "..\SQL and Visualization"
python main.py
```

## Output

Phase 1 writes:
- Data Ingestion and Transform/processed_data/combined_financial_metrics.csv
- Data Ingestion and Transform/processed_data/pipeline_errors.log

Phase 2 creates/loads:
- PostgreSQL database: sec_financial_data (created if missing)
- PostgreSQL table: sec_financials

## Run SQL Queries Before Power BI
After Phase 2 loads sec_financials, run the SQL scripts in this exact order:
1. SQL and Visualization/SQL Queries/01_create_tables.sql
2. SQL and Visualization/SQL Queries/02_insert_rows.sql
3. SQL and Visualization/SQL Queries/03_create_views.sql

These scripts create and populate normalized tables (companies, financials), then create the KPI views used by Power BI.

Views used in Power BI:
- profit_margin
- debt_to_equity
- return_on_assets
- revenue_growth
- industry_average_metrics

## Connect to Power BI (PostgreSQL)
1. Open Power BI Desktop.
2. Choose Get Data -> PostgreSQL database.
3. Enter server: localhost and database: sec_financial_data.
4. Select Import (or DirectQuery if preferred).
5. Select the views (profit_margin, debt_to_equity, return_on_assets, revenue_growth, industry_average_metrics) and load those.

If prompted, install the PostgreSQL driver (Npgsql) and authenticate with your DB credentials.

## Dashboard

### Profit Margin and Debt to Equity
Slicers: ticker (single selection), date. Shows profit margin % and debt-to-equity ratio for a chosen company across the selected date range.

![Profit Margin and Debt to Equity](SQL%20and%20Visualization/PowerBI%20Visuals/Profit%20Margin%20and%20Debt%20to%20Equity.png)

### ROA and Revenue Growth
Slicers: ticker (single selection), date. Shows return on assets and year-over-year revenue growth for a chosen company, surfacing how efficiently it converts assets into earnings relative to its growth trajectory.

![ROA and Revenue Growth](SQL%20and%20Visualization/PowerBI%20Visuals/ROA%20and%20Revenue%20Growth.png)

### Industry Averages
Slicers: sic_description (single selection), date. Aggregates all available metrics for a chosen industry so sector-level trends can be examined across the selected date range.

![Industry Averages](SQL%20and%20Visualization/PowerBI%20Visuals/Industry%20Averages.png)

## Notes If Something Breaks

### 1) 403 or request errors from SEC
- Make sure USER_AGENT is set to your real name/email.
- Reduce request pressure if needed by lowering MAX_WORKERS.

### 2) PostgreSQL connection failed
- Confirm PostgreSQL service is running.
- Re-check DB_HOST, DB_PORT, DB_USER, and DB_PASSWORD.

### 3) CSV not found in Phase 2
- Run Phase 1 first, or verify the INPUT_CSV path in SQL and Visualization/config.py.

### 4) Some rows are skipped during SQL load
- This can be normal. The loader drops malformed rows (for example, missing ticker values or invalid dates) before inserting.

## What I Learned
- Real SEC data is noisy, and data cleaning is not optional if you want reliable analytics.
- Rate limiting is a real engineering constraint, not just a best practice.
- Parallelism helps a lot for API-heavy workloads, but only when paired with safe logging and throttling.
- Normalizing metric aliases is essential when different companies report similar values under different tag names.
- Breaking a project into phases makes debugging, reruns, and iteration much easier.

## What I Would Improve Next
- Add unit tests around the transformation and CSV-to-PostgreSQL load path.
- Keep run history (runtime, failures, cleaned rows) in a small audit table.
- Add a retry queue for failed tickers so reruns are smaller and faster.
- Later: schedule this and add basic alerting when failures spike.
