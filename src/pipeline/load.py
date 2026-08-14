from __future__ import annotations
import sqlite3
from pathlib import Path
import pandas as pd

def initialize_database(database_path: Path)->None:

    database_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS processed_source_files (
                source_file TEXT PRIMARY KEY,
                source_sha256 TEXT NOT NULL,
                processed_at_utc TEXT NOT NULL,
                loaded_row_count INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS pipeline_execution_log (
                execution_id TEXT PRIMARY KEY,
                pipeline_name TEXT NOT NULL,
                started_at_utc TEXT NOT NULL,
                ended_at_utc TEXT,
                duration_seconds REAL,
                discovered_files INTEGER NOT NULL,
                processed_files INTEGER NOT NULL,
                skipped_files INTEGER NOT NULL,
                extracted_rows INTEGER NOT NULL,
                accepted_rows INTEGER NOT NULL,
                rejected_rows INTEGER NOT NULL,
                loaded_rows INTEGER NOT NULL,
                status TEXT NOT NULL,
                error_message TEXT
            );
            """
        )


def get_processed_hash(
        database_path: Path,
        source_file: str,
) -> str | None:
    with sqlite3.connect(database_path) as connection:
        row = connection.execute(
            """
            SELECT source_sha256
            FROM processed_source_files
            WHERE source_file = ?
            """,
            (source_file,),
        ).fetchone()
    return row[0] if row else None

def load_fact_and_mark_processed(
        database_path: Path,
        fact: pd.DataFrame,
        source_file: str,
        source_sha256: str,
) -> None:
    with sqlite3.connect(database_path) as connection:
        fact.to_sql(
            "fact_weekly_sales",
            connection,
            if_exists="append",
            index = False,
        )
        connection.execute(
            """
            INSERT INTO processed_source_files (
                source_file,
                source_sha256,
                processed_at_utc,
                loaded_row_count
            )
            VALUES (?, ?, ?, ?);
            """
        ,
        (
            source_file,
            source_sha256,
            pd.Timestamp.now(tz="UTC").isoformat(),len(fact),
        ),
        )

        connection.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS
                ux_fact_store_dept_date
            ON fact_weekly_sales (store, dept, date);
            """
    )

def write_execution_to_database(
        database_path: Path,
        record: dict[str, object],
) -> None:
    columns = list(record)
    placeholders = ", ".join("?" for _ in columns)
    column_sql = ", ".join(columns)
    values = [record[column] for column in columns]

    with sqlite3.connect(database_path) as connection:
        connection.execute(
            f"Insert INTO pipeline_execution_log ({column_sql})"
            f"VALUES ({placeholders})",
            values,
        )