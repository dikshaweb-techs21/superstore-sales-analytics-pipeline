# Superstore Sales Analytics Pipeline (AWS + Power BI)

An end-to-end cloud data pipeline that ingests Superstore retail sales data, cleans and transforms it using AWS Glue, catalogs it for SQL querying via Amazon Athena, and visualizes it in an interactive Power BI dashboard.

## Architecture

```
Kaggle Superstore Dataset (CSV)
        │
        ▼
   [Python] Encoding cleanup (Latin-1/cp1252 → UTF-8, non-breaking space removal)
        │
        ▼
   Amazon S3 (raw/)
        │
        ▼
   AWS Glue Crawler (superstore-raw-crawler) ──► Data Catalog table: superstore_db.raw
        │
        ▼
   AWS Glue ETL Job (superstore-transform-job)
        │   - Reads CSV directly from S3 with explicit multiline/quote handling
        │   - Drops duplicate rows
        │   - Converts to Parquet (Snappy compression)
        ▼
   Amazon S3 (processed/)
        │
        ▼
   AWS Glue Crawler (superstore-processed-crawler) ──► Data Catalog table: superstore_db.processed
        │
        ▼
   Amazon Athena — SQL queries via ODBC
        │
        ▼
   Power BI Desktop — interactive dashboard
```

## Features

- **Data ingestion**: Superstore sales CSV (9,994 rows, 21 columns) uploaded to S3, with a Python pre-processing step to resolve encoding issues (non-breaking space characters, cp1252 vs UTF-8 mismatches) that caused repeated Glue parsing failures.
- **Data cataloging**: AWS Glue Crawlers scan S3 folders and register table schemas in the Glue Data Catalog automatically.
- **ETL transformation**: A Glue ETL job reads the raw CSV directly from S3 with explicit format options (multiline records, custom quote/escape characters) to handle embedded line breaks and special characters, removes duplicate rows, and writes the result to S3 as Parquet.
- **Type-aware querying**: Diagnosed and worked around a schema type mismatch (all columns inferred as strings) using explicit `CAST()` operations in Athena SQL queries.
- **Serverless querying**: Amazon Athena runs SQL directly against the Parquet files in S3.
- **BI visualization**: Power BI Desktop connects to Athena via the Amazon Athena ODBC driver (using a locally configured DSN with IAM credential authentication) to build an interactive sales dashboard.

## Tech Stack

- **Amazon S3** — data lake storage (raw and processed zones)
- **AWS Glue** — Crawlers (schema discovery) and ETL (Spark-based transformation)
- **Amazon Athena** — serverless SQL querying
- **AWS IAM** — access control and service authentication
- **Amazon Athena ODBC Driver** — connects Power BI to Athena
- **Power BI Desktop** — dashboard and data visualization
- **Python / Pandas** — source data cleaning (encoding fixes) prior to ingestion

## Project Structure

```
superstore_lake/
├── clean_data.py              # Fixes source CSV encoding issues before upload to S3
├── dashboard_screenshot.png   # Screenshot of the final Power BI dashboard
└── .gitignore
```

*(Raw and processed data files, and the Power BI .pbix file, are excluded from this repo via .gitignore — data lives in S3, and the .pbix file may contain cached credentials.)*

## How It Works

