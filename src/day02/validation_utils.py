from __future__ import annotations

def require_columns(
        actual_columns: set[str],
        required_columns: set[str],
) -> None:

    missing = required_columns - actual_columns
    if missing:
        raise ValueError(
            "Missing required columns:"
            +",".join(sorted(missing))
        )

def parse_boolean(raw_value: str) -> bool:
    normalized = raw_value.strip().lower()
    if normalized == "true":
        return True
    if normalized == "false":
        return False
    raise ValueError(
        f"Expected 'true' or 'false' , received {raw_value!r}"
    )

def convert_float(raw_value: str, field_name: str) -> float:
    try:
        return float(raw_value)
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"Invalid numeric value for {field_name}: {raw_value!r}"
        ) from error

    
    