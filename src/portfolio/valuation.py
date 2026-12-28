import pandas as pd

from pricing.models import FundPrice


def attach_fund_prices(
    frame: pd.DataFrame,
    prices: dict[str, FundPrice],
) -> pd.DataFrame:

    frame = frame.copy()
    quotes = frame["fund_code"].map(prices)

    frame["fund_name"] = quotes.map(lambda price: price.fund_name, na_action="ignore")
    frame["price_per_unit"] = quotes.map(
        lambda price: price.price_per_unit, na_action="ignore"
    )
    frame["price_type"] = quotes.map(lambda price: price.price_type, na_action="ignore")
    frame["price_as_of"] = quotes.map(lambda price: price.as_of, na_action="ignore")
    for field in ("nav", "iopv", "premium_rate"):
        frame[field] = quotes.map(
            lambda price, key=field: getattr(price, key), na_action="ignore"
        )

    return frame


def value_positions(
    frame: pd.DataFrame,
    prices: dict[str, FundPrice],
) -> pd.DataFrame:
    result = attach_fund_prices(frame, prices)
    has_position = result["holding_units"] > 0
    current_value = (result["price_per_unit"] * result["holding_units"]).where(
        has_position, 0.0
    )
    result["market_value"] = current_value.round(2)
    if "total_investment_cost" not in result:
        result["total_investment_cost"] = (
            result["average_cost_per_unit"] * result["holding_units"]
        )
    if "cash_dividend" not in result:
        result["cash_dividend"] = 0.0
    else:
        result["cash_dividend"] = result["cash_dividend"].fillna(0.0)

    unrealized_pnl = (
        current_value - result["total_investment_cost"] + result["cash_dividend"]
    ).where(has_position, 0.0)
    result["unrealized_pnl"] = unrealized_pnl.round(2)

    if "net_trade_cashflow" in result:
        cumulative_pnl = (
            current_value
            + result["cumulative_cash_dividend"]
            + result["net_trade_cashflow"]
        )
        result["realized_pnl"] = (cumulative_pnl - unrealized_pnl).round(2)
    else:
        # Manual holdings assume no previous sales unless a realized P&L is supplied.
        if "realized_pnl" not in result:
            result["realized_pnl"] = 0.0
        result["realized_pnl"] = pd.to_numeric(result["realized_pnl"]).fillna(0.0)
        cumulative_pnl = unrealized_pnl + result["realized_pnl"]
    result["cumulative_pnl"] = cumulative_pnl.round(2)

    has_cost = result["total_investment_cost"] > 0
    result["holding_return_pct"] = (
        (unrealized_pnl / result["total_investment_cost"])
        .where(has_cost)
        .where(has_position, 0.0)
        .round(4)
    )

    return result
