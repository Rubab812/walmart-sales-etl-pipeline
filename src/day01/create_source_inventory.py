from __future__ import annotations
import csv
from pathlib import Path

from schema_registry import EXPECTED_SCHEMAS
from datetime import datetime, timezone

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIRECTORY = PROJECT_ROOT / "data" / "raw" / "walmart"

OUTPUT_FILE = (
    PROJECT_ROOT / "data" / "processed"  / "source_inventory.csv"
)

def inspect_csv(file_path: Path) -> dict[str, str | int | float]:
    with file_path.open(
        mode = "r",
        encoding = "utf-8",
        newline = "",
    ) as source:

        reader = csv.reader(source)
        try:
            header = next(reader)
        except StopIteration:
            header = []

        row_count = sum(1 for _ in reader)

    expected = EXPECTED_SCHEMAS.get(file_path.name, set())
    actual = set(header)
    missing = sorted(expected - actual) 
    unexpected = sorted(actual - expected) if expected else []

    if not header:
        status = "Empty or missing header"
    elif missing:
        status = "Missing columns"
    elif unexpected:
        status = "Valid with extra columns"
    elif expected:
        status = "Valid"
    else:
        status = "No registered schema"

    return {
        "source_file": file_path.name,
        "row_count": row_count,
        "column_count": len(header),
        "size_mb": round(file_path.stat().st_size / 1_048_576, 3),
        "schema_status" : status,
        "missing_columns" : "|".join(missing),
        "unexpected_columns": "|".join(unexpected),
    }

def create_inventory() -> Path:

    if not RAW_DIRECTORY.exists():
        raise FileNotFoundError(
            f"Source directory does not exist: {RAW_DIRECTORY}"
        )

    csv_files = sorted(RAW_DIRECTORY.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(
            f"No CSV files found in : {RAW_DIRECTORY}"
        )

    records = [inspect_csv(path) for path in csv_files]
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok = True)


    fieldnames = [
        "source_file",
        "row_count",
        "column_count",
        "size_mb",
        "schema_status",
        "missing_columns",
        "unexpected_columns",
    ]

    with OUTPUT_FILE.open(
        mode= "w",
        encoding = "utf-8",
        newline="", 
    ) as target:
        writer = csv.DictWriter(target, fieldnames= fieldnames)
        writer.writeheader()
        writer.writerows(records)

    return OUTPUT_FILE


if __name__ == "__main__":
    output_path = create_inventory()
    print(f"Inventory written to: {output_path}")