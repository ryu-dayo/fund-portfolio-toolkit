import pandas as pd
import pytest

from portfolio.strategy import Strategy, StrategyRule


@pytest.mark.parametrize("units,expected", [(1, False), (0, True)])
def test_strict_threshold_and_closed_target(units, expected):
    positions = pd.DataFrame(
        {
            "parent_strategy": ["core", "core", "other"],
            "child_strategy": ["gold", "stocks", "stocks"],
            "holding_units": [units, 4, 100],
            "market_value": [units, 4, 100],
        }
    )
    strategy = Strategy(
        "core", "child_strategy", (StrategyRule("gold", "weight", "<", 0.2, "low"),)
    )
    result = strategy.analyze(positions)
    assert result.weight.sum() == pytest.approx(1)
    assert bool(strategy.evaluate_rules(result)) is expected


def test_report_left_aligns_mixed_names(capsys):
    from reporting import render_amount_breakdown

    render_amount_breakdown(
        pd.DataFrame(
            {
                "name": ["Unclassified", "永久组合"],
                "market_value": [30.0, 70.0],
                "weight": [0.3, 0.7],
            }
        )
    )
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("Unclassified")
    assert lines[1].startswith("永久组合")
