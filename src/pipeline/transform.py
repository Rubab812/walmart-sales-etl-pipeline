from __future__ import annotations
import pandas as pd

def transform_month(
        sales: pd.DataFrame,
        stores: pd.DataFrame,
        features: pd.DataFrame,
        source_file: str,
        source_sha256: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:

    if "is_holiday" not in sales.columns or "is_holiday" not in features.columns:
        raise KeyError("sales and features must contain 'is_holiday'")

    sales_for_join = sales.rename(
        columns = {"is_holiday": "is_holiday_sales"}
    )

    features_for_join = features.rename(
        columns ={"is_holiday": "is_holiday_features"}
    )

    joined = sales_for_join.merge(
        stores, on = "store", how= "left",
        validate = "many_to_one",
        indicator = "store_join_status",
        )

    joined = joined.merge(
        features_for_join, on = ["store", "date"], how = "left",
        validate="many_to_one",
        indicator = "feature_join_status",
    )

    reasons = pd.Series("", index=joined.index, dtype = "string")
    reasons.loc[joined["store_join_status"].ne("both")] = (
        "Missing store dimension"
    )

    missing_features = joined["feature_join_status"]. ne("both")
    existing = reasons.loc[missing_features]
    reasons.loc[missing_features] = (
        existing
        + existing.ne("").map({True: "|", False: ""})
        + "Missing store-date feaures"
    )
    holiday_mismatch = (
        joined["is_holiday_sales"].notna()
        & joined["is_holiday_features"].notna()
        & joined["is_holiday_sales"].ne(joined["is_holiday_features"])
    )

    existing = reasons.loc[holiday_mismatch]
    reasons.loc[holiday_mismatch] = (
           existing
           + existing.ne("").map({True: "|", False: ""})
           + "Holiday flag mismatch"
    )

    rejected= joined.loc[reasons.ne("")].copy()
    rejected["rejection_reason"] = reasons.loc[reasons.ne("")]
    rejected["source_file"] = source_file
    rejected["rejected_at_utc"] = pd.Timestamp.now(tz = "UTC").isoformat()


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
        fact[markdown_columns].astype("Float64").fillna(0).sum(axis=1)
    )

    fact["sales_per_1000_sq_ft"] = ( fact["weekly_sales"] / fact["size"] * 1000 )
    fact["sales_year"] = fact["date"].dt.year
    fact["sales_month"] = fact["date"].dt.month
    fact["sales_quarter"] = fact["date"].dt.quarter
    fact["sales_year"] = fact["date"].dt.to_period("M").astype("string")
    fact["source_file"] = source_file
    fact["source_sha256"] = source_sha256
    fact["loaded_at_utc"] = pd.Timestamp.now(tz="UTC").isoformat()

    fact = fact.drop(
        columns = [
            "is_holiday_sales",
            "is_holiday_features",
            "store_join_status",
            "feature_join_status",
        ]
    )

    return fact, rejected