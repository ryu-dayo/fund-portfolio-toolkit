from decimal import Decimal
from typing import Protocol, cast

import pandas as pd


class _TransactionRow(Protocol):
    transaction_type: str
    confirmed_amount: float
    fee: float
    confirmed_units: float


class FundPosition:
    """Track position cost, share count, and cash movements for a single fund."""

    def __init__(self):
        self.total_cost = 0.0
        self.total_shares = Decimal(0)
        self.total_cash_dividends = 0.0
        self.holding_cash_dividends = 0.0
        self.net_trade_cash = 0.0

    def buy(self, cash, shares):
        self.total_cost += cash
        self.total_shares += Decimal(str(shares))
        self.net_trade_cash -= cash

    def sell(self, cash, shares):
        shares_to_sell = Decimal(str(shares))
        if shares_to_sell > self.total_shares:
            raise ValueError("Sell quantity exceeds current share balance")

        sell_ratio = float(shares_to_sell / self.total_shares)
        cost_to_deduct = sell_ratio * self.total_cost
        self.total_cost -= cost_to_deduct
        self.total_shares -= shares_to_sell
        self.holding_cash_dividends -= sell_ratio * self.holding_cash_dividends
        self.net_trade_cash += cash

        if self.total_shares == 0:
            self.total_cost = 0
            self.holding_cash_dividends = 0

    def income(self, cash=0, shares=0):
        if cash and cash > 0:
            self.total_cash_dividends += cash
            self.holding_cash_dividends += cash
        if shares and shares > 0:
            self.total_shares += Decimal(str(shares))

    def average_cost_per_unit(self):
        if self.total_shares == 0:
            return 0.0
        return self.total_cost / float(self.total_shares)


TRANSACTION_SUMMARY_COLUMNS = [
    "fund_code",
    "total_investment_cost",
    "holding_units",
    "average_cost_per_unit",
    "parent_strategy",
    "child_strategy",
    "cash_dividend",
    "cumulative_cash_dividend",
    "net_trade_cashflow",
]


def analyze_transactions(transactions: pd.DataFrame) -> pd.DataFrame:

    ordered = transactions.sort_values(by="trade_date", kind="stable").reset_index(
        drop=True
    )
    grouped = ordered.groupby(["fund_code", "parent_strategy"])

    rows = []
    for (fund_code, parent), frame in grouped:
        position = FundPosition()

        for raw_row in frame.itertuples():
            row = cast(_TransactionRow, raw_row)
            match row.transaction_type:
                case "Buy":
                    position.buy(row.confirmed_amount + row.fee, row.confirmed_units)
                case "Sell":
                    position.sell(row.confirmed_amount, row.confirmed_units)
                case "Income":
                    position.income(row.confirmed_amount, row.confirmed_units)
                case _:
                    raise ValueError(
                        f"Unknown transaction type: {row.transaction_type}"
                        f"fund_code={fund_code}"
                    )

        children = frame["child_strategy"]
        child_strategies = children[children.ne("")].unique()
        if child_strategies.size > 1:
            raise ValueError(
                f"Conflicting child strategies for {fund_code}: {child_strategies}"
            )

        child_strategy = child_strategies[0] if child_strategies.size else ""
        rows.append(
            [
                fund_code,
                position.total_cost,
                float(position.total_shares),
                round(position.average_cost_per_unit(), 4),
                parent,
                child_strategy,
                position.holding_cash_dividends,
                position.total_cash_dividends,
                position.net_trade_cash,
            ]
        )

    return pd.DataFrame(rows, columns=TRANSACTION_SUMMARY_COLUMNS)
