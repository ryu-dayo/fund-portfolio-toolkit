import logging

import pandas as pd
import pytest

from pricing.models import FundPrice
from pricing.service import PricingService


def make_price(code: str) -> FundPrice:
    return FundPrice(
        fund_code=code,
        price_per_unit=1.25,
        price_type="nav",
        as_of=None,
        source="fake",
        fund_name="Sample fund",
    )


@pytest.mark.parametrize(
    ("configured_market", "expected_code"),
    [("exchange", "510300.SH"), ("otc", "000001")],
)
def test_unconfigured_market_does_not_block_other_prices(
    configured_market, expected_code
):
    calls = []
    price = make_price(expected_code)

    def fetch(codes):
        calls.append(codes)
        return {expected_code: price}

    service = PricingService(**{f"{configured_market}_fetcher": fetch})
    result = service.get_fund_prices(pd.Series(["510300.SH", "000001"]))

    assert calls == [[expected_code]]
    assert result == {expected_code: price}
    assert result[expected_code].fund_name == "Sample fund"


@pytest.mark.parametrize("failed_market", ["exchange", "otc"])
@pytest.mark.parametrize("error_type", [RuntimeError, NotImplementedError])
def test_failed_market_keeps_other_prices(failed_market, error_type, caplog):
    def fail(codes):
        raise error_type("simulated pricing failure")

    def fetch(codes):
        return {code: make_price(code) for code in codes}

    fetchers = {"exchange_fetcher": fetch, "otc_fetcher": fetch}
    fetchers[f"{failed_market}_fetcher"] = fail
    expected_code = "000001" if failed_market == "exchange" else "510300.SH"

    with caplog.at_level(logging.WARNING, logger="pricing.service"):
        result = PricingService(**fetchers).get_fund_prices(
            pd.Series(["510300.SH", "000001"])
        )

    assert list(result) == [expected_code]
    assert f"{failed_market} price fetch failed" in caplog.text
    assert "simulated pricing failure" in caplog.text


def test_fetcher_programming_errors_are_not_hidden():
    def broken(codes):
        raise TypeError("invalid adapter implementation")

    with pytest.raises(TypeError, match="invalid adapter implementation"):
        PricingService(otc_fetcher=broken).get_fund_prices(pd.Series(["000001"]))
