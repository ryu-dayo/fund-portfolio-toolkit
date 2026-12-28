import sys
from types import SimpleNamespace

import pandas as pd
import pytest

import main
from pricing.models import FundPrice
from storage import writers
from storage.readers import read_transactions
from transactions.analysis import TRANSACTION_SUMMARY_COLUMNS, analyze_transactions


def sample_transactions() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "fund_code": "000001",
                "confirmed_units": 10.0,
                "confirmed_amount": 100.0,
                "fee": 1.0,
                "trade_date": "2024-01-01",
                "transaction_type": "Buy",
                "parent_strategy": "core",
                "child_strategy": "alpha",
            },
            {
                "fund_code": "000001",
                "confirmed_units": 0.0,
                "confirmed_amount": 10.0,
                "fee": 0.0,
                "trade_date": "2024-01-02",
                "transaction_type": "Income",
                "parent_strategy": "core",
                "child_strategy": "",
            },
            {
                "fund_code": "000001",
                "confirmed_units": 4.0,
                "confirmed_amount": 60.0,
                "fee": 0.0,
                "trade_date": "2024-01-03",
                "transaction_type": "Sell",
                "parent_strategy": "core",
                "child_strategy": "",
            },
            {
                "fund_code": "000001",
                "confirmed_units": 1.0,
                "confirmed_amount": 0.0,
                "fee": 0.0,
                "trade_date": "2024-01-04",
                "transaction_type": "Income",
                "parent_strategy": "core",
                "child_strategy": "",
            },
            {
                "fund_code": "000001",
                "confirmed_units": 2.0,
                "confirmed_amount": 20.0,
                "fee": 0.0,
                "trade_date": "2024-01-01",
                "transaction_type": "Buy",
                "parent_strategy": "satellite",
                "child_strategy": "beta",
            },
        ]
    )


def test_analyze_transactions_preserves_position_algorithm():
    actual = analyze_transactions(sample_transactions())
    expected = pd.DataFrame(
        [
            ["000001", 60.6, 7.0, 8.6571, "core", "alpha", 6.0, 10.0, -41.0],
            ["000001", 20.0, 2.0, 10.0, "satellite", "beta", 0.0, 0.0, -20.0],
        ],
        columns=TRANSACTION_SUMMARY_COLUMNS,
    )

    pd.testing.assert_frame_equal(actual, expected)


@pytest.fixture
def ledger(tmp_path, monkeypatch):
    tx = tmp_path / "transactions.csv"
    manual = tmp_path / "positions.csv"
    sample_transactions().to_csv(tx, index=False)
    manual.write_text(
        "fund_code,holding_units,average_cost_per_unit,parent_strategy\n510300.SH,2,4,core\n"
    )
    monkeypatch.setattr(main, "TRANSACTIONS_PATH", tx)
    monkeypatch.setattr(main, "POSITIONS_PATH", manual)
    monkeypatch.setattr(writers, "TRANSACTION_POSITIONS_PATH", tmp_path / "export.csv")

    def fetch(codes):
        return {
            c: FundPrice(c, 10, "market" if "." in c else "nav", None, "test")
            for c in codes
        }

    config = SimpleNamespace(
        EXCHANGE_FETCHER=fetch, OTC_FETCHER=fetch, BACKUP_DIR=tmp_path / "backup"
    )
    monkeypatch.setitem(sys.modules, "config", config)
    return config


def test_valuation_and_optional_files(ledger, tmp_path):
    result = main.load_positions()
    assert result.market_value.tolist() == [70, 20, 20]
    assert result.unrealized_pnl.tolist() == [15.4, 0, 12]
    assert result.cumulative_pnl.tolist() == [39, 0, 12]
    assert not writers.TRANSACTION_POSITIONS_PATH.exists()
    assert not ledger.BACKUP_DIR.exists()
    main.load_positions(backup=True, export=True)
    assert (
        ledger.BACKUP_DIR / "transactions_backup.csv"
    ).read_bytes() == main.TRANSACTIONS_PATH.read_bytes()
    assert (
        ledger.BACKUP_DIR / "positions_backup.csv"
    ).read_bytes() == main.POSITIONS_PATH.read_bytes()
    assert len(pd.read_csv(writers.TRANSACTION_POSITIONS_PATH)) == 2


