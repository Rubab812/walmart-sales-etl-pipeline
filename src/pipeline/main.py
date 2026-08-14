from __future__ import annotations
from pathlib import Path

from config import PipelineConfig
from execution_report import append_execution_csv
from extract import (
    discover_monthly_files,
    read_csv_as_strings,
    sha256_file,
)
from load import (
    get_processed_hash,
    initialize_database,
    load_fact_and_mark_processed,
    write_execution_to_database,
)
from logging_config import configure_logging
from models import RunMetrics
from transform import transform_month
from validate import (
    validate_sales,
    validate_features,
    validate_stores,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]

def run_pipeline() -> None:
    config = PipelineConfig.from_project_root(PROJECT_ROOT)
    config.create_directories()
    logger = configure_logging(config.log_directory)
    metrics = RunMetrics.start("walmart_monthly_local_etl")

    initialize_database(config.database_path)

    try:
        stores_result = validate_stores(
            read_csv_as_strings(config.stores_file)
        )
        features_result = validate_features(
            read_csv_as_strings(config.features_file)
        )     

        if not stores_result.rejected.empty:
            raise ValueError("stores.csv contains rejected dimension records")
        if not features_result.rejected.empty:
            raise ValueError("features.csv contains rejected feature records")

        source_files = discover_monthly_files(
            config.monthly_sales_directory
        )
        metrics.discovered_files = len(source_files)

        for source_path in source_files:
            source_hash = sha256_file(source_path)
            saved_hash = get_processed_hash(
                config.database_path,
                source_path.name,
            )

            if saved_hash == source_hash:
                metrics.skipped_files += 1
                logger.info("Skipping previously loaded file: %s", source_path.name)
                continue

            if saved_hash and saved_hash != source_hash:
                raise RuntimeError(f"{source_path.name} changed after processing."
                                "Use a controlled reprocessing procedure."
                                )

            logger.info("Processing source file: %s", source_path.name)
            raw_sales = read_csv_as_strings(source_path)
            metrics.extracted_rows += len(raw_sales)

            sales_result = validate_sales(raw_sales, source_path.name)
            metrics.accepted_rows += len(sales_result.accepted)
            metrics.rejected_rows += len(sales_result.rejected)

            if not sales_result.rejected.empty:
                rejected_path = (
                    config.rejected_directory
                    / f"rejected_{source_path.stem}.csv"
                )
                sales_result.rejected.to_csv(rejected_path, index=False)

            fact, join_rejected = transform_month(
                sales=sales_result.accepted,
                stores=stores_result.accepted,
                features=features_result.accepted,
                source_file=source_path.name,
                source_sha256=source_hash,
            )

            if not join_rejected.empty:
                metrics.rejected_rows += len(join_rejected)
                join_rejected.to_csv(
                    config.rejected_directory
                    / f"rejected_join_{source_path.stem}.csv",
                    index=False,
            )
                
            load_fact_and_mark_processed(
                config.database_path,
                fact,
                source_path.name,
                source_hash,
            )

            metrics.loaded_rows += len(fact)
            metrics.processed_files += 1
            logger.info(
                "Loaded %s rows from %s",
                len(fact),
                source_path.name,
            )
        metrics.finish("SUCCESS")
        logger.info("Pipeline completed successfully")

    except Exception as error:
        metrics.finish("FAILED", str(error))
        logger.exception("Pipeline failed")
    finally:
        record = metrics.as_record()

        append_execution_csv(config.execution_log_csv, record)
        write_execution_to_database(config.database_path, record)

    if metrics.status =="FAILED":
        raise RuntimeError(metrics.error_message or "Pipeline failed")
    
if __name__ == "__main__":
    run_pipeline()