import pandas as pd

from portfolio.valuation import value_positions
from pricing.service import PricingService
from storage.writers import save_transaction_positions
from transactions.analysis import analyze_transactions


def build_portfolio_snapshot(
    transactions: pd.DataFrame,
    manual_positions: pd.DataFrame,
    pricing_service: PricingService,
    *,
    export: bool = False,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Value both position sources using the same quotes."""
    transaction_positions = analyze_transactions(transactions)
    if export:
        save_transaction_positions(transaction_positions)

    active_codes = pd.concat(
        [
            positions.loc[positions["holding_units"] > 0, "fund_code"]
            for positions in (transaction_positions, manual_positions)
        ],
        ignore_index=True,
    )
    prices = pricing_service.get_fund_prices(active_codes)
    transaction_values = value_positions(transaction_positions, prices)
    manual_values = value_positions(manual_positions, prices)
    return transaction_values, manual_values
