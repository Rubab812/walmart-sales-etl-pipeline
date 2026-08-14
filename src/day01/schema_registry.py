EXPECTED_SCHEMAS: dict[str, set[str]] = {
    "train.csv": {
        "Store",
        "Dept",
        "Date",
        "Weekly_Sales",
        "IsHoliday",
    },
    "stores.csv": {
        "Store",
        "Type",
        "Size",
    },
    "features.csv": {
        "Store",
        "Date",
        "Temperature",
        "Fuel_Price",
        "MarkDown1",
        "MarkDown2",
        "MarkDown3",
        "MarkDown4",
        "MarkDown5",
        "CPI",
        "Unemployment",
        "IsHoliday",
    },

}