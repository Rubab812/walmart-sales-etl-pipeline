from pathlib import Path
import pandas as pd

raw_directory = Path("data/raw/walmart")

sales_raw = pd.read_csv(
    raw_directory / "train.csv",
    dtype= "string",
    keep_default_na=True,
)

stores_raw = pd.read_csv(
    raw_directory / "stores.csv",
    dtype= "string",
    keep_default_na=True,
)

features_raw = pd.read_csv(
    raw_directory / "features.csv",
    dtype= "string",
    keep_default_na=True,
)

for name, frame in {
    "sales" : sales_raw,
    "stores": stores_raw,
    "features": features_raw,
}.items():

    #print(f"{name.upper()}")
    #print("shape:", frame.shape)
    #print("columns:", frame.columns.tolist())
    #print(frame.head(3).to_string(index=False))

    #print (sales_raw.isna().sum())
    #print(stores_raw.nunique(dropna=False))
    #print(features_raw[["MarkDown1", "MarkDown2", "CPI"]].isna().sum())



    sales_dates = pd.to_datetime(
        sales_raw["Date"],
        errors="coerce",
    )

    #print("Minimum date:", sales_dates.min())
    #print("Maximum date:", sales_dates.max())
    #print("Invalid dates:", sales_dates.isna().sum())

sales = sales_raw.copy()

sales["Store"] = pd.to_numeric(sales["Store"], errors="coerce")
sales["Dept"] = pd.to_numeric(sales["Dept"], errors="coerce")
sales["Date"] = pd.to_datetime(sales["Date"], errors="coerce")
sales["Weekly_Sales"] = pd.to_numeric(sales["Weekly_Sales"], errors="coerce")
sales["IsHoliday"] = sales["IsHoliday"].str.strip().str.lower().map({"true": True, "false": False})

selected = sales.loc[
    (sales["Store"] == 1)
    & (sales["Dept"] == 10)
    & (sales["Date"] >= "2011-01-01"),
    ["Store", "Dept", "Date", "Weekly_Sales", "IsHoliday"],
].copy()

selected = selected.sort_values(
    ["Weekly_Sales", "Date"],
    ascending=[False, True],
)
#print(selected.head(10).to_string(index=False))


store_five_2012 = (
    sales.loc[
        (sales["Store"] == 5)
        & (sales["Date"].dt.year == 2012),
        ["Store", "Dept", "Date", "Weekly_Sales"],
    ]
    .sort_values("Weekly_Sales", ascending = False)
    .head(20)
)

#print(store_five_2012.to_string(index = False))

def standardize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result.columns = (
        result.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
    )
    return result

sales = standardize_columns(sales_raw)
#print(sales.columns.to_list())

sales["store"] = pd.to_numeric(
    sales["store"],
    errors = "coerce",
).astype("Int64")

sales["dept"] = pd.to_numeric(
    sales["dept"],
    errors = "coerce",
).astype("Int64")

sales["date"] = pd.to_datetime(
    sales["date"],
    errors = "coerce",
)

sales["weekly_sales"] = pd.to_numeric(
    sales["weekly_sales"],
    errors = "coerce",
)

sales["isholiday"] = pd.to_numeric(
    sales["isholiday"]
    .astype("string")
    .str.strip()
    .str.lower()
    .map({"true": True, "false": False})
    .astype("boolean")
)

#sales = sales.drop(columns="[isholiday]")

stores= standardize_columns(stores_raw)
stores["store"] = pd.to_numeric(
    stores["store"], errors = "coerce"
).astype("Int64")

stores["size"] = pd.to_numeric(
    stores["size"], errors = "coerce"
).astype("Int64")

stores["type"] =(
    stores["type"].astype("string").str.strip().str.upper()
)



def add_reason(
        reasons: pd.Series,
        mask: pd.Series,
        message: str,
) -> None:
    existing = reasons.loc[mask]
    seperator = existing.ne("").map({True: "|", False: ""})
    reasons.loc[mask] = existing + seperator + message

reasons = pd.Series("", index=sales.index, dtype = "string")

add_reason(reasons, sales["store"].isna(), "Missing or invalid store")
add_reason(reasons, sales["dept"].isna(), "Missing or invalid department")
add_reason(reasons, sales["date"].isna(), "Missing or invalid date")
add_reason(reasons, sales["weekly_sales"].isna(), "Missing or weekly_sales")
add_reason(reasons, sales.duplicated(["store","dept","date"],keep = False), "Duplicate store-dept-date key", )


accepted_sales = sales.loc[reasons.eq("")].copy()
rejected_sales = sales.loc[reasons.ne("")].copy()
rejected_sales["rejection_reason"] = reasons.loc[reasons.ne("")]
rejected_sales["source_file"] = "train.csv"
rejected_sales["rejected_at_utc"] = pd.Timestamp.now(
tz=
"UTC"
).isoformat()



store_reasons = pd.Series("", index = stores.index, dtype= "string")

add_reason(store_reasons, stores["store"].isna(), "Invalid store")

add_reason(
    store_reasons,
    ~stores["type"].isin(["A","B","C"]),
    "Store type must be A, B, or C",
)
add_reason(
    store_reasons,
    stores["size"].isna() | stores["size"].le(0),
    "Store size must be greater than zero",
)
add_reason(
    store_reasons,
    stores.duplicated(["store"], keep=False),
    "Duplicate store key",
)

store_summary = (
    accepted_sales
    .groupby("store", as_index=False)
    .agg(
        total_sales=("weekly_sales", "sum"),
        average_weekly_sales= ("weekly_sales", "mean"),
        minimum_weekly_sales= ("weekly_sales", "min"),
        maximum_weekly_sales= ("weekly_sales", "max"),
        department_count= ("dept", "nunique"),
        record_count= ("weekly_sales", "size"),
    )
    .sort_values("total_sales", ascending=False)
)

print(store_summary.head(10).to_string(index=False))

monthly_summary = (
    accepted_sales
    .assign(year_month=accepted_sales["date"].dt.to_period("M"))
    .groupby("year_month", as_index=False)
    .agg(
        total_sales=("weekly_sales","sum"),
        average_weekly_sales=("weekly_sales","mean"),
        store_count=("store","nunique"),
        record_count=("weekly_sales","size"),
        )
    )

monthly_summary["year_month"] = monthly_summary[
    "year_month"].astype("string")


department_summary = (
    accepted_sales
    .groupby("dept", as_index=False)
    .agg(
        total_sales=("weekly_sales","sum"),
        average_weekly_sales=("weekly_sales","mean"),
        store_count=("store","nunique"),
        record_count=("weekly_sales","size"),
        )
        .sort_values("total_sales", ascending = False)
    )

