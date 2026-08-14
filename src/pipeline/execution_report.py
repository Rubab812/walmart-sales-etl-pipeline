from __future__ import annotations
import csv
from pathlib import Path

def append_execution_csv(
    output_file: Path,
    record: dict[str, object],
) -> None:
   
    output_file.parent.mkdir(parents=True, exist_ok=True)
    write_header = not output_file.exists() or output_file.stat().st_size == 0

    with output_file.open(
        mode="a",
        encoding="utf-8",
        newline="",
    ) as target:
        writer = csv.DictWriter(target, fieldnames=list(record))

        if write_header:
            writer.writeheader()

        writer.writerow(record)