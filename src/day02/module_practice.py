from pathlib import Path
from date_utils import parse_sales_date, year_month_key
from file_utils import find_csv_files, read_header
from validation_utils import parse_boolean

raw_directory = Path("data/raw/walmart")

for file_path in find_csv_files(raw_directory):
    print(file_path.name, read_header(file_path))

sales_date = parse_sales_date("2012-10-26")
print(year_month_key(sales_date))
print(parse_boolean("False"))