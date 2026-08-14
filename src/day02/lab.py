import csv
from pathlib import Path

source_file = Path("data/raw/walmart/train.csv")

with source_file.open(
    mode = "r",
    encoding = "utf-8-sig",
    newline ="",
) as source:
    reader = csv.DictReader(source)

    for row_number, row in enumerate(reader, start =1):
        print(
            row["Store"],
            row["Dept"],
            row["Date"],
            row["Weekly_Sales"],
        )
        if row_number == 5:
            break