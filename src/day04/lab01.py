import pandas as pd

sales = pd.read_csv(
    "data/staged/stg_sales.csv",
    parse_dates = ["date"],
)

stores = pd.read_csv("data/staged/stg_stores.csv")

features = pd.read_csv(
    "data/staged/stg_features.csv",
    parse_dates= ["date"],
)

def require_unique_key(
        frame: pd.DataFrame,
        key_columns: list[str],
        dataset_name: str,
)-> None:

    duplicate_rows = frame.loc[
        frame.duplicated(key_columns, keep=False)
    ]

    if not duplicate_rows.empty:
        raise ValueError(
            f"{dataset_name} has {len(duplicate_rows)} duplicate-key rows "
            f" for {key_columns}"
        )

    require_unique_key(sales, ["store", "dept", "date"], "sales")
    require_unique_key(stores, ["store"], "stores")
    require_unique_key(features, ["store","date"], "features")


sales_store_keys = set(sales["store"].dropna().astype(int))
store_dimension_keys = set(stores["store"]. dropna().astype(int))

missing_store_keys = sales_store_keys - store_dimension_keys
#print("Missing dimension stores: ", sorted(missing_store_keys))

sales_store_dates = sales[["store", "date"]].drop_duplicates()
feature_store_dates = features [["store", "date"]].drop_duplicates()

coverage = sales_store_dates.merge(
    feature_store_dates,
    on = ["store", "date"],
    how = "left",
    indicator = True,
)

missing_pairs = coverage.loc[coverage["_merge"].eq("left_only")]

#print("Sales store-date pairs:", len(sales_store_dates))
#print("Feature store-date pairs:", len(feature_store_dates))
#print("Missing feature-date pairs:", len(missing_pairs))

sales_for_join = sales.rename(
    columns={"is_holiday": "is_holiday_sales"}
)
features_for_join = features.rename(
    columns={"is_holiday": "is_holiday_features"}
)

joined = sales_for_join.merge(
    stores, on="store", how="left",
    validate= "many_to_one",
    indicator = "store_join_status"
)


joined = joined.merge(
    features_for_join,
    on=["store", "date"],
    how= "left",
    validate="many_to_one",
    indicator="feature_join_status",
)

assert len(joined) == len(sales)
assert "is_holiday_sales" in joined.columns
assert "is_holiday_features" in joined.columns

#print(joined["store_join_status"].value_counts(dropna=False))
#print(joined["feature_join_status"].value_counts(dropna=False))

holiday_mismatch = (
    joined["is_holiday_sales"].notna()
    & joined["is_holiday_features"].notna()
    & joined ["is_holiday_sales"].ne(joined["is_holiday_features"])
)

#print("Holiday mismatches:", int(holiday_mismatch.sum()))

conditions = [
    joined["store_join_status"].ne("both"),
    joined["feature_join_status"].ne("both"),
    holiday_mismatch,
]

messages = [
    "Missing store dimension",
    "Missing sore-date features",
    "Holiday flag mismatch",
]

join_reason = pd.Series("", index = joined.index, dtype = "string")
for mask, message in zip(conditions, messages):
    existing= join_reason.loc[mask]
    seperator = existing.ne("").map({True:" | ", False: "" })
    join_reason.loc[mask] = existing + seperator + message


rejected_join = joined.loc[join_reason.ne("")].copy()
rejected_join["rejection_reason"] = join_reason.loc[
    join_reason.ne("")
]


fact = joined.loc[
    joined["store_join_status"].eq("both")
    & joined["feature_join_status"].eq("both")
    & ~holiday_mismatch
].copy()

fact["is_holiday"] = fact["is_holiday_sales"].astype("boolean")

markdown_columns = [
    "markdown1",
    "markdown2",
    "markdown3",
    "markdown4",
    "markdown5", 
]

fact["markdown_total"] = (
    fact[markdown_columns]
    .astype("Float64")
    .fillna(0)
    .sum(axis=1)
)

fact["sales_per_1000_sq_ft"] = (
    fact["weekly_sales"] / fact["size"]*1000
)