1. **`clean_data.py`** reads the original Kaggle Superstore CSV using `cp1252` encoding (the file's actual source encoding), replaces non-breaking space characters, and re-saves it as clean UTF-8 CSV with proper quoting.
2. The cleaned CSV is uploaded to `s3://<bucket>/raw/`.
3. **`superstore-raw-crawler`** scans `raw/` and creates the `superstore_db.raw` table.
4. **`superstore-transform-job`** reads the CSV directly from S3 (bypassing the Data Catalog table to allow explicit parsing options), applies `multiLine: true` and custom quote/escape settings to handle embedded line breaks in text fields, drops duplicate rows, and writes Parquet output to `s3://<bucket>/processed/`.
5. **`superstore-processed-crawler`** scans `processed/` and creates the `superstore_db.processed` table.
6. In Athena, numeric fields (Sales, Profit, Quantity) are queried using explicit `CAST(... AS DOUBLE)` since the crawler inferred all columns as strings.
7. **Power BI Desktop** connects to Athena via a locally configured ODBC DSN (region, S3 output location, and IAM Access Key/Secret Key authentication) and imports `superstore_db.processed` to build the dashboard.

## Dashboard Highlights

The Power BI dashboard includes:
- KPI cards: Total Revenue, Total Sales, Total Profit, Total Quantity
- Revenue trend over time (by month/year)
- Revenue and Profit by Region
- Quantity by Category and Segment
- Revenue by Region and Category (stacked)
- Quantity by Ship Mode (donut chart)
- Interactive filters/slicers by Region, Category, Segment, and Order Date

*(See `dashboard_screenshot.png` for a full view.)*

## Sample Query

```sql
SELECT region,
       ROUND(SUM(CAST(sales AS DOUBLE)), 2) as total_sales,
       ROUND(SUM(CAST(profit AS DOUBLE)), 2) as total_profit
FROM superstore_db.processed
GROUP BY region
ORDER BY total_sales DESC;
```

| Region  | Total Sales | Total Profit |
|---------|-------------|---------------|
| West    | 725,457.82  | 108,418.45    |
| East    | 678,781.24  | 91,522.78     |
| Central | 501,239.89  | 39,706.36     |
| South   | 391,721.91  | 46,749.43     |

## Key Issues Debugged

- **Encoding mismatch**: The source CSV contained a non-breaking space character (`0xa0`) that is valid in Latin-1/cp1252 but invalid in UTF-8, causing repeated `FatalException` errors in Glue's CSV reader. Resolved by reading the file with the correct source encoding in Python and explicitly stripping the problematic character before re-saving as UTF-8.
- **Multiline records**: Some text fields in the source data contained embedded line breaks, breaking naive CSV row parsing. Resolved by enabling the `multiLine` format option in the Glue ETL job's S3 source node.
- **Schema type inference**: The Glue Crawler inferred all columns (including numeric fields like Sales and Profit) as `string`, causing `SUM()` to fail in Athena with a `FUNCTION_NOT_FOUND` error. Resolved with explicit `CAST()` in SQL queries.
- **IAM setup for BI tooling**: Created a dedicated IAM user with scoped permissions (Athena + S3 access) and an access key specifically for the Power BI ODBC connection, rather than using root or console credentials.

## Setup & Running

**Prerequisites:** AWS account (Free Tier is sufficient), Python 3.12+, Power BI Desktop, Amazon Athena ODBC Driver

1. Clone the repo:
   ```bash
   git clone https://github.com/dikshaweb-techs21/superstore-sales-analytics-pipeline.git
   cd superstore-sales-analytics-pipeline
   ```

2. Place the raw Superstore CSV in the project folder and run the cleaning script:
   ```bash
   pip install pandas --break-system-packages
   python clean_data.py
   ```

3. Upload `superstore_clean.csv` to your S3 bucket under a `raw/` prefix.

4. In AWS Glue:
   - Create a crawler pointing at `raw/`, targeting a Glue database (e.g., `superstore_db`)
   - Create an ETL job: S3 source (CSV, multiline enabled) → Drop Duplicates transform → S3 target (Parquet, `processed/` prefix)
   - Create a second crawler pointing at `processed/`

5. In Amazon Athena, set a query result location and confirm queries run against `superstore_db.processed` (using `CAST()` for numeric aggregations).

6. Install the Amazon Athena ODBC Driver, then create a DSN in Windows ODBC Data Source Administrator with your AWS region, S3 output location, and IAM Access Key/Secret Key.

7. In Power BI Desktop, connect via **Get Data → Amazon Athena**, enter the DSN name, and import the `processed` table to build visuals.

## Key Concepts Demonstrated

- **Data lake architecture** with separated raw and processed zones
- **Schema-on-read** and the tradeoffs of automatic schema inference
- **Serverless ETL** using Spark under the hood via AWS Glue
- **Root-cause debugging** of source data encoding issues across multiple iterations
- **SQL-level type handling** when upstream schema inference is imperfect
- **BI tool integration** with cloud data warehouses via ODBC
- **IAM least-privilege thinking** for service-specific access

## Future Improvements

- Rewrite the Glue ETL job as hand-coded PySpark instead of relying on Visual ETL's generated script, for finer control and more transferable skills
- Automate the full pipeline (crawler → ETL job → crawler) with Apache Airflow using boto3
- Fix schema type inference at the crawler level (custom classifier) instead of casting in every query
- Partition the processed data by year/region for faster Athena queries at scale
- Publish the Power BI dashboard to Power BI Service for online sharing
