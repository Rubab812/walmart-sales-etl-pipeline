from __future__ import annotations
import hashlib
from pathlib import Path
import pandas as pd
import sqlite3

def discover_monthly_files(directory: Path) -> list[Path]:

    if not directory.exists():
        raise FileNotFoundError(
            f"Monthly source directory does not exist: {directory}"
        )

    files= sorted(directory.glob("sales_????_??.csv"))
    if not files:
        raise FileNotFoundError(
            f"No monthly sales files found in {directory}"
        )

    return files


def sha256_file(file_path: Path, chunk_size: int= 1_048_576) -> str:

    digest = hashlib.sha256()
    with file_path.open("rb") as source:
        while chunk :=source.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()

def read_csv_as_strings(file_path: Path) -> pd.DataFrame:

    if not file_path.exists():
        raise FileNotFoundError(f"Source file not found: {file_path}")

    return pd.read_csv(file_path,dtype="string",keep_default_na=True,)

