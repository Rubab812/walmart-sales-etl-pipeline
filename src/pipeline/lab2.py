from logging_config import configure_logging
from models import RunMetrics
from pathlib import Path
from config import PipelineConfig

project_root = Path.cwd()
config = PipelineConfig.from_project_root(project_root)

logger = configure_logging(config.log_directory)
metrics = RunMetrics.start("walmart_monthly_local_etl")

logger.info("Pipeline started | execution_id=%s", metrics.execution_id)

metrics.extracted_rows += 1000
metrics.accepted_rows += 995
metrics.rejected_rows += 5
metrics.finish("SUCCESS")

logger.info(
    "Pipeline finished | status=%s | duration=%s",
    metrics.status,
    metrics.duration_seconds,
)