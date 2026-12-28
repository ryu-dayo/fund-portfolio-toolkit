import pandas as pd

from app_paths import TRANSACTION_POSITIONS_PATH


def save_transaction_positions(positions: pd.DataFrame) -> None:

    TRANSACTION_POSITIONS_PATH.parent.mkdir(parents=True, exist_ok=True)

    positions.to_csv(
        TRANSACTION_POSITIONS_PATH,
        index=False,
        encoding="utf-8-sig",
    )
