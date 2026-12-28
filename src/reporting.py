from collections.abc import Iterable

import pandas as pd

from portfolio.allocation import summarize_strategies

_CELL_WIDTH = 12
_DEFAULT_SEPARATOR = "-" * 30


def render_label_value_pairs(
    pairs: list[tuple[str, float]],
    separator: str = _DEFAULT_SEPARATOR,
) -> None:

    for label, value in pairs:
        print(f"{label:<{_CELL_WIDTH}}{value:>{_CELL_WIDTH}.2f}")
    print(separator)


def render_valuation_totals(
    frame: pd.DataFrame,
    metrics: dict[str, str] | None = None,
    separator: str = _DEFAULT_SEPARATOR,
) -> None:

    default_metrics = {
        "Total Value": "market_value",
        "Unrealized P&L": "unrealized_pnl",
        "Cumulative P&L": "cumulative_pnl",
    }
    metrics = metrics or default_metrics

    totals: list[tuple[str, float]] = []
    for label, column in metrics.items():
        if column not in frame:
            continue
        totals.append((label, round(float(frame[column].sum()), 2)))

    render_label_value_pairs(totals, separator=separator)


def render_missing_prices(
    fund_codes: Iterable[object],
    separator: str = _DEFAULT_SEPARATOR,
) -> None:
    codes = ", ".join(str(code) for code in fund_codes)
    print(f"No price available for active fund(s): {codes}")
    print("Valuation was skipped.")
    print(separator)


def render_amount_breakdown(
    frame: pd.DataFrame,
    amount_column: str = "market_value",
    percentage_label: str = "weight",
    separator: str = _DEFAULT_SEPARATOR,
) -> None:

    if frame.empty:
        print("No rows available for breakdown.")
        print(separator)
        return

    if amount_column not in frame:
        raise KeyError(f"Column {amount_column!r} is missing from the DataFrame.")

    total_amount = frame[amount_column].sum()
    if total_amount == 0:
        print("Total amount is zero; percentage breakdown is undefined.")
        print(separator)
        return

    columns = [frame.columns[0], amount_column, percentage_label]
    rows = frame.loc[frame[amount_column] > 0, columns]
    for label, amount, weight in rows.itertuples(index=False, name=None):
        print(
            f"{label!s:<{_CELL_WIDTH}}"
            f"{amount:>{_CELL_WIDTH}.2f}"
            f"{weight:>{_CELL_WIDTH}.2%}"
        )
    print(separator)


def render_portfolio_report(positions: pd.DataFrame) -> None:
    exchange = positions["fund_code"].str.contains(".", regex=False, na=False)
    missing = positions["holding_units"].gt(0) & (
        positions["price_per_unit"].isna() | positions["market_value"].isna()
    )

    print(_DEFAULT_SEPARATOR)
    for label, mask, show_returns in (
        ("OTC funds", ~exchange, True),
        ("Exchange-traded funds", exchange, False),
    ):
        frame = positions.loc[mask]
        if frame.empty:
            continue
        print(label)
        missing_codes = positions.loc[mask & missing, "fund_code"].unique()
        if missing_codes.size:
            render_missing_prices(missing_codes)
            continue

        metrics = {"Total Value": "market_value"}
        if show_returns:
            if frame["unrealized_pnl"].notna().all():
                metrics["Holding P&L"] = "unrealized_pnl"
            else:
                print("Holding P&L unavailable: missing cost data.")
            if frame["cumulative_pnl"].notna().all():
                metrics["Cumulative P&L"] = "cumulative_pnl"
            else:
                print("Cumulative P&L unavailable: incomplete data.")
        render_valuation_totals(frame, metrics=metrics)

    if missing.any():
        print("Strategy summary skipped because some prices are missing.")
        return
    print("Strategies")
    render_amount_breakdown(summarize_strategies(positions))
