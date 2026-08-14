from __future__ import annotations

import sqlite3
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATABASE_PATH = PROJECT_ROOT / "data" / "processed" / "walmart_analytics.db"

def get_top_departments(
        minimum_year: int,
        row_limit: int = 10,
) ->list [tuple]:

    query="""
        SELECT
            dept,
            ROUND(SUM(weekly_sales), 2) AS total_sales,
            COUNT(*) AS record_count
        FROM fact_weekly_Sales
        WHERE sales_year >=?
        GROUP BY dept
        ORDER BY total_sales DESC
        LIMIT ?;
        """

    with sqlite3.connect(DATABASE_PATH) as connection:
        cursor = connection.execute(query, (minimum_year, row_limit))
        return cursor.fetchall()





if __name__ == "__main__":
    for department, total_sales, record_count in get_top_departments(2011):
        print(
            f"Department {department:>3}: "
            f"sales = {total_sales:>14,.2f}, "
            f"records = {record_count:,}"
        )


