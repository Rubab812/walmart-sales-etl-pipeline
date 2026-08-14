from __future__ import annotations
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from bigquery_utils import(
    ensure_dataset,
    get_table_row_count,
    load_csv_object_to_staging,
    run_target_transformations,
    write_execution_log,
)

from gcp_config import load_gcp_config
from gcs_utils import (
    archive_object,
    upload_csv_files,
    verify_bucket,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOCAL_SOURCE_DIRECTORY = PROJECT_ROOT / "data" / "raw" / "walmart"

def run_pipeline() -> None:
    config = load_gcp_config()
    execution_id = uuid4().hex
    started_at = datetime.now(timezone.utc)
    ended_at = started_at
    status = "RUNNING"
    error_message: str | None = None
    source_objects: list[str] = []
    staging_row_count = 0
    fact_row_count = 0
    rejected_row_count = 0

    try:
        verify_bucket(config)
        ensure_dataset(config)

        source_objects = upload_csv_files(
            config,
            LOCAL_SOURCE_DIRECTORY,
            destination_prefix="raw/walmart",
        )

        for object_name in source_objects:
            loaded_rows = load_csv_object_to_staging(config, object_name)
            staging_row_count += loaded_rows
            print(f"Loaded {loaded_rows:,} rows from {object_name}")


        run_target_transformations(config)
        fact_row_count = get_table_row_count(config, "fact_weekly_sales")
        rejected_row_count = get_table_row_count(config, "rejected_sales")

        for object_name in source_objects:
            archived_name = archive_object(config, object_name)
            print(f"Archived {object_name} as {archived_name}")

        status = "SUCCESS"

    except Exception as error:
        status = "FAILED"
        error_message = str(error)
        raise

    finally:
        ended_at =datetime.now(timezone.utc)
        try:
            write_execution_log(
                config= config,
                executionn_id = execution_id,
                started_at_utc = started_at,
                ended_at_utc= ended_at,
                status=status,
                source_object_count=len(source_objects),
                staging_row_count = staging_row_count,
                fact_row_count=fact_row_count,
                rejected_row_count=rejected_row_count,
                error_message=error_message,
            )
        except Exception as logging_error:
            print(f"Unable to write BigQuery execution log:{logging_error}")
    print(
        f"Pieplien {status}: fact_rows = {fact_row_count:,},"
        f"rejected_rows = {rejected_row_count:,}"
    )


if __name__ == "__main__":
    run_pipeline()