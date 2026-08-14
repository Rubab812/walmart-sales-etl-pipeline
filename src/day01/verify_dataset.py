from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATE_DIRECTORY = PROJECT_ROOT / "data" / "raw" / "walmart"

REQUIRED_FILES = {
    "train.csv",
    "stores.csv",
    "features.csv",
}

def verify_dataset() -> None:

    if not RAW_DATE_DIRECTORY.exists():
        raise FileNotFoundError(
            f"Raw data directory not found at {RAW_DATE_DIRECTORY}."
        )

    available_files = {
        path.name for path in RAW_DATE_DIRECTORY.glob("*.csv")
                       }
    missing_files = REQUIRED_FILES - available_files

    if missing_files:
        formatted_files = "\n".join(
            f" - {name}" for name in sorted(missing_files)
        )
        raise FileNotFoundError(
            f"Missing required files:\n{formatted_files}"
        )

    print ("Dataset verification successful.")

    for filename in sorted(REQUIRED_FILES):
        file_path = RAW_DATE_DIRECTORY / filename
        size_mb = file_path.stat().st_size / 1_048_576
        print(f"{filename}: {size_mb:.2f} MB")


if __name__ == "__main__":
    verify_dataset()

