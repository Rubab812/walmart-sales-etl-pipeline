from google.cloud import bigquery
from __future__ import annotations
from datetime import datetime
import pandas as pd
from google.api_core.exceptions import NotFound
from gcp_config import GCPConfig

SOURCE_SCHEMAS : dict[str, list[bigquery.SchemaField]] = {
    "train.csv" : [
        bigquery.SchemaField("Store", "INTEGER", mode="REQUIRED"),
        bigquery.SchemaField("Dept", "INTEGER", mode="REQUIRED"),
        bigquery.SchemaField("Date", "DATE", mode="REQUIRED"),
        bigquery.SchemaField("Weekly_Sales", "FLOAT", mode="NULLABLE"),
        bigquery.SchemaField("IsHoliday", "BOOLEAN", mode="NULLABLE"),
    ],
    "store.csv" : [
        bigquery.SchemaField("Store", "INTEGER", mode="REQUIRED"),
        bigquery.SchemaField("Type", "STRING", mode="NULLABLE"),
        bigquery.SchemaField("Size", "INTEGER", mode="NULLABLE"),
    ],
    "features.csv" : [
        bigquery.SchemaField("Store", "INTEGER", mode="REQUIRED"),
        bigquery.SchemaField("Date", "DATE", mode="REQUIRED"),
        bigquery.SchemaField("Temperature", "FLOAT", mode="NULLABLE"),
        bigquery.SchemaField("Fuel_Price", "FLOAT", mode="NULLABLE"),
        bigquery.SchemaField("MarkDown1", "FLOAT", mode="NULLABLE"),
        bigquery.SchemaField("MarkDown2", "FLOAT", mode="NULLABLE"),
        bigquery.SchemaField("MarkDown3", "FLOAT", mode="NULLABLE"),
        bigquery.SchemaField("MarkDown4", "FLOAT", mode="NULLABLE"),
        bigquery.SchemaField("MarkDown5", "FLOAT", mode="NULLABLE"),
        bigquery.SchemaField("CPI", "FLOAT", mode="NULLABLE"),
        bigquery.SchemaField("Unemployment", "FLOAT", mode="NULLABLE"),
        bigquery.SchemaField("IsHoliday", "BOOLEAN", mode="NULLABLE"),
    ],
}

STAGING_TABLES = {
    "train.csv" : "stg_sales",
    "stores.csv" : "stg_stores",
    "features.csv" : "stg_features"
}

def get_bigquery_client(config: GCPConfig) -> bigquery.Client:
    return bigquery.Client(project=config.project_id, location= config.location)

def ensure_dataset(config:GCPConfig) -> None:
    client = get_bigquery_client(config)
    dataset_id = f"{config.project_id}.{config.dataset_id}"

    try:
        client.get_dataset(dataset_id)
    except NotFound:
        dataset = bigquery.Dataset(dataset_id)
        dataset.location = config.location
        client.create_dataset(dataset)
        print(f"Created BigQuery dataset: {dataset_id}")


def load_csv_object_to_staging(
        config: GCPConfig,
        object_name: str,
)-> int:

    file_name = object_name.rsplit("/", maxsplit=1)[-1]
    if file_name not in STAGING_TABLES:
        raise ValueError(f"No staging mapping for file: {file_name}")

    client = get_bigquery_client(config)
    table_id = config.table_id(STAGING_TABLES[file_name])
    source_uri = f"gs://{config.bucket_name}/{object_name}"

    job_config = bigquery.LoadJobConfig(
        schema=SOURCE_SCHEMAS[file_name],
        source_format = bigquery.SourceFormat.CSV,
        skip_leading_rows = 1,
        write_disposition = bigquery.WriteDisposition.WRITE_TRUNCATE,
        allow_quoted_newlines = True,
    )

    job = client.load_table_from_uri(
        source_uri,
        table_id, 
        job_config=job_config,
        location=config.location,
    )
    job.result()

    table = client.get_table(table_id)
    return table.num_rows

