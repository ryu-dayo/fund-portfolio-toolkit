from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class FundPrice:
    fund_code: str
    price_per_unit: float
    price_type: str
    as_of: datetime | None
    source: str
    fund_name: str = ""
    nav: float | None = None
    iopv: float | None = None
    premium_rate: float | None = None  # Fraction, e.g. 0.0011 for 0.11%.
