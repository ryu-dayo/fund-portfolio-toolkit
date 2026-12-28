from io import StringIO

import pandas as pd
import pytest

from portfolio.valuation import value_positions
from pricing.models import FundPrice
from storage.readers import read_positions

HEADER = (
    "fund_code,holding_units,average_cost_per_unit,parent_strategy,child_strategy\n"
)


def test_negative_exchange_cost():
    positions = read_positions(
        StringIO(HEADER + "512980.SH,1000,-1.797,,\n000001,10,1,,")
    )
    prices = {"512980.SH": FundPrice("512980.SH", 1.2, "market", None, "test")}
    row = value_positions(positions, prices).iloc[0]
    assert row.total_investment_cost == -1797
    assert row.market_value == 1200
    assert pd.isna(row.holding_return_pct)


@pytest.mark.parametrize(
    "row", ["000001,10,-1", "512980.SH,-1,1", "512980.SH,1,-inf", "512980.SH,1,inf"]
)
def test_invalid_position(row):
    with pytest.raises(ValueError, match="Invalid numeric field"):
        read_positions(StringIO(HEADER + row + ",,"))
