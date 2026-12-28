import math
import operator
from dataclasses import dataclass

import pandas as pd

from portfolio.allocation import calculate_allocation

COMPARISONS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}
METRICS = {
    "weight": "weight",
    "market_value": "market_value",
    "持仓占比": "weight",
    "市值": "market_value",
}


@dataclass(frozen=True)
class StrategyRule:
    target: str
    metric: str
    operator: str
    threshold: float
    action: str

    def __post_init__(self) -> None:
        if self.metric not in METRICS or self.operator not in COMPARISONS:
            raise ValueError(f"Unsupported condition: {self.metric} {self.operator}")
        if (
            not math.isfinite(self.threshold)
            or self.threshold < 0
            or (METRICS[self.metric] == "weight" and self.threshold > 1)
        ):
            raise ValueError(
                f"Invalid threshold {self.threshold}. Use a nonnegative value and a weight between 0 and 1."
            )


@dataclass(frozen=True)
class Strategy:
    name: str
    group_by: str = "fund_code"
    rules: tuple[StrategyRule, ...] = ()

    def analyze(self, positions: pd.DataFrame) -> pd.DataFrame:
        """Summarize active holdings. Weight is a fraction of this strategy's value."""
        if self.group_by not in ("fund_code", "child_strategy"):
            raise ValueError(f"Unsupported grouping: {self.group_by!r}")

        name = self.name.strip()
        selected = positions["parent_strategy"].eq(name)

        if not name or not selected.any():
            raise ValueError(f"No matching strategy in ledger: {self.name!r}")

        active = positions.loc[selected & positions["holding_units"].gt(0)]
        groups = active[self.group_by]
        if groups.fillna("").eq("").any():
            raise ValueError(f"{self.name}: missing {self.group_by}")

        result = calculate_allocation(active, groups)
        if self.rules:
            known = set(positions.loc[selected, self.group_by].dropna()) - {""}
            targets = {rule.target for rule in self.rules}
            if unknown := targets - known:
                raise ValueError(f"Unknown targets in {name}: {sorted(unknown)}")
            # Keep previously held targets visible at zero after liquidation.
            result = result.set_index(self.group_by)
            for target in sorted(targets - set(result.index)):
                result.loc[target] = [
                    0.0,
                    0.0 if result["market_value"].sum() > 0 else float("nan"),
                ]
            result = result.reset_index()
        return result

    def evaluate_rules(self, result: pd.DataFrame) -> list[str]:
        values = result.set_index(self.group_by)
        alerts = []
        for rule in self.rules:
            metric = METRICS[rule.metric]
            value = values.at[rule.target, metric]
            if pd.notna(value) and COMPARISONS[rule.operator](value, rule.threshold):
                fmt = ".2%" if metric == "weight" else ".2f"
                alerts.append(
                    f"{rule.target} {metric.replace('_', ' ')} {value:{fmt}} "
                    f"{rule.operator} {rule.threshold:{fmt}} - {rule.action}"
                )
        return alerts
