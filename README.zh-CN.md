# 基金记账与策略分析工具

从交易流水还原持仓，合并手动记录的基金，按市场展示资产，再按策略计算市值和占比。工具只在运行时查询行情和检查规则，不会自动交易。

## 快速开始

在项目根目录使用 Python 3.14 或更高版本和 uv。首次使用时执行以下命令。macOS 和 Linux 下的 `cp -n` 会保留已有文件。

```sh
uv sync
cp -n src/config.example.py src/config.py
cp -n data/transactions.example.csv data/transactions.csv
cp -n data/positions.example.csv data/positions.csv
uv run python src/main.py --help
```

两张 CSV 都要存在。暂时不用的表保留表头即可。仓库不包含私人行情接口，示例配置也没有启用取价。未配置行情时仍可用 `--export` 核对交易持仓。

| 目的 | 命令 |
|---|---|
| 查看总账和所有已配置策略 | `uv run python src/main.py` |
| 查看总账和指定策略 | `uv run python src/main.py --strategy 永久组合` |
| 导出流水计算出的持仓 | `uv run python src/main.py --export` |
| 备份两张账表并导出持仓 | `uv run python src/main.py --backup --export` |

默认运行不会改写账本、备份或导出文件。命令行参数可以组合使用。

## 如何记账

同一笔份额只记录一次。两张表会直接合并，不会根据基金代码去重。基金代码要保留前导零。代码包含英文句点时走场内接口，例如 `510300.SH`、`159915.SZ`。其余代码走场外接口。

### 有完整流水的基金

编辑 [交易表模板](data/transactions.example.csv) 对应的本地文件 `data/transactions.csv`。以下是虚构的记账示例。

```csv
fund_code,confirmed_units,confirmed_nav,confirmed_amount,fee,trade_date,transaction_type,parent_strategy,child_strategy
000001,10,10,100,1,2026-01-05,Buy,示例组合,股票
000001,0,,10,0,2026-01-06,Income,示例组合,股票
000001,4,15,60,0,2026-01-07,Sell,示例组合,股票
000001,1,,0,0,2026-01-08,Income,示例组合,股票
```

| 类型 | 份额 confirmed_units | 金额 confirmed_amount | 手续费 fee |
|---|---|---|---|
| Buy 买入 | 实际确认份额 | 不含手续费的买入金额 | 另计入成本 |
| Sell 卖出 | 实际卖出份额 | 扣费后到账金额 | 不再重复扣除 |
| Income 现金分红 | 0 | 到账金额 | 填 0 |
| Income 红利再投 | 新增份额 | 填 0 | 填 0 |

- 日期使用 `YYYY-MM-DD`，同日交易按文件顺序处理。买卖份额必须大于零。份额、金额、手续费不可留空。
- 交易确认净值 `confirmed_nav` 可留空。计算采用确认金额和份额。按实际确认份额录入。份额加减使用十进制计算，不固定舍入到两位或四位。
- 同一基金在不同父策略下独立核算。卖出时要沿用买入时的父策略。同一基金在同一父策略下只能有一个非空子策略。
- 再投资时不要把同一笔分红同时填成现金和新增份额，否则两项都会计入。

### 只有当前持仓的基金

编辑 [持仓表模板](data/positions.example.csv) 对应的本地文件 `data/positions.csv`。

```csv
fund_code,holding_units,average_cost_per_unit,parent_strategy,child_strategy
510300.SH,100,3.50,示例组合,股票
159915.SZ,200,-0.25,,
```

`holding_units` 为当前份额，不能为负。`average_cost_per_unit` 是每份成本，场内允许负成本。父策略和子策略可以留空。手动记录需要自行更新份额和成本。

可选字段 `realized_pnl` 和 `cash_dividend` 默认取 0。成本已经包含历史卖出或分红影响时，避免再次计入相同收益。

## 如何核对报表

