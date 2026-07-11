# Sales Data Lake Pipeline (AWS)

A cloud-based ETL pipeline that ingests raw e-commerce sales data, cleans and transforms it using AWS Glue, and makes it queryable via Amazon Athena — built entirely on AWS-managed, serverless services.

## Architecture

```
Kaggle Sales Dataset (CSV)
        │
        ▼
   [Python] Encoding cleanup (BOM removal, UTF-8 conversion)
        │
        ▼
   Amazon S3 (raw/)
        │
        ▼
   AWS Glue Crawler (sales-raw-crawler) ──► Data Catalog table: sales_db.raw
        │
        ▼
   AWS Glue ETL Job (sales-transform-job)
        │   - Reads from Data Catalog
        │   - Drops duplicate rows
        │   - Converts to Parquet (Snappy compression)
        ▼
   Amazon S3 (processed/)
        │
        ▼
   AWS Glue Crawler (sales-processed-crawler) ──► Data Catalog table: sales_db.processed
        │
        ▼
   Amazon Athena — SQL queries directly on S3 data
```

## Features

- **Data ingestion**: Raw sales CSV (2,823 rows, 25 columns) uploaded to S3, with a Python pre-processing step to fix source encoding issues (BOM character, Latin-1 to UTF-8 conversion) that caused parsing failures in Glue.
- **Data cataloging**: AWS Glue Crawlers automatically scan S3 folders and infer schema, registering table definitions in the Glue Data Catalog — no manual schema definition required.
- **ETL transformation**: A Glue Visual ETL job reads the raw catalog table, removes duplicate rows, and writes the result to S3 in **Parquet** format (compressed, columnar, query-optimized) rather than CSV.
- **Serverless querying**: Amazon Athena runs standard SQL directly against the Parquet files in S3 — no database server to provision or manage.
- **IAM-based access control**: A dedicated IAM role (`AWSGlueServiceRole-SalesProject`) grants Glue the specific permissions needed to read from and write to the S3 bucket.

## Tech Stack

- **Amazon S3** — data lake storage (raw and processed zones)
- **AWS Glue** — Crawlers (schema discovery) and Visual ETL (transformation)
- **Amazon Athena** — serverless SQL querying
- **AWS IAM** — access control
- **Python / Pandas** — source data cleaning (encoding fixes) prior to ingestion

## Project Structure

```
sales_data_lake/
├── clean_data.py          # Fixes source CSV encoding (BOM, Latin-1) before upload to S3
└── .gitignore
```

*(Raw and processed data files are excluded from this repo via `.gitignore` — they live in S3, not in version control.)*

## How It Works

1. **`clean_data.py`** reads the original Kaggle sales CSV (which contains a BOM character and encoding inconsistencies that break Glue's CSV parser), and re-saves it as clean UTF-8 with proper quoting.
2. The cleaned CSV is uploaded to `s3://<bucket>/raw/`.
3. **`sales-raw-crawler`** scans the `raw/` folder and creates the `sales_db.raw` table in the Glue Data Catalog, inferring all 25 columns and their data types.
4. **`sales-transform-job`** (a Glue Visual ETL job) reads from `sales_db.raw`, applies a **Drop Duplicates** transform, and writes the result to `s3://<bucket>/processed/` in Parquet format.
5. **`sales-processed-crawler`** scans the `processed/` folder and creates the `sales_db.processed` table.
6. Analysts (or this project's author) can now run SQL queries directly against `sales_db.processed` via Athena — for example, total sales by country or product line — without needing a traditional database.

## Sample Query & Result

```sql
SELECT COUNTRY, ROUND(SUM(SALES), 2) as total_sales
FROM sales_db.processed
GROUP BY COUNTRY
ORDER BY total_sales DESC
LIMIT 5;
```

| Country   | Total Sales   |
|-----------|---------------|
| USA       | 3,627,982.83  |
| Spain     | 1,215,686.92  |
| France    | 1,110,916.52  |
| Australia | 630,623.10    |
| UK        | 478,880.46    |

## Setup & Running

**Prerequisites:** AWS account (Free Tier is sufficient), Python 3.12+, an S3 bucket

1. Clone the repo:
   ```bash
   git clone https://github.com/dikshaweb-techs21/sales-data-lake-pipeline.git
   cd sales-data-lake-pipeline
   ```

2. Place the raw sales CSV in the project folder and run the cleaning script:
   ```bash
   pip install pandas --break-system-packages
   python clean_data.py
   ```

3. Upload `sales_data_clean.csv` to your S3 bucket under a `raw/` prefix.

4. In AWS Glue:
   - Create a crawler pointing at `raw/`, targeting a Glue database (e.g., `sales_db`)
   - Create a Visual ETL job: Data Catalog source → Drop Duplicates transform → S3 target (Parquet format, `processed/` prefix)
   - Create a second crawler pointing at `processed/`

5. In Amazon Athena, set a query result location (any S3 path) and run SQL queries against `sales_db.processed`.

## Key Concepts Demonstrated

- **Data lake architecture** — separating raw and processed data zones in object storage
- **Schema-on-read** — using crawlers to infer schema rather than defining it upfront
- **Serverless ETL** — transforming data without provisioning or managing servers
- **File format optimization** — converting CSV to Parquet for better query performance and compression
- **IAM least-privilege thinking** — scoping a service role's permissions to what the pipeline actually needs
- **Root-cause debugging** — diagnosing and fixing a source data encoding issue (BOM character) that caused pipeline failures

## Future Improvements

- Automate the pipeline end-to-end with Apache Airflow (extract, clean, upload, trigger Glue job, notify on completion)
- Partition the `processed/` data by year/month for faster, cheaper Athena queries at scale
- Add a Glue Data Quality ruleset to validate the transformed data automatically
- Replace `AmazonS3FullAccess` with a tightly scoped custom IAM policy for production use
- Coalesce Glue job output into fewer, larger Parquet files to avoid the "small files problem"