fact["sales_year"] = fact["date"].dt.year.astype("Int64")
fact["sales_month"] = fact["date"].dt.month.astype("Int64")
fact["sales_quarter"] = fact["date"].dt.quarter.astype("Int64")
fact["year_month"] = fact["date"].dt.to_period("M").astype("string")


monthly_store = (
    fact
    .groupby(
        ["store", "type", "year_month"],
        as_index = False,
        dropna = False,
    )
    .agg(
        total_sales=("weekly_sales", "sum"),
        average_weekly_sales=("weekly_sales", "mean"),
        department_week_count=("weekly_sales", "size"),
        holiday_record_count=("is_holiday", "sum"),
        markdown_total=("markdown_total", "sum"),

    )
)

fact["sales_band"] = pd.cut(
    fact["weekly_sales"],
    bins=[float("-inf"), 0, 10_000, 50_000, float("inf")],
    labels = ["Negative", "Under 10K", "10K to 50K", "Over 50K"],
    right = False
)

import sqlite3
from pathlib import Path

output_directory = Path("data/processed")
output_directory.mkdir(parents=True, exist_ok=True)
database_path = output_directory/"walmart_analytics.db"

with sqlite3.connect(database_path) as connection:
    fact.to_sql(
        "fact_weekly_sales",
        connection, 
        if_exists="replace",
        index=False,
    )

    stores.to_sql(
        "dim_store",
        connection,
        if_exists="replace",
        index=False,
    )

    monthly_store.to_sql(
        "agg_monthly_store_sales",
        connection,
        if_exists="replace",
        index=False,
    )

    connection.executescript(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS
        ux_fact_store_dept_date
        ON fact_weekly_sales (store, dept, date);

        CREATE INDEX IF NOT EXISTS
        ix_fact_store_date
        ON fact_weekly_sales(store, date);
        """
    )

#print(database_path)


with sqlite3.connect(database_path) as connection:
    for table_name in[
        "fact_weekly_sales",
        "dim_store",
        "agg_monthly_store_sales",
    ]:

        row_count = connection.execute(
            f"SELECT COUNT (*) FROM {table_name}"
        ).fetchone()[0]
        #print(table_name, row_count)

with sqlite3.connect(database_path) as connection:
    connection.execute(
        """
        CREATE INDEX IF NOT EXISTS
        ix_monthly_year_month
        ON agg_monthly_store_sales(year_month);
        """
    )
   # print(
    #    connection.execute(
    #        " PRAGMA index_list('agg_monthly_store_sales')"
    #    ).fetchall()
    #)

query = """
        SELECT
            dept,
            ROUND(SUM(weekly_sales),2) as total_sales,
            COUNT(*) as record_count
        FROM fact_weekly_sales
        WHERE sales_year >= ?
        GROUP BY dept
        ORDER BY total_sales DESC
        LIMIT ?;
"""

# with sqlite3.connect(database_path) as connection:
#     rows = connection.execute(query, (2011, 10)).fetchall()

ranking_query = """
WITH ranked AS (
    SELECT
        year_month,
        store,
        total_sales,
        RANK() OVER(
            PARTITION BY year_month
            ORDER BY total_sales DESC
        ) AS sales_rank
    FROM agg_monthly_store_sales
) 
SELECT
    year_month,
    store,
    total_sales,
    sales_rank
FROM ranked
WHERE sales_rank =< 3
ORDER BY year_month, sales_rank;
"""

# with sqlite3.connect(database_path) as connection:
#     rows = connection.execute(ranking_query).fetchmany(20)
#     for row in rows:
#         print(row)

query = """
    SELECT 
        type,
        ROUND(AVG(weekly_sales), 2) AS average_weekly_sales,
        ROUND(AVG(sales_per_1000_sq_ft), 2)
            AS average_sales_per_1000_sq_ft
    FROM fact_weekly_sales
    GROUP BY type
    ORDER BY average_weekly_sales DESC;
"""
with sqlite3.connect(database_path) as connection:
    print(connection.execute(query).fetchall())
