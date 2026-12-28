from pathlib import Path

import pandas as pd

from storage.validators import validate_positions, validate_transactions


def read_fund_csv(source_path: Path) -> pd.DataFrame:
    df = pd.read_csv(source_path, dtype={"fund_code": str})

    for column in ("parent_strategy", "child_strategy"):
        if column not in df:
            df[column] = ""
        else:
            df[column] = df[column].astype("string").fillna("")

    for column in df.select_dtypes(include=["string", "object"]):
        df[column] = df[column].str.strip()

    return df


def read_transactions(path: Path) -> pd.DataFrame:
    frame = read_fund_csv(path)
    validate_transactions(frame)
    return frame


def read_positions(path: Path) -> pd.DataFrame:
    frame = read_fund_csv(path)
    validate_positions(frame)
    return frame
