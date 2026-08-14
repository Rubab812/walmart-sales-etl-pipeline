from __future__ import annotations
from datetime import date, datetime

DATE_FORMAT = "%Y-%m-%d"

def parse_sales_date(raw_date: str)-> date:
    try:
        return datetime.strptime(raw_date, DATE_FORMAT).date()
    except ValueError as error:
        raise ValueError(
            f"Invalid sales date: {raw_date!r}. "
            f"Expected format {DATE_FORMAT}"
        ) from error

def year_month_key(value: date) -> str:
    """Return a stable key suitable for monthly filenames."""
    return value.strftime("%Y_%m")

print(parse_sales_date("2012-10-26"))