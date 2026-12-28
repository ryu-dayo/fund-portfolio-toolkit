from pathlib import Path

from pricing.protocol import PriceFetcher

BACKUP_DIR: Path | None = None

EXCHANGE_FETCHER: PriceFetcher | None = None
OTC_FETCHER: PriceFetcher | None = None

# Configured strategies run by default. These thresholds are examples only.
# from portfolio.strategy import Strategy, StrategyRule
# STRATEGIES = (
#     Strategy("永久组合", group_by="child_strategy", rules=(
#         StrategyRule("黄金", "weight", "<", 0.20, "Below lower limit"),
#         StrategyRule("黄金", "weight", ">", 0.46, "Above upper limit"),
#     )),
# )