| 输出 | 计算范围 |
|---|---|
| OTC funds | 场外基金，包括两张表中的场外持仓 |
| Total Value | 每笔持仓的份额乘以当前价格，逐笔保留两位小数后汇总 |
| Holding P&L | 场外在持市值减剩余成本，加归属剩余份额的现金分红 |
| Cumulative P&L | 流水持仓按市值加累计现金分红和交易净现金流计算，含已清仓记录。手动持仓按持有收益加已实现收益计算 |
| Exchange-traded funds | 场内只展示市值，避免将券商摊薄成本推算的收益当作实际浮盈浮亏 |
| Strategies | 两个市场合并后按父策略汇总，占比分母包含未分类持仓 |
| Unclassified | 未填写父策略的持仓 |

以上面的四笔流水为例，买入成本为 101 元。卖出四成后成本剩 60.60 元，现金分红中仍归属持仓的部分为 6 元。再投后共 7 份。假设当前净值为 10 元，市值为 70 元，持有收益为 15.40 元，累计收益为 39 元。

## 行情配置

在 `src/config.py` 中设置 `OTC_FETCHER` 和 `EXCHANGE_FETCHER`。如果本地已经有对应的私人模块，可以使用以下配置。

```python
from local_providers.eastmoney import EastmoneyProvider
from local_providers.tencent import get_exchange_prices

OTC_FETCHER = EastmoneyProvider().get_otc_prices
EXCHANGE_FETCHER = get_exchange_prices
```

自行接入时，取价函数接收一批基金代码，返回以原始代码为键、[FundPrice](src/pricing/models.py) 为值的字典。场内使用市场价，场外使用单位净值。可选字段 `nav`、`iopv`、`premium_rate` 不参与当前估值。折溢价率按小数保存，例如 0.0011 代表 0.11%。

只请求有持仓的代码。价格须为有限正数，缺价时省略对应代码。服务会捕获取价函数抛出的 `RuntimeError`，继续查询另一个市场。缺价市场暂停汇总，全账户策略占比也会跳过。价格完整的单个策略仍可分析。

## 策略与提醒

在 `src/config.py` 中配置需要自动分析的策略。下例阈值仅用于演示。只配置一个策略时，保留外层元组的末尾逗号。

```python
from portfolio.strategy import Strategy, StrategyRule

STRATEGIES = (
    Strategy(
        name="示例组合",
        group_by="child_strategy",
        rules=(
            StrategyRule("股票", "weight", ">", 0.60, "Above upper limit"),
            StrategyRule("股票", "market_value", "<", 1000, "Below lower limit"),
        ),
    ),
)
```

- 默认分析全部已配置策略。`--strategy` 只替换本次明细列表，仍然展示总账。指定账本中存在但未配置的策略时，按基金代码分组。
- 默认分组字段为 `fund_code`。使用 `child_strategy` 时，所有在持记录都需要填写子策略。
- 规则依次填写目标、指标、运算符、阈值、提醒文本。支持 `<`、`<=`、`>`、`>=`。市值用金额，权重用 0 到 1 的小数。权重分母仅包含当前策略。
- 规则目标必须能在账本中找到。已有历史记录且已清仓的目标在策略仍有市值时按 0% 检查。整个策略市值为零时占比无定义。

## 备份和导出

在 `src/config.py` 中指定备份目录，例如 `BACKUP_DIR = Path.home() / "fund-backups"`。

- `--backup` 同时备份两张账表，分别生成 `transactions_backup.csv` 和 `positions_backup.csv`。两份副本都通过校验后才逐个替换旧文件。任一源文件为空或体积不足上次备份的 80% 时，本次备份会中止。
- `--export` 在取价前覆盖 `output/transaction_positions.csv`。文件包含从流水计算的持仓和已清仓记录，不包含手动持仓。下次计算不会读取它。
- Git 忽略真实账本、私人配置、私人行情模块和导出目录。请另行备份配置与私人模块。

## 测试

```sh
uv run python -m pytest -q
uv run python -m pytest -v tests/test_workflow.py
uv run python -m pytest -k negative_exchange_cost
uv run ruff check src tests
uv run ruff format --check src tests
git diff HEAD --check
```

测试用临时目录和模拟行情验证计算，不需要访问真实账户。缺少本地东方财富模块时，对应解析测试会跳过。测试通过不代表外部行情接口当前可用。
