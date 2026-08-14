from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class PipelineConfig:


    project_root: Path
    monthly_sales_directory: Path
    stores_file: Path
    features_file: Path
    processed_directory: Path
    rejected_directory: Path
    log_directory: Path
    database_path: Path
    execution_log_csv: Path
    archive_directory: Path

    @classmethod

    def from_project_root(cls, project_root: Path) -> "PipelineConfig":
        root = project_root.resolve()
        return cls(
            project_root=root,
            monthly_sales_directory=(
                root / "data" / "staged" / "monthly_sales"
            ),
            stores_file=root / "data" / "raw" / "walmart" / "stores.csv",
            features_file=(
                root / "data" / "raw" / "walmart" / "features.csv"
                ),
            processed_directory=root / "data" / "processed",
            rejected_directory=root / "data" / "rejected" / "incremental",
            log_directory=root / "logs",
            database_path=(
                root / "data" / "processed" / "walmart_incremental.db"
                ),
            execution_log_csv=(
                root / "data" / "processed" / "pipeline_execution_log.csv"
            ),
            archive_directory=(root / "data" / "archive" / "monthly_sales"

            ),
        )

    def create_directories(self) -> None:

        for directory in (
            self.processed_directory,
            self.rejected_directory,
            self.log_directory,
            self.archive_directory,

        ):  
            directory.mkdir(parents=True, exist_ok=True)
            