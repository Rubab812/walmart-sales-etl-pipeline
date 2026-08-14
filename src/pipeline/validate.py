from __future__ import annotations
from dataclasses import dataclass
import pandas as pd

@dataclass(frozen= True)
class ValidationResult:
    accepted: pd.DataFrame
    rejected: pd.DataFrame


def standardize_columns(frame: pd.DataFrame) -> pd.DataFrame:

    result = frame.copy()
    result.columns = (
        result.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_", regex = False)
    )
    return result

def parse_boolean(series: pd.Series) -> pd.Series:
    return(
        series.astype("string")
        .str.strip()
        .str.lower()
        .map({"true": True, "false": False})
        .astype("boolean")
    )

def add_reason(reasons: pd.Series, mask: pd.Series, messsage: str) -> None:

    existing = reasons.loc[mask]
    separator = existing.ne("").map({True: "|", False: ""})
    reasons.loc[mask] = existing  + separator + messsage

def split_result(
        frame: pd.DataFrame,
        reasons: pd.Series,
        source_file: str,
) -> ValidationResult:

    accepted = frame.loc[reasons.eq("")].copy()
    rejected = frame.loc[reasons.ne("")].copy()
    rejected["rejection_reason"] = reasons.loc[reasons.ne("")]
    rejected["source_file"] = source_file
    rejected["rejected_at_utc"] = pd.Timestamp.now(tz="UTC").isoformat()
    return ValidationResult(accepted, rejected)

def validate_sales(raw: pd.DataFrame, source_file: str) -> ValidationResult:
    sales = standardize_columns(raw)
    required = {"store", "dept", "date", "weekly_sales", "isholiday"}
    missing = required - set(sales.columns)
    if missing:
        raise ValueError(
            f"{source_file} is missing columns: {sorted(missing)}"
        )
    sales["store"] = pd.to_numeric(sales["store"], errors="coerce").astype("Int64")
    sales["dept"] = pd.to_numeric(sales["dept"], errors="coerce").astype("Int64")
    sales["date"] = pd.to_datetime(sales["date"], errors="coerce")
    sales["weekly_sales"] = pd.to_numeric(sales["weekly_sales"], errors="coerce")
    sales["is_holiday"] = parse_boolean(sales["isholiday"])
    sales = sales.drop(columns=["isholiday"])

    reasons = pd.Series("", index=sales.index, dtype="string")
    add_reason(reasons, sales["store"].isna(), "Invalid store")
    add_reason(reasons, sales["dept"].isna(), "Invalid department")
    add_reason(reasons, sales["date"].isna(), "Invalid date")
    add_reason(reasons, sales["weekly_sales"].isna(), "Invalid weekly_sales")
    add_reason(reasons, sales["is_holiday"].isna(), "Invalid holiday flag")
    add_reason(
        reasons,
        sales.duplicated(["store", "dept","date"], keep=False),
        "Duplicate store-dept-date key",
    )
    return split_result(sales, reasons, source_file)

def validate_stores(raw: pd.DataFrame) -> ValidationResult:

    stores = standardize_columns(raw)
    stores["store"] = pd.to_numeric(stores["store"], errors= "coerce"). astype("Int64")
    stores["type"] = stores["type"]. astype("string").str.strip().str.upper()
    stores["size"] = pd.to_numeric(stores["size"], errors= "coerce"). astype("Int64")

    reasons = pd.Series("", index= stores.index, dtype= "string")
    add_reason(reasons, stores["store"].isna(), "Invalid store")
    add_reason(reasons, ~stores["type"].isin(["A", "B", "C"]), "Invalid type")
    add_reason(reasons, stores["size"].isna() | stores ["size"].le(0), "Invalid size")
    add_reason(reasons, stores.duplicated(["store"], keep= False), "Duplicate store key",)

    return split_result(stores, reasons, "stores.csv")


def validate_features(raw: pd.DataFrame) -> ValidationResult:

    features = standardize_columns(raw)
    features["store"] = pd.to_numeric( features["store"], errors = "coerce").astype("Int64")
    features["date"] = pd.to_datetime(features["date"], errors = "coerce")

    numeric_columns = [
        "temperature",
        "fuel_price",
        "markdown1",
        "markdown2",
        "markdown3",
        "markdown4",
        "markdown5",
        "cpi",
        "unemployment",
    ]

    for column in numeric_columns:
        features[column] = pd.to_numeric(features[column], errors= "coerce")

    features["is_holiday"] = parse_boolean(features["isholiday"])
    features = features.drop(columns="isholiday")

    reasons = pd.Series("", index= features.index, dtype= "string")
    add_reason(reasons, features["store"].isna(), "Invalid store")
    add_reason(reasons, features["date"].isna(), "Invalid date")
    add_reason(reasons, features["is_holiday"].isna(), "Invalid holiday flag")
    add_reason(reasons, features["fuel_price"].notna() & features["fuel_price"].lt(0), "Negative fuel price")
    add_reason(reasons, features.duplicated(["store", "date"], keep= False), "Duplicate store-date key",)

    return split_result(features, reasons, "features.csv")