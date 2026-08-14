source_file = "train.csv"
store_number = 1
department_number = 10
weekly_sales = 24950.75
is_holiday = False
error_message = None

""" 
print(f"Source File: {source_file}")
print(f"Store type : {type(store_number).__name__}")
print(f"Department type : {type(department_number).__name__}")
print(f"Weekly Sales type : {type(weekly_sales).__name__}")
print(f"Is Holiday type : {type(is_holiday).__name__}")
print(f"Error Message type : {type(error_message).__name__}") """

raw_store = "45"
raw_sales = "18342.90"

store = int(raw_store)
sales = float(raw_sales)

""" 
print(store + 1)
print(round(sales * 1.110, 2))
 """


def convert_float(raw_value: str, field_name: str) -> float:
    try:
        return float(raw_value)
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"Invalid numeric value for {field_name}: {raw_value!r}"
        ) from error

#print(convert_float("abc", "weekly_sales"))


def clean_column_name(raw_name: str) -> str:
    return (
        raw_name
        .strip()
        .lower()
        .replace(" ", "_")
        .replace("-", "_")
    )

raw_headers = [
    "Store ",
    "Weekly Sales",
    "Fuel-Price",
    "IsHoliday",
]

clean_headers = [clean_column_name(name) for name in raw_headers]
#print(clean_headers)


file_names = [
    "train.csv",
    "stores.csv",
    "features.csv",
    "notes.txt",
]

""" for file_name in file_names : 
    if file_name.lower().endswith(".csv"):
        print(f"CSV source: {file_name}")
    else:
        print(f"Non-CSV source: {file_name}") """


from schema_registry import EXPECTED_SCHEMAS

actual_columns = {
    "Store",
    "Dept",
    "new",
    "Weekly_Sales",
    "IsHoliday",
}

expected_columns = EXPECTED_SCHEMAS["train.csv"]

missing_columns = expected_columns - actual_columns
unexpected_columns = actual_columns - expected_columns

#print(f"Missing columns: {sorted(missing_columns)}")
#print(f"Unexpected columns: {sorted(unexpected_columns)}")


def split_counts(total_rows: int, rejected_rows: int) -> tuple[int, int]:
    accepted_rows = total_rows - rejected_rows
    return accepted_rows, rejected_rows

accepted, rejected = split_counts(1000, 15)
#print(f"Accepted rows: {accepted}, Rejected rows: {rejected}")


from pathlib import Path

raw_directory = Path("data/raw/walmart")
required_files = { "train.csv", "stores.csv", "features.csv"}

for position, file_path in enumerate(
    sorted(raw_directory.iterdir()),
    start = 1,
):
    if not file_path.is_file():
        continue

    if file_path.suffix.lower() != ".csv":
        print(f"{position}: ignored non--csv file {file_path.name}")
        continue

    if file_path.name in required_files:
        print(f"{position}: found required file {file_path.name}")
    else:
        print(f"{position}: found unexpected file {file_path.name}")