def load_dataframe(
        config: GCPConfig,
        frame: pd.DataFrame,
        table_name: str,
        write_disposition,
) -> int:
    client = get_bigquery_client(config)
    table_id = config.table_id(table_name)
    job_config= bigquery.LoadJobConfig(
        write_disposition=write_disposition,
    )
    client.load_table_from_dataframe(
        frame,
        table_id,
        job_config=job_config,
        location=config.location,
    ).result()

    return client.get_table(table_id).num_rows

def run_target_transformations(config: GCPConfig) -> None:

    client = get_bigquery_client(config)
    project = config.project_id
    dataset = config.dataset_id

    sql = f"""
    CREATE OR REPLACE TABLE `{project}.{dataset}.dim_store` AS
    SELECT
        Store AS store,
        UPPER(TRIM(Type)) AS store_type,
        Size AS store_size
    FROM `{project}.{dataset}.stg_stores`
    WHERE
        Store IS NOT NULL
        AND UPPER(TRIM(Type)) IN ('A', 'B', 'C')
        AND Size > 0
    QUALIFY COUNT(*) OVER (PARTITION BY Store) = 1;
    CREATE OR REPLACE TABLE `{project}.{dataset}.rejected_sales` AS
    SELECT
        s.*,
        CASE
            WHEN s.Store IS NULL THEN 'Missing store'
            WHEN s.Dept IS NULL THEN 'Missing department'
            WHEN s.Date IS NULL THEN 'Missing date'
            WHEN s.Weekly_Sales IS NULL THEN 'Missing weekly sales'
            WHEN s.IsHoliday IS NULL THEN 'Missing holiday flag'
            WHEN d.store IS NULL THEN 'Missing store dimension'
            WHEN f.Store IS NULL THEN 'Missing store-date features'
            WHEN f.IsHoliday IS NULL THEN 'Missing feature holiday flag'
            WHEN s.IsHoliday != f.IsHoliday THEN 'Holiday flag mismatch'
            ELSE 'Unknown validation error'
        END AS rejection_reason,
        CURRENT_TIMESTAMP() AS rejected_at_utc
    FROM `{project}.{dataset}.stg_sales` AS s
    LEFT JOIN `{project}.{dataset}.dim_store` AS d
        ON s.Store = d.store
    LEFT JOIN `{project}.{dataset}.stg_features` AS f
        ON s.Store = f.Store
        AND s.Date = f.Date
    WHERE
        s.Store IS NULL
        OR s.Dept IS NULL
        OR s.Date IS NULL
        OR s.Weekly_Sales IS NULL
        OR s.IsHoliday IS NULL
        OR d.store IS NULL
        OR f.Store IS NULL
        OR f.IsHoliday IS NULL
        OR s.IsHoliday != f.IsHoliday;

    CREATE TABLE IF NOT EXISTS `{project}.{dataset}.fact_weekly_sales` (
        store INT64,
        dept INT64,
        sales_date DATE,
        weekly_sales FLOAT64,
        is_holiday BOOL,
        store_type STRING,
        store_size INT64,
        temperature FLOAT64,
        fuel_price FLOAT64,
        markdown1 FLOAT64,
        markdown2 FLOAT64,
        markdown3 FLOAT64,
        markdown4 FLOAT64,
        markdown5 FLOAT64,
        markdown_total FLOAT64,
        cpi FLOAT64,
        unemployment FLOAT64,
        sales_per_1000_sq_ft FLOAT64,
        sales_year INT64,
        sales_month INT64,
        sales_quarter INT64,
        year_month STRING,
        updated_at_utc TIMESTAMP
    )
    PARTITION BY sales_date
    CLUSTER BY store, dept;

    MERGE `{project}.{dataset}.fact_weekly_sales` AS target
    USING (
        SELECT
            s.Store AS store,
            s.Dept AS dept,
            s.Date AS sales_date,
            s.Weekly_Sales AS weekly_sales,
            s.IsHoliday AS is_holiday,
            d.store_type,
            d.store_size,
            f.Temperature AS temperature,
            f.Fuel_Price AS fuel_price,
            f.MarkDown1 AS markdown1,
            f.MarkDown2 AS markdown2,
            f.MarkDown3 AS markdown3,
            f.MarkDown4 AS markdown4,
            f.MarkDown5 AS markdown5,
            COALESCE(f.MarkDown1, 0)
                + COALESCE(f.MarkDown2, 0)
                + COALESCE(f.MarkDown3, 0)
                + COALESCE(f.MarkDown4, 0)
                + COALESCE(f.MarkDown5, 0) AS markdown_total,
            f.CPI AS cpi,
            f.Unemployment AS unemployment,
            SAFE_DIVIDE(s.Weekly_Sales * 1000, d.store_size)
                AS sales_per_1000_sq_ft,
            EXTRACT(YEAR FROM s.Date) AS sales_year,
            EXTRACT(MONTH FROM s.Date) AS sales_month,
            EXTRACT(QUARTER FROM s.Date) AS sales_quarter,
            FORMAT_DATE('%Y-%m', s.Date) AS year_month,
            CURRENT_TIMESTAMP() AS updated_at_utc
        FROM `{project}.{dataset}.stg_sales` AS s
        INNER JOIN `{project}.{dataset}.dim_store` AS d
            ON s.Store = d.store
        INNER JOIN `{project}.{dataset}.stg_features` AS f
            ON s.Store = f.Store
            AND s.Date = f.Date
        WHERE
            s.Store IS NOT NULL
            AND s.Dept IS NOT NULL
            AND s.Date IS NOT NULL
            AND s.Weekly_Sales IS NOT NULL
            AND s.IsHoliday IS NOT NULL
            AND f.IsHoliday IS NOT NULL
            AND s.IsHoliday = f.IsHoliday
        QUALIFY COUNT(*) OVER (
            PARTITION BY s.Store, s.Dept, s.Date
        ) = 1
    ) AS source
    ON
        target.store = source.store
        AND target.dept = source.dept
        AND target.sales_date = source.sales_date
    WHEN MATCHED THEN UPDATE SET
        weekly_sales = source.weekly_sales,
        is_holiday = source.is_holiday,
        store_type = source.store_type,
        store_size = source.store_size,
        temperature = source.temperature,
        fuel_price = source.fuel_price,
        markdown1 = source.markdown1,
        markdown2 = source.markdown2,
        markdown3 = source.markdown3,
        markdown4 = source.markdown4,
        markdown5 = source.markdown5,
        markdown_total = source.markdown_total,
        cpi = source.cpi,
        unemployment = source.unemployment,
        sales_per_1000_sq_ft = source.sales_per_1000_sq_ft,
        sales_year = source.sales_year,
        sales_month = source.sales_month,
        sales_quarter = source.sales_quarter,
        year_month = source.year_month,
        updated_at_utc = source.updated_at_utc
    WHEN NOT MATCHED THEN INSERT (
        store,
        dept,
        sales_date,
        weekly_sales,
        is_holiday,
        store_type,
        store_size,
        temperature,
        fuel_price,
        markdown1,
        markdown2,
        markdown3,
        markdown4,
        markdown5,
        markdown_total,
        cpi,
        unemployment,
        sales_per_1000_sq_ft,
        sales_year,
        sales_month,
        sales_quarter,
        year_month,
        updated_at_utc
    ) VALUES (
        source.store,
        source.dept,
        source.sales_date,
        source.weekly_sales,
        source.is_holiday,
        source.store_type,
        source.store_size,
        source.temperature,
        source.fuel_price,
        source.markdown1,
        source.markdown2,
        source.markdown3,
        source.markdown4,
        source.markdown5,
        source.markdown_total,
        source.cpi,
        source.unemployment,
        source.sales_per_1000_sq_ft,
        source.sales_year,
        source.sales_month,
        source.sales_quarter,
        source.year_month,
        source.updated_at_utc
    );
    CREATE OR REPLACE TABLE `{project}.{dataset}.agg_monthly_store_sales` AS
    SELECT
        store,
        store_type,
        year_month,
        ROUND(SUM(weekly_sales), 2) AS total_sales,
        ROUND(AVG(weekly_sales), 2) AS average_weekly_sales,
        COUNT(*) AS department_week_count,
        COUNTIF(is_holiday) AS holiday_record_count,
        ROUND(SUM(markdown_total), 2) AS markdown_total
    FROM `{project}.{dataset}.fact_weekly_sales`
    GROUP BY store, store_type, year_month;
    """
    client.query(sql, location=config.location).result()

