from __future__ import annotations
import csv
import logging

from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from typing import TextIO

from date_utils import parse_sales_date, year_month_key
from validation_utils import require_columns

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SOURCE_FILE = PROJECT_ROOT / "data" / "raw" / "walmart" / "train.csv"
OUTPUT_DIRECTORY = (
    PROJECT_ROOT / "data" / "staged" / "monthly_sales" 
)
REJECTED_FILE = (
    PROJECT_ROOT / "data" / "rejected" / "invalid_sales_dates.csv"
)

REQUIRED_COLUMNS = {
    "Store",
    "Dept",
    "Date",
    "Weekly_Sales",
    "IsHoliday",
    }


logging.basicConfig(
    level = logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)

def partition_sales() -> Counter[str]:
    if not SOURCE_FILE.exists():
        raise FileNotFoundError(f"Source file not found: {SOURCE_FILE}")

    OUTPUT_DIRECTORY.mkdir(parents=True, exist_ok=True)
    REJECTED_FILE.parent.mkdir(parents=True, exist_ok=True)

    counts : Counter[str] = Counter()

    with ExitStack() as stack:
        source = stack.enter_context(
            SOURCE_FILE.open(
                mode = "r",
                encoding = "utf-8-sig",
                newline = "",
            )
        )

        reader = csv.DictReader(source)
        require_columns(set(reader.fieldnames or []), REQUIRED_COLUMNS)

        rejected_target = stack.enter_context(
            REJECTED_FILE.open(
                mode = "w",
                encoding = "utf-8",
                newline = "",
            )
        )

        rejected_fields = [*(reader.fieldnames or []), "rejected_reason"]
        rejected_writer = csv.DictWriter(
            rejected_target,
            fieldnames = rejected_fields,
        )
        rejected_writer.writeheader()

        open_targets: dict[str, TextIO] = {}
        writers: dict[str, csv.DictWriter] = {}

        for row_number, row in enumerate(reader, start =2):
            try:
                sales_date = parse_sales_date(row["Date"])
            except ValueError as error:
                rejected_writer.writerow(
                    {**row, "rejection_reason": str(error)}
                )        
                counts["rejected"] += 1
                logger.warning("Rejected source row %s", row_number)
                continue

            month_key = year_month_key(sales_date)

            if month_key not in writers:
                output_path = (
                    OUTPUT_DIRECTORY / f"sales_{month_key}.csv"
                )
                target = stack.enter_context(
                    output_path.open(
                        mode = "w",
                        encoding="utf-8",
                        newline = "",
                    )
                )
                writer = csv.DictWriter(
                    target, 
                    fieldnames=reader.fieldnames,
                )
                writer.writeheader()
                open_targets[month_key] = target
                writers[month_key] = writer
                writers[month_key].writerow(row)
                counts[month_key] +=1
                counts["accepted"] +=1

            _=open_targets
    return counts

if __name__ == "__main__":
    result = partition_sales()
    logger.info("Accepted rows: %s", result["accepted"])
    logger.info("Rejected rows: %s", result["rejected"])
    logger.info(
        "Monthly files created: %s",
        len([key for key in result if key not in {"accepted", "rejected"}]),
    )
