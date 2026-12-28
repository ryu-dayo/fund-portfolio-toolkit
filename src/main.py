#!/usr/bin/env python3
import argparse
import sys
from pathlib import Path

import pandas as pd

import reporting
from app_paths import POSITIONS_PATH, TRANSACTIONS_PATH
from portfolio.snapshot import build_portfolio_snapshot
from portfolio.strategy import Strategy
from pricing.service import PricingService
from storage.backup import backup_ledgers
from storage.readers import read_positions, read_transactions


def load_positions(*, export: bool = False, backup: bool = False) -> pd.DataFrame:
    import config

    transactions = read_transactions(TRANSACTIONS_PATH)
    manual_positions = read_positions(POSITIONS_PATH)

    if backup:
        backup_ledgers(Path(config.BACKUP_DIR), TRANSACTIONS_PATH, POSITIONS_PATH)

    pricing_service = PricingService(
        exchange_fetcher=config.EXCHANGE_FETCHER,
        otc_fetcher=config.OTC_FETCHER,
    )

    transaction_values, manual_values = build_portfolio_snapshot(
        transactions, manual_positions, pricing_service, export=export
    )
    return pd.concat([transaction_values, manual_values], ignore_index=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Portfolio and strategy report")
    parser.add_argument(
        "--backup",
        action="store_true",
        help="Back up transactions and manual positions to BACKUP_DIR",
    )
    parser.add_argument(
        "--export",
        action="store_true",
        help="Export positions calculated from transactions to CSV",
    )
    parser.add_argument(
        "--strategy",
        metavar="NAME",
        help="Show details for one strategy (default: all configured strategies)",
    )
    args = parser.parse_args()

    import config

    if args.backup and not config.BACKUP_DIR:
        parser.error("Set BACKUP_DIR in config.py first.")
    positions = load_positions(export=args.export, backup=args.backup)
    reporting.render_portfolio_report(positions)
    strategies = getattr(config, "STRATEGIES", ())
    if args.strategy is not None:
        name = args.strategy.strip()
        strategy = next(
            (s for s in strategies if s.name.strip() == name), Strategy(name)
        )
        strategies = (strategy,)

    for strategy in strategies:
        try:
            result = strategy.analyze(positions)
            alerts = strategy.evaluate_rules(result)
        except ValueError as exc:
            if args.strategy is not None:
                parser.error(str(exc))
            print(f"Warning: Skipping {strategy.name}: {exc}", file=sys.stderr)
            continue
        print(strategy.name)
        reporting.render_amount_breakdown(result)
        for alert in alerts:
            print(alert)


if __name__ == "__main__":
    main()
