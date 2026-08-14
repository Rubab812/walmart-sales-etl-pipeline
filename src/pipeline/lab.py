from pathlib import Path
from config import PipelineConfig
import os

project_root = Path.cwd()
config = PipelineConfig.from_project_root(project_root)
config.create_directories()

#print(config.monthly_sales_directory)
#print(config.database_path)
#print(config.execution_log_csv)

raw_override = os.getenv("WALMART_MONTHLY_SOURCE")
monthly_directory = (
    Path(raw_override)
    if raw_override
    else project_root / "data" / "staged" / "monthly_sales"
)