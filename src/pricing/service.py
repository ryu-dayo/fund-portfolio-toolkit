import logging
import math

import pandas as pd

from .models import FundPrice
from .protocol import PriceFetcher

logger = logging.getLogger(__name__)


class PricingService:
    def __init__(
        self,
        exchange_fetcher: PriceFetcher | None = None,
        otc_fetcher: PriceFetcher | None = None,
    ) -> None:
        self.exchange_fetcher = exchange_fetcher
        self.otc_fetcher = otc_fetcher

    def get_fund_prices(
        self,
        codes: pd.Series,
    ) -> dict[str, FundPrice]:

        codes = codes.dropna().astype(str).str.strip().drop_duplicates()
        codes = codes[codes.ne("")]

        mask = codes.str.contains(".", regex=False)

        exchange_codes = codes[mask].tolist()
        otc_codes = codes[~mask].tolist()

        prices: dict[str, FundPrice] = {}

        for market, fetcher, market_codes in (
            ("exchange", self.exchange_fetcher, exchange_codes),
            ("otc", self.otc_fetcher, otc_codes),
        ):
            if fetcher is None or not market_codes:
                continue
            try:
                quotes = fetcher(market_codes)
            except RuntimeError as exc:
                logger.warning("%s price fetch failed: %s", market, exc)
                continue
            for code in market_codes:
                quote = quotes.get(code)
                if quote is None:
                    continue
                price = quote.price_per_unit
                if quote.fund_code != code or not math.isfinite(price) or price <= 0:
                    logger.warning("Invalid %s price for %s", market, code)
                    continue
                prices[code] = quote

        return prices
