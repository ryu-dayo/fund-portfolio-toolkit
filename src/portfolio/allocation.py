import pandas as pd


def summarize_strategies(positions: pd.DataFrame) -> pd.DataFrame:
    names = positions["parent_strategy"].replace("", "Unclassified")

    return calculate_allocation(positions, names)


def calculate_allocation(
    positions: pd.DataFrame,
    groups: pd.Series,
) -> pd.DataFrame:

    if not positions.index.equals(groups.index):
        raise ValueError("Group index does not match positions index")

    if positions["market_value"].isna().any():
        raise ValueError("Missing market value")

    values = positions["market_value"].groupby(groups).sum()
    result = values.reset_index()

    total = values.sum()
    result["weight"] = result["market_value"] / total if total else float("nan")

    return result
