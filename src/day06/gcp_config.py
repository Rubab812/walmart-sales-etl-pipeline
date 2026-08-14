from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv


@dataclass(frozen = True)
class GCPConfig:
    project_id: str
    bucket_name: str
    dataset_id: str
    location: str

    def table_id(self, table_name: str) -> str:
        return f"{self.project_id}.{self.dataset_id}.{table_name}"


def load_gcp_config() -> GCPConfig:

    load_dotenv()
    values = {
        "GCP_PROJECT_ID": os.getenv("GCP_PROJECT_ID"),
        "GCS_BUCKET_NAME": os.getenv("GCS_BUCKET_NAME"),
        "BIGQUERY_DATASET_ID": os.getenv("BIGQUERY_DATASET_ID"),
        "GCP_LOCATION": os.getenv("GCP_LOCATION", "EU"),
    }
    missing = [name for name, value in values.items() if not value]

    if missing:
        raise ValueError(
            "Missing environment variables: "+", ".join(missing)
        )

    return GCPConfig(
        project_id = str(values["GCP_PROJECT_ID"]),
        bucket_name= str(values["GCS_BUCKET_NAME"]), 
        dataset_id= str(values["BIGQUERY_DATASET_ID"]),
        location=str(values["GCP_LOCATION"])
    )