@pytest.mark.parametrize(
    "field,value",
    [
        ("transaction_type", "Other"),
        ("confirmed_units", 99),
        ("child_strategy", "wrong"),
    ],
)
def test_invalid_ledger_preserves_backup(ledger, field, value):
    main.load_positions(backup=True)
    backup = ledger.BACKUP_DIR / "transactions_backup.csv"
    before = backup.read_bytes()
    data = sample_transactions()
    data.loc[2, field] = value
    data.to_csv(main.TRANSACTIONS_PATH, index=False)
    with pytest.raises(ValueError):
        main.load_positions(backup=True)
    assert backup.read_bytes() == before
    assert set(ledger.BACKUP_DIR.iterdir()) == {
        backup,
        ledger.BACKUP_DIR / "positions_backup.csv",
    }


def test_missing_exchange_prices_keep_otc_report(ledger, monkeypatch, capsys):
    ledger.EXCHANGE_FETCHER = None
    monkeypatch.setattr(sys, "argv", ["main"])
    main.main()
    text = capsys.readouterr().out
    assert "90.00" in text and "510300.SH" in text
    assert "Strategies" not in text


def test_default_and_named_strategy(ledger, monkeypatch, capsys):
    from portfolio.strategy import Strategy, StrategyRule

    ledger.STRATEGIES = (
        Strategy("core", rules=(StrategyRule("510300.SH", "weight", "<", 0.3, "low"),)),
        Strategy("satellite"),
    )
    for args, count in [
        ([], 1),
        (["--strategy", "core"], 1),
        (["--strategy", "satellite"], 0),
    ]:
        monkeypatch.setattr(sys, "argv", ["main", *args])
        main.main()
        assert capsys.readouterr().out.count(" - low") == count


@pytest.mark.parametrize(
    "field,value",
    [
        ("fund_code", " "),
        ("trade_date", "2026-02-30"),
        ("fee", -1),
        ("confirmed_units", 0),
        ("confirmed_amount", "inf"),
    ],
)
def test_validation(ledger, field, value):
    data = sample_transactions().astype({field: object})
    data.loc[0, field] = value
    data.to_csv(main.TRANSACTIONS_PATH, index=False)
    with pytest.raises(ValueError, match="rows .*2"):
        read_transactions(main.TRANSACTIONS_PATH)


def test_fractional_units_survive_partial_sale_and_reinvestment(ledger):
    data = sample_transactions().iloc[:4].copy()
    data["confirmed_units"] = [1.004, 0, 1, 0.00001]
    data.to_csv(main.TRANSACTIONS_PATH, index=False)
    row = main.load_positions(export=True).iloc[0]
    assert row.holding_units == 0.00401
    assert row.total_investment_cost > 0
    assert (
        pd.read_csv(writers.TRANSACTION_POSITIONS_PATH).holding_units.iloc[0] == 0.00401
    )
    data.loc[2, "confirmed_units"] = 1.005
    with pytest.raises(ValueError, match="exceeds"):
        analyze_transactions(data)


def test_exact_liquidation():
    data = sample_transactions().iloc[:3].copy()
    data["confirmed_units"] = [0.1, 0.2, 0.3]
    row = analyze_transactions(data).iloc[0]
    assert row.holding_units == row.total_investment_cost == 0


def test_shrunken_positions_protect_both_backups(ledger):
    main.POSITIONS_PATH.write_text(
        main.POSITIONS_PATH.read_text() + "159915.SZ,25,2,satellite\n" * 3
    )
    main.load_positions(backup=True)
    before = {p.name: p.read_bytes() for p in ledger.BACKUP_DIR.iterdir()}
    main.POSITIONS_PATH.write_text("fund_code,holding_units,average_cost_per_unit\n")
    main.TRANSACTIONS_PATH.write_text(main.TRANSACTIONS_PATH.read_text() + "\n")
    with pytest.raises(ValueError, match="positions.csv"):
        main.load_positions(backup=True)
    assert {p.name: p.read_bytes() for p in ledger.BACKUP_DIR.iterdir()} == before