def get_table_row_count(config: GCPConfig, table_name: str) -> int:
    client = get_bigquery_client(config)
    return client.get_table(config.table_id(table_name)).num_rows


def write_execution_log(
        config:GCPConfig,
        execution_id: str,
        started_at_utc: datetime,
        ended_at_utc: datetime,
        status: str,
        source_object_count: int,
        staging_row_count: int,
        fact_row_count: int,
        rejected_row_count: int,
        error_message: str | None,
) -> None:

    client = get_bigquery_client(config)
    table_id = config.table_id("pipeline_execution_log")

    create_sql = f"""
    CREATE TABLE IF NOT EXISTS `{table_id}´(
        execution_id STRING,
        piepline_name STRING,
        started_at_utc TIMESTAMP,
        ended_at_utc TIMESTAMP,
        duration_seconds FLOAT64,
        status STRING,
        source_object_count INT64,
        staging_row_count INT64,
        fact_row_count INT64,
        rejected_row_count INT64,
        error_message STRING
    )
    PARTITION BY DATE(started_at_utc);
    """
    client.query(create_sql, location= config.location).result()

    insert_sql = f"""
    INSERT INTO `{table_id}´(
        execution_id,
        pipeline_name,
        started_at_utc,
        ended_at_utc,
        durqation_seconds,
        status,
        source_object_count,
        staging_row_count,
        fact_row_count,
        rejected_row_count,
        error_message
    )

    VALUES(
        @execution_id,
        'walmart_gcs_bigquery_batch,
        @started_at_utc,
        @ended_at_utc,
        @duration_seconds,
        @status,
        @source_object_count,
        @staging_row_count,
        @fact_row_count,
        @rejected_row_count,
        @error_message
    );
"""

    duration = (ended_at_utc - started_at_utc).total_seconds()
    job_config = bigquery.QueryJobConfig(
        query_parameters = [
            bigquery.ScalarQueryParameter(
                "execution_id", "STRING", execution_id
            ),
            bigquery.ScalarQueryParameter(
                "started_at_utc", "TIMESTAMP", started_at_utc
            ),
            bigquery.ScalarQueryParameter(
                "ended_at_utc", "TIMESTAMP", ended_at_utc
            ),
            bigquery.ScalarQueryParameter(
                "duration_seconds", "FLOAT64", duration
            ),
            bigquery.ScalarQueryParameter(
                "status", "STRING", status
            ),
            bigquery.ScalarQueryParameter(
                "source_object_count", "INT64", source_object_count
            ),
            bigquery.ScalarQueryParameter(
                "staging_row_count", "INT64", staging_row_count
            ),
            bigquery.ScalarQueryParameter(
                "fact_row_count", "INT64", fact_row_count
            ),
            bigquery.ScalarQueryParameter(
                "rejected_row_count", "INT64", rejected_row_count
            ),
            bigquery.ScalarQueryParameter(
                "error_message", "STRING", error_message
            ),      
        ]
    )

    client.query(
        insert_sql,
        job_config=job_config,
        location=config.location,
    ).result()