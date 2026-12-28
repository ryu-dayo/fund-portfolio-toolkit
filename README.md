# Fund Portfolio Toolkit

A local Python CLI for tracking funds from transaction history and manual holdings.
It reports OTC and exchange-traded funds separately, then combines both markets
for strategy allocation. It never places orders.

## Setup

Use Python 3.14 or later and uv. Run these commands from the repository root.
The copy commands preserve existing files.

```sh
uv sync
cp -n src/config.example.py src/config.py
cp -n data/transactions.example.csv data/transactions.csv
cp -n data/positions.example.csv data/positions.csv
uv run python src/main.py --help
```

Both CSV files must exist. Keep the header in an unused file. The local config,
real ledgers, output directory and private quote adapters are ignored by Git.
Back them up separately. The example config has no live data providers.

## Ledger conventions

- Use six-digit OTC codes with leading zeros and exchange codes such as
  `510300.SH` or `159915.SZ`. A dot selects the exchange provider.
- In `transactions.csv`, use YYYY-MM-DD dates. Same-day trades run in file order.
  Buy and Sell require positive units. Fractional units are accumulated using
  decimal arithmetic without rounding balances to two or four places. Buy adds the fee to the confirmed
  amount. Sell uses net proceeds, so do not deduct the fee again. Use Income
  for cash dividends or reinvested units. Enter zero for unused numeric amounts,
  units or fees. The confirmed NAV can be blank.
- Transactions are grouped by fund and parent strategy. Each group can have
  one nonempty child strategy. An empty parent appears as Unclassified.
- In `positions.csv`, enter units and average cost per unit for holdings
  not covered by transactions. Avoid counting the same units twice.
  Exchange-traded funds may have a negative average cost per unit. Units must
  remain nonnegative. Returns as a percentage are undefined for nonpositive costs.
  Optional realized_pnl and cash_dividend default to zero.
- Holding P&L includes dividends attributed to remaining units. Transaction
  cumulative P&L includes net trade cash flow and all cash dividends, even
  after liquidation. Manual cumulative P&L assumes no prior realized gains
  or losses unless supplied.

## Quotes

Set OTC_FETCHER and EXCHANGE_FETCHER in src/config.py. Each callable receives
a batch of codes and returns a dictionary keyed by the original codes.
For example, this offline fixture exercises the reporting flow with dummy prices.
Replace it before using the report for actual accounting.

```python
from pricing.models import FundPrice

def demo_prices(codes):
    return {
        code: FundPrice(code, 1.0, "market" if "." in code else "nav", None, "demo")
        for code in codes
    }

OTC_FETCHER = EXCHANGE_FETCHER = demo_prices
```

For live quotes, restore your own adapters under src/local_providers.
Raise RuntimeError on a provider outage. Omit unavailable quotes. Only
finite positive prices with matching codes are used. A missing price for an
active position blocks that market's totals and the combined allocation.
Other markets and complete strategies can still be reported. Optional nav,
iopv and premium_rate fields do not affect valuation.

## Usage

```sh
uv run python src/main.py
uv run python src/main.py --strategy core
uv run python src/main.py --export
uv run python src/main.py --backup --export
```

The default run prints OTC value and returns, exchange market value, overall
strategy weights and all configured strategy details. It writes no files.
A named strategy selects only that detail report. Unconfigured names are
grouped by fund code. Names must match the ledger.

- `--export` overwrites output/transaction_positions.csv with the transaction
  summary before pricing. It excludes manual positions and is never read as input.
- `--backup` requires BACKUP_DIR in src/config.py. It saves both ledgers as
  transactions_backup.csv and positions_backup.csv. Both copies are checked
  before either file is replaced. An empty source or a file smaller than 80%
  of its previous backup cancels the backup. Each file is replaced individually.
  Configuration and private adapters need separate backups.

## Strategy rules

In src/config.py, define a tuple of strategies. Keep the trailing comma for
a single entry. The following thresholds are examples only.

```python
from portfolio.strategy import Strategy, StrategyRule

STRATEGIES = (
    Strategy("core", group_by="child_strategy", rules=(
        StrategyRule("gold", "weight", "<", 0.20, "Below lower limit"),
        StrategyRule("gold", "market_value", ">=", 10000, "Review allocation"),
    )),
)
```

Group by fund_code (default) or child_strategy. Rules support <, <=, > and >=.
Weights are fractions of the selected strategy, not the entire account.
Targets must exist in the ledger. Previously held targets with no active units
have zero weight when the strategy still has value. With zero total value,
weight is undefined. Alerts are printed only when the CLI runs.

## Development

```sh
uv run python -m pytest -q
uv run ruff check src tests
git diff HEAD --check
```

Tests use synthetic data and temporary directories. The Eastmoney parser test
is skipped when the optional private adapter is absent.
