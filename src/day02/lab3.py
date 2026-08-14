import csv
from pathlib import Path

source_file = Path("data/raw/walmart/train.csv")
output_file = Path("data/processed/holiday_sales_sample.csv")
output_file.parent.mkdir(parents=True, exist_ok=True)

with (
    source_file.open("r", encoding="utf-8-sig", newline="") as source,
    output_file.open("w", encoding="utf-8", newline="") as target,
):
    reader = csv.DictReader(source)
    writer = csv.DictWriter(target, fieldnames=reader.fieldnames)
    writer.writeheader()

    for row_number, row in enumerate(reader, start =1):
        if row["IsHoliday"].strip().lower() == "true":
            writer.writerow(row)
        if row_number == 10_000:
            break

print(output_file)
