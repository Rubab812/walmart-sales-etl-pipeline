from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import pandas as pd

PROJECT_ROOT=Path(__file__).resolve().parents[2]

RAW_DIRECTORY=PROJECT_ROOT / "data"/"raw"/"walmart"

STAGED_DIRECTORY= PROJECT_ROOT/"data"/"staged"

REJECTED_DIRECTORY=PROJECT_ROOT/"data"/"rejected"

SUMMARY_FILE=(
    PROJECT_ROOT / "data" / "processed" / "day03_validation_summary.csv"
)

@dataclass(frozen=True)
class ValidationResult:
    accepted: pd.DataFrame
    rejected: pd.DataFrame


def standardize_columns(frame: pd.DataFrame) ->pd.DataFrame:
    result = frame.copy()
    result.columns = (
        result.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_", regex =False)
    )
    return result

def parse_boolean_series(series: pd.Series) ->pd.Series:
    normalized = series.astype("string").str.strip().str.lower()
    return normalized.map({"true": True, "false": False}).astype("boolean")

def add_reason(
        reasons: pd.Series,
        mask: pd.Series,
        message: str,
)->None:
    existing = reasons.loc[mask]
    separator = existing.ne("").map({True: " | ", False: ""})
    reasons.loc[mask] = existing+separator+message

def finalize_validation(
        frame: pd.DataFrame,
        reasons: pd.Series,
        source_file: str,
)-> ValidationResult:

    accepted = frame.loc[reasons.eq("")].copy()
    rejected = frame.loc[reasons.ne("")].copy()

    rejected["rejection_reason"] = reasons.loc[reasons.ne("")]
    rejected["source_file"] = source_file
    rejected["rejected_at_utc"]=pd.Timestamp.now(tz="UTC").isoformat()

    return ValidationResult(accepted=accepted, rejected=rejected)

def clean_sales(raw: pd.DataFrame) ->ValidationResult:

    sales = standardize_columns(raw)
    sales["store"] = pd.to_numeric(sales["store"], errors = "coerce").astype("Int64")
    sales["dept"] = pd.to_numeric(sales["dept"], errors = "coerce").astype("Int64")
    sales["date"] = pd.to_datetime(sales["date"], errors = "coerce") 
    sales["weekly_sales"] = pd.to_numeric(sales["weekly_sales"], errors = "coerce").astype("Int64")

    sales["is_holiday"] = parse_boolean_series(sales["isholiday"])
    sales=sales.drop(columns=["isholiday"])


    reasons = pd.Series("", index=sales.index, dtype="string")
    add_reason(reasons, sales["store"].isna(), "Missing or invalid store")
    add_reason(reasons, sales["dept"].isna(), "Missing or invalid department")
    add_reason(reasons, sales["date"].isna(), "Missing or invalid date")
    add_reason(reasons, sales["weekly_sales"].isna(), "Missing or invalid weekly sales")
    add_reason(reasons, sales["is_holiday"].isna(), "Missing or invalid holiday flag")

    duplicate_key = sales.duplicated(
        subset = ["store", "dept", "date"],
        keep = False,
    )
    add_reason(reasons, duplicate_key, "Duplicate store-dept-date key")

    return finalize_validation(sales,reasons, "train.csv")


def clean_stores(raw: pd.DataFrame) -> ValidationResult:
    stores = standardize_columns(raw)
    stores["store"] = pd.to_numeric(stores["store"], errors = "coerce").astype("Int64")
    stores["size"] = pd.to_numeric(stores["size"], errors = "coerce").astype("Int64")
    stores["type"] =(stores["type"].astype("string").str.strip().str.upper())

    reasons = pd.Series("", index = stores.index, dtype= "string")
    add_reason(
        reasons,
        ~stores["type"].isin(["A","B","C"]),
        "Store type must be A, B, or C",
    )
    add_reason(
        reasons,
        stores["size"].isna() | stores["size"].le(0),
        "Store size must be greater than zero",
    )
    add_reason(
        reasons,
        stores.duplicated(["store"], keep=False),
        "Duplicate store key",
    )

    return finalize_validation(stores, reasons, "stores.csv")

def clean_features(raw: pd.DataFrame) -> ValidationResult:

    features = standardize_columns(raw)
    features["store"] = pd.to_numeric(features["store"], errors="coerce").astype("Int64")
    features["date"] = pd.to_datetime(features["date"], errors="coerce")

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
        features[column] = pd.to_numeric(features[column], errors="coerce")


    features["is_holiday"] = parse_boolean_series(features["isholiday"])
    features = features.drop(columns=["isholiday"])

    reasons = pd.Series("", index=features.index, dtype="string")

    add_reason(reasons, features["store"].isna(), "Missing or invalid store")
    add_reason(reasons, features["date"].isna(), "Missing or invalid date")
    add_reason(reasons,features["is_holiday"].isna(),"Missing or invalid holiday flag",)
    add_reason(reasons,features["fuel_price"].notna() & features["fuel_price"].lt(0),"Fuel price cannot be negative",)
    add_reason(reasons,features["cpi"].notna() & features["cpi"].lt(0),"CPI cannot be negative",)
    add_reason(reasons,features["unemployment"].notna() & features["unemployment"].lt(0),"Unemployment cannot be negative",)
    add_reason(reasons,features.duplicated(subset=["store","date"], keep=False),"Duplicate store-date key",)

    return finalize_validation(features, reasons,"features.csv")


def write_result(
        result: ValidationResult,
        staged_name = str,
        rejected_name = str,
) -> None:
    STAGED_DIRECTORY.mkdir(parents = True, exist_ok=True)
    REJECTED_DIRECTORY.mkdir(parents=True, exist_ok=True)

    result.accepted.to_csv(
        STAGED_DIRECTORY / staged_name,
        index = False,
        date_format= "%Y-%m-%d",
    )

    result.rejected.to_csv(
            REJECTED_DIRECTORY / rejected_name,
            index = False,
            date_format= "%Y-%m-%d",
        )


def main()-> None:

    source_frames = {
        "sales": pd.read_csv(
            RAW_DIRECTORY / "train.csv",
            dtype="string",
            keep_default_na=True,
        ),
        "stores": pd.read_csv(
            RAW_DIRECTORY / "stores.csv",
            dtype="string",
            keep_default_na=True,
        ),
        "features": pd.read_csv(
            RAW_DIRECTORY / "features.csv",
            dtype="string",
            keep_default_na=True,
        ),
    }


    results = {
        "sales" : clean_sales(source_frames["sales"]),
        "stores" : clean_stores(source_frames["stores"]),
        "features" : clean_features(source_frames["features"]),
    }

    write_result(
        results["sales"],
        "stg_sales.csv",
        "rejected_sales.csv"
    )
    
    write_result(
        results["stores"],
        "stg_stores.csv",
        "rejected_stores.csv"
    )
                
    write_result(
        results["features"],
        "stg_features.csv",
        "rejected_features.csv"
    )


    summary_records = []

    for name, result in results.items():
        extracted = len(source_frames[name])
        accepted = len(result.accepted)
        rejected = len(result.rejected)
        summary_records.append(
            {
                "dataset": name,
                "extracted_rows": extracted,
                "accepted_rows": accepted,
                "rejected_rows": rejected,
                "acceptance_rate_percent": round(
                    100* accepted / extracted if extracted else 0,
                    2,
                ),
            }
        )

    SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(summary_records).to_csv(SUMMARY_FILE, index=False)

    print("Day 3 staging pipeline completed.")
    print(pd.DataFrame(summary_records).to_string(index=False))


if __name__ == "__main__":
    main()