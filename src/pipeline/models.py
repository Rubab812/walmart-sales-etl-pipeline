from __future__ import annotations
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from uuid import uuid4


@dataclass
class RunMetrics:
    execution_id: str
    pipeline_name: str
    started_at_utc: str
    ended_at_utc: str | None = None
    duration_seconds: float | None = None
    discovered_files: int = 0
    processed_files: int = 0
    skipped_files: int = 0
    extracted_rows: int = 0
    accepted_rows: int = 0
    rejected_rows: int = 0
    loaded_rows: int = 0
    status: str= "RUNNING"
    error_message: str | None = None

    @classmethod
    def start(cls, pipeline_name: str) -> "RunMetrics":

        return cls(
            execution_id=uuid4().hex,
            pipeline_name=pipeline_name,
            started_at_utc=datetime.now(timezone.utc).isoformat(),
        )

    def finish(self, status: str, error_message: str | None = None) -> None:

        ended = datetime.now(timezone.utc)
        started = datetime.fromisoformat(self.started_at_utc)
        self.ended_at_utc = ended.isoformat()
        self.duration_seconds = round((ended - started).total_seconds(), 3)
        self.status = status
        self.error_message = error_message


    def as_record(self) -> dict[str, object]:
        return asdict(self)