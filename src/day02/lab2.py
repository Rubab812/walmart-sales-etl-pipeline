import csv
from pathlib import Path

source_file = Path("data/raw/walmart/train.csv")
output_file = Path("data/processed/sales_sample.csv")
output_file.parent.mkdir(parents=True, exist_ok=True)

output_fields = ["Store", "Dept", "Date", "Weekly_Sales"]

with (
    source_file.open("r", encoding="utf-8-sig", newline="") as source,
    output_file.open("w", encoding="utf-8", newline="") as target,
):
    reader = csv.DictReader(source)
    writer = csv.DictWriter(target, fieldnames=output_fields)
    writer.writeheader()

    for row_number, row in enumerate(reader, start =1):
        writer.writerow({field: row[field] for field in output_fields})
        if row_number == 100:
            break

print(output_file)
