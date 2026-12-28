import pandas as pd


def validate_required_fields(
    frame: pd.DataFrame,
    fields: tuple[str, ...],
) -> None:

    missing = set(fields) - set(frame.columns)

    if missing:
        raise ValueError(f"Missing columns: {missing}")

    for field in fields:
        values = frame[field]
        invalid = values.isna() | values.eq("")

        if invalid.any():
            rows = (frame.index[invalid] + 2).tolist()

            raise ValueError(f"Empty field {field!r} at rows {rows}")


def validate_numeric_fields(
    frame: pd.DataFrame,
    fields: tuple[str, ...],
    *,
    allow_negative: pd.Series | None = None,
) -> None:

    for field in fields:
        if pd.api.types.is_bool_dtype(frame[field]):
            raise ValueError(f"Invalid numeric field {field!r}")

        values = pd.to_numeric(frame[field], errors="coerce")

        negative = values.lt(0)
        if allow_negative is not None:
            negative &= ~allow_negative
        invalid = values.isna() | values.abs().eq(float("inf")) | negative

        if invalid.any():
            rows = (frame.index[invalid] + 2).tolist()

            raise ValueError(f"Invalid numeric field {field!r} at rows {rows}")

        frame[field] = values


def validate_transactions(frame: pd.DataFrame) -> None:
    numeric_fields = (
        "confirmed_units",
        "confirmed_amount",
        "fee",
    )

    validate_required_fields(
        frame,
        (
            "fund_code",
            "trade_date",
            "transaction_type",
            *numeric_fields,
        ),
    )

    validate_numeric_fields(frame, numeric_fields)

    dates = pd.to_datetime(
        frame["trade_date"],
        format="%Y-%m-%d",
        errors="coerce",
    )

    invalid = dates.isna()

    if invalid.any():
        rows = (frame.index[invalid] + 2).tolist()
        raise ValueError(f"Invalid trade date at rows {rows}")

    frame["trade_date"] = dates

    is_trade = frame["transaction_type"].isin(["Buy", "Sell"])
    invalid = is_trade & frame["confirmed_units"].eq(0)

    if invalid.any():
        rows = (frame.index[invalid] + 2).tolist()
        raise ValueError(f"Trade units must be positive at rows {rows}")


def validate_positions(frame: pd.DataFrame) -> None:
    numeric_fields = (
        "holding_units",
        "average_cost_per_unit",
    )

    validate_required_fields(
        frame,
        (
            "fund_code",
            *numeric_fields,
        ),
    )

    validate_numeric_fields(frame, ("holding_units",))
    exchange = frame["fund_code"].str.contains(".", regex=False, na=False)
    validate_numeric_fields(frame, ("average_cost_per_unit",), allow_negative=exchange)
