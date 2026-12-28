import json

import pandas as pd
import pytest

from pricing.models import FundPrice
from pricing.service import PricingService


@pytest.mark.parametrize("bad", [0, -1, float("inf"), float("nan")])
def test_invalid_quote_does_not_hide_other_funds(bad):
    def fetch(codes):
        return {
            c: FundPrice(c, p, "nav", None, "test") for c, p in zip(codes, [bad, 1.2])
        }

    prices = PricingService(otc_fetcher=fetch).get_fund_prices(
        pd.Series(["000001", "000002"])
    )
    assert list(prices) == ["000002"]


def test_local_eastmoney_mixed_batch():
    provider = pytest.importorskip("local_providers.eastmoney").EastmoneyProvider()
    items = [
        {"FCODE": str(i), "DWJZ": v}
        for i, v in enumerate([None, "", "-", "NaN", "inf", "0", -1, False, "1.2345"])
    ]
    prices = provider._parse_fund_prices(json.dumps({"Data": {"KFS": items}}))
    assert list(prices) == ["8"]
    assert prices["8"].price_per_unit == prices["8"].nav == 1.2345
