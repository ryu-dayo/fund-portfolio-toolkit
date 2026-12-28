from collections.abc import Callable, Iterable

from .models import FundPrice

PriceFetcher = Callable[[Iterable[str]], dict[str, FundPrice]]
