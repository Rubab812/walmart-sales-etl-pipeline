from __future__ import annotations

import csv
from pathlib import Path

def find_csv_files(directory: Path) ->list[Path]:

    if not directory.exists():
        raise FileNotFoundError(
            f"Directory does not exist: {directory}"
        )

    files = sorted(directory.glob("*.csv"))
    if not files:
        raise FileNotFoundError(
            f"No CSV files found in {directory}"
        )
    return files

def read_header(file_path: Path) -> list[str]:

    with file_path.open(
        mode="r",
        encoding = "utf-8-sig",
        newline = "",
    ) as source:
        reader = csv.reader(source)
        return next(reader, [])

def ensure_directory(directory: Path) -> Path:
    directory.mkdir(parents = True, exist_ok=True)
    return directory

def count_data_rows(file_path: Path) -> int:
    with file_path.open(
        mode = "r",
        encoding="utf-8-sig",
        newline = "",
    ) as source:
        reader = csv.reader(source)
        next(reader, None)
        return sum( 1 for _ in reader)
    