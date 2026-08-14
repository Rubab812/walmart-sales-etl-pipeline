from __future__ import annotations
import sqlite3
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
STAGED_DIRECTORY = PROJECT_ROOT / "data" / "staged"
PROCESSED_DIRECTORY = PROJECT_ROOT / "data" / "processed"
REJECTED_DIRECTORY = PROJECT_ROOT / "data" / "rejected"
DATABASE_PATH = PROCESSED_DIRECTORY / "walmart_analytics.db"


def require_unique_key(
        frame: pd.DataFrame,
        key_columns: list[str],
        dataset_name: str,
)-> None:
    duplicate_count = int(frame.duplicated(key_columns, keep=False).sum())
    if duplicate_count:
        raise ValueError(
            f"{dataset_name} contians {duplicate_count} rows with "
            f"duplicate key values: {key_columns}"
        )

def load_staged_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    sales = pd.read_csv(
        STAGED_DIRECTORY / "stg_sales.csv",
        parse_dates = ["date"],
        dtype = {"store": "Int64", "dept": "Int64"},
    )
    stores = pd.read_csv(
        STAGED_DIRECTORY / "stg_stores.csv",
        dtype = {"store": "Int64", "size":"Int64", "type": "string"},
    )

    features = pd.read_csv(
        STAGED_DIRECTORY / "stg_features.csv",
        parse_dates = ["date"],
        dtype = {"store": "Int64"}
    )
    return sales, stores, features


def build_fact_table(
        sales: pd.DataFrame,
        stores: pd.DataFrame,
        features: pd.DataFrame,
)-> tuple[pd.DataFrame, pd.DataFrame]:

    require_unique_key(sales, ["store", "dept", "date"], "sales")
    require_unique_key(stores, ["store"], "stores")
    require_unique_key(features, ["store", "date"], "features")

    if "is_holiday" not in sales.columns or "is_holiday" not in features.columns:
        raise KeyError("sales and features must contain 'is_holiday' ")

    sales_for_join = sales.rename(
        columns = {"is_holiday": "is_holiday_sales"}
    ).copy()

    features_for_join = features.rename(
        columns = { "is_holiday": "is_holiday_features"}
    ).copy()

    joined = sales_for_join.merge(
        stores, on="store", how="left",
        validate = "many_to_one",
        indicator = "store_join_status",
    )

    joined = joined.merge(
        features_for_join, on=["store", "date"], how="left",
        validate = "many_to_one",
        indicator = "feature_join_status",
    )

    reasons = pd.Series("", index = joined.index, dtype = "string")

    missing_store = joined["store_join_status"].ne("both")
    reasons.loc[missing_store] = "Missing store dimension record"

    missing_feature = joined["feature_join_status"].ne("both")
    reasons.loc[missing_store] = reasons.loc[missing_feature].where(
        reasons.loc[missing_feature].eq(""),
        reasons.loc[missing_feature]+"|",
    ) + "Missing store-date feature record"

    holiday_mismatch = (
        joined["is_holiday_sales"].notna()
        & joined["is_holiday_features"].notna()
        & joined["is_holiday_sales"].ne(joined["is_holiday_features"])
        )

    reasons.loc[holiday_mismatch] = reasons.loc[holiday_mismatch].where(
    reasons.loc[holiday_mismatch].eq(""),
    reasons.loc[holiday_mismatch] + " | ",
    ) + "Holiday flag mismatch"

    rejected = joined.loc[reasons.ne("")].copy()
    rejected["rejection_reason"] = reasons.loc[reasons.ne("")]
    rejected["source_file"] = "staged join"
    rejected["rejected_at_utc"] = pd.Timestamp.now(tz="UTC").isoformat()


    fact = joined.loc[reasons.eq("")].copy()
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
        fact["weekly_sales"] / fact["size"] * 1000
    )
    fact["sales_year"] = fact["date"].dt.year.astype("Int64")
    fact["sales_month"] = fact["date"].dt.month.astype("Int64")
    fact["sales_quarter"] = fact["date"].dt.quarter.astype("Int64")
    fact["year_month"] = fact["date"].dt.to_period("M").astype("string")

    fact = fact.drop(
        columns=[
            "is_holiday_sales",
            "is_holiday_features",
            "store_join_status",
            "feature_join_status",
        ]
    )
    return fact, rejected

def create_aggregations(
        fact: pd.DataFrame,
    ) -> tuple[pd.DataFrame, pd.DataFrame]:

    
    monthly_store = (
        fact.groupby(
            ["store", "type", "year_month"],
            as_index=False,
            dropna=False,
        )
        .agg(
            total_sales=("weekly_sales", "sum"),
            average_weekly_sales=("weekly_sales","mean"),
            department_week_count=("weekly_sales","size"),
            holiday_record_count=("is_holiday","sum"),
            markdown_total=("markdown_total","sum"),
        )
        .sort_values(["year_month","store"])
    )
    department = (
            fact.groupby(["dept"], as_index=False)
            .agg(
                total_sales=("weekly_sales","sum"),
                average_weekly_sales=("weekly_sales","mean"),
                store_count=("store","nunique"),
                record_count=("weekly_sales","size"),
            )
            .sort_values("total_sales", ascending=False)
    )
    return monthly_store, department

def load_sqlite(
    fact: pd.DataFrame,
    stores: pd.DataFrame,
    monthly_store: pd.DataFrame,
    department: pd.DataFrame,
) -> None:

    PROCESSED_DIRECTORY.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE_PATH) as connection:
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
        department.to_sql(
            "agg_department_sales",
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
        ON fact_weekly_sales (store, date);
           
        CREATE UNIQUE INDEX IF NOT EXISTS
            ux_dim_store
        ON dim_store (store);
        """
    )

def main() -> None:

    sales, stores, features = load_staged_data()
    fact, rejected = build_fact_table(sales, stores, features)
    monthly_store, department = create_aggregations(fact)

    PROCESSED_DIRECTORY.mkdir(parents=True, exist_ok=True)
    REJECTED_DIRECTORY.mkdir(parents=True, exist_ok=True)

    fact.to_csv(
        PROCESSED_DIRECTORY / "fact_weekly_sales.csv",
        index=False,
        date_format="%Y-%m-%d",
    )

    stores.to_csv(
        PROCESSED_DIRECTORY/"dim_store.csv", 
        index=False,
        )
    
    monthly_store.to_csv(
        PROCESSED_DIRECTORY / "agg_monthly_store_sales.csv",
        index = False,
    )
    
    department.to_csv(
        PROCESSED_DIRECTORY/"agg_department_sales.csv",
        index=False,
        )
    
    rejected.to_csv(
        PROCESSED_DIRECTORY / "rejected_join_records",
        index = False,
        date_format = "%Y-%m-%d",
    )

    load_sqlite(fact, stores, monthly_store, department)

    print(f"Fact rows: {len(fact):,}")
    print(f"Rejected join rows: {len(rejected):,}")
    print(f"SQLite database: {DATABASE_PATH}")

    store_type_monthly = (
            fact
            .groupby(["type", "year_month"], as_index=False)
            .agg(
                total_sales=("weekly_sales","sum"),
                average_weekly_sales=("weekly_sales","mean"),
                store_count=("store","nunique"),
                )
    )


    store_type_monthly.to_csv(
            PROCESSED_DIRECTORY / "agg_store_type_sales.csv",
            index=False,
    )

    with sqlite3.connect(DATABASE_PATH) as connection:
        store_type_monthly.to_sql(
            "agg_store_type_sales",
            connection,
            if_exists= "replace",
            index=False,
    )


if __name__ =="__main__":
    main()
   